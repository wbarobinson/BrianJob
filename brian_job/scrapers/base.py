import abc
import time
import random
import logging

import requests

from brian_job.models import Job

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}


class BaseScraper(abc.ABC):
    name: str = "base"

    def __init__(self, search_queries: list[str]):
        self.search_queries = search_queries
        self.session = requests.Session()
        self.session.headers.update(HEADERS)

    @abc.abstractmethod
    def scrape(self) -> list[Job]:
        ...

    def _get(self, url: str, **kwargs) -> requests.Response:
        delay = random.uniform(1.0, 3.0)
        time.sleep(delay)
        try:
            resp = self.session.get(url, timeout=15, **kwargs)
            resp.raise_for_status()
            return resp
        except requests.RequestException as e:
            logger.warning(f"[{self.name}] Failed to fetch {url}: {e}")
            raise

    def _safe_scrape(self) -> list[Job]:
        try:
            jobs = self.scrape()
            logger.info(f"[{self.name}] Found {len(jobs)} jobs")
            return jobs
        except Exception as e:
            logger.error(f"[{self.name}] Scraper failed: {e}")
            return []
