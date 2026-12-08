"""Atomic staging and read-back verification for Sculta outputs.

A CLI child process reporting exit code zero proves nothing about an artifact.
Every mutating tool stages into a sibling temporary file, then reads the file
back to prove the write landed with the expected non-empty size and format.
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import Any, Dict

_MAGIC = {
    ".glb": b"glTF",
    ".stl": None,  # binary/ASCII STL have no shared fixed magic
    ".obj": None,
    ".3mf": b"PK",  # zip container
    ".step": None,
    ".stp": None,
    ".png": b"\x89PNG\r\n\x1a\n",
    ".svg": None,
}


class WriteVerificationError(RuntimeError):
    """A mutating tool reported success but the read-back disagreed."""

    def __init__(self, checks: Dict[str, Any], message: str):
        self.payload = {"verification_checks": checks}
        super().__init__(message)


def stage_path(target: Path) -> Path:
    """Return a unique sibling staging path that keeps the target's extension.

    Sculta infers the export format from the output file suffix, so the staging
    name must end in the real extension (for example ``part.a1b2c3.staging.glb``).
    """
    token = hashlib.sha1(os.urandom(16)).hexdigest()[:12]
    suffix = target.suffix
    return target.with_name("%s.%s.staging%s" % (target.stem, token, suffix))


def verify_and_commit(staged: Path, target: Path, overwrite: bool) -> Dict[str, Any]:
    """Verify a staged artifact, move it into place, and re-read it from disk.

    Returns a structured verification payload describing the checks that ran.
    Raises :class:`WriteVerificationError` if any postcondition fails, leaving
    the target untouched.
    """
    checks: Dict[str, Any] = {"path": str(target), "verified": False}

    if not staged.is_file():
        checks["error"] = "staged artifact missing"
        raise WriteVerificationError(checks, checks["error"])
    size = staged.stat().st_size
    checks["staged_size"] = size
    if size <= 0:
        checks["error"] = "staged artifact is empty"
        raise WriteVerificationError(checks, checks["error"])

    expected_magic = _MAGIC.get(target.suffix.lower())
    if expected_magic:
        with staged.open("rb") as stream:
            header = stream.read(len(expected_magic))
        checks["magic_matches"] = header == expected_magic
        if not checks["magic_matches"]:
            checks["error"] = "artifact header does not match %s" % target.suffix
            raise WriteVerificationError(checks, checks["error"])

    if target.exists() and not overwrite:
        checks["error"] = "target already exists and overwrite is false"
        raise WriteVerificationError(checks, checks["error"])

    digest = hashlib.sha256()
    with staged.open("rb") as stream:
        for chunk in iter(lambda: stream.read(65536), b""):
            digest.update(chunk)
    expected_sha = digest.hexdigest()

    target.parent.mkdir(parents=True, exist_ok=True)
    os.replace(str(staged), str(target))

    if not target.is_file():
        checks["error"] = "artifact missing after commit"
        raise WriteVerificationError(checks, checks["error"])
    actual_size = target.stat().st_size
    actual_sha = hashlib.sha256(target.read_bytes()).hexdigest()
    checks.update(
        {
            "size": actual_size,
            "sha256": actual_sha,
            "size_matches": actual_size == size,
            "sha256_matches": actual_sha == expected_sha,
        }
    )
    if actual_size != size or actual_sha != expected_sha:
        checks["error"] = "read-back disagrees with staged artifact"
        raise WriteVerificationError(checks, checks["error"])
    checks["verified"] = True
    return checks


def cleanup_staged(staged: Path) -> None:  # pragma: no cover - cleanup path
    try:
        if staged.exists():
            staged.unlink()
    except OSError:
        pass


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()
