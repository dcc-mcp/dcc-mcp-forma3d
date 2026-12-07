"""Validate tools.yaml and SKILL.md against the core contract."""

from pathlib import Path

import yaml

SKILL_DIR = Path(__file__).resolve().parents[1] / "src/dcc_mcp_forma3d/skills/forma3d-pipeline"


def test_tools_yaml_parses():
    data = yaml.safe_load((SKILL_DIR / "tools.yaml").read_text(encoding="utf-8"))
    tools = data["tools"]
    names = {tool["name"] for tool in tools}
    assert {
        "get_status",
        "get_capabilities",
        "inspect_source",
        "validate_model",
        "export_model",
        "render_preview",
        "write_model_source",
    } <= names
    for tool in tools:
        script = SKILL_DIR / tool["source_file"]
        assert script.is_file(), tool["name"]
        assert tool["input_schema"]["type"] == "object"
        assert tool["output_schema"]["type"] == "object"


def test_skill_metadata():
    text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    assert text.startswith("---")
    assert "name: forma3d-pipeline" in text
    assert "tools: tools.yaml" in text


def test_compat_matrix_schema():
    from dcc_mcp_forma3d import compat

    matrix = compat.load_matrix()
    assert matrix["host"] == "forma"
    assert matrix["schema_version"] == 1
    assert compat.supported_range_labels(matrix) == ["0.4.x"]
