"""Documents page - generated PDF library and viewer."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from job_agent.dashboard.onboarding import render_page_howto
from job_agent.models.contracts import JobStatus
from job_agent.skills.resume_generator import generate_cover_letter, generate_tailored_resume
from job_agent.store.json_store import list_documents, load_all_jobs, load_profile


def render_documents():
    st.title("Documents")
    render_page_howto("Documents")

    # --- Generate section ---
    st.subheader("Generate Tailored Resume / Cover Letter")

    profile = load_profile()
    if not profile:
        st.warning("Upload your resume in the Profile page first.")
    else:
        jobs = load_all_jobs()
        scored_jobs = [j for j in jobs if j.ai_score is not None and j.status != JobStatus.EXPIRED]
        scored_jobs.sort(key=lambda j: j.ai_score or 0, reverse=True)

        if not scored_jobs:
            st.info("No scored jobs available. Scrape and score jobs from the Dashboard first.")
        else:
            job_options = {f"{j.title} @ {j.company} (Score: {j.ai_score})": j for j in scored_jobs[:30]}
            selected_label = st.selectbox("Select a job", list(job_options.keys()))
            selected_job = job_options[selected_label]

            gen_cols = st.columns(2)
            with gen_cols[0]:
                if st.button("Generate Resume", type="primary"):
                    with st.spinner("Generating tailored resume..."):
                        result = generate_tailored_resume(selected_job, profile)
                        if result:
                            st.success(f"Resume saved: {Path(result).name}")
                        else:
                            st.error("AI unavailable. Set PERPLEXITY_API_KEY in .env (or configure OpenAI / Anthropic / Ollama).")
            with gen_cols[1]:
                if st.button("Generate Cover Letter"):
                    with st.spinner("Generating cover letter..."):
                        result = generate_cover_letter(selected_job, profile)
                        if result:
                            st.success(f"Cover letter saved: {Path(result).name}")
                        else:
                            st.error("AI unavailable. Set PERPLEXITY_API_KEY in .env (or configure OpenAI / Anthropic / Ollama).")

    st.divider()

    # --- Document library ---
    st.subheader("Generated Documents")
    documents = list_documents()

    if not documents:
        st.info("No documents generated yet.")
        return

    for doc in documents:
        col1, col2, col3 = st.columns([3, 1, 1])
        with col1:
            st.text(doc["filename"])
        with col2:
            st.caption(f"{doc['size_kb']} KB")
        with col3:
            file_path = Path(doc["path"])
            if file_path.exists():
                with open(file_path, "rb") as f:
                    st.download_button(
                        "Download",
                        data=f.read(),
                        file_name=doc["filename"],
                        mime="application/pdf",
                        key=f"dl_{doc['filename']}",
                    )
