"""Evaluate a Forma-Pipe script for strict manifold verification."""

import json
import sys

from _common import FormaBridge, emit, fail


def main():
    try:
        args = json.load(sys.stdin)
        source = args["source"]
        strict = args.get("strict", True)
        timeout = args.get("timeout_secs", 600)
        status = FormaBridge().validate_model(source, strict=strict, timeout_secs=timeout)
        emit(status)
        return 0
    except Exception as exc:
        return fail(exc)


if __name__ == "__main__":
    raise SystemExit(main())
