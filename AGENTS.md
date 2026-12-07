# Repository guidance

This repository is the DCC-MCP adapter for the Forma headless 3D modeling CLI.
It is a Python 3.7+ package that supervises an external `forma` executable as a
child process. It never bundles the GPL-3.0 Forma binary and stays MIT-licensed.

## Layout

- `src/dcc_mcp_forma3d/server.py` — composition root (`DccServerBase`); keep it wiring-only.
- `src/dcc_mcp_forma3d/bridge.py` — typed wrapper around the Forma CLI; all host calls go through here.
- `src/dcc_mcp_forma3d/_process.py` — bounded process execution with full-tree cleanup.
- `src/dcc_mcp_forma3d/compat.py` + `compat_matrix.json` — single source of truth for host version support.
- `src/dcc_mcp_forma3d/doctor.py` — Install SOP lifecycle using the core deployment contract.
- `src/dcc_mcp_forma3d/write_contract.py` — atomic staging and SHA-256 read-back verification.
- `src/dcc_mcp_forma3d/skills/forma3d-pipeline/` — progressive skill package (`tools.yaml` + scripts).
- `tests/` — unit tests plus a real-host smoke marked `forma`.

## Rules

- Do not hand-roll a second script executor; route host calls through `bridge.py`.
- Do not parse or rewrite `SKILL.md` or `tools.yaml` in runtime code; the core
  skill catalog owns them.
- Do not accept arbitrary CLI flags, raw file includes, or unbounded source text.
- Every mutating tool stages, verifies, commits, and reads the artifact back.
- Keep DCC identity data-driven (`forma3d`, `dcc-mcp-forma3d`, env prefix `DCC_MCP_FORMA3D_*`).
- Use core helpers for skill discovery, project tools, diagnostics, resources,
  and gateway failover before writing adapter-local wrappers.
- Code, comments, commit messages, and PR text are English.
- Keep Python 3.7 compatibility until 2026-12-31. Run `just check` before pushing.
- Do not put local paths, machine names, or internal identifiers in public text.
