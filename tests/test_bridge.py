"""Integration tests against the fake Sculta CLI."""

import pytest

from dcc_mcp_sculta.bridge import ScultaBridge, ScultaError, ScultaHostUnsupportedError

SCRIPT = "flange = box(4, 2, 0.4) | cut(cyl(0.5, 1))"


def test_get_status(fake_sculta):
    status = ScultaBridge().get_status()
    assert status["supported"] is True
    assert status["version"] == "0.4.6"


def test_require_supported(fake_sculta):
    assert ScultaBridge().require_supported_host()["supported"] is True


def test_eval_and_export(fake_sculta, tmp_path):
    bridge = ScultaBridge()
    result = bridge.export_model(SCRIPT, str(tmp_path / "flange.glb"))
    assert result["status"] == "ok"
    assert result["verification"]["verified"] is True
    assert result["verification"]["sha256_matches"] is True


def test_render(fake_sculta, tmp_path):
    result = ScultaBridge().render_preview(SCRIPT, str(tmp_path / "preview.png"))
    assert result["status"] == "ok"
    assert result["verification"]["verified"] is True


def test_inspect(fake_sculta, tmp_path):
    artifact = tmp_path / "part.glb"
    artifact.write_bytes(b"glTF" + b"\x00" * 16)
    result = ScultaBridge().inspect_artifact(str(artifact))
    assert result["watertight"] is True


def test_validate_failure(fake_sculta):
    with pytest.raises(ScultaError):
        ScultaBridge().validate_model("FAIL")


def test_unsupported_host(fake_sculta, monkeypatch):
    monkeypatch.setenv("FAKE_SCULTA_VERSION", "0.5.0")
    with pytest.raises(ScultaHostUnsupportedError):
        ScultaBridge().require_supported_host()


def test_bad_view(fake_sculta):
    with pytest.raises(ScultaError):
        ScultaBridge().render_preview(SCRIPT, "x.png", view="diagonal")


def test_outside_roots(fake_sculta, tmp_path):
    with pytest.raises(ScultaError):
        ScultaBridge().export_model(SCRIPT, str(tmp_path / "outside" / "x.glb"))


@pytest.mark.parametrize("method", ["export_model", "render_preview", "draw_blueprint"])
def test_timeout_removes_staged_artifact(fake_sculta, tmp_path, monkeypatch, method):
    """A timeout after staged bytes exist must not leave a staged file behind."""
    from pathlib import Path

    from dcc_mcp_sculta import bridge

    def fake_run(self, args, timeout_secs, input_text=None):
        # Simulate the CLI having written staged bytes before the timeout.
        for index, arg in enumerate(args):
            if arg in ("--out", "--render", "--draw") and index + 1 < len(args):
                Path(args[index + 1]).write_bytes(b"partial")
        raise bridge.ScultaTimeoutError("timed out")

    monkeypatch.setattr(ScultaBridge, "_run", fake_run)
    suffix = ".svg" if method == "draw_blueprint" else ".glb"
    output = str(tmp_path / ("out" + suffix))
    with pytest.raises(bridge.ScultaTimeoutError):
        getattr(ScultaBridge(), method)(SCRIPT, output)
    staged = [p for p in tmp_path.iterdir() if ".staging" in p.name]
    assert staged == [], "staged file left behind after timeout: %r" % staged
