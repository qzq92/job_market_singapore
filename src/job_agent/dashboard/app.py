"""Streamlit app entry point with page routing."""

import os
import sys
from pathlib import Path

# Patch for Windows OPENSSL_Uplink error when using requests/urllib3
if sys.platform == "win32":
    if "SSLKEYLOGFILE" in os.environ:
        del os.environ["SSLKEYLOGFILE"]
    try:
        import ssl
        import _ssl  # noqa: F401
        _ = ssl.OPENSSL_VERSION  # Force initialization
    except ImportError:
        pass
    import truststore
    truststore.inject_into_ssl()

import streamlit as st
from dotenv import load_dotenv

# Ensure src is importable when running via streamlit
_src = Path(__file__).resolve().parents[2]
if str(_src) not in sys.path:
    sys.path.insert(0, str(_src))

from job_agent.dashboard.onboarding import render_setup_sidebar

load_dotenv()

st.set_page_config(
    page_title="SG Jobs Dashboard",
    page_icon="🇸🇬",
    layout="wide",
    initial_sidebar_state="expanded",
)


def main():
    st.sidebar.title("SG Jobs Agent")
    page = st.sidebar.radio(
        "Navigate",
        ["Dashboard", "Profile", "Documents"],
        index=0,
    )

    render_setup_sidebar()

    if page == "Dashboard":
        from job_agent.dashboard.pages.dashboard import render_dashboard
        render_dashboard()
    elif page == "Profile":
        from job_agent.dashboard.pages.profile import render_profile
        render_profile()
    elif page == "Documents":
        from job_agent.dashboard.pages.documents import render_documents
        render_documents()


if __name__ == "__main__":
    main()
