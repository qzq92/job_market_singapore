"""First-run setup progress and on-page instructions."""

from __future__ import annotations

from dataclasses import dataclass

import streamlit as st

from job_agent.models.contracts import JobStatus
from job_agent.store.json_store import list_documents, load_all_jobs, load_profile


@dataclass(frozen=True)
class SetupStep:
    key: str
    title: str
    page: str
    instruction: str
    done: bool


def get_setup_steps() -> list[SetupStep]:
    profile = load_profile()
    jobs = load_all_jobs()
    scored = [job for job in jobs if job.ai_score is not None and job.status != JobStatus.EXPIRED]
    documents = list_documents()

    return [
        SetupStep(
            key="profile",
            title="Upload your resume",
            page="Profile",
            instruction="Open **Profile**, upload a `.txt` or `.md` resume, then click **Parse & Save Profile**.",
            done=profile is not None,
        ),
        SetupStep(
            key="scrape",
            title="Scrape Singapore jobs",
            page="Dashboard",
            instruction="Open **Dashboard** and click **Scrape New Jobs**. MyCareersFuture and Careers@Gov run by default.",
            done=len(jobs) > 0,
        ),
        SetupStep(
            key="score",
            title="Score jobs against your profile",
            page="Dashboard",
            instruction="On **Dashboard**, click **Score Unscored Jobs**. AI scoring is used if an LLM key is set; otherwise keyword scoring is used.",
            done=len(scored) > 0,
        ),
        SetupStep(
            key="documents",
            title="Generate a tailored PDF",
            page="Documents",
            instruction="Open **Documents**, pick a scored job, then generate a resume or cover letter PDF.",
            done=len(documents) > 0,
        ),
    ]


def render_setup_sidebar() -> None:
    """Persistent first-run checklist in the sidebar."""
    steps = get_setup_steps()
    next_step = next((step for step in steps if not step.done), None)
    _render_sidebar(steps, next_step)


def render_page_howto(current_page: str) -> None:
    """How-to panel for the current page. Call after the page title."""
    steps = get_setup_steps()
    next_step = next((step for step in steps if not step.done), None)
    _render_page_instructions(current_page, next_step)


def _render_sidebar(steps: list[SetupStep], next_step: SetupStep | None) -> None:
    done_count = sum(1 for step in steps if step.done)
    total = len(steps)

    st.sidebar.divider()
    st.sidebar.subheader("First-run setup")
    st.sidebar.progress(done_count / total, text=f"{done_count} of {total} steps complete")

    if next_step is None:
        st.sidebar.success("Setup complete. Keep scraping, scoring, and generating PDFs as you apply.")
    else:
        st.sidebar.info(f"**Next:** {next_step.title}")

    for index, step in enumerate(steps, start=1):
        marker = "✅" if step.done else ("👉" if next_step and step.key == next_step.key else "⬜")
        st.sidebar.markdown(f"{marker} **{index}. {step.title}**")
        if next_step and step.key == next_step.key:
            st.sidebar.caption(f"Go to **{step.page}**. {step.instruction}")

    st.sidebar.caption(
        "Optional later: on Dashboard, click **Expire Stale** to mark old postings as expired."
    )


def _render_page_instructions(current_page: str, next_step: SetupStep | None) -> None:
    """Short how-to panel at the top of the current page."""
    page_help = {
        "Dashboard": (
            "Use this page to ingest, score, and track jobs.",
            [
                "Click **Scrape New Jobs** to fetch Singapore listings.",
                "Click **Score Unscored Jobs** after your profile is saved.",
                "Filter by status, source, score, or keyword, then update a job's status as you apply.",
                "Optional: click **Expire Stale** to hide old postings.",
            ],
        ),
        "Profile": (
            "Start here so later scoring and document generation match your background.",
            [
                "Upload a `.txt` or `.md` resume.",
                "Click **Parse & Save Profile** to extract skills, seniority, and search keywords.",
                "Edit skills or keywords if the parser missed anything, then save.",
            ],
        ),
        "Documents": (
            "Create application PDFs tailored to a scored job.",
            [
                "Select a scored job from the list.",
                "Generate a tailored resume and/or cover letter.",
                "Download files from the library below. They are stored in `data/documents/`.",
            ],
        ),
    }

    heading, bullets = page_help[current_page]
    with st.expander("How to use this page", expanded=next_step is not None):
        if next_step and next_step.page == current_page:
            st.warning(f"Next setup step: {next_step.instruction}")
        elif next_step:
            st.info(f"Next setup step is on **{next_step.page}**: {next_step.instruction}")
        else:
            st.success("First-run setup is complete. Use the steps below anytime.")

        st.markdown(heading)
        for bullet in bullets:
            st.markdown(f"- {bullet}")
