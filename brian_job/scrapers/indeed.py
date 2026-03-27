import logging
from urllib.parse import quote_plus

from bs4 import BeautifulSoup

from brian_job.models import Job
from brian_job.scrapers.base import BaseScraper

logger = logging.getLogger(__name__)


class IndeedScraper(BaseScraper):
    name = "Indeed"

    def scrape(self) -> list[Job]:
        jobs: list[Job] = []
        seen_urls: set[str] = set()

        for query in self.search_queries:
            # Try Indeed RSS feed first (more reliable than HTML scraping)
            rss_url = (
                f"https://www.indeed.com/rss?q={quote_plus(query)}"
                f"&l={quote_plus('Canada')}&sort=date"
            )
            try:
                resp = self._get(rss_url)
                jobs.extend(self._parse_rss(resp.text, seen_urls))
                continue
            except Exception:
                pass

            # Fallback to HTML search
            html_url = (
                f"https://www.indeed.com/jobs?q={quote_plus(query)}"
                f"&l={quote_plus('Canada')}&sort=date"
            )
            try:
                resp = self._get(html_url)
                jobs.extend(self._parse_html(resp.text, seen_urls))
            except Exception:
                continue

        return jobs

    def _parse_rss(self, xml_text: str, seen_urls: set[str]) -> list[Job]:
        jobs: list[Job] = []
        soup = BeautifulSoup(xml_text, "lxml-xml")

        for item in soup.find_all("item"):
            try:
                title_el = item.find("title")
                link_el = item.find("link")
                if not title_el or not link_el:
                    continue

                url = link_el.get_text(strip=True)
                if url in seen_urls:
                    continue
                seen_urls.add(url)

                title = title_el.get_text(strip=True)

                # Indeed RSS often has "Job Title - Company - Location" format
                source_el = item.find("source")
                company = source_el.get_text(strip=True) if source_el else "Unknown"

                pub_date = item.find("pubDate")
                date_posted = pub_date.get_text(strip=True) if pub_date else None

                desc_el = item.find("description")
                description = desc_el.get_text(strip=True) if desc_el else ""

                # Try to extract location from description or georss
                geo = item.find("georss:point") or item.find("point")
                location = "Canada"
                if geo:
                    location = geo.get_text(strip=True)

                jobs.append(
                    Job(
                        title=title,
                        company=company,
                        location=location,
                        url=url,
                        source=self.name,
                        description=description,
                        date_posted=date_posted,
                        remote="remote" in title.lower() or "remote" in description.lower(),
                    )
                )
            except Exception as e:
                logger.debug(f"[{self.name}] Failed to parse RSS item: {e}")
                continue

        return jobs

    def _parse_html(self, html: str, seen_urls: set[str]) -> list[Job]:
        jobs: list[Job] = []
        soup = BeautifulSoup(html, "lxml")

        for card in soup.select(
            ".job_seen_beacon, .jobsearch-ResultsList > li, .result, .tapItem"
        ):
            try:
                link_el = card.select_one("a[href*='/viewjob'], a[href*='/rc/clk'], h2 a, a.jcs-JobTitle")
                if not link_el:
                    continue

                href = link_el.get("href", "")
                if href.startswith("/"):
                    href = "https://www.indeed.com" + href
                if href in seen_urls:
                    continue
                seen_urls.add(href)

                title = link_el.get_text(strip=True)
                if not title:
                    continue

                company_el = card.select_one(".companyName, .company, [data-testid='company-name']")
                company = company_el.get_text(strip=True) if company_el else "Unknown"

                location_el = card.select_one(".companyLocation, .location, [data-testid='text-location']")
                location = location_el.get_text(strip=True) if location_el else "Unknown"

                date_el = card.select_one(".date, .new, span[data-testid='myJobsStateDate']")
                date_posted = date_el.get_text(strip=True) if date_el else None

                desc_el = card.select_one(".job-snippet, .summary")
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
                logger.debug(f"[{self.name}] Failed to parse HTML listing: {e}")
                continue

        return jobs
