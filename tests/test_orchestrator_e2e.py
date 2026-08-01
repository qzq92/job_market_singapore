from datetime import datetime, timezone
from pathlib import Path

from job_agent.agent import orchestrator
from job_agent.models.contracts import (
    JobCategory,
    JobSearchOutput,
    NormalizedJobPosting,
    OrchestratorInput,
    SeniorityLevel,
    SourceFetchResult,
)


def test_orchestrator_runs_end_to_end_with_stubbed_search():
    fixture_resume = Path(__file__).parent / "fixtures" / "sample_resume.txt"

    def fake_run_job_search(*args, **kwargs):
        return JobSearchOutput(
            jobs=[
                NormalizedJobPosting(
                    source_name="stub_source",
                    fetched_at=datetime.now(timezone.utc),
                    title="Backend Engineer",
                    company="Acme",
                    location="Singapore",
                    url="https://example.com/job/abc",
                    posted_at=datetime.now(timezone.utc),
                    description="Python backend role",
                    tags=["python", "backend"],
                    is_remote=False,
                    category=JobCategory.SOFTWARE_ENGINEERING,
                    seniority=SeniorityLevel.MID,
                )
            ],
            source_results=[
                SourceFetchResult(
                    source_name="stub_source",
                    fetched_at=datetime.now(timezone.utc),
                    status="ok",
                    returned_count=1,
                )
            ],
        )

    original = orchestrator.run_job_search
    orchestrator.run_job_search = fake_run_job_search
    try:
        output = orchestrator.run_agent(
            OrchestratorInput(
                resume_path=str(fixture_resume),
                target_location="Singapore",
                max_results=10,
                top_n=3,
            )
        )
    finally:
        orchestrator.run_job_search = original

    assert output.candidate_profile.location_preference == "Singapore"
    assert len(output.search_output.jobs) == 1
    assert len(output.match_output.recommendations) == 1
    assert str(output.match_output.recommendations[0].url) == "https://example.com/job/abc"
