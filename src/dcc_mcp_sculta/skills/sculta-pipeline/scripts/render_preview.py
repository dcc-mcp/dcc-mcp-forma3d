"""Render a deterministic studio preview PNG from a Sculta-Pipe script."""

import json
import sys

from _common import ScultaBridge, emit, fail


def main():
    try:
        args = json.load(sys.stdin)
        result = ScultaBridge().render_preview(
            args["source"],
            args["output_path"],
            view=args.get("view", "quad"),
            size=args.get("size", 512),
            unit=args.get("unit", "m"),
            scene=args.get("scene", False),
            overwrite=args.get("overwrite", False),
            timeout_secs=args.get("timeout_secs", 600),
        )
        emit(result)
        return 0
    except Exception as exc:
        return fail(exc)


if __name__ == "__main__":
    raise SystemExit(main())
