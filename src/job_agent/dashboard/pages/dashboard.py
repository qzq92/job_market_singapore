"""Main dashboard page - bucketed views, filters, search, scrape action."""

from __future__ import annotations

import streamlit as st

from job_agent.dashboard.onboarding import render_page_howto
from job_agent.lifecycle.manager import (
    expire_stale_jobs,
    filter_jobs,
    get_job_counts,
    get_today_scraped_count,
)
from job_agent.models.contracts import JobSearchInput, JobStatus
from job_agent.skills.job_scorer import score_job
from job_agent.skills.job_search_sg import run_job_search
from job_agent.store.json_store import load_all_jobs, load_profile, update_job_score, update_job_status, upsert_jobs_from_search


def render_dashboard():
    st.title("Job Dashboard")
    render_page_howto("Dashboard")

    # --- Status buckets ---
    counts = get_job_counts()
    cols = st.columns(7)
    bucket_labels = [
        ("Total", counts.get("total", 0)),
        ("New", counts.get("new", 0)),
        ("Applied", counts.get("applied", 0)),
        ("In Progress", counts.get("in_progress", 0)),
        ("Not Interested", counts.get("not_interested", 0)),
        ("Rejected", counts.get("rejected", 0)),
        ("Expired", counts.get("expired", 0)),
    ]
    for col, (label, count) in zip(cols, bucket_labels):
        col.metric(label, count)

    st.caption(f"Scraped today: {get_today_scraped_count()}")

    st.divider()

    # --- Actions row ---
    action_cols = st.columns(3)
    with action_cols[0]:
        if st.button("Scrape New Jobs", type="primary"):
            _run_scrape()
    with action_cols[1]:
        if st.button("Score Unscored Jobs"):
            _run_scoring()
    with action_cols[2]:
        if st.button("Expire Stale"):
            expired = expire_stale_jobs()
            st.success(f"Expired {expired} stale jobs.")

    st.divider()

    # --- Filters ---
    filter_cols = st.columns(4)
    with filter_cols[0]:
        status_filter = st.selectbox(
            "Status",
            ["All"] + [s.value for s in JobStatus],
            index=0,
        )
    with filter_cols[1]:
        source_filter = st.selectbox(
            "Source",
            ["All", "mycareersfuture_api", "careers_gov_sg_html", "jobstreet_apify"],
            index=0,
        )
    with filter_cols[2]:
        score_range = st.slider("Score range", 0, 100, (0, 100))
    with filter_cols[3]:
        search_text = st.text_input("Search", placeholder="keyword...")

    today_only = st.checkbox("Scraped today only")

    # --- Apply filters ---
    jobs = filter_jobs(
        status=status_filter if status_filter != "All" else None,
        source=source_filter if source_filter != "All" else None,
        search_text=search_text or None,
        min_score=score_range[0] if score_range[0] > 0 else None,
        max_score=score_range[1] if score_range[1] < 100 else None,
        today_only=today_only,
    )

    st.subheader(f"Showing {len(jobs)} jobs")

    # --- Job cards ---
    for job in jobs:
        with st.expander(f"{'⭐ ' if job.ai_score and job.ai_score >= 70 else ''}{job.title} @ {job.company} | Score: {job.ai_score or '—'}"):
            col1, col2 = st.columns([3, 1])
            with col1:
                st.markdown(f"**Source:** {job.source_name} | **Category:** {job.category.value} | **Location:** {job.location}")
                st.markdown(f"**URL:** [{job.url}]({job.url})")
                if job.description:
                    st.text(job.description[:500])
                if job.ai_rationale:
                    st.info(f"AI: {job.ai_rationale}")
            with col2:
                new_status = st.selectbox(
                    "Status",
                    [s.value for s in JobStatus],
                    index=[s.value for s in JobStatus].index(job.status.value),
                    key=f"status_{job.id}",
                )
                if new_status != job.status.value:
                    update_job_status(job.id, JobStatus(new_status))
                    st.rerun()


def _run_scrape():
    """Execute a scrape run and persist results."""
    profile = load_profile()
    keywords = profile.preferred_job_keywords if profile else []
    with st.spinner("Scraping jobs from sources..."):
        search_input = JobSearchInput(
            target_location="Singapore",
            keywords=keywords,
            max_results=int(st.session_state.get("max_results", 100)),
            include_remote=False,
        )
        output = run_job_search(search_input)
        job_dicts = [job.model_dump(mode="json") for job in output.jobs]
        added = upsert_jobs_from_search(job_dicts)

    source_summary = ", ".join(
        f"{r.source_name}: {r.returned_count}" for r in output.source_results if r.status == "ok"
    )
    errors = [r for r in output.source_results if r.status == "error"]
    st.success(f"Added {added} new jobs. Sources: {source_summary}")
    for err in errors:
        st.warning(f"Source {err.source_name} failed: {err.error_message}")


def _run_scoring():
    """Score all unscored jobs."""
    profile = load_profile()
    if not profile:
        st.error("Please upload your resume in the Profile page first.")
        return

    jobs = load_all_jobs()
    unscored = [j for j in jobs if j.ai_score is None and j.status == JobStatus.NEW]
    if not unscored:
        st.info("All jobs are already scored.")
        return

    progress = st.progress(0, text="Scoring jobs...")
    scored = 0
    for i, job in enumerate(unscored):
        score, rationale = score_job(job, profile)
        update_job_score(job.id, score, rationale)
        scored += 1
        progress.progress((i + 1) / len(unscored), text=f"Scored {scored}/{len(unscored)}")

    st.success(f"Scored {scored} jobs.")
