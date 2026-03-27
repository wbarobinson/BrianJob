# Brian's Job Scraping Agent

Scrapes storyboard artist job listings from multiple sources, scores them by relevance, and generates personalized cover letters using Claude AI.

## Setup

### 1. Install Python 3.10+

Make sure you have Python 3.10 or later installed.

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Set up your API key

Copy the example env file and add your Anthropic API key:

```bash
cp .env.example .env
```

Edit `.env` and replace `your-api-key-here` with your actual API key from [console.anthropic.com](https://console.anthropic.com/).

### 4. Customize your profile (optional)

Your profile is pre-filled in `brian_job/profile.yaml`. You can edit it to update your experience, preferred locations, or search queries.

## Usage

### Basic run

```bash
python -m brian_job.main
```

### Options

```bash
# Skip cover letter generation (faster, no API cost)
python -m brian_job.main --no-cover-letters

# Only run specific scrapers
python -m brian_job.main --scrapers AWN Indeed LinkedIn

# Include previously seen jobs
python -m brian_job.main --include-seen

# Verbose logging
python -m brian_job.main -v
```

### Available scrapers

- **AWN** — Animation World Network (jobs.awn.com)
- **AnimatedJobs** — animatedjobs.com
- **StaffMeUp** — staffmeup.com (storyboard + animation dept)
- **Indeed** — indeed.com (RSS feed + HTML fallback)
- **LinkedIn** — linkedin.com (public job search)
- **ProductionHub** — productionhub.com

## Output

After each run, you'll find:

- **HTML Report**: `brian_job/output/report_YYYY-MM-DD.html` — open in your browser to see all jobs ranked by relevance with expandable cover letters
- **Cover Letters**: `brian_job/output/cover_letters/` — individual text files you can copy/paste into emails

## How scoring works

Each job is scored 0-100 based on:

| Factor | Points | What it looks for |
|--------|--------|-------------------|
| Title match | 40 | "storyboard", "story artist", "vis dev", etc. |
| Seniority | 20 | Senior/lead roles score higher |
| Tools | 10 | Storyboard Pro, Toon Boom, etc. |
| Studio | 15 | Known studios (Disney, Netflix, Nick, etc.) |
| Location | 15 | Montreal, remote, Toronto, Vancouver |

Jobs scoring below 30 are filtered out. Cover letters are only generated for jobs scoring 50+.

## Notes

- The agent respects rate limits and adds delays between requests
- Some job sites may block scraping — the agent handles this gracefully and reports which sources succeeded
- Previously seen jobs are tracked in `brian_job/data/seen_jobs.json` to avoid duplicates across runs
