"""SQL-запросы для раздела Продукты — кампании по продуктам."""

import logging

from config import FACEBOOK_ADS_DATASET, GOOGLE_ADS_CUSTOMER_ID, GOOGLE_ADS_DATASET

logger = logging.getLogger(__name__)


class ProductQueries:
    """Запросы для получения данных кампаний по продуктам."""

    @staticmethod
    def _build_keyword_filter(keywords: list, column: str = "campaign_name") -> str:
        """Строит OR-условие для фильтрации по keywords.

        Пример: keywords=["PRODUCT_A", "PRODUCT_B"] →
        (UPPER(campaign_name) LIKE '%PRODUCT_A%' OR UPPER(campaign_name) LIKE '%PRODUCT_B%')
        """
        conditions = " OR ".join([f"UPPER({column}) LIKE '%{kw}%'" for kw in keywords])
        return f"({conditions})"

    @staticmethod
    def facebook_campaigns_by_product(project: str, keywords: list, days: int = 7) -> str:
        kw_filter = ProductQueries._build_keyword_filter(keywords)
        query = f"""
        WITH campaign_data AS (
            SELECT
                campaign_name,
                SUM(spend) AS spend,
                SUM(impressions) AS impressions,
                SUM(reach) AS reach,
                SUM(clicks) AS clicks,
                SUM(unique_clicks) AS unique_clicks
            FROM `{project}.{FACEBOOK_ADS_DATASET}.ad_insights`
            WHERE {kw_filter}
                AND date_start BETWEEN DATE_SUB(CURRENT_DATE(), INTERVAL {days} DAY) AND DATE_SUB(CURRENT_DATE(), INTERVAL 1 DAY)
            GROUP BY campaign_name
        )
        SELECT
            campaign_name,
            spend,
            impressions,
            reach,
            clicks,
            unique_clicks,
            SAFE_DIVIDE(spend, NULLIF(clicks, 0)) AS cpc,
            SAFE_DIVIDE(spend, NULLIF(impressions, 0)) * 1000 AS cpm,
            SAFE_DIVIDE(clicks, NULLIF(impressions, 0)) * 100 AS ctr,
            SAFE_DIVIDE(impressions, NULLIF(reach, 0)) AS frequency
        FROM campaign_data
        WHERE spend > 0
        ORDER BY spend DESC
        """
        logger.info(f"Facebook campaigns query (keywords={keywords}, days={days})")
        return query

    @staticmethod
    def facebook_product_totals(project: str, keywords: list, days: int = 7) -> str:
        """Итого Facebook по продукту: текущий период vs предыдущий.

        7 дней: current = последние 7 дней, previous = 7 дней до этого (дни 8-14)
        30 дней: current = последние 30 дней, previous = 30 дней до этого (дни 31-60)
        """
        kw_filter = ProductQueries._build_keyword_filter(keywords)
        return f"""
        SELECT
            CASE
                WHEN date_start BETWEEN DATE_SUB(CURRENT_DATE(), INTERVAL {days} DAY) AND DATE_SUB(CURRENT_DATE(), INTERVAL 1 DAY)
                THEN 'current'
                ELSE 'previous'
            END AS period,
            SUM(IFNULL(spend, 0)) AS total_spend,
            SUM(IFNULL(clicks, 0)) AS total_clicks,
            SUM(IFNULL(impressions, 0)) AS total_impressions
        FROM `{project}.{FACEBOOK_ADS_DATASET}.ad_insights`
        WHERE {kw_filter}
            AND date_start BETWEEN DATE_SUB(CURRENT_DATE(), INTERVAL {days * 2} DAY) AND DATE_SUB(CURRENT_DATE(), INTERVAL 1 DAY)
        GROUP BY period
        """

    @staticmethod
    def google_campaigns_by_product(project: str, keywords: list, days: int = 7) -> str:
        conditions = " OR ".join([f"UPPER(campaign_name) LIKE '%{kw}%'" for kw in keywords])
        query = f"""
        WITH unique_campaigns AS (
            SELECT campaign_id, campaign_name
            FROM `{project}.{GOOGLE_ADS_DATASET}.p_ads_Campaign_{GOOGLE_ADS_CUSTOMER_ID}`
            QUALIFY ROW_NUMBER() OVER(PARTITION BY campaign_id ORDER BY _PARTITIONTIME DESC) = 1
        ),
        campaign_data AS (
            SELECT
                c.campaign_name,
                SUM(s.metrics_clicks) AS clicks,
                SUM(s.metrics_impressions) AS impressions,
                SUM(s.metrics_cost_micros) / 1000000 AS cost_usd,
                SUM(s.metrics_conversions) AS conversions
            FROM `{project}.{GOOGLE_ADS_DATASET}.p_ads_CampaignBasicStats_{GOOGLE_ADS_CUSTOMER_ID}` s
            JOIN unique_campaigns c ON s.campaign_id = c.campaign_id
            WHERE ({conditions})
                AND s.segments_date BETWEEN DATE_SUB(CURRENT_DATE(), INTERVAL {days} DAY) AND DATE_SUB(CURRENT_DATE(), INTERVAL 1 DAY)
            GROUP BY c.campaign_name
        )
        SELECT
            campaign_name, clicks, impressions, cost_usd, conversions,
            SAFE_DIVIDE(cost_usd, NULLIF(clicks, 0)) AS cpc,
            SAFE_DIVIDE(cost_usd, NULLIF(impressions, 0)) * 1000 AS cpm,
            SAFE_DIVIDE(clicks, NULLIF(impressions, 0)) * 100 AS ctr
        FROM campaign_data
        WHERE cost_usd > 0
        ORDER BY cost_usd DESC
        """
        logger.info(f"Google campaigns query (keywords={keywords}, days={days})")
        return query

    @staticmethod
    def google_product_totals(project: str, keywords: list, days: int = 7) -> str:
        conditions = " OR ".join([f"UPPER(campaign_name) LIKE '%{kw}%'" for kw in keywords])
        return f"""
        WITH unique_campaigns AS (
            SELECT campaign_id, campaign_name
            FROM `{project}.{GOOGLE_ADS_DATASET}.p_ads_Campaign_{GOOGLE_ADS_CUSTOMER_ID}`
            QUALIFY ROW_NUMBER() OVER(PARTITION BY campaign_id ORDER BY _PARTITIONTIME DESC) = 1
        )
        SELECT
            CASE 
                WHEN s.segments_date BETWEEN DATE_SUB(CURRENT_DATE(), INTERVAL {days} DAY) AND DATE_SUB(CURRENT_DATE(), INTERVAL 1 DAY)
                THEN 'current'
                ELSE 'previous'
            END AS period,
            SUM(s.metrics_cost_micros) / 1000000 AS total_spend,
            SUM(s.metrics_clicks) AS total_clicks,
            SUM(s.metrics_impressions) AS total_impressions
        FROM `{project}.{GOOGLE_ADS_DATASET}.p_ads_CampaignBasicStats_{GOOGLE_ADS_CUSTOMER_ID}` s
        JOIN unique_campaigns c ON s.campaign_id = c.campaign_id
        WHERE ({conditions})
            AND s.segments_date BETWEEN DATE_SUB(CURRENT_DATE(), INTERVAL {days * 2} DAY) AND DATE_SUB(CURRENT_DATE(), INTERVAL 1 DAY)
        GROUP BY period
        """
