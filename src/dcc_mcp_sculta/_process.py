"""Bounded Sculta CLI process execution with full-tree ownership."""

from __future__ import annotations

import os
import shutil
import signal
import subprocess
from typing import Dict, Mapping, Optional, Sequence

_MAX_OUTPUT_BYTES = 65536


class ProcessCleanupError(RuntimeError):
    """An owned process or its private probe directory survived cleanup."""


class CommandResult:
    __slots__ = ("returncode", "stdout", "stderr", "timed_out")

    def __init__(self, returncode: int, stdout: str, stderr: str, timed_out: bool):
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr
        self.timed_out = timed_out


def _trim_output(raw: bytes) -> str:
    return raw[:_MAX_OUTPUT_BYTES].decode("utf-8", "replace")


def resolve_executable(
    configured: Optional[str] = None,
    extra_names: Optional[Sequence[str]] = None,
) -> Optional[str]:
    """Resolve the Sculta CLI executable from config or PATH.

    The adapter never bundles the GPL-3.0 binary; it always locates an external
    installation. When ``configured`` is set, it must be an existing executable.
    """
    candidates = []
    if configured:
        candidates.append(configured)
    for name in extra_names or ("sculta", "sculta.exe"):
        candidates.append(name)
    for candidate in candidates:
        found = shutil.which(candidate)
        if found:
            return found
    return None


def run_bounded_command(
    argv: Sequence[str],
    *,
    timeout_secs: float,
    cwd: Optional[str] = None,
    env: Optional[Mapping[str, str]] = None,
    input_text: Optional[str] = None,
) -> CommandResult:
    """Run one command with a hard wall-clock deadline and a killed process tree.

    On POSIX the child is started in its own process group so the whole tree can
    be signalled at once. On Windows the process is created in a new process group
    and terminated with the Windows job semantics available from the standard
    library (``CREATE_NEW_PROCESS_GROUP`` plus ``taskkill /T`` fallback).
    """
    if timeout_secs <= 0:
        raise ValueError("timeout_secs must be positive")

    command_env: Optional[Dict[str, str]] = dict(os.environ) if env is None else dict(env)
    posix = os.name == "posix"
    popen_kwargs: Dict[str, object] = {
        "stdin": subprocess.PIPE if input_text is not None else subprocess.DEVNULL,
        "stdout": subprocess.PIPE,
        "stderr": subprocess.PIPE,
        "cwd": cwd,
        "env": command_env,
    }
    if posix:
        popen_kwargs["start_new_session"] = True
    else:  # pragma: no cover - exercised on Windows CI
        popen_kwargs["creationflags"] = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)

    process = subprocess.Popen([str(a) for a in argv], **popen_kwargs)
    timed_out = False
    payload = input_text.encode("utf-8") if input_text is not None else None
    try:
        stdout, stderr = process.communicate(input=payload, timeout=timeout_secs)
    except subprocess.TimeoutExpired:
        timed_out = True
        _kill_tree(process)
        try:
            stdout, stderr = process.communicate(timeout=10)
        except subprocess.TimeoutExpired:  # pragma: no cover - defensive
            process.kill()
            stdout, stderr = process.communicate()
    return CommandResult(process.returncode, _trim_output(stdout), _trim_output(stderr), timed_out)


def _kill_tree(process: "subprocess.Popen") -> None:  # pragma: no cover - OS specific
    """Terminate a process and all of its children."""
    try:
        if os.name == "posix":
            os.killpg(process.pid, signal.SIGTERM)
        else:
            subprocess.run(
                ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=15,
                check=False,
            )
    except (OSError, subprocess.TimeoutExpired):
        try:
            process.kill()
        except OSError:
            pass
