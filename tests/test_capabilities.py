"""Hermetic capability-inheritance tests for the Sculta adapter.

The adapter must expose the headless CLI surface that upstream Sculta publishes.
These tests pin that contract against a checked-in snapshot of the authoritative
capability list (from the official Sculta repository's SKILL.md / llms.txt), so
CI verifies support and inheritance without depending on a real Sculta host.
The real-host job remains the end-to-end smoke; this file is the stable guard.

Python 3.7 compatible: no f-strings, no dataclasses, no walrus operator.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / "src/dcc_mcp_sculta/skills/sculta-pipeline"
CAPABILITIES_SCRIPT = SKILL_DIR / "scripts/get_capabilities.py"

# Snapshot of the authoritative capability surface published by upstream Sculta
# (wrong-nebula/sculta, SKILL.md + llms.txt, 0.4.x). Keep in sync when the
# official surface changes; a mismatch here must be an explicit decision.
OFFICIAL_COMMANDS = {"eval", "lint", "render", "draw", "inspect", "spec", "version"}
OFFICIAL_EXPORT_FORMATS = {"glb", "obj", "stl", "3mf", "step", "blend"}
OFFICIAL_RENDER_VIEWS = {"quad", "front", "back", "right", "left", "top", "iso"}
OFFICIAL_UNITS = {"m", "cm", "mm", "um", "in", "ft"}


def _load_capabilities():
    """Load the skill tool module without executing its CLI entry point."""
    scripts_dir = str(CAPABILITIES_SCRIPT.parent)
    added = scripts_dir not in sys.path
    if added:
        sys.path.insert(0, scripts_dir)
    try:
        spec = importlib.util.spec_from_file_location(
            "sculta_get_capabilities", str(CAPABILITIES_SCRIPT)
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        if added:
            sys.path.remove(scripts_dir)


def _reported(caps):
    """Capture the JSON payload emitted by get_capabilities.main()."""
    import contextlib
    import io

    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        assert caps.main() == 0
    return json.loads(buffer.getvalue())


def _tools():
    return yaml.safe_load((SKILL_DIR / "tools.yaml").read_text(encoding="utf-8"))["tools"]


def test_get_capabilities_inherits_official_surface():
    """Every officially published CLI capability is reported by the adapter."""
    reported = _reported(_load_capabilities())
    assert OFFICIAL_COMMANDS <= set(reported["commands"])
    assert OFFICIAL_EXPORT_FORMATS <= set(reported["export_formats"])
    assert OFFICIAL_RENDER_VIEWS <= set(reported["views"])
    assert OFFICIAL_UNITS <= set(reported["units"])
    assert reported["strict_manifold"] is True


def test_get_capabilities_is_hermetic():
    """The capability report must never depend on a real Sculta installation."""
    # No DCC_MCP_SCULTA_EXECUTABLE is set here; a hermetic report still succeeds.
    reported = _reported(_load_capabilities())
    assert "error" not in reported
    assert reported["commands"]


def test_cli_binary_inheritance():
    """The adapter must discover the official Sculta CLI binary name."""
    from dcc_mcp_sculta import compat

    matrix = compat.load_matrix()
    assert matrix["host"] == "sculta"
    assert set(matrix["executable_names"]) == {"sculta", "sculta.exe"}


def test_tool_schemas_inherit_capabilities():
    """Declared tool enums must match the official formats, views and units."""
    by_name = {tool["name"]: tool for tool in _tools()}

    # Every officially published command needs a callable adapter entry point.
    entry_points = {
        "eval": "validate_model",
        "lint": "lint_model",
        "render": "render_preview",
        "draw": "draw_blueprint",
        "inspect": "inspect_source",
        "spec": "get_spec",
    }
    for command, tool_name in entry_points.items():
        assert command in OFFICIAL_COMMANDS
        assert tool_name in by_name, "no adapter tool for official command %s" % command
        assert tool_name in (ROOT / "README.md").read_text(encoding="utf-8"), (
            "README does not document tool %s" % tool_name
        )

    export = by_name["export_model"]["input_schema"]["properties"]["format"]["enum"]
    assert OFFICIAL_EXPORT_FORMATS <= set(export)

    inspect = by_name["inspect_source"]["input_schema"]["properties"]["unit"]["enum"]
    assert OFFICIAL_UNITS <= set(inspect)

    render = by_name["render_preview"]["input_schema"]["properties"]
    assert OFFICIAL_RENDER_VIEWS <= set(render["view"]["enum"])
    assert OFFICIAL_UNITS <= set(render["unit"]["enum"])

    export_props = by_name["export_model"]["input_schema"]["properties"]
    assert OFFICIAL_UNITS <= set(export_props["unit"]["enum"])
    assert "scene" in export_props  # multi-part assembly export
    assert "scene" in render  # multi-part assembly preview


def _call_tool(tool_name, arguments, env=None):
    """Execute a declared skill tool as CI would, returning its JSON payload."""
    by_name = {tool["name"]: tool for tool in _tools()}
    script = SKILL_DIR / by_name[tool_name]["source_file"]
    result = subprocess.run(
        [sys.executable, str(script)],
        input=json.dumps(arguments),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
    )
    assert result.returncode == 0, (tool_name, result.stderr[:400])
    return json.loads(result.stdout)


def test_official_commands_exercised_through_tools(fake_sculta, tmp_path):
    """CI proves lint/draw/spec work through real tool calls, not just declarations."""
    import os

    env = dict(os.environ)
    env["DCC_MCP_SCULTA_ALLOWED_ROOTS"] = str(tmp_path)
    source = "flange = box(4, 2, 0.4) | cut(cyl(0.5, 1))"

    lint = _call_tool("lint_model", {"source": source}, env=env)
    assert lint["status"] == "ok"
    assert lint["lint"]["clean"] is True  # actual lint output, not a declaration

    blueprint = tmp_path / "blueprint.svg"
    drawn = _call_tool(
        "draw_blueprint",
        {"source": source, "output_path": str(blueprint)},
        env=env,
    )
    assert drawn["status"] == "ok"
    assert drawn["verification"]["verified"] is True
    assert blueprint.read_bytes().startswith(b"<svg")

    spec = _call_tool("get_spec", {}, env=env)
    assert spec["status"] == "ok"
    assert "spec" in spec["spec"]

    spec_topic = _call_tool("get_spec", {"topic": "scene"}, env=env)
    assert "scene" in spec_topic["spec"]

    grammar = _call_tool("get_spec", {"gbnf": True}, env=env)
    assert "GBNF" in grammar["spec"]


def test_declared_tools_are_executable(fake_sculta, tmp_path):
    """Every declared skill tool resolves to an importable, executable script."""
    # Run against the fake CLI in an isolated workspace: never inherit a real
    # host or the developer's allowed roots, and redirect example outputs so
    # this unmarked test cannot write artifacts (e.g. build/flange.glb).
    import os

    env = dict(os.environ)
    env["DCC_MCP_SCULTA_ALLOWED_ROOTS"] = str(tmp_path)
    for tool in _tools():
        script = SKILL_DIR / tool["source_file"]
        assert script.is_file(), tool["name"]
        arguments = {}
        if tool.get("call_examples"):
            arguments = dict(tool["call_examples"][0].get("arguments", {}))
            for key in ("output_path", "output", "path"):
                if key in arguments:
                    arguments[key] = str(tmp_path / Path(arguments[key]).name)
        result = subprocess.run(
            [sys.executable, str(script)],
            input=json.dumps(arguments),
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
        )
        # Capability/status tools succeed with empty args; mutation tools reject
        # empty args with a structured JSON error, never a traceback.
        assert result.returncode in (0, 1), (tool["name"], result.stderr[:300])
        assert result.stdout.strip(), tool["name"]
        json.loads(result.stdout)


# Old-brand tokens that must not survive in any README / documentation file.
# 'format' and 'information' are intentionally excluded: they contain "forma"
# as a substring but are not the former product name.
STALE_BRAND_TOKENS = ("forma3d", "forma headless", "forma-pipe", "forma cli", "forma adapter")


def test_no_stale_brand_in_documentation():
    """No README or doc may retain former Forma/forma3d descriptions."""
    import re

    pattern = re.compile("|".join(re.escape(token) for token in STALE_BRAND_TOKENS), re.I)
    offenders = []
    for path in sorted(ROOT.rglob("*.md")):
        if ".git" in path.parts:
            continue
        if path.name == "install.md":
            # install.md documents the migration path and must name the former
            # package/receipt so users can find and remove them.
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        match = pattern.search(text)
        if match:
            offenders.append((str(path.relative_to(ROOT)), match.group(0)))
    assert not offenders, "stale Forma brand in docs: %r" % (offenders,)


def test_readme_documents_inherited_capabilities():
    """The README must state the official surface the adapter inherits."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "Inherited official Sculta surface" in readme
    for token in sorted(OFFICIAL_COMMANDS | OFFICIAL_EXPORT_FORMATS | OFFICIAL_UNITS):
        assert token in readme, token
    for view in sorted(OFFICIAL_RENDER_VIEWS):
        assert view in readme, view
