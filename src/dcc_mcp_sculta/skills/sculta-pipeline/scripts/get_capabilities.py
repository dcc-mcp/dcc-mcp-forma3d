"""Report the Sculta CLI surface the adapter relies on."""

from _common import emit, fail


def main():
    try:
        emit(
            {
                "commands": ["eval", "lint", "render", "draw", "inspect", "spec", "version"],
                "export_formats": ["glb", "obj", "stl", "3mf", "step", "blend"],
                "views": ["quad", "front", "back", "right", "left", "top", "iso"],
                "units": ["m", "cm", "mm", "um", "in", "ft"],
                "strict_manifold": True,
                "inspect_native_only": True,
                "mcp_note": (
                    "Sculta has its own sculta-mcp; this adapter wraps the CLI "
                    "and does not start a second MCP server by default."
                ),
            }
        )
        return 0
    except Exception as exc:
        return fail(exc)


if __name__ == "__main__":
    raise SystemExit(main())
