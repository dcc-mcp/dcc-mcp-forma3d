"""Verify the Sculta CLI, version, host matrix verdict, and runtime limits."""

from _common import ScultaBridge, emit, fail


def main():
    try:
        emit(ScultaBridge().get_status())
        return 0
    except Exception as exc:
        return fail(exc)


if __name__ == "__main__":
    raise SystemExit(main())
