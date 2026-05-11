import logging

from telegram import ReplyKeyboardMarkup, Update
from telegram.ext import Application, CommandHandler, ContextTypes

from config import ALLOWED_USERS

logger = logging.getLogger(__name__)

CB_PRODUCTS = "products"          

MAIN_KEYBOARD = ReplyKeyboardMarkup(
    [
        ["📋 Общая сводка", "✳️  Продукты"],
        ["📈 Утренний отчёт"],
    ],
    resize_keyboard=True,
    is_persistent=True,
)

BTN_OVERVIEW = "📋 Общая сводка"
BTN_PRODUCTS = "✳️  Продукты"
BTN_MORNING  = "📈 Утренний отчёт"


def is_allowed(user_id: int) -> bool:
    """Проверить доступ пользователя."""
    if not ALLOWED_USERS:
        logger.warning("ALLOWED_USERS пуст — доступ закрыт.")
        return False
    return user_id in ALLOWED_USERS


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик команды /start — показывает постоянную клавиатуру."""
    user = update.effective_user
    if not is_allowed(user.id):
        logger.warning(f"Доступ запрещён для user_id={user.id} (@{user.username})")
        await update.message.reply_text("⛔ Доступ запрещён.")
        return

    logger.info(f"Пользователь {user.id} (@{user.username}) открыл бота")
    await update.message.reply_text(
        f"👋 Привет, {user.first_name}!\n\n"
        "Я бот для маркетинговой отчётности.\n"
        "Используй кнопки меню ниже 👇",
        reply_markup=MAIN_KEYBOARD,
        parse_mode="HTML",
    )


def register_start_handlers(app: Application) -> None:
    """Зарегистрировать /start."""
    app.add_handler(CommandHandler("start", start_command))
