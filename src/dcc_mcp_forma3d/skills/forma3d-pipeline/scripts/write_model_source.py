"""Create a bounded self-contained .forma source file inside allowed roots."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from _common import emit, fail


def _roots():
    value = os.environ.get("DCC_MCP_FORMA3D_ALLOWED_ROOTS", "")
    roots = []
    for item in value.split(os.pathsep):
        item = item.strip()
        if item:
            roots.append(Path(item).expanduser().resolve())
    return roots


def main():
    try:
        args = json.load(sys.stdin)
        output = args["output_path"]
        source = args["source"]
        if not 1 <= len(source.encode("utf-8")) <= 262144:
            raise ValueError("source must be 1..262144 UTF-8 bytes")
        roots = _roots()
        target = Path(output).expanduser()
        if not target.is_absolute() and roots:
            target = roots[0] / target
        target = target.resolve()
        if roots:
            cand = os.path.normcase(str(target))
            if not any(
                os.path.commonpath((cand, os.path.normcase(str(r)))) == os.path.normcase(str(r))
                for r in roots
            ):
                raise ValueError("path outside DCC_MCP_FORMA3D_ALLOWED_ROOTS")
        if target.exists():
            raise FileExistsError("target already exists; overwrite is not accepted")
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("x", encoding="utf-8", newline="") as stream:
            stream.write(source)
            stream.flush()
            os.fsync(stream.fileno())
        readback = target.read_text(encoding="utf-8")
        if readback != source:
            raise OSError("read-back disagrees with written source")
        import hashlib

        emit(
            {
                "status": "ok",
                "path": str(target),
                "size": target.stat().st_size,
                "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
                "verified": True,
            }
        )
        return 0
    except Exception as exc:
        return fail(exc)


if __name__ == "__main__":
    raise SystemExit(main())
