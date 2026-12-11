"""Bounded Sculta CLI bridge used by all skill tools.

The adapter supervises an external ``sculta`` CLI as a child process and exposes
typed, single-purpose tools over it. It never passes arbitrary CLI flags from
callers and never bundles the GPL-3.0 Sculta binary.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence

from ._process import CommandResult, resolve_executable, run_bounded_command
from .compat import SUPPORTED, classify_host, unsupported_reason
from .write_contract import WriteVerificationError, stage_path, verify_and_commit

_VERSION = re.compile(r"sculta\s+(\d+\.\d+\.\d+)", re.I)
_EXPORT_FORMATS = {"glb", "obj", "stl", "3mf", "step", "blend"}
_VIEWS = {"quad", "front", "back", "right", "left", "top", "iso"}
_UNITS = {"m", "cm", "mm", "um", "in", "ft"}


class ScultaError(RuntimeError):
    """A bounded, user-actionable Sculta adapter failure."""


class ScultaTimeoutError(ScultaError):
    """Sculta did not complete before the configured deadline."""


class ScultaHostUnsupportedError(ScultaError):
    """The host version is outside the verified compatibility matrix."""

    ERROR_CODES = {
        "too_new": "sculta_host_version_unverified",
        "unlisted": "sculta_host_version_unlisted",
        "unknown": "sculta_host_version_unparsable",
        "too_old": "sculta_host_version_unsupported",
    }
    ERROR_CODE_UNSUPPORTED = "sculta_host_version_unsupported"

    def __init__(self, verdict: Mapping[str, Any]):
        self.verdict = dict(verdict)
        self.error_code = self.ERROR_CODES.get(verdict.get("status"), self.ERROR_CODE_UNSUPPORTED)
        super().__init__(unsupported_reason(verdict))


def _roots_from_env(name: str) -> List[Path]:
    value = os.environ.get(name, "")
    roots = []
    for item in value.split(os.pathsep):
        item = item.strip()
        if item:
            roots.append(Path(item).expanduser().resolve())
    return roots


def _within(path: Path, roots: Sequence[Path]) -> bool:
    candidate = os.path.normcase(os.path.abspath(str(path)))
    for root in roots:
        try:
            common = os.path.commonpath((candidate, os.path.normcase(str(root))))
            if common == os.path.normcase(str(root)):
                return True
        except ValueError:
            continue
    return False


def _resolve_source(value: str, roots: Sequence[Path]) -> Path:
    """Resolve a source path, enforcing the configured workspace boundaries."""
    path = Path(value).expanduser()
    if not path.is_absolute() and roots:
        path = roots[0] / path
    path = path.resolve()
    if roots and not _within(path, roots):
        raise ScultaError("source path is outside DCC_MCP_SCULTA_ALLOWED_ROOTS")
    if not path.is_file():
        raise ScultaError("source file does not exist: %s" % path.name)
    return path


def _resolve_output(value: str, roots: Sequence[Path]) -> Path:
    path = Path(value).expanduser()
    if not path.is_absolute() and roots:
        path = roots[0] / path
    path = path.resolve()
    if roots and not _within(path, roots):
        raise ScultaError("output path is outside DCC_MCP_SCULTA_ALLOWED_ROOTS")
    return path


class ScultaBridge:
    """Typed wrapper around the external Sculta CLI."""

    def __init__(
        self, executable: Optional[str] = None, env_var: str = "DCC_MCP_SCULTA_EXECUTABLE"
    ):
        self._executable = executable or os.environ.get(env_var, "")
        self._env_var = env_var
        self._allowed_roots = _roots_from_env("DCC_MCP_SCULTA_ALLOWED_ROOTS")

    @property
    def allowed_roots(self) -> List[Path]:
        return list(self._allowed_roots)

    def executable(self) -> str:
        found = resolve_executable(self._executable or None)
        if found is None:
            raise ScultaError(
                "Sculta CLI not found; install it and set %s to its path" % self._env_var
            )
        return found

    def _run(
        self,
        args: Sequence[str],
        timeout_secs: float,
        input_text: Optional[str] = None,
    ) -> CommandResult:
        argv = [self.executable()] + [str(a) for a in args]
        result = run_bounded_command(argv, timeout_secs=timeout_secs, input_text=input_text)
        if result.timed_out:
            raise ScultaTimeoutError("Sculta command timed out after %ss" % timeout_secs)
        return result

    def get_status(self) -> Dict[str, Any]:
        """Probe the CLI version, classify it, and report runtime limits."""
        result = self._run(["version"], timeout_secs=30)
        if result.returncode != 0:
            raise ScultaError(
                "sculta version failed: %s" % (result.stderr.strip() or "unknown error")
            )
        match = _VERSION.search(result.stdout)
        version = match.group(1) if match else ""
        verdict = classify_host(version)
        return {
            "executable": self.executable(),
            "version": version,
            "host_verdict": verdict,
            "supported": verdict["status"] == SUPPORTED,
            "allowed_roots": [str(root) for root in self._allowed_roots],
            "timeout_default_secs": 600,
        }

    def require_supported_host(self) -> Dict[str, Any]:
        status = self.get_status()
        if not status["supported"]:
            raise ScultaHostUnsupportedError(status["host_verdict"])
        return status

    def _script_arg(self, source: str) -> str:
        """Validate and resolve an inline script source or a source path."""
        if not source or len(source) > 262144:
            raise ScultaError("source must be 1..262144 characters")
        return source

    def _write_output(
        self,
        args: Sequence[str],
        output: str,
        overwrite: bool,
        timeout_secs: float,
        input_text: str,
    ) -> Dict[str, Any]:
        target = _resolve_output(output, self._allowed_roots)
        staged = stage_path(target)
        if staged.exists():
            staged.unlink()
        full_args = list(args) + ["--out", str(staged)]
        try:
            # _run can raise ScultaTimeoutError after the CLI has written
            # staged bytes; keep it inside the guard so cleanup still runs.
            result = self._run(full_args, timeout_secs=timeout_secs, input_text=input_text)
            if result.returncode != 0:
                raise ScultaError(
                    "sculta command failed (exit %d): %s"
                    % (result.returncode, result.stderr.strip() or result.stdout.strip())
                )
            return verify_and_commit(staged, target, overwrite)
        except WriteVerificationError:
            raise
        finally:
            if staged.exists():
                staged.unlink()

    def eval_model(
        self,
        source: str,
        *,
        unit: str = "m",
        strict: bool = True,
        scene: bool = False,
        output: Optional[str] = None,
        render: Optional[str] = None,
        timeout_secs: float = 600,
    ) -> Dict[str, Any]:
        """Evaluate a Sculta-Pipe script with strict manifold verification."""
        if unit not in _UNITS:
            raise ScultaError("unit must be one of %s" % ", ".join(sorted(_UNITS)))
        self._script_arg(source)
        args: List[str] = [
            "eval",
            "--json",
            "--unit",
            unit,
            "--strict" if strict else "--no-strict",
        ]
        if scene:
            args.append("--scene")
        if render:
            render_path = _resolve_output(render, self._allowed_roots)
            args += ["--render", str(render_path)]
        # Source is passed on stdin; the CLI reads `-` from standard input.
        args.append("-")
        if output:
            verification = self._write_output(
                args, output, overwrite=True, timeout_secs=timeout_secs, input_text=source
            )
        else:
            result = self._run(args, timeout_secs=timeout_secs, input_text=source)
            if result.returncode != 0:
                raise ScultaError(
                    "sculta eval failed (exit %d): %s"
                    % (result.returncode, result.stderr.strip() or result.stdout.strip())
                )
            verification = None
        return {"status": "ok", "strict": strict, "verification": verification}

    def validate_model(
        self, source: str, *, strict: bool = True, timeout_secs: float = 600
    ) -> Dict[str, Any]:
        """Evaluate a script purely for verification (no output artifact)."""
        return self.eval_model(source, strict=strict, timeout_secs=timeout_secs)

    def export_model(
        self,
        source: str,
        output: str,
        *,
        unit: str = "m",
        format: str = "glb",
        strict: bool = True,
        scene: bool = False,
        overwrite: bool = False,
        timeout_secs: float = 600,
    ) -> Dict[str, Any]:
        """Evaluate a script and export a geometry artifact."""
        if format not in _EXPORT_FORMATS:
            raise ScultaError("format must be one of %s" % ", ".join(sorted(_EXPORT_FORMATS)))
        suffix = Path(output).suffix.lower().lstrip(".")
        if suffix and suffix != format:
            raise ScultaError("output extension .%s does not match format %s" % (suffix, format))
        self._script_arg(source)
        args: List[str] = [
            "eval",
            "--json",
            "--unit",
            unit,
            "--strict" if strict else "--no-strict",
        ]
        if scene:
            args.append("--scene")
        args.append("-")
        verification = self._write_output(args, output, overwrite, timeout_secs, input_text=source)
        return {"status": "ok", "format": format, "verification": verification}

    def render_preview(
        self,
        source: str,
        output: str,
        *,
        view: str = "quad",
        size: int = 512,
        unit: str = "m",
        scene: bool = False,
        overwrite: bool = False,
        timeout_secs: float = 600,
    ) -> Dict[str, Any]:
        """Render a studio preview PNG from a script."""
        if view not in _VIEWS:
            raise ScultaError("view must be one of %s" % ", ".join(sorted(_VIEWS)))
        if not 64 <= size <= 4096:
            raise ScultaError("size must be between 64 and 4096")
        self._script_arg(source)
        target = _resolve_output(output, self._allowed_roots)
        staged = stage_path(target)
        if staged.exists():
            staged.unlink()
        args = [
            "eval",
            "--json",
            "--unit",
            unit,
            "--strict",
            "--render",
            str(staged),
            "--view",
            view,
            "--size",
            str(size),
        ]
        if scene:
            args.append("--scene")
        args.append("-")
        try:
            # _run may raise a timeout after staged bytes exist; include it in
            # the guarded block so the staged file is always removed.
            result = self._run(args, timeout_secs=timeout_secs, input_text=source)
            if result.returncode != 0:
                raise ScultaError(
                    "sculta render failed (exit %d): %s"
                    % (result.returncode, result.stderr.strip() or result.stdout.strip())
                )
            import json as _json

            verification = verify_and_commit(staged, target, overwrite)
            # The CLI may have emitted a JSON observation on stdout.
            observation = None
            try:
                observation = _json.loads(result.stdout)
            except (ValueError, TypeError):
                pass
            return {
                "status": "ok",
                "view": view,
                "size": size,
                "verification": verification,
                "observation": observation,
            }
        finally:
            if staged.exists():
                staged.unlink()

    def inspect_artifact(self, path: str, *, unit: str = "m") -> Dict[str, Any]:
        """Inspect a GLB/OBJ/STL artifact for invariants and compiled CAD facts.

        The ``inspect`` subcommand is native-only; the zero-install WASM build
        does not ship it. When the CLI lacks it, return a structured
        ``unsupported`` result with remediation instead of raising, so callers
        can branch on ``status`` without parsing prose.
        """
        if unit not in _UNITS:
            raise ScultaError("unit must be one of %s" % ", ".join(sorted(_UNITS)))
        artifact = _resolve_source(path, self._allowed_roots)
        result = self._run(["inspect", "--json", "--unit", unit, str(artifact)], timeout_secs=120)
        if result.returncode != 0:
            detail = result.stderr.strip() or result.stdout.strip()
            if "unknown subcommand" in detail.lower() or "unrecognized" in detail.lower():
                return {
                    "status": "unsupported",
                    "reason": "inspect-subcommand-unavailable",
                    "detail": detail,
                    "remediation": (
                        "The 'inspect' subcommand requires the native Sculta binary; "
                        "the WASM build does not ship it. Install the native CLI."
                    ),
                }
            raise ScultaError("sculta inspect failed (exit %d): %s" % (result.returncode, detail))
        try:
            return json.loads(result.stdout)
        except (ValueError, TypeError):
            return {"status": "ok", "raw": result.stdout}

    def lint_model(
        self,
        source: str,
        *,
        unit: str = "m",
        timeout_secs: float = 600,
    ) -> Dict[str, Any]:
        """Run deterministic craftsmanship lint over a Sculta-Pipe script."""
        if unit not in _UNITS:
            raise ScultaError("unit must be one of %s" % ", ".join(sorted(_UNITS)))
        self._script_arg(source)
        args = ["lint", "--json", "--unit", unit, "-"]
        result = self._run(args, timeout_secs=timeout_secs, input_text=source)
        if result.returncode != 0:
            raise ScultaError(
                "sculta lint failed (exit %d): %s"
                % (result.returncode, result.stderr.strip() or result.stdout.strip())
            )
        try:
            return json.loads(result.stdout)
        except (ValueError, TypeError):
            return {"status": "ok", "raw": result.stdout}

    def draw_blueprint(
        self,
        source: str,
        output: str,
        *,
        unit: str = "m",
        strict: bool = True,
        scene: bool = False,
        overwrite: bool = False,
        timeout_secs: float = 600,
    ) -> Dict[str, Any]:
        """Draw a dimensioned SVG blueprint with atomic staging and read-back."""
        if unit not in _UNITS:
            raise ScultaError("unit must be one of %s" % ", ".join(sorted(_UNITS)))
        if Path(output).suffix.lower().lstrip(".") not in ("", "svg"):
            raise ScultaError("blueprint output must use the .svg extension")
        self._script_arg(source)
        args: List[str] = [
            "draw",
            "--json",
            "--unit",
            unit,
            "--strict" if strict else "--no-strict",
        ]
        if scene:
            args.append("--scene")
        args.append("-")
        # The official draw command takes the blueprint path via --draw (not
        # --out), so stage and verify it explicitly with that flag.
        target = _resolve_output(output, self._allowed_roots)
        staged = stage_path(target)
        if staged.exists():
            staged.unlink()
        full_args = list(args) + ["--draw", str(staged)]
        try:
            # Keep _run inside the guarded block: a timeout raises before the
            # command completes, and the staged file must still be removed.
            result = self._run(full_args, timeout_secs=timeout_secs, input_text=source)
            if result.returncode != 0:
                raise ScultaError(
                    "sculta draw failed (exit %d): %s"
                    % (result.returncode, result.stderr.strip() or result.stdout.strip())
                )
            verification = verify_and_commit(staged, target, overwrite)
        finally:
            if staged.exists():
                staged.unlink()
        return {"status": "ok", "verification": verification}

    def spec_text(
        self,
        *,
        topic: Optional[str] = None,
        gbnf: bool = False,
        timeout_secs: float = 30,
    ) -> Dict[str, Any]:
        """Read the official language spec or GBNF grammar from the CLI."""
        _TOPICS = {"deform", "curves", "uv", "remesh", "scene"}
        if topic is not None and topic not in _TOPICS:
            raise ScultaError("topic must be one of %s" % ", ".join(sorted(_TOPICS)))
        args = ["spec"]
        if topic:
            args += ["--topic", topic]
        if gbnf:
            args.append("--gbnf")
        result = self._run(args, timeout_secs=timeout_secs)
        if result.returncode != 0:
            raise ScultaError(
                "sculta spec failed (exit %d): %s"
                % (result.returncode, result.stderr.strip() or result.stdout.strip())
            )
        return {
            "status": "ok",
            "topic": topic,
            "gbnf": gbnf,
            "spec": result.stdout.strip(),
        }
