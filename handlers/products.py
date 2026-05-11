import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.ext import Application, CallbackQueryHandler, ContextTypes, MessageHandler, filters

from bq_client import BigQueryClient
from config import BIGQUERY_PROJECT, PRODUCTS
from formatters import ProductFormatter
from queries import ProductQueries
from handlers.start import BTN_PRODUCTS, CB_PRODUCTS, is_allowed

logger = logging.getLogger(__name__)

CB_PRODUCT_PREFIX = "product_"   
CB_PERIOD_PREFIX  = "period_"    



def build_products_keyboard() -> InlineKeyboardMarkup:
    """Inline-клавиатура выбора продукта (3 кнопки в ряд)."""
    product_list = [
        (key, f"{product['emoji']} {product['display_name']}")
        for key, product in PRODUCTS.items()
    ]
    rows = []
    row = []
    for key, label in product_list:
        row.append(InlineKeyboardButton(label, callback_data=f"{CB_PRODUCT_PREFIX}{key}"))
        if len(row) == 3:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    return InlineKeyboardMarkup(rows)


def build_period_keyboard(product_key: str) -> InlineKeyboardMarkup:
    """Inline-клавиатура выбора периода после выбора продукта."""
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "📅 7 дней",
                callback_data=f"{CB_PERIOD_PREFIX}{product_key}_7",
            ),
            InlineKeyboardButton(
                "📅 30 дней",
                callback_data=f"{CB_PERIOD_PREFIX}{product_key}_30",
            ),
        ],
        [
            InlineKeyboardButton(
                "📅 Текущий месяц",
                callback_data=f"{CB_PERIOD_PREFIX}{product_key}_month",
            ),
        ],
        [InlineKeyboardButton("⬅️ К продуктам", callback_data=CB_PRODUCTS)],
    ])

def build_product_back_keyboard() -> InlineKeyboardMarkup:
    """Inline-кнопка «⬅️ К продуктам» внизу страницы кампаний."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("⬅️ К продуктам", callback_data=CB_PRODUCTS)]
    ])



async def products_menu_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обрабатывает нажатие текстовой кнопки «✳️  Продукты» — показывает список продуктов."""
    if not is_allowed(update.effective_user.id):
        await update.message.reply_text("⛔ Доступ запрещён.")
        return

    await update.message.reply_text(
        "✳️  <b>Выбери продукт</b> для просмотра активных кампаний:",
        reply_markup=build_products_keyboard(),
        parse_mode=ParseMode.HTML,
    )



async def products_back_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обрабатывает нажатие inline «⬅️ К продуктам» — возвращает список продуктов."""
    query = update.callback_query
    await query.answer()

    if not is_allowed(query.from_user.id):
        await query.message.reply_text("⛔ Доступ запрещён.")
        return

    await query.message.edit_text(
        "✳️  <b>Выбери продукт</b> для просмотра активных кампаний:",
        reply_markup=build_products_keyboard(),
        parse_mode=ParseMode.HTML,
    )



async def product_selected_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Обрабатывает нажатие inline-кнопки продукта (product_PRODUCT_A, ...).
    Показывает клавиатуру выбора периода (7 или 30 дней).
    """
    query = update.callback_query
    await query.answer()

    if not is_allowed(query.from_user.id):
        await query.message.reply_text("⛔ Доступ запрещён.")
        return

    product_key = query.data[len(CB_PRODUCT_PREFIX):]
    product_info = PRODUCTS.get(product_key)

    if not product_info:
        await query.message.reply_text("❌ Продукт не найден.")
        return

    display_name = product_info["display_name"]
    emoji        = product_info["emoji"]

    await query.message.edit_text(
        f"📅 <b>{emoji} {display_name}</b> — выбери период:",
        reply_markup=build_period_keyboard(product_key),
        parse_mode=ParseMode.HTML,
    )



