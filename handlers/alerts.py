import logging
from datetime import datetime, timedelta

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import Application, ContextTypes, MessageHandler, filters

from bq_client import BigQueryClient
from charts import DigestChartGenerator
from config import ALLOWED_USERS
from formatters import DigestFormatter
from queries import MarketingQueries
from handlers.start import BTN_MORNING, is_allowed

logger = logging.getLogger(__name__)

# Для cron: 09:00 Bishkek = 03:00 UTC
DIGEST_HOUR_UTC   = 3
DIGEST_MINUTE_UTC = 0



async def _send_digest(bot, user_ids: list) -> None:
    """
    Внутренняя функция отправки компактного утреннего дайджеста.
    Вызывается как планировщиком (scheduled_digest_job), так и по кнопке.
    """
    bq  = BigQueryClient()
    q   = MarketingQueries()
    fmt = DigestFormatter()
    dch = DigestChartGenerator()

    try:
        logger.info("=" * 50)
        logger.info("Формирую утренний дайджест...")
        logger.info("=" * 50)

        logger.info("Загружаю Google Ads (сводка)...")
        g = (bq.execute_query(q.google_ads_summary()) or [{}])[0]

        logger.info("Загружаю Facebook Ads (сводка)...")
        f = (bq.execute_query(q.facebook_ads_summary()) or [{}])[0]

        logger.info("Загружаю Yandex Direct (сводка)...")
        y = (bq.execute_query(q.yandex_direct_summary()) or [{}])[0]

        logger.info("Загружаю Adjust (сводка)...")
        a = (bq.execute_query(q.adjust_summary()) or [{}])[0]

        logger.info("Загружаю Adjust (organic/paid сводка)...")
        op = (bq.execute_query(q.adjust_organic_paid_summary()) or [{}])[0]

        logger.info("Загружаю органику GA4 (сводка)...")
        organic_data = (bq.execute_query(q.organic_traffic_summary()) or [{}])[0]

        logger.info("Загружаю данные для графиков (7 дней)...")
        adjust_daily_7       = bq.execute_query(q.adjust_daily(7))
        organic_paid_daily_7 = bq.execute_query(q.adjust_organic_paid_daily(7))

        total_organic  = op.get('total_organic_yesterday', 0) or 0
        total_paid     = op.get('total_paid_yesterday', 0) or 0
        total_installs = total_organic + total_paid

        report_date = datetime.now() - timedelta(days=1)

        logger.info("Формирую текст дайджеста...")
        text = fmt.build(
            google_cost=g.get('yesterday_cost'),
            facebook_cost=f.get('yesterday_cost'),
            yandex_cost=y.get('yesterday_cost'),
            total_installs=total_installs,
            organic_installs=total_organic,
            paid_installs=total_paid,
            organic_users_ga4=organic_data.get('yesterday_users'),
            adjust_summary=a,
            adjust_prev_week=a,   
            report_date=report_date,
        )

        logger.info("Генерирую графики дайджеста...")
        charts = []

        chart1 = dch.create_products_installs_line(adjust_daily_7)
        if chart1:
            charts.append(('digest_products_installs.png', chart1))

        chart2 = dch.create_organic_vs_paid_stacked_bar(organic_paid_daily_7)
        if chart2:
            charts.append(('digest_organic_paid.png', chart2))

        logger.info("Отправляю дайджест %s пользователям...", len(user_ids))
        for uid in user_ids:
            try:
                await bot.send_message(uid, text, parse_mode=ParseMode.HTML)
                for name, buf in charts:
                    buf.seek(0)
                    await bot.send_photo(uid, buf, filename=name)
                logger.info("✅ Дайджест отправлен пользователю.")
            except Exception as e:
                logger.error("❌ Ошибка отправки дайджеста пользователю: %s", e)

        logger.info("=" * 50)
        logger.info("Утренний дайджест успешно отправлен!")
        logger.info("=" * 50)

    except Exception as e:
        logger.error(f"❌ Критическая ошибка дайджеста: {e}")
        import traceback
        logger.error(traceback.format_exc())
        for uid in user_ids:
            try:
                await bot.send_message(uid, f"❌ Ошибка утреннего дайджеста:\n\n{str(e)}")
            except Exception:
                pass



async def morning_report_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Обрабатывает нажатие текстовой кнопки «📈 Утренний отчёт».
    Запускает дайджест вручную для текущего пользователя.
    """
    user = update.effective_user
    if not is_allowed(user.id):
        await update.message.reply_text("⛔ Доступ запрещён.")
        return

    chat_id = update.effective_chat.id

    loading_msg = await context.bot.send_message(
        chat_id,
        "⏳ Формирую утренний дайджест, подождите...",
    )

    await _send_digest(context.bot, [user.id])

    try:
        await loading_msg.delete()
    except Exception:
        pass



async def scheduled_digest_job(bot) -> None:
    """
    Задача планировщика — отправить дайджест всем пользователям из ALLOWED_USERS.
    Вызывается автоматически в 09:00 по Бишкеку (03:00 UTC).
    """
    logger.info(f"⏰ Запуск запланированного дайджеста (UTC: {datetime.utcnow().strftime('%H:%M')})")
    if not ALLOWED_USERS:
        logger.warning("ALLOWED_USERS пуст — дайджест не отправлен.")
        return
    await _send_digest(bot, ALLOWED_USERS)


def setup_scheduler(app: Application) -> AsyncIOScheduler:
    """
    Создаёт APScheduler с задачей утреннего дайджеста.
    (Альтернатива — настройка напрямую в bot.py через on_startup.)

    Расписание: 09:00 Asia/Bishkek = 03:00 UTC
    """
    scheduler = AsyncIOScheduler(timezone="UTC")
    scheduler.add_job(
        func=scheduled_digest_job,
        trigger=CronTrigger(hour=DIGEST_HOUR_UTC, minute=DIGEST_MINUTE_UTC, timezone="UTC"),
        args=[app.bot],
        id="morning_digest",
        name="Утренний дайджест 09:00 Bishkek",
        replace_existing=True,
    )
    logger.info(
        f"Планировщик настроен: дайджест в {DIGEST_HOUR_UTC:02d}:{DIGEST_MINUTE_UTC:02d} UTC "
        f"(09:00 Asia/Bishkek)"
    )
    return scheduler



def register_alert_handlers(app: Application) -> None:
    """Зарегистрировать MessageHandler для кнопки «📈 Утренний отчёт»."""
    app.add_handler(
        MessageHandler(filters.Text([BTN_MORNING]), morning_report_handler)
    )
