import logging

from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import Application, ContextTypes, MessageHandler, filters

from bq_client import BigQueryClient
from charts import ChartGenerator
from config import ADJUST_PRODUCTS
from formatters import ReportFormatter
from queries import MarketingQueries
from handlers.start import BTN_OVERVIEW, is_allowed

logger = logging.getLogger(__name__)



def _split_text(text: str, limit: int = 4096) -> list:
    """Разбить текст на части не более limit символов (по последнему \n)."""
    if len(text) <= limit:
        return [text]
    parts = []
    while text:
        if len(text) <= limit:
            parts.append(text)
            break
        split_at = text.rfind('\n', 0, limit)
        if split_at == -1:
            split_at = limit
        parts.append(text[:split_at])
        text = text[split_at:].lstrip('\n')
    return parts



async def overview_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Обработчик текстовой кнопки «📋 Общая сводка».

    Логика ИДЕНТИЧНА оригинальному MarketingReportBot.send():
      1. Загрузить все данные из BigQuery (те же запросы)
      2. Сформировать текст через ReportFormatter.build(o, g, f, y, a, op)
      3. send_message(text, parse_mode=HTML) — ТЕКСТ ПЕРВЫМ
      4. send_photo(chart) для каждого графика — как в оригинале
    """
    user = update.effective_user
    if not is_allowed(user.id):
        await update.message.reply_text("⛔ Доступ запрещён.")
        return

    chat_id = update.effective_chat.id

    loading_msg = await context.bot.send_message(
        chat_id,
        "⏳ Загружаю данные из BigQuery, это займёт около минуты...",
    )

    bq = BigQueryClient()
    q  = MarketingQueries()
    ch = ChartGenerator()
    fmt = ReportFormatter()

    try:
        logger.info("=" * 50)
        logger.info("Общая сводка: начинаю формирование отчёта...")
        logger.info("=" * 50)

        logger.info("Загружаю органику...")
        o = (bq.execute_query(q.organic_traffic_summary()) or [{}])[0]
        logger.info(f"Organic: {o}")

        logger.info("Загружаю Google Ads...")
        g = (bq.execute_query(q.google_ads_summary()) or [{}])[0]
        logger.info(f"Google Ads: {g}")

        logger.info("Загружаю Facebook...")
        f = (bq.execute_query(q.facebook_ads_summary()) or [{}])[0]
        logger.info(f"Facebook: {f}")

        logger.info("Загружаю Yandex...")
        y = (bq.execute_query(q.yandex_direct_summary()) or [{}])[0]
        logger.info(f"Yandex: {y}")

        logger.info("Загружаю Adjust (общие)...")
        a = (bq.execute_query(q.adjust_summary()) or [{}])[0]
        logger.info(f"Adjust: {a}")

        logger.info("Загружаю Adjust (organic/paid)...")
        op = (bq.execute_query(q.adjust_organic_paid_summary()) or [{}])[0]
        logger.info(f"Organic/Paid: {op}")

        logger.info("Загружаю данные для графиков...")
        o_d          = bq.execute_query(q.organic_traffic_daily(14))
        g_d          = bq.execute_query(q.google_ads_daily(14))
        f_d          = bq.execute_query(q.facebook_ads_daily(14))
        y_d          = bq.execute_query(q.yandex_direct_daily(14))
        a_d          = bq.execute_query(q.adjust_daily(14))
        op_d         = bq.execute_query(q.adjust_organic_paid_daily(14))
        op_by_prod_d = bq.execute_query(q.adjust_organic_paid_by_product_daily(14))

        logger.info("Формирую текст отчета...")
        text = fmt.build(o, g, f, y, a, op)

        logger.info("Генерирую графики...")
        charts = []

        chart = ch.create_line_chart(
            o_d, 'date', ['users', 'sessions'],
            'Органика: пользователи и сессии', ['Пользователи', 'Сессии'])
        if chart:
            charts.append(('organic.png', chart))

        chart = ch.create_dual_axis_chart(
            g_d, 'date', 'clicks', 'impressions',
            'Google Ads: клики и показы', 'Клики', 'Показы')
        if chart:
            charts.append(('google.png', chart))

        chart = ch.create_line_chart(
            f_d, 'date', ['clicks', 'reach'],
            'Facebook: клики и охват', ['Клики', 'Охват'])
        if chart:
            charts.append(('facebook.png', chart))

        chart = ch.create_dual_axis_chart(
            y_d, 'date', 'clicks', 'impressions',
            'Yandex Direct: клики и показы', 'Клики', 'Показы')
        if chart:
            charts.append(('yandex.png', chart))

        chart = ch.create_multi_product_chart(
            a_d, 'date', 'product', 'installs',
            'Установки по продуктам (всего)')
        if chart:
            charts.append(('adjust_total.png', chart))

        chart = ch.create_organic_paid_chart(op_d, 'Все продукты: Organic vs Paid')
        if chart:
            charts.append(('organic_paid_total.png', chart))

        for product in [p["display_name"] for p in ADJUST_PRODUCTS]:
            chart = ch.create_product_organic_paid_chart(op_by_prod_d, product)
            if chart:
                charts.append((f'{product.lower()}_organic_paid.png', chart))

        logger.info(f"Отправляю отчёт пользователю {user.id}...")

        try:
            await loading_msg.delete()
        except Exception:
            pass

        for chunk in _split_text(text):
            await context.bot.send_message(chat_id, chunk, parse_mode=ParseMode.HTML)

        for name, buf in charts:
            buf.seek(0)
            await context.bot.send_photo(chat_id, buf, filename=name)

        logger.info(f"✅ Отчёт отправлен пользователю {user.id}")
        logger.info("=" * 50)

    except Exception as e:
        logger.error(f"Ошибка при формировании общей сводки: {e}")
        import traceback
        logger.error(traceback.format_exc())
        try:
            await loading_msg.delete()
        except Exception:
            pass
        await context.bot.send_message(
            chat_id,
            f"❌ Ошибка при загрузке данных:\n\n<code>{e}</code>",
            parse_mode=ParseMode.HTML,
        )



async def send_overview_to_users(
    bot,
    user_ids: list,
    bq: BigQueryClient,
) -> None:
    """
    Отправить полный отчёт списку пользователей.
    Идентичная логика: текст первым, затем графики.
    """
    q   = MarketingQueries()
    ch  = ChartGenerator()
    fmt = ReportFormatter()

    try:
        logger.info("=" * 50)
        logger.info("Начинаю формирование отчёта (рассылка)...")
        logger.info("=" * 50)

        o  = (bq.execute_query(q.organic_traffic_summary()) or [{}])[0]
        g  = (bq.execute_query(q.google_ads_summary()) or [{}])[0]
        f  = (bq.execute_query(q.facebook_ads_summary()) or [{}])[0]
        y  = (bq.execute_query(q.yandex_direct_summary()) or [{}])[0]
        a  = (bq.execute_query(q.adjust_summary()) or [{}])[0]
        op = (bq.execute_query(q.adjust_organic_paid_summary()) or [{}])[0]

        o_d          = bq.execute_query(q.organic_traffic_daily(14))
        g_d          = bq.execute_query(q.google_ads_daily(14))
        f_d          = bq.execute_query(q.facebook_ads_daily(14))
        y_d          = bq.execute_query(q.yandex_direct_daily(14))
        a_d          = bq.execute_query(q.adjust_daily(14))
        op_d         = bq.execute_query(q.adjust_organic_paid_daily(14))
        op_by_prod_d = bq.execute_query(q.adjust_organic_paid_by_product_daily(14))

        text = fmt.build(o, g, f, y, a, op)

        charts = []

        chart = ch.create_line_chart(
            o_d, 'date', ['users', 'sessions'],
            'Органика: пользователи и сессии', ['Пользователи', 'Сессии'])
        if chart:
            charts.append(('organic.png', chart))

        chart = ch.create_dual_axis_chart(
            g_d, 'date', 'clicks', 'impressions',
            'Google Ads: клики и показы', 'Клики', 'Показы')
        if chart:
            charts.append(('google.png', chart))

        chart = ch.create_line_chart(
            f_d, 'date', ['clicks', 'reach'],
            'Facebook: клики и охват', ['Клики', 'Охват'])
        if chart:
            charts.append(('facebook.png', chart))

        chart = ch.create_dual_axis_chart(
            y_d, 'date', 'clicks', 'impressions',
            'Yandex Direct: клики и показы', 'Клики', 'Показы')
        if chart:
            charts.append(('yandex.png', chart))

        chart = ch.create_multi_product_chart(
            a_d, 'date', 'product', 'installs',
            'Установки по продуктам (всего)')
        if chart:
            charts.append(('adjust_total.png', chart))

        chart = ch.create_organic_paid_chart(op_d, 'Все продукты: Organic vs Paid')
        if chart:
            charts.append(('organic_paid_total.png', chart))

        for product in [p["display_name"] for p in ADJUST_PRODUCTS]:
            chart = ch.create_product_organic_paid_chart(op_by_prod_d, product)
            if chart:
                charts.append((f'{product.lower()}_organic_paid.png', chart))

        for rid in user_ids:
            try:
                for chunk in _split_text(text):
                    await bot.send_message(rid, chunk, parse_mode=ParseMode.HTML)
                for name, buf in charts:
                    buf.seek(0)
                    await bot.send_photo(rid, buf, filename=name)
                logger.info(f"✅ Отчёт отправлен пользователю {rid}")
            except Exception as e:
                logger.error(f"❌ Ошибка отправки пользователю {rid}: {e}")

    except Exception as e:
        logger.error(f"❌ Критическая ошибка отправки отчёта: {e}")
        import traceback
        logger.error(traceback.format_exc())
        for rid in user_ids:
            try:
                await bot.send_message(rid, f"❌ Ошибка бота:\n\n{str(e)}")
            except Exception:
                pass


def register_overview_handlers(app: Application) -> None:
    """Зарегистрировать MessageHandler для кнопки «📋 Общая сводка»."""
    app.add_handler(
        MessageHandler(filters.Text([BTN_OVERVIEW]), overview_handler)
    )
