"""UI entrypoint for the Streamlit dashboard."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv

if sys.platform == "win32":
    # Remove SSLKEYLOGFILE if set (typically by Avast antivirus)
    # This variable points to an antivirus proxy and breaks OpenSSL initialization
    if "SSLKEYLOGFILE" in os.environ:
        del os.environ["SSLKEYLOGFILE"]

    # Force Python's OpenSSL to initialize first by importing ssl and accessing
    # OPENSSL_VERSION. This establishes the applink before C++ bindings load.
    import ssl
    import _ssl
    _ = _ssl.OPENSSL_VERSION
    _ = ssl.OPENSSL_VERSION  # Force initialization

    # Let requests/urllib3 verify certificates against the Windows certificate
    # store. This keeps Avast/corporate TLS inspection roots trusted without
    # disabling certificate verification.
    import truststore
    truststore.inject_into_ssl()

load_dotenv()

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="job-agent",
        description="Launch the SG jobs Streamlit dashboard.",
    )
    parser.add_argument("--dashboard", action="store_true", help="Legacy flag. Dashboard launches by default.")
    return parser


def main() -> int:
    parser = build_parser()
    parser.parse_args()
    return _launch_dashboard()


def _launch_dashboard() -> int:
    """Launch the Streamlit dashboard app."""
    app_path = Path(__file__).parent / "dashboard" / "app.py"
    return subprocess.call([sys.executable, "-m", "streamlit", "run", str(app_path)])


if __name__ == "__main__":
    raise SystemExit(main())
