"""Job relevance ranking skill with explainable score breakdown."""

from __future__ import annotations

from datetime import datetime, timezone

from job_agent.models.contracts import JobMatchInput, JobMatchOutput, JobMatchScore, RankedJobRecommendation


def _jaccard_similarity(a: set[str], b: set[str]) -> float:
    if not a and not b:
        return 0.0
    intersection = len(a & b)
    union = len(a | b)
    return intersection / union if union else 0.0


def _seniority_match(candidate, job) -> float:
    if candidate.inferred_seniority.value == "unknown" or job.seniority.value == "unknown":
        return 0.5
    return 1.0 if candidate.inferred_seniority == job.seniority else 0.3


def _location_match(candidate, job) -> float:
    cand_loc = candidate.location_preference.lower()
    job_loc = job.location.lower()
    if cand_loc in job_loc:
        return 1.0
    if "remote" in job_loc:
        return 0.8
    return 0.1


def _recency_score(posted_at) -> float:
    if posted_at is None:
        return 0.5
    days = max((datetime.now(timezone.utc) - posted_at).days, 0)
    if days <= 3:
        return 1.0
    if days <= 7:
        return 0.8
    if days <= 14:
        return 0.6
    if days <= 30:
        return 0.4
    return 0.2


def run_job_match_rank(input_data: JobMatchInput) -> JobMatchOutput:
    """Rank jobs against candidate profile and return top recommendations."""
    candidate = input_data.candidate_profile
    candidate_skills = {skill.lower() for skill in candidate.extracted_skills}
    candidate_categories = set(candidate.inferred_categories)
    ranked: list[tuple[float, RankedJobRecommendation]] = []

    for job in input_data.jobs:
        job_terms = {term.lower() for term in ([job.title] + job.tags)}
        skills_match = _jaccard_similarity(candidate_skills, job_terms)
        category_match = 1.0 if job.category in candidate_categories else 0.2
        seniority_match = _seniority_match(candidate, job)
        location_match = _location_match(candidate, job)
        recency_score = _recency_score(job.posted_at)

        total = (
            (0.35 * skills_match)
            + (0.25 * category_match)
            + (0.15 * seniority_match)
            + (0.15 * location_match)
            + (0.10 * recency_score)
        )

        breakdown = JobMatchScore(
            skills_match=round(skills_match, 4),
            category_match=round(category_match, 4),
            seniority_match=round(seniority_match, 4),
            location_match=round(location_match, 4),
            recency_score=round(recency_score, 4),
            total_score=round(total, 4),
        )
        rationale = (
            f"Category={job.category.value}, skills overlap={breakdown.skills_match:.2f}, "
            f"seniority fit={breakdown.seniority_match:.2f}, location fit={breakdown.location_match:.2f}."
        )
        ranked.append(
            (
                total,
                RankedJobRecommendation(
                    rank=1,
                    title=job.title,
                    company=job.company,
                    category=job.category,
                    location=job.location,
                    url=job.url,
                    posted_at=job.posted_at,
                    source_name=job.source_name,
                    score=breakdown,
                    rationale=rationale,
                ),
            )
        )

    ranked.sort(key=lambda item: item[0], reverse=True)
    recommendations: list[RankedJobRecommendation] = []
    for index, (_, rec) in enumerate(ranked[: input_data.top_n], start=1):
        rec.rank = index
        recommendations.append(rec)

    return JobMatchOutput(recommendations=recommendations)
