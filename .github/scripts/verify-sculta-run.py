"""Fail if the real Sculta end-to-end test did not actually execute."""

from __future__ import annotations

import sys
import xml.etree.ElementTree as ET


def main(argv: list) -> int:
    if len(argv) != 2:
        print("usage: verify-sculta-run.py <junit.xml>")
        return 2
    path = argv[1]
    try:
        tree = ET.parse(path)
    except (OSError, ET.ParseError) as exc:
        print("cannot read JUnit report: %s" % exc)
        return 1
    root = tree.getroot()
    tests = 0
    failures = 0
    errors = 0
    skipped = 0
    for node in root.iter():
        if node.tag == "testsuite":
            tests += int(node.attrib.get("tests", "0"))
            failures += int(node.attrib.get("failures", "0"))
            errors += int(node.attrib.get("errors", "0"))
            skipped += int(node.attrib.get("skipped", "0"))
    print("tests=%d failures=%d errors=%d skipped=%d" % (tests, failures, errors, skipped))
    if tests == 0 or skipped >= tests:
        print("real Sculta end-to-end test did not execute")
        return 1
    return 0 if failures == 0 and errors == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
