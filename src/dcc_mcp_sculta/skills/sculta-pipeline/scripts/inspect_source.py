"""Inspect a Sculta artifact for invariants and compiled CAD facts."""

import json
import sys

from _common import ScultaBridge, emit, fail


def main():
    try:
        args = json.load(sys.stdin)
        path = args["path"]
        unit = args.get("unit", "m")
        emit(ScultaBridge().inspect_artifact(path, unit=unit))
        return 0
    except Exception as exc:
        return fail(exc)


if __name__ == "__main__":
    raise SystemExit(main())
