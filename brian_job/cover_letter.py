import logging

import anthropic

from brian_job.config import get_anthropic_api_key
from brian_job.models import ScoredJob, CoverLetterResult

logger = logging.getLogger(__name__)


def _build_profile_summary(profile: dict) -> str:
    lines = [
        f"Name: {profile['name']}",
        f"Title: {profile['title']}",
        f"Location: {profile['location']}",
        f"Portfolio: {profile['portfolio']}",
        f"Education: {profile['education']}",
        f"Years of Experience: {profile['years_experience']}",
        f"Skills: {', '.join(profile['skills'])}",
        "",
        "Work Experience:",
    ]
    for exp in profile.get("experience", []):
        project = exp.get("project", "")
        line = f"  - {exp['role']} at {exp['company']}"
        if project:
            line += f" — {project}"
        line += f" ({exp['period']})"
        lines.append(line)
    return "\n".join(lines)


def generate_cover_letter(
    scored_job: ScoredJob, profile: dict
) -> CoverLetterResult:
    client = anthropic.Anthropic(api_key=get_anthropic_api_key())

    profile_summary = _build_profile_summary(profile)

    prompt = f"""Write a professional cover letter for the following job posting.
The applicant is a storyboard artist (NOT an animator) applying for this role.

APPLICANT PROFILE:
{profile_summary}

JOB DETAILS:
Title: {scored_job.job.title}
Company: {scored_job.job.company}
Location: {scored_job.job.location}
Description: {scored_job.job.description}
URL: {scored_job.job.url}

INSTRUCTIONS:
- Write a concise, compelling cover letter (3-4 paragraphs max)
- Reference specific shows/studios from the applicant's experience that are most relevant to this role
- Highlight storyboarding skills specifically — Storyboard Pro proficiency, CG storyboarding experience, visual storytelling ability
- Tone: confident and professional, but warm and personable — not stiff or generic
- If the company is one the applicant has worked with before, mention that connection
- Do NOT mention skills the applicant doesn't have — stick to storyboarding, vis dev, and story art
- Do NOT include placeholder text like [Your Name] — use the actual name
- Include the portfolio URL naturally in the letter
- Format as a ready-to-send cover letter (no subject line needed, just the body)"""

    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}],
    )

    cover_letter_text = response.content[0].text

    logger.info(
        f"Generated cover letter for: {scored_job.job.title} at {scored_job.job.company}"
    )

    return CoverLetterResult(
        job=scored_job,
        cover_letter=cover_letter_text,
    )


def generate_cover_letters(
    scored_jobs: list[ScoredJob], profile: dict
) -> list[CoverLetterResult]:
    min_score = profile.get("min_score_for_cover_letter", 50)
    eligible = [sj for sj in scored_jobs if sj.score >= min_score]

    if not eligible:
        logger.info("No jobs scored high enough for cover letter generation")
        return []

    logger.info(f"Generating cover letters for {len(eligible)} jobs")
    results: list[CoverLetterResult] = []

    for sj in eligible:
        try:
            result = generate_cover_letter(sj, profile)
            results.append(result)
        except Exception as e:
            logger.error(
                f"Failed to generate cover letter for {sj.job.title}: {e}"
            )

    return results
