"""Shared fixtures: a fake Sculta CLI that speaks the real command surface."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

_FAKE_CLI = r'''#!/usr/bin/env python3
"""Deterministic fake Sculta CLI for adapter tests."""
import json
import os
import sys

VERSION = os.environ.get("FAKE_SCULTA_VERSION", "0.4.6")


def main():
    args = sys.argv[1:]
    if not args:
        return 0
    cmd = args[0]
    if cmd in ("--version", "-V", "version"):
        print("sculta " + VERSION)
        return 0
    if cmd == "--help" or cmd == "help":
        print("USAGE: sculta eval lint render draw inspect spec version")
        for flag in (
            "--strict", "--json", "--scene", "--render", "--draw",
            "--out", "--unit", "--view", "--topic", "--gbnf",
        ):
            print(flag)
        return 0
    if cmd in ("eval", "lint", "render", "draw"):
        source = sys.stdin.read()
        if "FAIL" in source:
            sys.stderr.write("strict manifold check failed\n")
            return 3
        out = None
        render = None
        draw = None
        for i, a in enumerate(args):
            if a == "--out" and i + 1 < len(args):
                out = args[i + 1]
            if a == "--render" and i + 1 < len(args):
                render = args[i + 1]
            if a == "--draw" and i + 1 < len(args):
                draw = args[i + 1]
        if out:
            with open(out, "wb") as f:
                f.write(b"glTF" + b"\x00" * 64 + json.dumps({"bytes": len(source)}).encode())
        if render:
            with open(render, "wb") as f:
                f.write(b"\x89PNG\r\n\x1a\n" + b"\x00" * 64)
        if draw:
            with open(draw, "wb") as f:
                f.write(b"<svg xmlns='http://www.w3.org/2000/svg'></svg>")
        if cmd == "lint":
            print(json.dumps({
                "status": "ok",
                "lint": {"clean": True, "contact_graph": [], "source_bytes": len(source)},
            }))
        else:
            print(json.dumps({"status": "ok", "source_bytes": len(source)}))
        return 0
    if cmd == "inspect":
        print(json.dumps({"status": "ok", "watertight": True, "genus": 0}))
        return 0
    if cmd == "spec":
        if "--gbnf" in args:
            print("GBNF fake grammar")
        elif "--topic" in args:
            topic = args[args.index("--topic") + 1]
            print("pipe spec topic " + topic)
        else:
            print("pipe spec")
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
'''


@pytest.fixture()
def fake_sculta(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Create an executable fake Sculta CLI and point the adapter at it."""
    directory = tmp_path / "bin"
    directory.mkdir()
    script = directory / "sculta_cli.py"
    script.write_text(_FAKE_CLI, encoding="utf-8")
    if os.name == "nt":
        # A .cmd launcher is required on Windows; a shebang text file is not
        # directly executable and subprocess would fail with WinError 216.
        exe = directory / "sculta.cmd"
        exe.write_text(
            '@echo off\r\n"%s" "%s" %%*\r\n' % (sys.executable, script),
            encoding="utf-8",
        )
    else:
        exe = directory / "sculta"
        exe.write_text("#!%s\n%s" % (sys.executable, _FAKE_CLI), encoding="utf-8")
        exe.chmod(0o755)
    monkeypatch.setenv("DCC_MCP_SCULTA_EXECUTABLE", str(exe))
    monkeypatch.setenv("DCC_MCP_SCULTA_ALLOWED_ROOTS", str(tmp_path))
    return exe
