from config import (
    ADJUST_DATASET,
    ADJUST_PRODUCTS,
    BIGQUERY_PROJECT,
    FACEBOOK_ADS_DATASET,
    GA4_DATASET,
    GOOGLE_ADS_CUSTOMER_ID,
    GOOGLE_ADS_DATASET,
    YANDEX_DATASET,
    YANDEX_RAW_TABLE,
)


class MarketingQueries:
    @staticmethod
    def _table(dataset: str, table: str) -> str:
        return f"`{BIGQUERY_PROJECT}.{dataset}.{table}`"

    @staticmethod
    def _google_campaign_stats_table() -> str:
        return MarketingQueries._table(
            GOOGLE_ADS_DATASET,
            f"p_ads_CampaignBasicStats_{GOOGLE_ADS_CUSTOMER_ID}",
        )

    @staticmethod
    def _adjust_kpi_table(product: dict) -> str:
        return MarketingQueries._table(ADJUST_DATASET, product["kpi_table"])

    @staticmethod
    def _adjust_realtime_table(product: dict) -> str:
        return MarketingQueries._table(ADJUST_DATASET, product["realtime_table"])

    @staticmethod
    def organic_traffic_summary() -> str:
        return f"""
        WITH daily_data AS (
            SELECT
                PARSE_DATE('%Y%m%d', event_date) AS date,
                COUNT(DISTINCT user_pseudo_id) AS users,
                COUNT(DISTINCT CONCAT(user_pseudo_id,
                    CAST((SELECT value.int_value FROM UNNEST(event_params) WHERE key = 'ga_session_id') AS STRING))) AS sessions
            FROM `{BIGQUERY_PROJECT}.{GA4_DATASET}.events_*`
            WHERE _TABLE_SUFFIX BETWEEN
                FORMAT_DATE('%Y%m%d', DATE_SUB(CURRENT_DATE(), INTERVAL 14 DAY))
                AND FORMAT_DATE('%Y%m%d', DATE_SUB(CURRENT_DATE(), INTERVAL 1 DAY))
                AND traffic_source.medium = 'organic'
            GROUP BY date
        )
        SELECT
            MAX(CASE WHEN date = DATE_SUB(CURRENT_DATE(), INTERVAL 1 DAY) THEN users END) AS yesterday_users,
            MAX(CASE WHEN date = DATE_SUB(CURRENT_DATE(), INTERVAL 1 DAY) THEN sessions END) AS yesterday_sessions,
            MAX(CASE WHEN date = DATE_SUB(CURRENT_DATE(), INTERVAL 8 DAY) THEN users END) AS last_week_users,
            MAX(CASE WHEN date = DATE_SUB(CURRENT_DATE(), INTERVAL 8 DAY) THEN sessions END) AS last_week_sessions
        FROM daily_data
        """

    @staticmethod
    def organic_traffic_daily(days: int = 14) -> str:
        return f"""
        SELECT
            PARSE_DATE('%Y%m%d', event_date) AS date,
            COUNT(DISTINCT user_pseudo_id) AS users,
            COUNT(DISTINCT CONCAT(user_pseudo_id,
                CAST((SELECT value.int_value FROM UNNEST(event_params) WHERE key = 'ga_session_id') AS STRING))) AS sessions
        FROM `{BIGQUERY_PROJECT}.{GA4_DATASET}.events_*`
        WHERE _TABLE_SUFFIX BETWEEN
            FORMAT_DATE('%Y%m%d', DATE_SUB(CURRENT_DATE(), INTERVAL {days} DAY))
            AND FORMAT_DATE('%Y%m%d', DATE_SUB(CURRENT_DATE(), INTERVAL 1 DAY))
            AND traffic_source.medium = 'organic'
        GROUP BY date
        ORDER BY date
        """

    @staticmethod
    def google_ads_summary() -> str:
        return f"""
        WITH daily_data AS (
            SELECT
                segments_date AS date,
                SUM(metrics_clicks) AS clicks,
                SUM(metrics_impressions) AS impressions,
                SUM(metrics_cost_micros) / 1000000 AS cost_usd,
                SUM(metrics_conversions) AS conversions
            FROM {MarketingQueries._google_campaign_stats_table()}
            WHERE segments_date BETWEEN
                DATE_SUB(CURRENT_DATE(), INTERVAL 14 DAY)
                AND DATE_SUB(CURRENT_DATE(), INTERVAL 2 DAY)
            GROUP BY date
        )
        SELECT
            MAX(CASE WHEN date = DATE_SUB(CURRENT_DATE(), INTERVAL 2 DAY) THEN clicks END) AS yesterday_clicks,
            MAX(CASE WHEN date = DATE_SUB(CURRENT_DATE(), INTERVAL 2 DAY) THEN impressions END) AS yesterday_impressions,
            MAX(CASE WHEN date = DATE_SUB(CURRENT_DATE(), INTERVAL 2 DAY) THEN cost_usd END) AS yesterday_cost,
            MAX(CASE WHEN date = DATE_SUB(CURRENT_DATE(), INTERVAL 2 DAY) THEN conversions END) AS yesterday_conversions,
            MAX(CASE WHEN date = DATE_SUB(CURRENT_DATE(), INTERVAL 9 DAY) THEN clicks END) AS last_week_clicks,
            MAX(CASE WHEN date = DATE_SUB(CURRENT_DATE(), INTERVAL 9 DAY) THEN cost_usd END) AS last_week_cost
        FROM daily_data
        """

    @staticmethod
    def google_ads_daily(days: int = 14) -> str:
        return f"""
        SELECT
            segments_date AS date,
            SUM(metrics_clicks) AS clicks,
            SUM(metrics_impressions) AS impressions,
            SUM(metrics_conversions) AS conversions
        FROM {MarketingQueries._google_campaign_stats_table()}
        WHERE segments_date BETWEEN
            DATE_SUB(CURRENT_DATE(), INTERVAL {days} DAY)
            AND DATE_SUB(CURRENT_DATE(), INTERVAL 2 DAY)
        GROUP BY date
        ORDER BY date
        """

    @staticmethod
    def facebook_ads_summary() -> str:
        return f"""
        WITH daily_data AS (
            SELECT
                date_start AS date,
                SUM(SAFE_CAST(clicks AS INT64)) AS clicks,
                SUM(SAFE_CAST(impressions AS INT64)) AS impressions,
                SUM(SAFE_CAST(reach AS INT64)) AS reach,
                SUM(SAFE_CAST(spend AS FLOAT64)) AS cost_usd
            FROM {MarketingQueries._table(FACEBOOK_ADS_DATASET, 'ad_insights')}
            WHERE date_start BETWEEN
                DATE_SUB(CURRENT_DATE(), INTERVAL 14 DAY)
                AND DATE_SUB(CURRENT_DATE(), INTERVAL 1 DAY)
            GROUP BY date
        )
        SELECT
            MAX(CASE WHEN date = DATE_SUB(CURRENT_DATE(), INTERVAL 1 DAY) THEN clicks END) AS yesterday_clicks,
            MAX(CASE WHEN date = DATE_SUB(CURRENT_DATE(), INTERVAL 1 DAY) THEN impressions END) AS yesterday_impressions,
            MAX(CASE WHEN date = DATE_SUB(CURRENT_DATE(), INTERVAL 1 DAY) THEN reach END) AS yesterday_reach,
            MAX(CASE WHEN date = DATE_SUB(CURRENT_DATE(), INTERVAL 1 DAY) THEN cost_usd END) AS yesterday_cost,
            MAX(CASE WHEN date = DATE_SUB(CURRENT_DATE(), INTERVAL 8 DAY) THEN clicks END) AS last_week_clicks,
            MAX(CASE WHEN date = DATE_SUB(CURRENT_DATE(), INTERVAL 8 DAY) THEN cost_usd END) AS last_week_cost
        FROM daily_data
        """

    @staticmethod
    def facebook_ads_daily(days: int = 14) -> str:
        return f"""
        SELECT
            date_start AS date,
            SUM(SAFE_CAST(clicks AS INT64)) AS clicks,
            SUM(SAFE_CAST(reach AS INT64)) AS reach
        FROM {MarketingQueries._table(FACEBOOK_ADS_DATASET, 'ad_insights')}
        WHERE date_start BETWEEN
            DATE_SUB(CURRENT_DATE(), INTERVAL {days} DAY)
            AND DATE_SUB(CURRENT_DATE(), INTERVAL 1 DAY)
        GROUP BY date
        ORDER BY date
        """

    @staticmethod
    def yandex_direct_summary() -> str:
        return f"""
        WITH daily_data AS (
            SELECT
                date,
                SUM(SAFE_CAST(Clicks AS INT64)) AS clicks,
                SUM(SAFE_CAST(Impressions AS INT64)) AS impressions,
                SUM(SAFE_CAST(Cost AS FLOAT64)) AS cost_rub
            FROM {MarketingQueries._table(YANDEX_DATASET, YANDEX_RAW_TABLE)}
            WHERE date BETWEEN
                DATE_SUB(CURRENT_DATE(), INTERVAL 14 DAY)
                AND DATE_SUB(CURRENT_DATE(), INTERVAL 1 DAY)
            GROUP BY date
        )
        SELECT
            MAX(CASE WHEN date = DATE_SUB(CURRENT_DATE(), INTERVAL 1 DAY) THEN clicks END) AS yesterday_clicks,
            MAX(CASE WHEN date = DATE_SUB(CURRENT_DATE(), INTERVAL 1 DAY) THEN impressions END) AS yesterday_impressions,
            MAX(CASE WHEN date = DATE_SUB(CURRENT_DATE(), INTERVAL 1 DAY) THEN cost_rub END) AS yesterday_cost,
            MAX(CASE WHEN date = DATE_SUB(CURRENT_DATE(), INTERVAL 8 DAY) THEN clicks END) AS last_week_clicks,
            MAX(CASE WHEN date = DATE_SUB(CURRENT_DATE(), INTERVAL 8 DAY) THEN cost_rub END) AS last_week_cost
        FROM daily_data
        """

    @staticmethod
    def yandex_direct_daily(days: int = 14) -> str:
        return f"""
        SELECT
            date,
            SUM(SAFE_CAST(Clicks AS INT64)) AS clicks,
            SUM(SAFE_CAST(Impressions AS INT64)) AS impressions
        FROM {MarketingQueries._table(YANDEX_DATASET, YANDEX_RAW_TABLE)}
        WHERE date BETWEEN
            DATE_SUB(CURRENT_DATE(), INTERVAL {days} DAY)
            AND DATE_SUB(CURRENT_DATE(), INTERVAL 1 DAY)
        GROUP BY date
        ORDER BY date
        """

    @staticmethod
    def adjust_summary() -> str:
        fields = []
        for product in ADJUST_PRODUCTS:
            prefix = product["metric_prefix"]
            table = MarketingQueries._adjust_kpi_table(product)
            fields.extend(
                [
                    f"(SELECT SAFE_CAST(installs AS INT64) FROM {table} "
                    f"WHERE date = DATE_SUB(CURRENT_DATE(), INTERVAL 1 DAY)) AS {prefix}_yesterday",
                    f"(SELECT SAFE_CAST(installs AS INT64) FROM {table} "
                    f"WHERE date = DATE_SUB(CURRENT_DATE(), INTERVAL 8 DAY)) AS {prefix}_last_week",
                    f"(SELECT SAFE_CAST(daus AS FLOAT64) FROM {table} "
                    f"WHERE date = DATE_SUB(CURRENT_DATE(), INTERVAL 1 DAY)) AS {prefix}_dau_yesterday",
                ]
            )
        return "SELECT\n            " + ",\n            ".join(fields)

    @staticmethod
    def adjust_daily(days: int = 14) -> str:
        selects = []
        for product in ADJUST_PRODUCTS:
            selects.append(
                f"""
        SELECT date, '{product["display_name"]}' AS product, SAFE_CAST(installs AS INT64) AS installs
        FROM {MarketingQueries._adjust_kpi_table(product)}
        WHERE date BETWEEN DATE_SUB(CURRENT_DATE(), INTERVAL {days} DAY) AND DATE_SUB(CURRENT_DATE(), INTERVAL 1 DAY)
                """.strip()
            )
        return "\n\n        UNION ALL\n\n        ".join(selects) + "\n\n        ORDER BY date, product"

    @staticmethod
    def _adjust_realtime_union(days: int = None, summary: bool = False, include_product: bool = True) -> str:
        selects = []
        for product in ADJUST_PRODUCTS:
            date_filter = (
                "SAFE.PARSE_DATE('%Y-%m-%d', CAST(date AS STRING)) IN ("
                "DATE_SUB(CURRENT_DATE(), INTERVAL 1 DAY), "
                "DATE_SUB(CURRENT_DATE(), INTERVAL 8 DAY))"
                if summary
                else (
                    "SAFE.PARSE_DATE('%Y-%m-%d', CAST(date AS STRING)) BETWEEN "
                    f"DATE_SUB(CURRENT_DATE(), INTERVAL {days} DAY) AND DATE_SUB(CURRENT_DATE(), INTERVAL 1 DAY)"
                )
            )
            product_column = f"'{product['display_name']}' AS product," if include_product else ""
            selects.append(
                f"""
            SELECT
                SAFE.PARSE_DATE('%Y-%m-%d', CAST(date AS STRING)) AS date,
                {product_column}
                network,
                SAFE_CAST(installs AS INT64) AS installs
            FROM {MarketingQueries._adjust_realtime_table(product)}
            WHERE {date_filter}
                """.strip()
            )
        return "\n\n            UNION ALL\n\n            ".join(selects)

    @staticmethod
    def adjust_organic_paid_summary() -> str:
        product_fields = []
        for product in ADJUST_PRODUCTS:
            prefix = product["metric_prefix"]
            display_name = product["display_name"]
            product_fields.extend(
                [
                    f"MAX(CASE WHEN date = DATE_SUB(CURRENT_DATE(), INTERVAL 1 DAY) AND product = '{display_name}' AND install_type = 'organic' THEN installs END) AS {prefix}_organic_yesterday",
                    f"MAX(CASE WHEN date = DATE_SUB(CURRENT_DATE(), INTERVAL 1 DAY) AND product = '{display_name}' AND install_type = 'paid' THEN installs END) AS {prefix}_paid_yesterday",
                    f"MAX(CASE WHEN date = DATE_SUB(CURRENT_DATE(), INTERVAL 8 DAY) AND product = '{display_name}' AND install_type = 'organic' THEN installs END) AS {prefix}_organic_last_week",
                    f"MAX(CASE WHEN date = DATE_SUB(CURRENT_DATE(), INTERVAL 8 DAY) AND product = '{display_name}' AND install_type = 'paid' THEN installs END) AS {prefix}_paid_last_week",
                ]
            )
        return f"""
        WITH all_products AS (
            {MarketingQueries._adjust_realtime_union(summary=True)}
        ),
        categorized AS (
            SELECT
                date,
                product,
                CASE
                    WHEN network IN ('Organic', 'Google Organic Search') THEN 'organic'
                    ELSE 'paid'
                END AS install_type,
                installs
            FROM all_products
        ),
        aggregated AS (
            SELECT
                date,
                product,
                install_type,
                SUM(installs) AS installs
            FROM categorized
            GROUP BY date, product, install_type
        )
        SELECT
            {",\n            ".join(product_fields)},
            SUM(CASE WHEN date = DATE_SUB(CURRENT_DATE(), INTERVAL 1 DAY) AND install_type = 'organic' THEN installs END) AS total_organic_yesterday,
            SUM(CASE WHEN date = DATE_SUB(CURRENT_DATE(), INTERVAL 1 DAY) AND install_type = 'paid' THEN installs END) AS total_paid_yesterday,
            SUM(CASE WHEN date = DATE_SUB(CURRENT_DATE(), INTERVAL 8 DAY) AND install_type = 'organic' THEN installs END) AS total_organic_last_week,
            SUM(CASE WHEN date = DATE_SUB(CURRENT_DATE(), INTERVAL 8 DAY) AND install_type = 'paid' THEN installs END) AS total_paid_last_week
        FROM aggregated
        """

    @staticmethod
    def adjust_organic_paid_daily(days: int = 14) -> str:
        return f"""
        WITH all_products AS (
            {MarketingQueries._adjust_realtime_union(days=days, include_product=False)}
        )
        SELECT
            date,
            SUM(CASE WHEN network IN ('Organic', 'Google Organic Search') THEN installs ELSE 0 END) AS organic_installs,
            SUM(CASE WHEN network NOT IN ('Organic', 'Google Organic Search') THEN installs ELSE 0 END) AS paid_installs
        FROM all_products
        GROUP BY date
        ORDER BY date
        """

    @staticmethod
    def adjust_organic_paid_by_product_daily(days: int = 14) -> str:
        return f"""
        WITH all_products AS (
            {MarketingQueries._adjust_realtime_union(days=days)}
        )
        SELECT
            date,
            product,
            SUM(CASE WHEN network IN ('Organic', 'Google Organic Search') THEN installs ELSE 0 END) AS organic_installs,
            SUM(CASE WHEN network NOT IN ('Organic', 'Google Organic Search') THEN installs ELSE 0 END) AS paid_installs
        FROM all_products
        GROUP BY date, product
        ORDER BY date, product
        """
