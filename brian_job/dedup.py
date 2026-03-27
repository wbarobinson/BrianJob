import json
import logging
from pathlib import Path

from brian_job.config import get_data_dir
from brian_job.models import Job

logger = logging.getLogger(__name__)


def _seen_jobs_path() -> Path:
    return get_data_dir() / "seen_jobs.json"


def load_seen_ids() -> set[str]:
    path = _seen_jobs_path()
    if not path.exists():
        return set()
    with open(path) as f:
        return set(json.load(f))


def save_seen_ids(ids: set[str]) -> None:
    path = _seen_jobs_path()
    with open(path, "w") as f:
        json.dump(sorted(ids), f, indent=2)


def deduplicate(jobs: list[Job]) -> list[Job]:
    """Remove duplicate jobs and filter out previously seen ones."""
    seen_ids = load_seen_ids()
    unique: dict[str, Job] = {}

    for job in jobs:
        if job.id in seen_ids:
            continue
        if job.id not in unique:
            unique[job.id] = job

    new_jobs = list(unique.values())

    # Save all IDs (old + new) for next run
    all_ids = seen_ids | set(unique.keys())
    save_seen_ids(all_ids)

    logger.info(
        f"Dedup: {len(jobs)} total -> {len(new_jobs)} new "
        f"({len(jobs) - len(new_jobs)} duplicates/seen)"
    )
    return new_jobs
