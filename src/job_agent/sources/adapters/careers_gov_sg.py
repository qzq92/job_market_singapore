"""Careers@Gov adapter based on public search HTML extraction."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from job_agent.models.contracts import JobSearchInput, RawJobPosting
from job_agent.sources.base import JobSourceAdapter


class CareersGovSgAdapter(JobSourceAdapter):
    """Extract job postings from Careers@Gov search pages."""

    source_name = "careers_gov_sg_html"
    base_url = "https://www.careers.gov.sg"

    def fetch_jobs(self, request: JobSearchInput) -> list[RawJobPosting]:
        term = " ".join(request.keywords[:4]).strip() or "Singapore"
        response = requests.get(
            f"{self.base_url}/jobsearch",
            params={"search": term},
            timeout=20,
            headers={"User-Agent": "job-agent/0.1 (+https://example.local)"},
        )
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        fetched_at = datetime.now(timezone.utc)
        jobs: list[RawJobPosting] = []

        for anchor in soup.select("a[href*='/jobs/'], a[href*='/job/']"):
            href = anchor.get("href") or ""
            title = anchor.get_text(" ", strip=True)
            if not title or len(title) < 3:
                continue
            parent_text = anchor.parent.get_text(" ", strip=True).lower() if anchor.parent else ""
            if "career" in parent_text and "job" not in parent_text:
                continue
            if request.target_location.lower() not in "singapore":
                continue

            url = urljoin(self.base_url, href)
            company_match = re.search(r"(ministry|agency|board|authority)", parent_text)
            company = "Singapore Government"
            if company_match:
                company = parent_text.title()

            jobs.append(
                RawJobPosting(
                    source_name=self.source_name,
                    fetched_at=fetched_at,
                    title=title,
                    company=company,
                    location="Singapore",
                    url=url,
                    posted_at=None,
                    description=anchor.parent.get_text(" ", strip=True) if anchor.parent else "",
                    tags=[],
                    is_remote=False,
                )
            )
            if len(jobs) >= request.max_results:
                break

        return jobs
