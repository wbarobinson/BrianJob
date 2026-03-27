from brian_job.scrapers.base import BaseScraper
from brian_job.scrapers.awn import AWNScraper
from brian_job.scrapers.animated_jobs import AnimatedJobsScraper
from brian_job.scrapers.staffmeup import StaffMeUpScraper
from brian_job.scrapers.indeed import IndeedScraper
from brian_job.scrapers.linkedin import LinkedInScraper
from brian_job.scrapers.production_hub import ProductionHubScraper

ALL_SCRAPERS: list[type[BaseScraper]] = [
    AWNScraper,
    AnimatedJobsScraper,
    StaffMeUpScraper,
    IndeedScraper,
    LinkedInScraper,
    ProductionHubScraper,
]
