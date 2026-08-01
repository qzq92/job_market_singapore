from datetime import datetime, timezone

from job_agent.models.contracts import (
    CandidateProfile,
    JobCategory,
    JobMatchInput,
    NormalizedJobPosting,
    SeniorityLevel,
)
from job_agent.skills.job_match_rank import run_job_match_rank


def test_job_match_rank_orders_best_fit_first():
    candidate = CandidateProfile(
        candidate_name="Alex",
        inferred_seniority=SeniorityLevel.SENIOR,
        inferred_categories=[JobCategory.SOFTWARE_ENGINEERING],
        extracted_skills=["python", "sql", "docker"],
        preferred_job_keywords=["python", "backend", "software engineering"],
        location_preference="Singapore",
        years_of_experience=7.0,
    )
    jobs = [
        NormalizedJobPosting(
            source_name="a",
            fetched_at=datetime.now(timezone.utc),
            title="Senior Backend Engineer",
            company="Good Fit",
            location="Singapore",
            url="https://example.com/1",
            posted_at=datetime.now(timezone.utc),
            description="Python backend work",
            tags=["python", "backend"],
            is_remote=False,
            category=JobCategory.SOFTWARE_ENGINEERING,
            seniority=SeniorityLevel.SENIOR,
        ),
        NormalizedJobPosting(
            source_name="b",
            fetched_at=datetime.now(timezone.utc),
            title="Finance Analyst",
            company="Bad Fit",
            location="Singapore",
            url="https://example.com/2",
            posted_at=datetime.now(timezone.utc),
            description="Finance role",
            tags=["finance"],
            is_remote=False,
            category=JobCategory.FINANCE,
            seniority=SeniorityLevel.JUNIOR,
        ),
    ]
    output = run_job_match_rank(JobMatchInput(candidate_profile=candidate, jobs=jobs, top_n=2))
    assert len(output.recommendations) == 2
    assert output.recommendations[0].company == "Good Fit"
    assert output.recommendations[0].score.total_score >= output.recommendations[1].score.total_score
