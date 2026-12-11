"""Run deterministic craftsmanship lint over a Sculta-Pipe script."""

import json
import sys

from _common import ScultaBridge, emit, fail


def main():
    try:
        args = json.load(sys.stdin)
        result = ScultaBridge().lint_model(
            args["source"],
            unit=args.get("unit", "m"),
            timeout_secs=args.get("timeout_secs", 600),
        )
        emit(result)
        return 0
    except Exception as exc:
        return fail(exc)


if __name__ == "__main__":
    raise SystemExit(main())
