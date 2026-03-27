import logging
import re
from datetime import datetime
from pathlib import Path

from jinja2 import Template

from brian_job.config import get_output_dir
from brian_job.models import ScoredJob, CoverLetterResult

logger = logging.getLogger(__name__)

REPORT_TEMPLATE = Template("""\
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Job Search Report — {{ date }}</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #f5f5f5; color: #333; padding: 20px; max-width: 1000px; margin: 0 auto; }
        h1 { color: #2c3e50; margin-bottom: 10px; }
        .summary { background: #fff; padding: 15px 20px; border-radius: 8px; margin-bottom: 20px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }
        .summary p { margin: 5px 0; color: #555; }
        .summary .count { font-weight: bold; color: #2c3e50; }
        .job-card { background: #fff; border-radius: 8px; padding: 20px; margin-bottom: 15px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); border-left: 4px solid #3498db; }
        .job-card.high-score { border-left-color: #27ae60; }
        .job-card.low-score { border-left-color: #e67e22; }
        .job-header { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 10px; }
        .job-title { font-size: 1.2em; font-weight: bold; color: #2c3e50; }
        .job-title a { color: #2c3e50; text-decoration: none; }
        .job-title a:hover { color: #3498db; }
        .score-badge { background: #27ae60; color: white; padding: 4px 12px; border-radius: 20px; font-weight: bold; font-size: 0.9em; white-space: nowrap; }
        .score-badge.medium { background: #f39c12; }
        .score-badge.low { background: #e74c3c; }
        .job-meta { color: #777; font-size: 0.9em; margin-bottom: 8px; }
        .job-meta span { margin-right: 15px; }
        .reasons { font-size: 0.85em; color: #888; margin-bottom: 10px; }
        .cover-letter { background: #f9f9f9; border: 1px solid #eee; border-radius: 4px; padding: 15px; margin-top: 10px; white-space: pre-wrap; font-size: 0.9em; line-height: 1.6; }
        .toggle-btn { background: #3498db; color: white; border: none; padding: 6px 14px; border-radius: 4px; cursor: pointer; font-size: 0.85em; margin-top: 8px; }
        .toggle-btn:hover { background: #2980b9; }
        .hidden { display: none; }
        .no-jobs { text-align: center; padding: 40px; color: #999; }
        .source-tag { background: #ecf0f1; padding: 2px 8px; border-radius: 3px; font-size: 0.8em; color: #7f8c8d; }
    </style>
</head>
<body>
    <h1>Job Search Report</h1>
    <div class="summary">
        <p>Generated: <span class="count">{{ date }}</span></p>
        <p>Total new jobs found: <span class="count">{{ total_jobs }}</span></p>
        <p>Jobs above score threshold: <span class="count">{{ scored_jobs }}</span></p>
        <p>Cover letters generated: <span class="count">{{ cover_letter_count }}</span></p>
    </div>

    {% if scored_job_list %}
    {% for item in scored_job_list %}
    <div class="job-card {% if item.score >= 70 %}high-score{% elif item.score < 40 %}low-score{% endif %}">
        <div class="job-header">
            <div class="job-title"><a href="{{ item.job.url }}" target="_blank">{{ item.job.title }}</a></div>
            <span class="score-badge {% if item.score >= 70 %}{% elif item.score >= 50 %}medium{% else %}low{% endif %}">{{ item.score | int }}/100</span>
        </div>
        <div class="job-meta">
            <span>{{ item.job.company }}</span>
            <span>{{ item.job.location }}</span>
            {% if item.job.date_posted %}<span>{{ item.job.date_posted }}</span>{% endif %}
            <span class="source-tag">{{ item.job.source }}</span>
        </div>
        <div class="reasons">{{ item.score_reasons | join(' · ') }}</div>
        {% if item.job.description %}
        <p style="font-size: 0.9em; color: #555; margin-bottom: 8px;">{{ item.job.description[:300] }}{% if item.job.description|length > 300 %}...{% endif %}</p>
        {% endif %}
        {% if item.cover_letter %}
        <button class="toggle-btn" onclick="this.nextElementSibling.classList.toggle('hidden'); this.textContent = this.textContent === 'Show Cover Letter' ? 'Hide Cover Letter' : 'Show Cover Letter';">Show Cover Letter</button>
        <div class="cover-letter hidden">{{ item.cover_letter }}</div>
        {% endif %}
    </div>
    {% endfor %}
    {% else %}
    <div class="no-jobs">
        <p>No new jobs found matching your criteria. Try again later!</p>
    </div>
    {% endif %}

    <script>
    // Keyboard shortcut: press 'a' to expand all cover letters
    document.addEventListener('keydown', function(e) {
        if (e.key === 'a' && !e.ctrlKey && !e.metaKey) {
            document.querySelectorAll('.cover-letter').forEach(function(el) {
                el.classList.toggle('hidden');
            });
        }
    });
    </script>
</body>
</html>
""")


def _sanitize_filename(s: str) -> str:
    return re.sub(r'[^\w\-]', '_', s.lower()).strip('_')[:60]


def generate_report(
    scored_jobs: list[ScoredJob],
    cover_letters: list[CoverLetterResult],
    total_scraped: int,
) -> Path:
    output_dir = get_output_dir()
    cover_letter_dir = output_dir / "cover_letters"
    cover_letter_dir.mkdir(parents=True, exist_ok=True)

    # Map job IDs to cover letters
    cl_map: dict[str, str] = {}
    for cl in cover_letters:
        cl_map[cl.job.job.id] = cl.cover_letter

    # Build template data
    date_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    template_items = []
    for sj in scored_jobs:
        cover_letter = cl_map.get(sj.job.id)
        template_items.append({
            "job": sj.job,
            "score": sj.score,
            "score_reasons": sj.score_reasons,
            "cover_letter": cover_letter,
        })

    html = REPORT_TEMPLATE.render(
        date=date_str,
        total_jobs=total_scraped,
        scored_jobs=len(scored_jobs),
        cover_letter_count=len(cover_letters),
        scored_job_list=template_items,
    )

    report_path = output_dir / f"report_{datetime.now().strftime('%Y-%m-%d')}.html"
    report_path.write_text(html)
    logger.info(f"Report written to: {report_path}")

    # Write individual cover letter files
    for cl in cover_letters:
        filename = _sanitize_filename(
            f"{cl.job.job.company}_{cl.job.job.title}"
        )
        cl_path = cover_letter_dir / f"{filename}.txt"
        cl_path.write_text(
            f"Cover Letter for: {cl.job.job.title} at {cl.job.job.company}\n"
            f"Job URL: {cl.job.job.url}\n"
            f"Score: {cl.job.score}/100\n"
            f"{'=' * 60}\n\n"
            f"{cl.cover_letter}\n"
        )
        logger.info(f"Cover letter saved: {cl_path}")

    return report_path
