"""Job recommendation agent package."""

import os
import sys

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

