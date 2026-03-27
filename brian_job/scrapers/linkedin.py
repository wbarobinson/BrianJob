import logging
from urllib.parse import quote_plus

from bs4 import BeautifulSoup

from brian_job.models import Job
from brian_job.scrapers.base import BaseScraper

logger = logging.getLogger(__name__)


class LinkedInScraper(BaseScraper):
    """Scrapes LinkedIn job listings via their public guest job search pages."""

    name = "LinkedIn"

    def scrape(self) -> list[Job]:
        jobs: list[Job] = []
        seen_urls: set[str] = set()

        for query in self.search_queries:
            # LinkedIn has public job search pages that don't require login
            url = (
                f"https://www.linkedin.com/jobs/search/"
                f"?keywords={quote_plus(query)}"
                f"&location={quote_plus('Canada')}"
                f"&sortBy=DD"
            )
            try:
                resp = self._get(url)
            except Exception:
                continue

            soup = BeautifulSoup(resp.text, "lxml")

            for card in soup.select(
                ".jobs-search__results-list > li, "
                ".base-card, "
                ".job-search-card, "
                ".result-card"
            ):
                try:
                    link_el = card.select_one(
                        "a.base-card__full-link, "
                        "a[href*='/jobs/view/'], "
                        "a.result-card__full-card-link, "
                        "h3 a"
                    )
                    if not link_el:
                        continue

                    href = link_el.get("href", "").split("?")[0]
                    if href in seen_urls:
                        continue
                    seen_urls.add(href)

                    title_el = card.select_one(
                        ".base-search-card__title, "
                        ".result-card__title, "
                        "h3"
                    )
                    title = title_el.get_text(strip=True) if title_el else link_el.get_text(strip=True)
                    if not title:
                        continue

                    company_el = card.select_one(
                        ".base-search-card__subtitle, "
                        ".result-card__subtitle, "
                        "h4"
                    )
                    company = company_el.get_text(strip=True) if company_el else "Unknown"

                    location_el = card.select_one(
                        ".job-search-card__location, "
                        ".result-card__meta, "
                        ".job-result-card__location"
                    )
                    location = location_el.get_text(strip=True) if location_el else "Unknown"

                    date_el = card.select_one("time, .job-search-card__listdate")
                    date_posted = None
                    if date_el:
                        date_posted = date_el.get("datetime") or date_el.get_text(strip=True)

                    desc_el = card.select_one(".base-search-card__snippet, p")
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
                            remote="remote" in location.lower() or "remote" in title.lower(),
                        )
                    )
                except Exception as e:
                    logger.debug(f"[{self.name}] Failed to parse listing: {e}")
                    continue

        return jobs
