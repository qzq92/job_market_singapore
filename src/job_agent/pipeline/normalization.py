"""Normalization and categorization helpers for job postings."""

from __future__ import annotations

from datetime import datetime, timezone

from job_agent.models.contracts import JobCategory, NormalizedJobPosting, RawJobPosting, SeniorityLevel


CATEGORY_KEYWORDS: dict[JobCategory, set[str]] = {
    JobCategory.SOFTWARE_ENGINEERING: {
        "software engineer",
        "developer",
        "backend",
        "frontend",
        "full stack",
        "devops",
        "sre",
    },
    JobCategory.DATA_AI: {
        "data",
        "machine learning",
        "ai",
        "ml",
        "analytics",
        "scientist",
    },
    JobCategory.PRODUCT: {"product manager", "product owner", "product"},
    JobCategory.DESIGN: {"designer", "ux", "ui", "product design"},
    JobCategory.SALES_MARKETING: {"sales", "business development", "marketing", "growth"},
    JobCategory.FINANCE: {"finance", "accounting", "auditor", "controller"},
    JobCategory.OPERATIONS: {"operations", "supply chain", "procurement", "logistics"},
    JobCategory.HUMAN_RESOURCES: {"hr", "human resources", "recruiter", "talent acquisition"},
    JobCategory.CUSTOMER_SUPPORT: {"customer support", "customer success", "helpdesk", "support"},
}


SENIORITY_KEYWORDS: dict[SeniorityLevel, set[str]] = {
    SeniorityLevel.INTERN: {"intern", "internship"},
    SeniorityLevel.JUNIOR: {"junior", "entry", "associate"},
    SeniorityLevel.MID: {"mid", "intermediate"},
    SeniorityLevel.SENIOR: {"senior", "principal", "staff"},
    SeniorityLevel.LEAD: {"lead", "head"},
    SeniorityLevel.MANAGER: {"manager", "director", "vp"},
}


def _to_lower_blob(raw: RawJobPosting) -> str:
    return " ".join(
        [
            raw.title.lower(),
            raw.description.lower(),
            " ".join(tag.lower() for tag in raw.tags),
        ]
    )


def classify_category(raw: RawJobPosting) -> JobCategory:
    """Infer a normalized category from posting text."""
    blob = _to_lower_blob(raw)
    for category, keywords in CATEGORY_KEYWORDS.items():
        if any(keyword in blob for keyword in keywords):
            return category
    return JobCategory.OTHER


def classify_seniority(raw: RawJobPosting) -> SeniorityLevel:
    """Infer a normalized seniority from posting text."""
    blob = _to_lower_blob(raw)
    for seniority, keywords in SENIORITY_KEYWORDS.items():
        if any(keyword in blob for keyword in keywords):
            return seniority
    return SeniorityLevel.UNKNOWN


def is_recent(posted_at: datetime | None, max_age_days: int = 30) -> bool:
    """Return true if post date is within configured recency window."""
    if posted_at is None:
        return True
    return (datetime.now(timezone.utc) - posted_at).days <= max_age_days


def normalize_jobs(raw_jobs: list[RawJobPosting], max_age_days: int = 30) -> list[NormalizedJobPosting]:
    """Normalize and classify raw jobs, excluding stale entries."""
    normalized: list[NormalizedJobPosting] = []
    for raw in raw_jobs:
        if not is_recent(raw.posted_at, max_age_days=max_age_days):
            continue
        normalized.append(
            NormalizedJobPosting(
                source_name=raw.source_name,
                fetched_at=raw.fetched_at,
                title=raw.title,
                company=raw.company,
                location=raw.location,
                url=raw.url,
                posted_at=raw.posted_at,
                description=raw.description,
                tags=raw.tags,
                is_remote=raw.is_remote,
                category=classify_category(raw),
                seniority=classify_seniority(raw),
            )
        )
    return normalized
