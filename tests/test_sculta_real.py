"""Real Sculta CLI end-to-end smoke (marked `sculta`, skipped without a host).

This exercises the exact contract the adapter promises: strict eval, GLB export
with read-back plus SHA-256, PNG render with read-back, and artifact inspection.
The CI `sculta-real` job installs a pinned Sculta CLI and fails if this test is
skipped, so a CLI break cannot stay invisible until release.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from dcc_mcp_sculta.bridge import ScultaBridge

pytestmark = pytest.mark.sculta

SCRIPT = "flange = box(4, 2, 0.4) | cut(cyl(0.5, 1)) | cut(cyl(0.25, 1))"


def _bridge_or_skip() -> ScultaBridge:
    bridge = ScultaBridge()
    try:
        status = bridge.get_status()
    except Exception as exc:  # pragma: no cover - depends on local install
        pytest.skip("no Sculta CLI available: %s" % exc)
    if not status["supported"]:
        pytest.skip("Sculta CLI outside the verified matrix: %s" % status["version"])
    return bridge


def test_sculta_end_to_end(tmp_path: Path):
    bridge = _bridge_or_skip()
    roots = str(tmp_path)
    os.environ["DCC_MCP_SCULTA_ALLOWED_ROOTS"] = roots
    bridge = ScultaBridge()
    assert bridge.require_supported_host()["supported"] is True

    exported = tmp_path / "flange.glb"
    export = bridge.export_model(SCRIPT, str(exported), unit="mm")
    assert export["verification"]["verified"] is True
    assert export["verification"]["sha256_matches"] is True
    assert exported.read_bytes().startswith(b"glTF")

    preview = tmp_path / "preview.png"
    render = bridge.render_preview(SCRIPT, str(preview), view="quad", size=256)
    assert render["verification"]["verified"] is True
    assert preview.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")

    # inspect is native-only; the WASM build returns a structured unsupported
    # result. Either outcome is a valid, non-crashing adapter response.
    inspection = bridge.inspect_artifact(str(exported), unit="mm")
    assert inspection.get("status") in ("ok", "unsupported")
