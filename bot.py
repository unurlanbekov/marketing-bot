
import logging
import sys

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from telegram.ext import Application

from config import ALLOWED_USERS, TELEGRAM_BOT_TOKEN
from handlers import (
    register_overview_handlers,
    register_product_handlers,
    register_start_handlers,
)
from handlers.alerts import (
    register_alert_handlers,
    scheduled_digest_job,
    DIGEST_HOUR_UTC,
    DIGEST_MINUTE_UTC,
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
)
logger = logging.getLogger(__name__)

_scheduler = AsyncIOScheduler(timezone="UTC")


async def on_startup(application: Application) -> None:
    """Вызывается после инициализации Application, до начала polling."""
    _scheduler.add_job(
        func=scheduled_digest_job,
        trigger=CronTrigger(hour=DIGEST_HOUR_UTC, minute=DIGEST_MINUTE_UTC, timezone="UTC"),
        args=[application.bot],
        id="morning_digest",
        name="Утренний дайджест 09:00 Bishkek",
        replace_existing=True,
    )
    _scheduler.start()
    logger.info(
        f"✅ Планировщик запущен. Дайджест в {DIGEST_HOUR_UTC:02d}:{DIGEST_MINUTE_UTC:02d} UTC "
        f"(09:00 Asia/Bishkek)"
    )


async def on_shutdown(application: Application) -> None:
    """Вызывается при остановке Application."""
    if _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("Планировщик остановлен.")


def main() -> None:
    if not TELEGRAM_BOT_TOKEN:
        logger.error("❌ TELEGRAM_BOT_TOKEN не задан!")
        sys.exit(1)

    if not ALLOWED_USERS:
        logger.warning("⚠️  TELEGRAM_RECIPIENT_IDS не задан — доступ к боту будет закрыт.")
    else:
        logger.info("Разрешённых пользователей: %s", len(ALLOWED_USERS))

    logger.info("Bot token загружен.")

    app = (
        Application.builder()
        .token(TELEGRAM_BOT_TOKEN)
        .post_init(on_startup)
        .post_shutdown(on_shutdown)
        .build()
    )

    register_start_handlers(app)
    register_overview_handlers(app)   
    register_product_handlers(app)     
    register_alert_handlers(app)       

    logger.info("=" * 50)
    logger.info("Marketing Bot запускается...")
    logger.info("=" * 50)

    app.run_polling(
        allowed_updates=["message", "callback_query"],
        drop_pending_updates=True,
    )


if __name__ == "__main__":
    main()
