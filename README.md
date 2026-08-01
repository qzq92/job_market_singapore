# job_market_singapore

Single Python CLI agent that combines multiple skills to:
- triage a resume into structured candidate signals,
- search latest Singapore job postings from multiple sources,
- classify each posting into a normalized job category,
- rank and recommend the most relevant jobs with URL and rationale.

## Architecture

The project uses one orchestrator agent with three internal skills:
1. `resume_triage_skill` - extracts profile signals from resume text
2. `job_search_sg_skill` - fetches latest jobs via source adapters
3. `job_match_rank_skill` - computes explainable relevance ranking

The source layer is adapter-based and policy-driven so you can allow/deny
specific sources without changing skill code.

## Project structure

```text
src/job_agent/
  agent/orchestrator.py
  skills/
    resume_triage.py
    job_search_sg.py
    job_match_rank.py
  sources/
    base.py
    adapters/
      mycareersfuture.py
      careers_gov_sg.py
      jobstreet.py
  pipeline/normalization.py
  models/contracts.py
```

## Setup

1. Create and activate a Python 3.11+ virtual environment.
2. Install the package:

```bash
pip install -e .
```

3. (Optional) copy `.env.example` to `.env` and fill keys for future adapters.

## CLI usage

Input resumes are currently supported in `.txt` or `.md` format for the MVP.

```bash
job-agent --resume ./tests/fixtures/sample_resume.txt --top-n 5
```

Optional flags:
- `--target-location Singapore`
- `--max-results 40`
- `--exclude-remote`
- `--json`
- `--output-json-path ./output.json`

## Example output

- Candidate seniority and inferred categories
- Source health per adapter (ok/error and item counts)
- Ranked recommendations with:
  - category
  - source name
  - URL
  - score breakdown and rationale

## Source governance and reliability

Best practices implemented:
- strict typed contracts (Pydantic) between all skills
- per-source policy allow/deny controls
- retry-with-backoff and graceful partial failure
- source attribution metadata (`source_name`, `fetched_at`, URL)
- deduplication by canonical URL
- explainable ranking score components

Current default sources:
- MyCareersFuture (API-style integration)
- Careers@Gov (public page extraction)

JobStreet note:
- JobStreet is **disabled by default** and only runs when explicitly enabled
  through Apify.
- Required environment variables:
  - `JOBSTREET_ENABLED=true`
  - `APIFY_API_TOKEN=<your_apify_token>`
  - `APIFY_JOBSTREET_ACTOR_ID=<actor_id_or_username_actor_name>`
- The adapter calls Apify's actor run API and consumes returned dataset items.

## Testing

Run tests:

```bash
pytest
```

Test suite includes:
- unit tests for triage, search, and ranking skills
- integration test for full orchestrator flow
- degraded-source behavior validation
