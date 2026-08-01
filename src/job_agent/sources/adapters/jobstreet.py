"""JobStreet adapter backed by Apify actor runs."""

from __future__ import annotations

import os
from datetime import datetime, timezone

import requests

from job_agent.models.contracts import JobSearchInput, RawJobPosting
from job_agent.sources.base import JobSourceAdapter


class JobStreetAdapter(JobSourceAdapter):
    """Adapter for JobStreet scraping via Apify actor."""

    source_name = "jobstreet_apify"

    @staticmethod
    def is_enabled() -> bool:
        """Return true only when JobStreet is explicitly enabled."""
        return os.getenv("JOBSTREET_ENABLED", "false").strip().lower() in {"1", "true", "yes"}

    def fetch_jobs(self, request: JobSearchInput) -> list[RawJobPosting]:
        if not self.is_enabled():
            raise RuntimeError(
                "JobStreet source is disabled. Set JOBSTREET_ENABLED=true and configure "
                "APIFY_API_TOKEN and APIFY_JOBSTREET_ACTOR_ID."
            )

        apify_token = os.getenv("APIFY_API_TOKEN", "").strip()
        actor_id = os.getenv("APIFY_JOBSTREET_ACTOR_ID", "").strip()
        if not apify_token:
            raise RuntimeError("Missing APIFY_API_TOKEN for JobStreet Apify integration.")
        if not actor_id:
            raise RuntimeError("Missing APIFY_JOBSTREET_ACTOR_ID for JobStreet Apify integration.")

        run_url = f"https://api.apify.com/v2/acts/{actor_id}/run-sync-get-dataset-items"
        actor_input = {
            "query": " ".join(request.keywords[:5]) or "singapore",
            "location": request.target_location,
            "maxItems": min(request.max_results, 100),
        }
        response = requests.post(
            run_url,
            params={"token": apify_token},
            json=actor_input,
            timeout=90,
            headers={"Content-Type": "application/json"},
        )
        response.raise_for_status()
        payload = response.json()
        items = payload if isinstance(payload, list) else (
            payload.get("items") or payload.get("data") or payload.get("results") or []
        )
        fetched_at = datetime.now(timezone.utc)
        jobs: list[RawJobPosting] = []

        for item in items:
            title = item.get("title") or item.get("jobTitle") or "Unknown role"
            company = item.get("company") or item.get("companyName") or "Unknown company"
            location = item.get("location") or item.get("locationName") or "Singapore"
            if request.target_location.lower() not in location.lower() and "singapore" not in location.lower():
                continue

            details_url = item.get("url") or item.get("jobUrl") or item.get("detailUrl") or item.get("link")
            if not details_url:
                continue

            description = item.get("description") or item.get("snippet") or ""
            tags = item.get("tags") or item.get("skills") or []
            if isinstance(tags, str):
                tags = [tags]
            is_remote = "remote" in f"{location} {description}".lower()
            if not request.include_remote and is_remote:
                continue

            posted_at = None
            posted_raw = item.get("postedAt") or item.get("postedDate") or item.get("createdAt")
            if isinstance(posted_raw, str):
                for candidate in (posted_raw, posted_raw.replace("Z", "+00:00")):
                    try:
                        posted_at = datetime.fromisoformat(candidate)
                        break
                    except ValueError:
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
                    tags=[str(tag) for tag in tags][:20],
                    is_remote=is_remote,
                )
            )
            if len(jobs) >= request.max_results:
                break

        return jobs
