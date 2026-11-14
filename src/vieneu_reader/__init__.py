"""ReadEase application package."""

import os

# onnxruntime has its own telemetry, started the moment it is imported. The
# privacy promise says none is sent, so the switch goes on here, before any
# module of this package can import onnxruntime. A value already set wins.
os.environ.setdefault("ORT_DISABLE_TELEMETRY", "1")

__version__ = "0.1.3"
