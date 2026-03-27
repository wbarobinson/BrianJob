import logging
from urllib.parse import quote_plus

from bs4 import BeautifulSoup

from brian_job.models import Job
from brian_job.scrapers.base import BaseScraper

logger = logging.getLogger(__name__)

BASE_URL = "https://jobs.awn.com"


class AWNScraper(BaseScraper):
    name = "AWN"

    def scrape(self) -> list[Job]:
        jobs: list[Job] = []
        seen_urls: set[str] = set()

        for query in self.search_queries:
            url = f"{BASE_URL}/search?q={quote_plus(query)}"
            try:
                resp = self._get(url)
            except Exception:
                continue

            soup = BeautifulSoup(resp.text, "lxml")

            # AWN jobs page uses standard job listing markup
            # Try common job board patterns
            for listing in soup.select(
                ".job-listing, .views-row, .job-item, article, .node--type-job"
            ):
                try:
                    link_el = listing.select_one("a[href*='/job'], a[href*='/node'], h2 a, h3 a, .title a")
                    if not link_el:
                        continue

                    href = link_el.get("href", "")
                    if href.startswith("/"):
                        href = BASE_URL + href
                    if href in seen_urls:
                        continue
                    seen_urls.add(href)

                    title = link_el.get_text(strip=True)
                    if not title:
                        continue

                    company_el = listing.select_one(
                        ".company, .field--name-field-company, .job-company, .employer"
                    )
                    company = company_el.get_text(strip=True) if company_el else "Unknown"

                    location_el = listing.select_one(
                        ".location, .field--name-field-location, .job-location"
                    )
                    location = location_el.get_text(strip=True) if location_el else "Unknown"

                    date_el = listing.select_one(
                        ".date, .field--name-field-date, time, .created"
                    )
                    date_posted = date_el.get_text(strip=True) if date_el else None

                    desc_el = listing.select_one(
                        ".description, .summary, .teaser, .field--name-body, p"
                    )
                    description = desc_el.get_text(strip=True) if desc_el else ""

                    jobs.append(
                        Job(
                            title=title,
                            company=company,
                            location=location,
                            url=href,
                            source=self.name,
                            description=description,
                            date_posted=date_posted,
                            remote="remote" in location.lower(),
                        )
                    )
                except Exception as e:
                    logger.debug(f"[{self.name}] Failed to parse listing: {e}")
                    continue

        return jobs