async def period_selected_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Обрабатывает нажатие inline-кнопки периода (period_PRODUCT_A_7, period_PRODUCT_A_30, ...).

    Порядок запросов:
      1. Facebook кампании (по keywords за days дней)
      2. Google кампании  (основной; fallback с JOIN если пусто)
      3. Facebook итого   (current vs previous period)
      4. Google итого     (current vs previous period)
    """
    query = update.callback_query
    await query.answer()

    if not is_allowed(query.from_user.id):
        await query.message.reply_text("⛔ Доступ запрещён.")
        return

    raw = query.data[len(CB_PERIOD_PREFIX):]
    parts = raw.rsplit("_", 1)
    if len(parts) != 2:
        await query.message.reply_text("❌ Некорректный формат callback данных.")
        return

    product_key, days_str = parts
    
    is_month = (days_str == "month")
    if is_month:
        from datetime import datetime, timedelta
        today = datetime.now().date()
        first_of_month = today.replace(day=1)
        days = (today - first_of_month).days  # с 1-го числа по вчера
        if days < 1:
            days = 1
    else:
        try:
            days = int(days_str)
        except ValueError:
            await query.message.reply_text("❌ Некорректное значение периода.")
            return

    product_info = PRODUCTS.get(product_key)
    if not product_info:
        await query.message.reply_text("❌ Продукт не найден.")
        return

    display_name = product_info["display_name"]
    keywords     = product_info["keywords"]
    emoji        = product_info["emoji"]

    logger.info(f"[Products] {product_key} | {days}д | keywords={keywords}")

    period_label = "текущий месяц" if is_month else f"{days} дней"
    await query.message.edit_text(
        f"⏳ Загружаю активные кампании для <b>{emoji} {display_name}</b> ({period_label})...",
        parse_mode=ParseMode.HTML,
        reply_markup=None,
    )

    bq = BigQueryClient()

    fb_campaigns = []
    try:
        fb_query = ProductQueries.facebook_campaigns_by_product(BIGQUERY_PROJECT, keywords, days)
        fb_campaigns = bq.execute_query(fb_query)
        logger.info(f"[Facebook] {len(fb_campaigns)} campaigns for {product_key}")
        if not fb_campaigns:
            logger.warning(f"[Facebook] 0 campaigns. Full query:\n{fb_query}")
    except Exception as e:
        logger.error(f"[Facebook] error for {product_key}: {e}")
        fb_campaigns = []

    google_campaigns = []
    try:
        g_query = ProductQueries.google_campaigns_by_product(BIGQUERY_PROJECT, keywords, days)
        google_campaigns = bq.execute_query(g_query)
        logger.info(f"[Google] (no JOIN) {len(google_campaigns)} campaigns for {product_key}")
        if not google_campaigns:
            logger.info(f"[Google] 0 results without JOIN, trying JOIN...")
            g_query_join = ProductQueries.google_campaigns_by_product_join(BIGQUERY_PROJECT, keywords, days)
            google_campaigns = bq.execute_query(g_query_join)
            logger.info(f"[Google] (JOIN) {len(google_campaigns)} campaigns for {product_key}")
    except Exception as e:
        logger.error(f"[Google] error for {product_key}: {e}")
        google_campaigns = []

    fb_current  = {}
    fb_previous = {}
    try:
        fb_totals = bq.execute_query(
            ProductQueries.facebook_product_totals(BIGQUERY_PROJECT, keywords, days)
        )
        fb_current  = next((r for r in fb_totals if r.get('period') == 'current'),  {})
        fb_previous = next((r for r in fb_totals if r.get('period') == 'previous'), {})
        logger.info(f"[Facebook totals] current={fb_current} | previous={fb_previous}")
    except Exception as e:
        logger.error(f"[Facebook totals] error for {product_key}: {e}")

    g_current  = {}
    g_previous = {}
    try:
        g_totals = bq.execute_query(
            ProductQueries.google_product_totals(BIGQUERY_PROJECT, keywords, days)
        )
        g_current  = next((r for r in g_totals if r.get('period') == 'current'),  {})
        g_previous = next((r for r in g_totals if r.get('period') == 'previous'), {})
        logger.info(f"[Google totals] current={g_current} | previous={g_previous}")
    except Exception as e:
        logger.error(f"[Google totals] error for {product_key}: {e}")

    total_spend_current  = (fb_current.get('total_spend', 0) or 0) + (g_current.get('total_spend', 0) or 0)
    total_spend_previous = (fb_previous.get('total_spend', 0) or 0) + (g_previous.get('total_spend', 0) or 0)
    total_clicks_current  = (fb_current.get('total_clicks', 0) or 0) + (g_current.get('total_clicks', 0) or 0)
    total_clicks_previous = (fb_previous.get('total_clicks', 0) or 0) + (g_previous.get('total_clicks', 0) or 0)

    try:
        messages = ProductFormatter.build_campaigns(
            product_display=f"{emoji} {display_name}",
            fb_campaigns=fb_campaigns,
            g_campaigns=google_campaigns,
            days=days,
            fb_current=fb_current,
            fb_previous=fb_previous,
            g_current=g_current,
            g_previous=g_previous,
            period_label=period_label,
        )

        if messages:
            is_only = (len(messages) == 1)
            await query.message.edit_text(
                messages[0],
                parse_mode=ParseMode.HTML,
                reply_markup=build_product_back_keyboard() if is_only else None,
            )
            for i, msg in enumerate(messages[1:], start=1):
                is_last = (i == len(messages) - 1)
                await query.message.reply_text(
                    msg,
                    parse_mode=ParseMode.HTML,
                    reply_markup=build_product_back_keyboard() if is_last else None,
                )
        else:
            await query.message.edit_text(
                ProductFormatter.no_campaigns(f"{emoji} {display_name}", days),
                parse_mode=ParseMode.HTML,
                reply_markup=build_product_back_keyboard(),
            )

    except Exception as e:
        logger.error(f"[Format/Send] error for {product_key}: {e}")
        import traceback
        logger.error(traceback.format_exc())
        await query.message.edit_text(
            f"❌ Ошибка при загрузке данных для <b>{emoji} {display_name}</b>:\n\n"
            f"<code>{e}</code>",
            parse_mode=ParseMode.HTML,
            reply_markup=build_product_back_keyboard(),
        )



def register_product_handlers(app: Application) -> None:
    """Зарегистрировать handlers для раздела «Продукты»."""
    app.add_handler(MessageHandler(filters.Text([BTN_PRODUCTS]), products_menu_handler))
    app.add_handler(CallbackQueryHandler(products_back_callback, pattern=f"^{CB_PRODUCTS}$"))
    app.add_handler(CallbackQueryHandler(product_selected_callback, pattern=f"^{CB_PRODUCT_PREFIX}"))
    app.add_handler(CallbackQueryHandler(period_selected_callback, pattern=f"^{CB_PERIOD_PREFIX}"))
