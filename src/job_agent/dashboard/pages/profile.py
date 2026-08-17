"""Profile page - resume upload and parsed profile display."""

from __future__ import annotations

import streamlit as st

from job_agent.dashboard.onboarding import render_page_howto
from job_agent.models.contracts import ResumeTriageInput
from job_agent.skills.resume_triage import run_resume_triage
from job_agent.store.json_store import load_profile, save_profile


def render_profile():
    st.title("Profile")
    render_page_howto("Profile")

    profile = load_profile()

    # --- Upload section ---
    st.subheader("Upload Resume")
    uploaded_file = st.file_uploader(
        "Upload your resume (.txt or .md)",
        type=["txt", "md"],
        help="Your resume will be parsed to extract skills, experience, and preferences.",
    )

    if uploaded_file is not None:
        resume_text = uploaded_file.read().decode("utf-8")
        if st.button("Parse & Save Profile", type="primary"):
            with st.spinner("Parsing resume..."):
                new_profile = run_resume_triage(
                    ResumeTriageInput(resume_text=resume_text, target_location="Singapore")
                )
                save_profile(new_profile)
                st.success("Profile saved successfully!")
                profile = new_profile

    st.divider()

    # --- Display current profile ---
    if profile:
        st.subheader("Current Profile")
        col1, col2 = st.columns(2)

        with col1:
            st.markdown(f"**Name:** {profile.candidate_name or 'Not detected'}")
            st.markdown(f"**Seniority:** {profile.inferred_seniority.value}")
            st.markdown(f"**Years of experience:** {profile.years_of_experience or 'Unknown'}")
            st.markdown(f"**Location:** {profile.location_preference}")

        with col2:
            st.markdown("**Categories:**")
            for cat in profile.inferred_categories:
                st.markdown(f"- {cat.value}")

        st.markdown("**Skills:**")
        if profile.extracted_skills:
            st.write(", ".join(profile.extracted_skills))
        else:
            st.write("None detected")

        st.markdown("**Search keywords:**")
        if profile.preferred_job_keywords:
            st.write(", ".join(profile.preferred_job_keywords))

        # --- Manual edit ---
        st.divider()
        st.subheader("Edit Profile")
        with st.form("edit_profile"):
            name = st.text_input("Name", value=profile.candidate_name or "")
            skills_text = st.text_area(
                "Skills (comma-separated)",
                value=", ".join(profile.extracted_skills),
            )
            keywords_text = st.text_area(
                "Job search keywords (comma-separated)",
                value=", ".join(profile.preferred_job_keywords),
            )

            if st.form_submit_button("Save Changes"):
                profile.candidate_name = name or None
                profile.extracted_skills = [s.strip() for s in skills_text.split(",") if s.strip()]
                profile.preferred_job_keywords = [k.strip() for k in keywords_text.split(",") if k.strip()]
                save_profile(profile)
                st.success("Profile updated!")
                st.rerun()
    else:
        st.info("No profile found. Upload your resume above to get started.")
