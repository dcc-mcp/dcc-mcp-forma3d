"""Tests for atomic staging and read-back verification."""

import pytest

from dcc_mcp_forma3d import write_contract as wc


def test_stage_and_commit_glb(tmp_path):
    target = tmp_path / "part.glb"
    staged = wc.stage_path(target)
    staged.write_bytes(b"glTF" + b"\x00" * 32)
    checks = wc.verify_and_commit(staged, target, overwrite=False)
    assert checks["verified"] is True
    assert checks["sha256_matches"] and checks["size_matches"]
    assert target.is_file()
    assert not staged.exists()


def test_reject_empty(tmp_path):
    target = tmp_path / "part.glb"
    staged = wc.stage_path(target)
    staged.write_bytes(b"")
    with pytest.raises(wc.WriteVerificationError):
        wc.verify_and_commit(staged, target, overwrite=False)
    assert not target.exists()


def test_reject_bad_magic(tmp_path):
    target = tmp_path / "part.glb"
    staged = wc.stage_path(target)
    staged.write_bytes(b"NOPE" + b"\x00" * 32)
    with pytest.raises(wc.WriteVerificationError):
        wc.verify_and_commit(staged, target, overwrite=False)


def test_reject_existing_without_overwrite(tmp_path):
    target = tmp_path / "part.glb"
    target.write_bytes(b"glTF" + b"\x00" * 32)
    staged = wc.stage_path(target)
    staged.write_bytes(b"glTF" + b"\x11" * 32)
    with pytest.raises(wc.WriteVerificationError):
        wc.verify_and_commit(staged, target, overwrite=False)
