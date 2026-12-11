"""Shared helper for Sculta skill tool scripts."""

from __future__ import annotations

import json
import sys
from pathlib import Path

# Allow `python scripts/<tool>.py` to import the installed package from src.
_SRC = Path(__file__).resolve().parents[3]
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from dcc_mcp_sculta.bridge import ScultaBridge, ScultaError  # noqa: E402

__all__ = ["ScultaBridge", "ScultaError", "emit", "fail", "read_stdin_source"]


def emit(payload):
    print(json.dumps(payload, ensure_ascii=False, sort_keys=True))


def fail(error: Exception):
    emit({"status": "error", "error_type": type(error).__name__, "error": str(error)})
    return 1


def read_stdin_source() -> str:
    return sys.stdin.read()
