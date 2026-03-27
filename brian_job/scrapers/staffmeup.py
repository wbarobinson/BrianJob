import logging
from urllib.parse import quote_plus

from bs4 import BeautifulSoup

from brian_job.models import Job
from brian_job.scrapers.base import BaseScraper

logger = logging.getLogger(__name__)

BASE_URL = "https://staffmeup.com"

# Pre-built URLs for storyboard-specific job pages
CATEGORY_URLS = [
    f"{BASE_URL}/production-jobs/Storyboard+Artist-for-All-Types-in-All-Locations",
    f"{BASE_URL}/production-jobs/Storyboard+Director-for-All-Types-in-All-Locations",
    f"{BASE_URL}/production-jobs/department/Animation",
]


class StaffMeUpScraper(BaseScraper):
    name = "StaffMeUp"

    def scrape(self) -> list[Job]:
        jobs: list[Job] = []
        seen_urls: set[str] = set()

        urls_to_try = list(CATEGORY_URLS)
        for query in self.search_queries:
            urls_to_try.append(
                f"{BASE_URL}/production-jobs/{quote_plus(query)}-for-All-Types-in-All-Locations"
            )

        for url in urls_to_try:
            try:
                resp = self._get(url)
            except Exception:
                continue

            soup = BeautifulSoup(resp.text, "lxml")

            for listing in soup.select(
                ".job-listing, .job-card, .job-row, article, tr.job, .listing-item, .card"
            ):
                try:
                    link_el = listing.select_one("a[href*='job'], a[href*='production'], h2 a, h3 a, a")
                    if not link_el:
                        continue

                    href = link_el.get("href", "")
                    if href.startswith("/"):
                        href = BASE_URL + href
                    if not href.startswith("http"):
                        continue
                    if href in seen_urls:
                        continue
                    seen_urls.add(href)

                    title = link_el.get_text(strip=True)
                    if not title or len(title) < 3:
                        continue

                    company_el = listing.select_one(".company, .employer, .production-company")
                    company = company_el.get_text(strip=True) if company_el else "Unknown"

                    location_el = listing.select_one(".location, .city, .job-location")
                    location = location_el.get_text(strip=True) if location_el else "Unknown"

                    date_el = listing.select_one(".date, time, .posted-date")
                    date_posted = date_el.get_text(strip=True) if date_el else None

                    desc_el = listing.select_one(".description, .summary, p")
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
