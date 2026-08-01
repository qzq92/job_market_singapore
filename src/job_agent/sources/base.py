"""Base contract for job source adapters."""

from __future__ import annotations

from abc import ABC, abstractmethod

from job_agent.models.contracts import JobSearchInput, RawJobPosting


class JobSourceAdapter(ABC):
    """Adapter interface for a single job source."""

    source_name: str

    @abstractmethod
    def fetch_jobs(self, request: JobSearchInput) -> list[RawJobPosting]:
        """Fetch and return raw jobs for the given request."""

