#!/usr/bin/env python3
"""Brian's Job Scraping Agent — finds storyboard jobs, scores them, and generates cover letters."""

import argparse
import logging
import sys

from brian_job.config import load_profile
from brian_job.scrapers import ALL_SCRAPERS
from brian_job.dedup import deduplicate
from brian_job.triager import triage_jobs
from brian_job.cover_letter import generate_cover_letters
from brian_job.output import generate_report


def setup_logging(verbose: bool = False):
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )


def main():
    parser = argparse.ArgumentParser(
        description="Scrape storyboard job listings, score them, and generate cover letters."
    )
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="Enable verbose logging"
    )
    parser.add_argument(
        "--no-cover-letters",
        action="store_true",
        help="Skip cover letter generation (saves API costs)",
    )
    parser.add_argument(
        "--scrapers",
        nargs="+",
        help="Only run specific scrapers (e.g., --scrapers AWN Indeed)",
    )
    parser.add_argument(
        "--include-seen",
        action="store_true",
        help="Include previously seen jobs (skip dedup)",
    )
    args = parser.parse_args()

    setup_logging(args.verbose)
    logger = logging.getLogger(__name__)

    logger.info("Loading profile...")
    profile = load_profile()

    search_queries = profile.get("search_queries", ["storyboard artist"])

    # Determine which scrapers to run
    scraper_filter = set(s.lower() for s in args.scrapers) if args.scrapers else None

    scrapers_to_run = []
    for scraper_cls in ALL_SCRAPERS:
        if scraper_filter and scraper_cls.name.lower() not in scraper_filter:
            continue
        scrapers_to_run.append(scraper_cls(search_queries))

    if not scrapers_to_run:
        logger.error("No scrapers selected. Available: " + ", ".join(s.name for s in ALL_SCRAPERS))
        sys.exit(1)

    # Scrape
    logger.info(f"Running {len(scrapers_to_run)} scrapers...")
    all_jobs = []
    for scraper in scrapers_to_run:
        logger.info(f"Scraping {scraper.name}...")
        jobs = scraper._safe_scrape()
        all_jobs.extend(jobs)

    total_scraped = len(all_jobs)
    logger.info(f"Total jobs scraped: {total_scraped}")

    if not all_jobs:
        logger.warning(
            "No jobs found from any source. This could mean:\n"
            "  - Job sites are blocking requests (try again later)\n"
            "  - No matching jobs are currently posted\n"
            "  - Network connectivity issues\n"
            "A report will still be generated."
        )

    # Deduplicate
    if not args.include_seen:
        all_jobs = deduplicate(all_jobs)

    # Triage
    scored_jobs = triage_jobs(all_jobs, profile)
    logger.info(f"Jobs after triage: {len(scored_jobs)}")

    # Cover letters
    cover_letters = []
    if not args.no_cover_letters and scored_jobs:
        try:
            cover_letters = generate_cover_letters(scored_jobs, profile)
        except RuntimeError as e:
            logger.warning(f"Skipping cover letters: {e}")

    # Generate report
    report_path = generate_report(scored_jobs, cover_letters, total_scraped)

    print(f"\n{'=' * 60}")
    print(f"  Job Search Complete!")
    print(f"  Jobs found: {total_scraped}")
    print(f"  Jobs after triage: {len(scored_jobs)}")
    print(f"  Cover letters generated: {len(cover_letters)}")
    print(f"  Report: {report_path}")
    print(f"{'=' * 60}\n")


if __name__ == "__main__":
    main()
