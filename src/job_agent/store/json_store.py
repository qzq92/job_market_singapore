"""Local JSON file store - replaces any database for personal use."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from typing import Any

from job_agent.models.contracts import CandidateProfile, JobStatus, StoredJob


def _data_dir() -> Path:
    base = os.getenv("DATA_DIR", "./data")
    path = Path(base)
    path.mkdir(parents=True, exist_ok=True)
    return path


def _jobs_path() -> Path:
    return _data_dir() / "jobs.json"


def _profile_path() -> Path:
    return _data_dir() / "profile.json"


def _docs_dir() -> Path:
    path = _data_dir() / "documents"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _load_json(path: Path) -> Any:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _save_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")


def _job_id(url: str, title: str) -> str:
    return sha256(f"{url}|{title}".encode()).hexdigest()[:12]


# --- Jobs CRUD ---


def load_all_jobs() -> list[StoredJob]:
    raw = _load_json(_jobs_path())
    if not raw or not isinstance(raw, list):
        return []
    return [StoredJob.model_validate(item) for item in raw]


def save_all_jobs(jobs: list[StoredJob]) -> None:
    _save_json(_jobs_path(), [job.model_dump(mode="json") for job in jobs])


def upsert_jobs_from_search(normalized_jobs: list[dict]) -> int:
    """Merge newly scraped jobs into store, skip duplicates. Return count of new jobs added."""
    existing = load_all_jobs()
    existing_ids = {job.id for job in existing}
    added = 0

    for item in normalized_jobs:
        url = str(item.get("url", ""))
        title = item.get("title", "")
        job_id = _job_id(url, title)
        if job_id in existing_ids:
            continue
        existing.append(StoredJob(
            id=job_id,
            source_name=item.get("source_name", "unknown"),
            fetched_at=item.get("fetched_at", datetime.now(timezone.utc)),
            title=title,
            company=item.get("company", "Unknown"),
            location=item.get("location", "Singapore"),
            url=url,
            posted_at=item.get("posted_at"),
            description=item.get("description", ""),
            tags=item.get("tags", []),
            category=item.get("category", "other"),
            seniority=item.get("seniority", "unknown"),
            status=JobStatus.NEW,
            scraped_at=datetime.now(timezone.utc),
        ))
        existing_ids.add(job_id)
        added += 1

    save_all_jobs(existing)
    return added


def update_job_status(job_id: str, status: JobStatus) -> bool:
    jobs = load_all_jobs()
    for job in jobs:
        if job.id == job_id:
            job.status = status
            save_all_jobs(jobs)
            return True
    return False


def update_job_score(job_id: str, score: int, rationale: str) -> bool:
    jobs = load_all_jobs()
    for job in jobs:
        if job.id == job_id:
            job.ai_score = score
            job.ai_rationale = rationale
            save_all_jobs(jobs)
            return True
    return False


# --- Profile CRUD ---


def load_profile() -> CandidateProfile | None:
    raw = _load_json(_profile_path())
    if not raw:
        return None
    return CandidateProfile.model_validate(raw)


def save_profile(profile: CandidateProfile) -> None:
    _save_json(_profile_path(), profile.model_dump(mode="json"))


# --- Documents ---


def docs_directory() -> Path:
    return _docs_dir()


def list_documents() -> list[dict]:
    """Return metadata for all generated PDFs."""
    docs_path = _docs_dir()
    documents = []
    for pdf_file in sorted(docs_path.glob("*.pdf"), key=lambda p: p.stat().st_mtime, reverse=True):
        documents.append({
            "filename": pdf_file.name,
            "path": str(pdf_file),
            "size_kb": round(pdf_file.stat().st_size / 1024, 1),
            "created_at": datetime.fromtimestamp(pdf_file.stat().st_ctime, tz=timezone.utc).isoformat(),
        })
    return documents
