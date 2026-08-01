"""Single multi-skill orchestrator agent."""

from __future__ import annotations

import json
from pathlib import Path

from job_agent.models.contracts import (
    JobMatchInput,
    JobSearchInput,
    OrchestratorInput,
    OrchestratorOutput,
    ResumeTriageInput,
)
from job_agent.skills.job_match_rank import run_job_match_rank
from job_agent.skills.job_search_sg import run_job_search
from job_agent.skills.resume_triage import run_resume_triage


def _read_resume_text(resume_path: str) -> str:
    path = Path(resume_path)
    if not path.exists():
        raise FileNotFoundError(f"Resume file does not exist: {resume_path}")
    if path.suffix.lower() not in {".txt", ".md"}:
        raise ValueError("Only .txt and .md resumes are currently supported in this MVP.")
    return path.read_text(encoding="utf-8")


def run_agent(input_data: OrchestratorInput) -> OrchestratorOutput:
    """Run triage, search, and ranking as one agent flow."""
    resume_text = _read_resume_text(input_data.resume_path)

    candidate_profile = run_resume_triage(
        ResumeTriageInput(resume_text=resume_text, target_location=input_data.target_location)
    )
    search_output = run_job_search(
        JobSearchInput(
            target_location=input_data.target_location,
            keywords=candidate_profile.preferred_job_keywords,
            max_results=input_data.max_results,
            include_remote=input_data.include_remote,
        )
    )
    match_output = run_job_match_rank(
        JobMatchInput(
            candidate_profile=candidate_profile,
            jobs=search_output.jobs,
            top_n=input_data.top_n,
        )
    )
    output = OrchestratorOutput(
        candidate_profile=candidate_profile,
        search_output=search_output,
        match_output=match_output,
    )

    if input_data.output_json_path:
        Path(input_data.output_json_path).write_text(output.model_dump_json(indent=2), encoding="utf-8")

    return output


def output_to_text(output: OrchestratorOutput) -> str:
    """Render output for terminal display."""
    profile = output.candidate_profile
    lines = [
        "=== Candidate Triage ===",
        f"Name: {profile.candidate_name or 'Unknown'}",
        f"Seniority: {profile.inferred_seniority.value}",
        f"Categories: {', '.join(category.value for category in profile.inferred_categories)}",
        f"Skills: {', '.join(profile.extracted_skills) if profile.extracted_skills else 'None detected'}",
        "",
        "=== Source Health ===",
    ]

    for source_result in output.search_output.source_results:
        if source_result.status == "ok":
            lines.append(f"[OK] {source_result.source_name}: {source_result.returned_count} jobs")
        else:
            lines.append(f"[ERR] {source_result.source_name}: {source_result.error_message}")

    lines.extend(["", "=== Top Recommendations ==="])
    recommendations = output.match_output.recommendations
    if not recommendations:
        lines.append("No matching jobs found.")
        return "\n".join(lines)

    for rec in recommendations:
        lines.extend(
            [
                f"{rec.rank}. {rec.title} @ {rec.company}",
                f"   Category: {rec.category.value} | Location: {rec.location} | Source: {rec.source_name}",
                f"   Score: {rec.score.total_score:.2f} | URL: {rec.url}",
                f"   Why: {rec.rationale}",
            ]
        )

    return "\n".join(lines)


def output_to_json(output: OrchestratorOutput) -> str:
    """Render JSON result as string."""
    return json.dumps(output.model_dump(mode="json"), indent=2)
