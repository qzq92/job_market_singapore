# job_market_singapore

Single Python agent that combines multiple skills to:
- triage a resume into structured candidate signals,
- search latest Singapore job postings from multiple sources,
- classify each posting into a normalized job category,
- score and rank jobs with AI (0-100) using LiteLLM,
- generate tailored resumes and cover letters as PDFs,
- track application status with a Streamlit web dashboard.

## Architecture

The project uses one orchestrator agent with skills and a Streamlit UI:

```text
src/job_agent/
  main.py                         # UI entrypoint (launches Streamlit dashboard)
  agent/orchestrator.py           # Single agent flow
  skills/
    resume_triage.py              # Profile extraction
    job_search_sg.py              # Multi-source scraping
    job_match_rank.py             # Keyword-based ranking
    job_scorer.py                 # AI scoring (0-100) via LiteLLM
    resume_generator.py           # AI resume/cover letter + PDF generation
  sources/
    base.py
    adapters/
      mycareersfuture.py
      careers_gov_sg.py
      jobstreet.py                # Via Apify (config-gated)
  pipeline/normalization.py
  models/contracts.py
  store/json_store.py             # Local JSON file persistence
  lifecycle/manager.py            # Expire stale jobs, status tracking
  dashboard/
    app.py                        # Streamlit entry
    pages/
      dashboard.py                # Job listing + filters + actions
      profile.py                  # Resume upload + profile display
      documents.py                # Generated PDF library
```

## Storage (No Database)

All state lives in a local `data/` folder (gitignored):
- `data/jobs.json` - scraped job listings with status and scores
- `data/profile.json` - parsed resume / candidate profile
- `data/documents/` - generated PDF resumes and cover letters

## How It Works

1. **Profile setup**
   - You upload a resume (`.txt` or `.md`) in the Profile page.
   - `resume_triage` extracts skills, seniority, and preferred job keywords.
   - Parsed profile is saved into `data/profile.json`.

2. **Job ingestion**
   - Dashboard "Scrape New Jobs" calls `job_search_sg`.
   - Active sources fetch Singapore postings:
     - MyCareersFuture
     - Careers@Gov
     - JobStreet (only if Apify vars are enabled)
   - Jobs are normalized, categorized, deduplicated, and stored in `data/jobs.json`.

3. **Scoring and ranking**
   - "Score Unscored Jobs" evaluates each job against your profile.
   - If LLM keys are set, LiteLLM returns AI score + rationale.
   - If not, fallback keyword scoring is used.
   - Scores and rationales are persisted in `data/jobs.json`.

4. **Application tracking**
   - You can set status buckets (`new`, `applied`, `in_progress`, `not_interested`, `rejected`, `expired`) directly in the dashboard.
   - "Expire Stale" marks old jobs as `expired`.

5. **Document generation**
   - In Documents page, choose a scored job.
   - Generate tailored resume / cover letter PDFs.
   - Files are written to `data/documents/`.

## Startup Procedure

### 1) Install dependencies

This project uses [uv](https://docs.astral.sh/uv/) for fast dependency management.

```bash
uv sync
```
*(Alternatively, you can use `uv venv` and `uv pip install -e .`)*

### 2) Create a `.env` file

Create a `.env` file in the project root. Nothing is required to start the UI and scrape MyCareersFuture / Careers@Gov. Fill in keys only for the features you want.

```dotenv
# --- JobStreet via Apify (optional; leave disabled if unused) ---
JOBSTREET_ENABLED=false
APIFY_API_TOKEN=
APIFY_JOBSTREET_ACTOR_ID=

# --- LLM for AI scoring and resume/cover letter generation (optional) ---
# Option A: Perplexity
LITELLM_MODEL=perplexity/sonar
PERPLEXITY_API_KEY=

# Option B: OpenAI
# LITELLM_MODEL=gpt-4o-mini
# OPENAI_API_KEY=

# Option C: Anthropic
# LITELLM_MODEL=claude-sonnet-4-20250514
# ANTHROPIC_API_KEY=

# Option D: local Ollama (no cloud API key)
# LITELLM_MODEL=ollama/llama3.1
# OLLAMA_API_BASE=http://localhost:11434

# --- Optional overrides ---
DATA_DIR=./data
MAX_SCRAPE_RESULTS=100
SCORE_THRESHOLD=50
```

| Variable | Required? | Purpose |
|---|---|---|
| `JOBSTREET_ENABLED` | No (default `false`) | Set to `true` to include JobStreet in scrapes |
| `APIFY_API_TOKEN` | Only if JobStreet is enabled | Apify API token |
| `APIFY_JOBSTREET_ACTOR_ID` | Only if JobStreet is enabled | Apify actor id (e.g. `username/actor-name`) |
| `LITELLM_MODEL` | No | Model id. Use `perplexity/sonar`, `gpt-4o-mini`, a Claude model, or `ollama/<model>` |
| `PERPLEXITY_API_KEY` | For AI features if using Perplexity | Enables AI scoring and PDF generation via Perplexity |
| `OPENAI_API_KEY` | For AI features if using OpenAI | Enables AI scoring and PDF generation |
| `ANTHROPIC_API_KEY` | For AI features if using Anthropic | Use instead of `OPENAI_API_KEY` when `LITELLM_MODEL` is a Claude model |
| `OLLAMA_API_BASE` | No (default `http://localhost:11434`) | Ollama server URL when using `ollama/...` models |
| `DATA_DIR` | No (default `./data`) | Local folder for jobs, profile, and PDFs |
| `MAX_SCRAPE_RESULTS` | No (default `100`) | Cap on jobs fetched per scrape |
| `SCORE_THRESHOLD` | No (default `50`) | Suggested minimum score for prioritizing jobs |

**Perplexity:** set `LITELLM_MODEL=perplexity/sonar` and `PERPLEXITY_API_KEY` from [Perplexity API settings](https://www.perplexity.ai/settings/api). Use `perplexity/sonar-pro` for a stronger model.

Without a cloud LLM key or Ollama, scraping still works and scoring falls back to keywords. Without Apify vars, JobStreet is skipped and the other sources still run.

### 3) Start the app

Run the dashboard using `uv run`:

```bash
uv run python -m job_agent.main
```
*(Or simply `uv run job-agent`)*

This starts Streamlit and opens the app in your browser.

### 4) First-run flow in UI

1. Go to **Profile** page and upload your resume.
2. Go to **Dashboard** page and click **Scrape New Jobs**.
3. Click **Score Unscored Jobs**.
4. (Optional) Click **Expire Stale** to clean old jobs.
5. Go to **Documents** page to generate tailored PDFs.

## Usage

### Web Dashboard (recommended)

```bash
uv run python -m job_agent.main
```

This launches a Streamlit app in your browser with:
- Job listing with status buckets (New, Applied, In Progress, etc.)
- Full-text search + source/score/date filters
- One-click scrape, score, and expire actions
- Resume upload with auto-parsing
- AI-generated tailored resumes and cover letters (PDF)

## Sources

Default active sources:
- MyCareersFuture (API integration)
- Careers@Gov (public page extraction)

Config-gated:
- JobStreet via Apify actor (requires `JOBSTREET_ENABLED=true` + Apify credentials)

## Testing

```bash
uv run pytest
```

Test suite includes:
- unit tests for triage, search, and ranking skills
- integration test for full orchestrator flow
- degraded-source behavior validation
