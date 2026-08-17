"""AI-powered job scoring skill using LiteLLM (0-100 score with rationale)."""

from __future__ import annotations

import json
import re

from job_agent.llm import complete, is_ai_available
from job_agent.models.contracts import CandidateProfile, StoredJob


def score_job(job: StoredJob, profile: CandidateProfile) -> tuple[int, str]:
    """Score a job 0-100 against the candidate profile.

    Returns (score, rationale). Falls back to keyword-based scoring if no LLM key is set.
    """
    if not is_ai_available():
        return _keyword_score(job, profile)
    return _ai_score(job, profile)


def _keyword_score(job: StoredJob, profile: CandidateProfile) -> tuple[int, str]:
    """Simple keyword overlap scorer as fallback."""
    job_blob = f"{job.title} {job.description} {' '.join(job.tags)}".lower()
    matches = [skill for skill in profile.extracted_skills if skill.lower() in job_blob]
    total_skills = max(len(profile.extracted_skills), 1)
    raw_score = int((len(matches) / total_skills) * 100)
    score = min(raw_score, 100)
    rationale = f"Keyword match: {len(matches)}/{total_skills} skills found in posting."
    return score, rationale


def _ai_score(job: StoredJob, profile: CandidateProfile) -> tuple[int, str]:
    """Use LiteLLM to score the job against the profile."""
    prompt = f"""Score how well this job matches the candidate on a scale of 0-100.

CANDIDATE PROFILE:
- Name: {profile.candidate_name or 'Unknown'}
- Skills: {', '.join(profile.extracted_skills)}
- Seniority: {profile.inferred_seniority.value}
- Categories: {', '.join(c.value for c in profile.inferred_categories)}
- Years of experience: {profile.years_of_experience or 'Unknown'}

JOB POSTING:
- Title: {job.title}
- Company: {job.company}
- Location: {job.location}
- Description: {job.description[:2000]}
- Tags: {', '.join(job.tags[:10])}

Respond with ONLY valid JSON: {{"score": <0-100>, "rationale": "<1-2 sentence explanation>"}}"""

    try:
        content = complete(
            [{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=200,
        )
        # Extract JSON from response
        json_match = re.search(r"\{.*\}", content, re.DOTALL)
        if json_match:
            parsed = json.loads(json_match.group())
            score = max(0, min(100, int(parsed.get("score", 0))))
            rationale = parsed.get("rationale", "AI scored this job.")
            return score, rationale
    except Exception:  # noqa: BLE001
        pass

    return _keyword_score(job, profile)
