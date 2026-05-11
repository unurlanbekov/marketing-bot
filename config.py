import os
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
BIGQUERY_PROJECT = os.getenv('BIGQUERY_PROJECT', 'your-gcp-project-id')
GA4_DATASET = os.getenv('GA4_DATASET', 'ga4_dataset')
GOOGLE_ADS_DATASET = os.getenv('GOOGLE_ADS_DATASET', 'google_ads_dataset')
GOOGLE_ADS_CUSTOMER_ID = os.getenv('GOOGLE_ADS_CUSTOMER_ID', '0000000000')
FACEBOOK_ADS_DATASET = os.getenv('FACEBOOK_ADS_DATASET', 'facebook_ads_dataset')
YANDEX_DATASET = os.getenv('YANDEX_DATASET', 'yandex_ads_dataset')
YANDEX_RAW_TABLE = os.getenv('YANDEX_RAW_TABLE', 'yandex_raw_data')
ADJUST_DATASET = os.getenv('ADJUST_DATASET', 'adjust_dataset')
ALLOWED_USERS = [int(x.strip()) for x in os.getenv('TELEGRAM_RECIPIENT_IDS', '').split(',') if x.strip()]

PRODUCTS = {
    "PRODUCT_A": {
        "display_name": "Product A",
        "keywords": ["PRODUCT_A"],
        "adjust_table": "adjust_product_a",
        "emoji": "📱"
    },
    "PRODUCT_B": {
        "display_name": "Product B",
        "keywords": ["PRODUCT_B"],
        "adjust_table": "adjust_product_b",
        "emoji": "💼"
    },
    "PRODUCT_C": {
        "display_name": "Product C",
        "keywords": ["PRODUCT_C"],
        "adjust_table": "adjust_product_c",
        "emoji": "🧾"
    },
    "PRODUCT_D": {
        "display_name": "Product D",
        "keywords": ["PRODUCT_D"],
        "adjust_table": "adjust_product_d",
        "emoji": "📊"
    },
    "PRODUCT_E": {
        "display_name": "Product E",
        "keywords": ["PRODUCT_E"],
        "adjust_table": None,
        "emoji": "💸"
    },
    "PRODUCT_F": {
        "display_name": "Product F",
        "keywords": ["PRODUCT_F"],
        "adjust_table": None,
        "emoji": "👤"
    },
    "PRODUCT_G": {
        "display_name": "Product G",
        "keywords": ["PRODUCT_G"],
        "adjust_table": None,
        "emoji": "✈️"
    },
    "PRODUCT_H": {
        "display_name": "Product H",
        "keywords": ["PRODUCT_H"],
        "adjust_table": None,
        "emoji": "🔧"
    },
    "PRODUCT_I": {
        "display_name": "Product I",
        "keywords": ["PRODUCT_I"],
        "adjust_table": None,
        "emoji": "🎫"
    },
    "PRODUCT_J": {
        "display_name": "Product J",
        "keywords": ["PRODUCT_J"],
        "adjust_table": None,
        "emoji": "🛒"
    },
    "PRODUCT_K": {
        "display_name": "Product K",
        "keywords": ["PRODUCT_K"],
        "adjust_table": None,
        "emoji": "🎁"
    },
    "PRODUCT_L": {
        "display_name": "Product L",
        "keywords": ["PRODUCT_L"],
        "adjust_table": None,
        "emoji": "➕"
    },
    "PRODUCT_M": {
        "display_name": "Product M",
        "keywords": ["PRODUCT_M"],
        "adjust_table": None,
        "emoji": "💳"
    },
    "PRODUCT_N": {
        "display_name": "Product N",
        "keywords": ["PRODUCT_N"],
        "adjust_table": None,
        "emoji": "📑"
    },
    "PRODUCT_O": {
        "display_name": "Product O",
        "keywords": ["PRODUCT_O"],
        "adjust_table": None,
        "emoji": "🍽 "
 },  
}

ADJUST_PRODUCTS = [
    {
        "metric_prefix": "product_a",
        "display_name": "Product A",
        "kpi_table": os.getenv('ADJUST_PRODUCT_A_KPI_TABLE', 'adjust_product_a_kpis'),
        "realtime_table": os.getenv('ADJUST_PRODUCT_A_REALTIME_TABLE', 'adjust_product_a_real_time'),
    },
    {
        "metric_prefix": "product_b",
        "display_name": "Product B",
        "kpi_table": os.getenv('ADJUST_PRODUCT_B_KPI_TABLE', 'adjust_product_b_kpis'),
        "realtime_table": os.getenv('ADJUST_PRODUCT_B_REALTIME_TABLE', 'adjust_product_b_real_time'),
    },
    {
        "metric_prefix": "product_c",
        "display_name": "Product C",
        "kpi_table": os.getenv('ADJUST_PRODUCT_C_KPI_TABLE', 'adjust_product_c_kpis'),
        "realtime_table": os.getenv('ADJUST_PRODUCT_C_REALTIME_TABLE', 'adjust_product_c_real_time'),
    },
    {
        "metric_prefix": "product_d",
        "display_name": "Product D",
        "kpi_table": os.getenv('ADJUST_PRODUCT_D_KPI_TABLE', 'adjust_product_d_kpis'),
        "realtime_table": os.getenv('ADJUST_PRODUCT_D_REALTIME_TABLE', 'adjust_product_d_real_time'),
    },
]
