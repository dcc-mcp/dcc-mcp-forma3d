---
name: sculta-pipeline
description: >-
  Evaluate, validate, export, render, and inspect deterministically generated
  watertight 3D models through the bounded external Sculta CLI. Use for
  Sculta-Pipe geometry pipelines; do not use it for arbitrary command-line flags.
  Bounded self-contained source creation is supported.
license: MIT
compatibility: "Python 3.7+; Sculta 0.4.x; dcc-mcp-core 0.22.2+"
allowed-tools: "python"
metadata:
  dcc-mcp:
    dcc: sculta
    layer: domain
    version: "0.2.0"  # x-release-please-version
    tags: [sculta, cad, 3d-modeling, headless, pipeline]
    search-hint: >-
      Sculta status capabilities inspect GLB STL export render PNG strict manifold
      watertight validate Sculta-Pipe geometry scene
    tools: tools.yaml
---

# Sculta 3D Pipeline

Use these tools for deterministic, headless Sculta modeling workflows. Start with
`get_status`, validate unfamiliar scripts before exporting, and use
`render_preview` for PNGs.

All source and output paths must stay under `DCC_MCP_SCULTA_ALLOWED_ROOTS`.
The scripts are inline Sculta-Pipe programs passed to the CLI on standard input;
arbitrary CLI flags and file includes are not accepted through these tools.
Exports and renders are staged to a sibling temporary file and moved into place
only after Sculta succeeds.

Both `export_model` and `render_preview` are mutating tools, so both read the
artifact back before returning: the MCP result carries
`context.verification_checks` with a boolean `postcondition.verified`, and a
write that did not land raises an error naming the expected and actual values
rather than reporting success. Sculta is an external CLI child process, not an
embedded Python host, so a zero exit code alone proves nothing about the
artifact.

Sculta ships its own `sculta-mcp` server. This adapter wraps the CLI and does not
start a second MCP server by default; bridging `sculta-mcp` is an optional future
mode. The adapter never bundles the GPL-3.0 Sculta binary; it supervises the
external executable configured by `DCC_MCP_SCULTA_EXECUTABLE`.
