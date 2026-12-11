"""Doctor lifecycle tests against the fake Sculta CLI."""

import json

from dcc_mcp_sculta import doctor


def test_doctor_ok(fake_sculta, tmp_path):
    request = doctor.DoctorRequest("doctor", receipt_path=tmp_path / "receipt.json")
    result = doctor.run_doctor(request)
    assert result["status"] == "ok", result
    assert result["verify"]["directly_usable"] is True
    assert result["runtime"]["version"] == "0.4.6"
    assert result["runtime"]["host_matrix"]["status"] == "supported"


def test_status_without_receipt(tmp_path):
    request = doctor.DoctorRequest("status", receipt_path=tmp_path / "missing.json")
    result = doctor.run_doctor(request)
    assert result["status"] == "partial"
    assert result["verify"]["failure_reason"] == "receipt_missing"


def test_verify_without_receipt(fake_sculta, tmp_path):
    request = doctor.DoctorRequest("verify", receipt_path=tmp_path / "missing.json")
    result = doctor.run_doctor(request)
    assert result["status"] == "failed"
    assert result["verify"]["failure_reason"] == "receipt_missing"


def test_install_plan(fake_sculta, tmp_path):
    request = doctor.DoctorRequest("install", receipt_path=tmp_path / "receipt.json")
    result = doctor.run_doctor(request)
    assert result["status"] == "planned"
    assert result["next_steps"]


def test_schema_validates():
    doctor._validate_schema_loader()


def test_version_tuple():
    assert doctor._version_tuple("0.22.2") == (0, 22, 2)
    assert doctor._version_tuple("bad") == ()


def _install_receipt(fake_sculta, path):
    """Run a real install so the receipt has validated identity records."""
    result = doctor.run_doctor(doctor.DoctorRequest("install", receipt_path=path, yes=True))
    assert result["status"] == "ok", result
    return path


def test_doctor_subcommand_via_server_main(fake_sculta, capsys):
    """The documented `dcc-mcp-sculta doctor --json` must produce a report."""
    from dcc_mcp_sculta import server

    code = server.main(["doctor", "--json"])
    out = capsys.readouterr().out
    assert code in (0, doctor.EXIT_OK)
    assert '"status"' in out
    assert '"exit_code"' in out


def test_lifecycle_subcommands_via_server_main(fake_sculta, tmp_path, capsys):
    """All lifecycle operations must route to the doctor parser, not the server one."""
    from dcc_mcp_sculta import server

    receipt = tmp_path / "sculta.json"
    for operation in ("install", "status", "verify", "uninstall", "migrate"):
        capsys.readouterr()
        code = server.main([operation, "--json", "--receipt", str(receipt)])
        out = capsys.readouterr().out
        # A server-parser rejection prints no JSON report; a routed operation
        # always emits the stable result envelope.
        assert '"exit_code"' in out, (operation, code, out[:200])


def test_migrate_legacy_receipt(fake_sculta, tmp_path):
    """A former Forma receipt is migrated only after full owner validation."""
    current = tmp_path / "sculta.json"
    legacy = tmp_path / "forma3d.json"
    _install_receipt(fake_sculta, current)

    # Convert the validated receipt into the former Forma format.
    import json

    payload = json.loads(current.read_text(encoding="utf-8"))
    # Reuse the validated sculta identity record with the legacy product name.
    forma = dict(payload["sculta"])
    forma["product"] = "Forma"
    payload.pop("sculta")
    payload["dcc_type"] = "forma3d"
    payload["forma"] = forma
    legacy.write_text(json.dumps(payload), encoding="utf-8")
    current.unlink()

    result = doctor.run_doctor(doctor.DoctorRequest("migrate", receipt_path=current, yes=True))
    assert result["status"] == "ok", result
    assert result["migration"]["migrated"] is True
    assert result["migration"]["owner_validated"] is True
    migrated = json.loads(current.read_text(encoding="utf-8"))
    assert migrated["dcc_type"] == "sculta"
    # Binary identity (path/hash/version) is preserved; only the renamed
    # product label is updated to the current Sculta name.
    assert migrated["sculta"]["product"] == "Sculta"
    assert migrated["sculta"]["path"] == forma["path"]


def test_migrate_rejects_foreign_receipt(fake_sculta, tmp_path):
    """A malformed legacy receipt is refused, never silently migrated."""
    current = tmp_path / "sculta.json"
    legacy = tmp_path / "forma3d.json"
    legacy.write_text('{"dcc_type": "other", "receipt_version": 1}', encoding="utf-8")
    result = doctor.run_doctor(doctor.DoctorRequest("migrate", receipt_path=current, yes=True))
    assert result["status"] == "failed"
    assert result["verify"]["failure_reason"] == "receipt_invalid"


def test_migrate_dry_run_never_writes(fake_sculta, tmp_path):
    """A --dry-run migration previews the plan without creating the receipt."""
    current = tmp_path / "sculta.json"
    legacy = tmp_path / "forma3d.json"
    _install_receipt(fake_sculta, current)
    payload = json.loads(current.read_text(encoding="utf-8"))
    forma = dict(payload["sculta"])
    forma["product"] = "Forma"
    payload.pop("sculta")
    payload["dcc_type"] = "forma3d"
    payload["forma"] = forma
    legacy.write_text(json.dumps(payload), encoding="utf-8")
    current.unlink()

    result = doctor.run_doctor(
        doctor.DoctorRequest("migrate", receipt_path=current, yes=True, dry_run=True)
    )
    assert result["status"] == "planned", result
    assert result["migration"]["migrated"] is False
    assert result["migration"]["owner_validated"] is True
    assert not current.exists(), "dry run must not create the migrated receipt"


def test_legacy_receipt_path_uses_normalized_parent(monkeypatch, tmp_path):
    """A ~-based --receipt resolves its legacy sibling from the expanded path."""
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    from pathlib import Path

    receipt = Path("~/migration/sculta.json")
    resolved = doctor._receipt_path(receipt)
    legacy = doctor._legacy_receipt_path(resolved, receipt)
    assert legacy == resolved.parent / "forma3d.json"
    assert str(home) in str(legacy)
