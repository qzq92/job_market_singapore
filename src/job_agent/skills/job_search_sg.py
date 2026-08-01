"""Singapore job search skill with source adapter orchestration."""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime, timezone
from time import sleep

from job_agent.models.contracts import JobSearchInput, JobSearchOutput, RawJobPosting, SourceFetchResult
from job_agent.pipeline.normalization import normalize_jobs
from job_agent.sources.adapters.careers_gov_sg import CareersGovSgAdapter
from job_agent.sources.adapters.jobstreet import JobStreetAdapter
from job_agent.sources.adapters.mycareersfuture import MyCareersFutureAdapter
from job_agent.sources.base import JobSourceAdapter


@dataclass
class SourcePolicy:
    """Simple policy control for source governance."""

    allowed_sources: set[str]
    denied_sources: set[str]

    def allows(self, source_name: str) -> bool:
        return source_name in self.allowed_sources and source_name not in self.denied_sources


DEFAULT_POLICY = SourcePolicy(
    allowed_sources={
        "mycareersfuture_api",
        "careers_gov_sg_html",
    },
    denied_sources=set(),
)


def _is_jobstreet_enabled() -> bool:
    return os.getenv("JOBSTREET_ENABLED", "false").strip().lower() in {"1", "true", "yes"}


def _fetch_with_retry(adapter: JobSourceAdapter, request: JobSearchInput, retries: int = 2) -> list[RawJobPosting]:
    last_error: Exception | None = None
    for attempt in range(retries + 1):
        try:
            return adapter.fetch_jobs(request)
        except Exception as exc:  # noqa: BLE001 - intentional broad catch for resilience
            last_error = exc
            if attempt < retries:
                sleep(0.5 * (attempt + 1))
    assert last_error is not None
    raise last_error


def run_job_search(
    input_data: JobSearchInput,
    adapters: list[JobSourceAdapter] | None = None,
    policy: SourcePolicy = DEFAULT_POLICY,
) -> JobSearchOutput:
    """Fetch jobs from configured adapters and normalize output."""
    active_adapters = adapters
    if active_adapters is None:
        active_adapters = [MyCareersFutureAdapter(), CareersGovSgAdapter()]
        if _is_jobstreet_enabled():
            active_adapters.append(JobStreetAdapter())

    effective_policy = policy
    if _is_jobstreet_enabled() and "jobstreet_apify" not in effective_policy.allowed_sources:
        effective_policy = SourcePolicy(
            allowed_sources=set(effective_policy.allowed_sources) | {"jobstreet_apify"},
            denied_sources=set(effective_policy.denied_sources),
        )

    source_results: list[SourceFetchResult] = []
    merged_raw_jobs: list[RawJobPosting] = []

    for adapter in active_adapters:
        if not effective_policy.allows(adapter.source_name):
            source_results.append(
                SourceFetchResult(
                    source_name=adapter.source_name,
                    fetched_at=datetime.now(timezone.utc),
                    status="error",
                    error_message="Source denied by policy.",
                    returned_count=0,
                )
            )
            continue

        try:
            source_jobs = _fetch_with_retry(adapter, input_data)
            merged_raw_jobs.extend(source_jobs)
            source_results.append(
                SourceFetchResult(
                    source_name=adapter.source_name,
                    fetched_at=datetime.now(timezone.utc),
                    status="ok",
                    returned_count=len(source_jobs),
                )
            )
        except Exception as exc:  # noqa: BLE001 - source failures should not fail whole pipeline
            source_results.append(
                SourceFetchResult(
                    source_name=adapter.source_name,
                    fetched_at=datetime.now(timezone.utc),
                    status="error",
                    error_message=str(exc),
                    returned_count=0,
                )
            )

    normalized = normalize_jobs(merged_raw_jobs)

    deduped: dict[str, int] = {}
    unique_jobs = []
    for job in normalized:
        key = str(job.url).rstrip("/")
        if key in deduped:
            continue
        deduped[key] = 1
        unique_jobs.append(job)
        if len(unique_jobs) >= input_data.max_results:
            break

    return JobSearchOutput(jobs=unique_jobs, source_results=source_results)
