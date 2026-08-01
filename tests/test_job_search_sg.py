from datetime import datetime, timezone

from job_agent.models.contracts import JobSearchInput, RawJobPosting
from job_agent.skills.job_search_sg import SourcePolicy, run_job_search
from job_agent.sources.base import JobSourceAdapter


class GoodAdapter(JobSourceAdapter):
    source_name = "good_adapter"

    def fetch_jobs(self, request: JobSearchInput):
        return [
            RawJobPosting(
                source_name=self.source_name,
                fetched_at=datetime.now(timezone.utc),
                title="Senior Data Engineer",
                company="Example Co",
                location="Singapore",
                url="https://example.com/job/1",
                description="Build data pipelines in Python.",
                tags=["python", "data"],
                is_remote=False,
            )
        ]


class FailingAdapter(JobSourceAdapter):
    source_name = "failing_adapter"

    def fetch_jobs(self, request: JobSearchInput):
        raise RuntimeError("boom")


def test_job_search_returns_partial_results_on_source_failure():
    request = JobSearchInput(target_location="Singapore", max_results=5)
    policy = SourcePolicy(allowed_sources={"good_adapter", "failing_adapter"}, denied_sources=set())
    output = run_job_search(
        request,
        adapters=[GoodAdapter(), FailingAdapter()],
        policy=policy,
    )

    assert len(output.jobs) == 1
    status_map = {result.source_name: result.status for result in output.source_results}
    assert status_map["good_adapter"] == "ok"
    assert status_map["failing_adapter"] == "error"
