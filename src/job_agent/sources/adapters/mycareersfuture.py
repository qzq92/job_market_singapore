"""MyCareersFuture adapter with resilient response parsing."""

from __future__ import annotations

from datetime import datetime, timezone

import requests

from job_agent.models.contracts import JobSearchInput, RawJobPosting
from job_agent.sources.base import JobSourceAdapter


def _parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    value = value.strip()
    if not value:
        return None
    for candidate in (value, value.replace("Z", "+00:00")):
        try:
            return datetime.fromisoformat(candidate)
        except ValueError:
            continue
    return None


class MyCareersFutureAdapter(JobSourceAdapter):
    """Fetch Singapore postings from MyCareersFuture search API."""

    source_name = "mycareersfuture_api"
    endpoint = "https://api.mycareersfuture.gov.sg/v2/search"

    def fetch_jobs(self, request: JobSearchInput) -> list[RawJobPosting]:
        response = requests.get(
            self.endpoint,
            params={
                "search": " ".join(request.keywords[:5]),
                "limit": min(request.max_results, 100),
                "page": 0,
                "sortBy": "new_posting_date",
            },
            timeout=20,
        )
        response.raise_for_status()
        payload = response.json()
        results = payload.get("results") or payload.get("data") or payload.get("items") or []
        fetched_at = datetime.now(timezone.utc)
        jobs: list[RawJobPosting] = []

        for item in results:
            title = item.get("title") or item.get("jobTitle") or "Unknown role"
            company = (
                item.get("hiringCompany", {}).get("name")
                or item.get("company")
                or item.get("companyName")
                or "Unknown company"
            )
            location = (
                item.get("location")
                or item.get("locationName")
                or item.get("address", {}).get("formattedAddress")
                or "Singapore"
            )
            if "singapore" not in location.lower() and request.target_location.lower() not in location.lower():
                continue

            job_id = item.get("uuid") or item.get("adUuid") or item.get("id")
            details_url = item.get("jobPostUrl") or item.get("url")
            if not details_url and job_id:
                details_url = f"https://www.mycareersfuture.gov.sg/job/{job_id}"
            if not details_url:
                continue

            description = item.get("description") or item.get("jobDescription") or ""
            tags = []
            for skill in item.get("skills", []):
                if isinstance(skill, dict):
                    label = skill.get("skill") or skill.get("name")
                    if label:
                        tags.append(label)
                elif isinstance(skill, str):
                    tags.append(skill)

            posted_at = _parse_datetime(
                item.get("newPostingDate") or item.get("postedDate") or item.get("updatedAt")
            )
            is_remote = "remote" in (description.lower() + " " + location.lower())
            if not request.include_remote and is_remote:
                continue

            jobs.append(
                RawJobPosting(
                    source_name=self.source_name,
                    fetched_at=fetched_at,
                    title=title,
                    company=company,
                    location=location,
                    url=details_url,
                    posted_at=posted_at,
                    description=description[:5000],
                    tags=tags,
                    is_remote=is_remote,
                )
            )
            if len(jobs) >= request.max_results:
                break

        return jobs
