from job_agent.models.contracts import JobCategory, ResumeTriageInput
from job_agent.skills.resume_triage import run_resume_triage


def test_resume_triage_extracts_profile_signals():
    resume_text = """
Jane Doe
Senior Software Engineer with 8 years experience in backend systems.
Skills: Python, AWS, Docker, Kubernetes, SQL.
Worked on data pipelines and machine learning platform integrations.
"""
    output = run_resume_triage(ResumeTriageInput(resume_text=resume_text, target_location="Singapore"))

    assert output.candidate_name == "Jane Doe"
    assert output.years_of_experience == 8.0
    assert "python" in output.extracted_skills
    assert output.location_preference == "Singapore"
    assert JobCategory.SOFTWARE_ENGINEERING in output.inferred_categories
