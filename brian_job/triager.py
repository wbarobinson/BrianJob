import logging
import re

from brian_job.models import Job, ScoredJob

logger = logging.getLogger(__name__)

# Keywords that indicate a good storyboarding role
TITLE_POSITIVE = [
    "storyboard",
    "story artist",
    "story board",
    "sb artist",
    "board artist",
    "vis dev",
    "visual development",
    "storyboard revisionist",
    "boards artist",
]

# Keywords that indicate a role Brian doesn't want
TITLE_NEGATIVE = [
    "animator",
    "animation director",
    "rigger",
    "modeler",
    "3d modeler",
    "illustrator",
    "character designer",
    "compositor",
    "effects artist",
    "vfx",
    "technical director",
    "td ",
    "pipeline",
]

SENIORITY_POSITIVE = ["senior", "lead", "sr.", "sr "]
SENIORITY_NEGATIVE = ["junior", "jr.", "jr ", "intern", "entry level", "entry-level"]

TOOL_KEYWORDS = [
    "storyboard pro",
    "toon boom",
    "harmony",
    "photoshop",
    "clip studio",
]

# Studios Brian has worked with or similar tier
KNOWN_STUDIOS = [
    "disney", "nickelodeon", "nick", "netflix", "apple",
    "cbc", "pbs", "atomic cartoons", "mercury filmworks",
    "jam filled", "guru studio", "9 story", "brown bag",
    "industrial brothers", "nelvana", "wildbrain", "hasbro",
    "warner", "cartoon network", "dreamworks", "illumination",
    "pixar", "sony pictures", "paramount", "blue sky",
    "claynosaurz",
]

LOCATION_SCORES = {
    "montreal": 15,
    "remote": 14,
    "quebec": 13,
    "toronto": 10,
    "vancouver": 9,
    "ottawa": 8,
    "canada": 7,
    "los angeles": 5,
    "new york": 5,
    "burbank": 5,
}


def score_job(job: Job, profile: dict) -> ScoredJob:
    score = 0.0
    reasons: list[str] = []
    title_lower = job.title.lower()
    desc_lower = job.description.lower()
    combined = f"{title_lower} {desc_lower}"

    # Title match (up to 40 pts)
    title_score = 0
    for kw in TITLE_POSITIVE:
        if kw in title_lower:
            title_score = 40
            reasons.append(f"Title matches '{kw}'")
            break
    if title_score == 0:
        # Check description as fallback
        for kw in TITLE_POSITIVE:
            if kw in desc_lower:
                title_score = 20
                reasons.append(f"Description mentions '{kw}'")
                break

    # Penalty for wrong role type
    for kw in TITLE_NEGATIVE:
        if kw in title_lower:
            title_score = max(0, title_score - 30)
            reasons.append(f"Title contains '{kw}' (not a storyboard role)")
            break

    score += title_score

    # Seniority match (up to 20 pts)
    seniority_score = 10  # baseline for mid-level
    for kw in SENIORITY_POSITIVE:
        if kw in title_lower or kw in desc_lower:
            seniority_score = 20
            reasons.append(f"Senior/lead role (+)")
            break
    for kw in SENIORITY_NEGATIVE:
        if kw in title_lower:
            seniority_score = 0
            reasons.append(f"Junior/intern role (-)")
            break
    score += seniority_score

    # Tool match (up to 10 pts)
    tool_score = 0
    for kw in TOOL_KEYWORDS:
        if kw in combined:
            tool_score = 10
            reasons.append(f"Mentions '{kw}'")
            break
    score += tool_score

    # Studio/network match (up to 15 pts)
    studio_score = 0
    company_lower = job.company.lower()
    for studio in KNOWN_STUDIOS:
        if studio in company_lower or studio in combined:
            studio_score = 15
            reasons.append(f"Known studio: '{studio}'")
            break
    score += studio_score

    # Location match (up to 15 pts)
    location_lower = job.location.lower()
    location_score = 0
    for loc, pts in LOCATION_SCORES.items():
        if loc in location_lower:
            location_score = max(location_score, pts)
            reasons.append(f"Location: '{loc}' (+{pts})")
    score += location_score

    return ScoredJob(job=job, score=min(score, 100), score_reasons=reasons)


def triage_jobs(jobs: list[Job], profile: dict) -> list[ScoredJob]:
    min_score = profile.get("min_score_to_include", 30)
    scored = [score_job(job, profile) for job in jobs]
    filtered = [sj for sj in scored if sj.score >= min_score]
    filtered.sort(key=lambda sj: sj.score, reverse=True)

    logger.info(
        f"Triage: {len(scored)} scored, {len(filtered)} above threshold ({min_score})"
    )
    return filtered
