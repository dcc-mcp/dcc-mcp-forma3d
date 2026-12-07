"""Integration tests against the fake Forma CLI."""

import pytest

from dcc_mcp_forma3d.bridge import FormaBridge, FormaError, FormaHostUnsupportedError

SCRIPT = "flange = box(4, 2, 0.4) | cut(cyl(0.5, 1))"


def test_get_status(fake_forma):
    status = FormaBridge().get_status()
    assert status["supported"] is True
    assert status["version"] == "0.4.6"


def test_require_supported(fake_forma):
    assert FormaBridge().require_supported_host()["supported"] is True


def test_eval_and_export(fake_forma, tmp_path):
    bridge = FormaBridge()
    result = bridge.export_model(SCRIPT, str(tmp_path / "flange.glb"))
    assert result["status"] == "ok"
    assert result["verification"]["verified"] is True
    assert result["verification"]["sha256_matches"] is True


def test_render(fake_forma, tmp_path):
    result = FormaBridge().render_preview(SCRIPT, str(tmp_path / "preview.png"))
    assert result["status"] == "ok"
    assert result["verification"]["verified"] is True


def test_inspect(fake_forma, tmp_path):
    artifact = tmp_path / "part.glb"
    artifact.write_bytes(b"glTF" + b"\x00" * 16)
    result = FormaBridge().inspect_artifact(str(artifact))
    assert result["watertight"] is True


def test_validate_failure(fake_forma):
    with pytest.raises(FormaError):
        FormaBridge().validate_model("FAIL")


def test_unsupported_host(fake_forma, monkeypatch):
    monkeypatch.setenv("FAKE_FORMA_VERSION", "0.5.0")
    with pytest.raises(FormaHostUnsupportedError):
        FormaBridge().require_supported_host()


def test_bad_view(fake_forma):
    with pytest.raises(FormaError):
        FormaBridge().render_preview(SCRIPT, "x.png", view="diagonal")


def test_outside_roots(fake_forma, tmp_path):
    with pytest.raises(FormaError):
        FormaBridge().export_model(SCRIPT, str(tmp_path / "outside" / "x.glb"))
