"""Evaluate a Sculta-Pipe script and export a verified geometry artifact."""

import json
import sys

from _common import ScultaBridge, emit, fail


def main():
    try:
        args = json.load(sys.stdin)
        result = ScultaBridge().export_model(
            args["source"],
            args["output_path"],
            unit=args.get("unit", "m"),
            format=args.get("format", "glb"),
            strict=args.get("strict", True),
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
