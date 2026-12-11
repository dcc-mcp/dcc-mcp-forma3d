"""Read the official Sculta language spec or GBNF grammar."""

import json
import sys

from _common import ScultaBridge, emit, fail


def main():
    try:
        args = json.load(sys.stdin)
        result = ScultaBridge().spec_text(
            topic=args.get("topic"),
            gbnf=args.get("gbnf", False),
            timeout_secs=args.get("timeout_secs", 30),
        )
        emit(result)
        return 0
    except Exception as exc:
        return fail(exc)


if __name__ == "__main__":
    raise SystemExit(main())
