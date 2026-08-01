"""Resume triage skill for candidate profile extraction."""

from __future__ import annotations

import re

from job_agent.models.contracts import CandidateProfile, JobCategory, ResumeTriageInput, SeniorityLevel
from job_agent.pipeline.normalization import CATEGORY_KEYWORDS, SENIORITY_KEYWORDS


KNOWN_SKILLS = {
    "python",
    "java",
    "javascript",
    "typescript",
    "sql",
    "aws",
    "gcp",
    "azure",
    "docker",
    "kubernetes",
    "react",
    "node.js",
    "machine learning",
    "pytorch",
    "tensorflow",
    "tableau",
    "power bi",
    "excel",
    "git",
}


def _infer_candidate_name(lines: list[str]) -> str | None:
    if not lines:
        return None
    first_line = lines[0].strip()
    if 2 <= len(first_line.split()) <= 4 and not any(char.isdigit() for char in first_line):
        return first_line
    return None


def _infer_seniority(resume_blob: str) -> SeniorityLevel:
    for level, keywords in SENIORITY_KEYWORDS.items():
        if any(keyword in resume_blob for keyword in keywords):
            return level
    return SeniorityLevel.UNKNOWN


def _infer_categories(resume_blob: str) -> list[JobCategory]:
    categories: list[JobCategory] = []
    for category, keywords in CATEGORY_KEYWORDS.items():
        if any(keyword in resume_blob for keyword in keywords):
            categories.append(category)
    return categories[:3] if categories else [JobCategory.OTHER]


def _extract_years_of_experience(resume_blob: str) -> float | None:
    match = re.search(r"(\d+)\+?\s+years", resume_blob)
    if match:
        return float(match.group(1))
    return None


def _extract_skills(resume_blob: str) -> list[str]:
    matched = [skill for skill in KNOWN_SKILLS if skill in resume_blob]
    return sorted(matched)


def run_resume_triage(input_data: ResumeTriageInput) -> CandidateProfile:
    """Extract structured profile signals from resume text."""
    resume_text = input_data.resume_text.strip()
    lines = [line for line in resume_text.splitlines() if line.strip()]
    resume_blob = resume_text.lower()

    categories = _infer_categories(resume_blob)
    extracted_skills = _extract_skills(resume_blob)

    preferred_job_keywords = sorted(
        set(extracted_skills[:8] + [category.value.replace("_", " ") for category in categories])
    )

    return CandidateProfile(
        candidate_name=_infer_candidate_name(lines),
        inferred_seniority=_infer_seniority(resume_blob),
        inferred_categories=categories,
        extracted_skills=extracted_skills,
        preferred_job_keywords=preferred_job_keywords,
        location_preference=input_data.target_location,
        years_of_experience=_extract_years_of_experience(resume_blob),
    )
