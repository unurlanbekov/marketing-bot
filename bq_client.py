import logging
from typing import Dict, List

from google.cloud import bigquery

from config import BIGQUERY_PROJECT

logger = logging.getLogger(__name__)


class BigQueryClient:
    def __init__(self):
        self.client = bigquery.Client(project=BIGQUERY_PROJECT)

    def execute_query(self, query: str) -> List[Dict]:
        try:
            logger.info("Executing query...")
            results = self.client.query(query).result()
            data = [dict(row) for row in results]
            logger.info(f"Query returned {len(data)} rows")
            return data
        except Exception as e:
            logger.error(f"BigQuery error: {e}")
            logger.error(f"Query was: {query[:500]}...")
            return []
