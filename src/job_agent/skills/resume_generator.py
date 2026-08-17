"""AI-tailored resume and cover letter generator with PDF output."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path

from fpdf import FPDF

from job_agent.llm import complete, is_ai_available
from job_agent.models.contracts import CandidateProfile, StoredJob
from job_agent.store.json_store import docs_directory


def _generate_text_with_ai(prompt: str) -> str:
    """Call LiteLLM to generate text content."""
    return complete(
        [{"role": "user", "content": prompt}],
        temperature=0.4,
        max_tokens=2000,
    )


def _text_to_pdf(text: str, output_path: Path, title: str = "") -> None:
    """Render plain text to a PDF file."""
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.set_font("Helvetica", size=10)

    if title:
        pdf.set_font("Helvetica", "B", size=14)
        pdf.cell(0, 10, title, new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", size=10)
        pdf.ln(4)

    for line in text.split("\n"):
        pdf.multi_cell(0, 5, line)

    pdf.output(str(output_path))


def generate_tailored_resume(job: StoredJob, profile: CandidateProfile) -> str | None:
    """Generate a tailored resume PDF for a specific job.

    Returns the output file path, or None if AI is unavailable.
    """
    if not is_ai_available():
        return None

    prompt = f"""Create a tailored resume for this candidate applying to this specific job.
Focus on highlighting the most relevant skills and experience.

CANDIDATE:
- Name: {profile.candidate_name or 'Candidate'}
- Skills: {', '.join(profile.extracted_skills)}
- Seniority: {profile.inferred_seniority.value}
- Years of experience: {profile.years_of_experience or 'Not specified'}
- Categories: {', '.join(c.value for c in profile.inferred_categories)}

TARGET JOB:
- Title: {job.title}
- Company: {job.company}
- Description: {job.description[:2000]}

Write a clean, professional resume in plain text format.
Include sections: Summary, Skills, Experience highlights, Education (placeholder).
Tailor the summary and skills to match this specific job."""

    content = _generate_text_with_ai(prompt)

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    safe_company = re.sub(r"[^\w\s-]", "", job.company)[:20].strip().replace(" ", "_")
    filename = f"resume_{safe_company}_{timestamp}.pdf"
    output_path = docs_directory() / filename
    _text_to_pdf(content, output_path, title=f"Resume - {job.title} @ {job.company}")

    return str(output_path)


def generate_cover_letter(job: StoredJob, profile: CandidateProfile) -> str | None:
    """Generate a tailored cover letter PDF for a specific job.

    Returns the output file path, or None if AI is unavailable.
    """
    if not is_ai_available():
        return None

    prompt = f"""Write a professional cover letter for this candidate applying to this job.

CANDIDATE:
- Name: {profile.candidate_name or 'Candidate'}
- Skills: {', '.join(profile.extracted_skills)}
- Years of experience: {profile.years_of_experience or 'Not specified'}

JOB:
- Title: {job.title}
- Company: {job.company}
- Description: {job.description[:1500]}

Write a concise, compelling cover letter (3-4 paragraphs).
Explain why the candidate is a great fit for this specific role."""

    content = _generate_text_with_ai(prompt)

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    safe_company = re.sub(r"[^\w\s-]", "", job.company)[:20].strip().replace(" ", "_")
    filename = f"cover_letter_{safe_company}_{timestamp}.pdf"
    output_path = docs_directory() / filename
    _text_to_pdf(content, output_path, title=f"Cover Letter - {job.title} @ {job.company}")

    return str(output_path)
