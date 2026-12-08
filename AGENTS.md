# Repository guidance

This repository is the DCC-MCP adapter for the Sculta headless 3D modeling CLI.
It is a Python 3.7+ package that supervises an external `sculta` executable as a
child process. It never bundles the GPL-3.0 Sculta binary and stays MIT-licensed.

## Layout

- `src/dcc_mcp_sculta/server.py` — composition root (`DccServerBase`); keep it wiring-only.
- `src/dcc_mcp_sculta/bridge.py` — typed wrapper around the Sculta CLI; all host calls go through here.
- `src/dcc_mcp_sculta/_process.py` — bounded process execution with full-tree cleanup.
- `src/dcc_mcp_sculta/compat.py` + `compat_matrix.json` — single source of truth for host version support.
- `src/dcc_mcp_sculta/doctor.py` — Install SOP lifecycle using the core deployment contract.
- `src/dcc_mcp_sculta/write_contract.py` — atomic staging and SHA-256 read-back verification.
- `src/dcc_mcp_sculta/skills/sculta-pipeline/` — progressive skill package (`tools.yaml` + scripts).
- `tests/` — unit tests plus a real-host smoke marked `sculta`.

## Rules

- Do not hand-roll a second script executor; route host calls through `bridge.py`.
- Do not parse or rewrite `SKILL.md` or `tools.yaml` in runtime code; the core
  skill catalog owns them.
- Do not accept arbitrary CLI flags, raw file includes, or unbounded source text.
- Every mutating tool stages, verifies, commits, and reads the artifact back.
- Keep DCC identity data-driven (`sculta`, `dcc-mcp-sculta`, env prefix `DCC_MCP_SCULTA_*`).
- Use core helpers for skill discovery, project tools, diagnostics, resources,
  and gateway failover before writing adapter-local wrappers.
- Code, comments, commit messages, and PR text are English.
- Keep Python 3.7 compatibility until 2026-12-31. Run `just check` before pushing.
- Do not put local paths, machine names, or internal identifiers in public text.
