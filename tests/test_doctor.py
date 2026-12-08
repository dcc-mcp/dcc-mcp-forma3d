"""Doctor lifecycle tests against the fake Sculta CLI."""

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
