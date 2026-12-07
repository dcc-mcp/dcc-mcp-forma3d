# dcc-mcp-forma3d

DCC-MCP adapter for the [Forma](https://github.com/wrong-nebula/forma) headless
3D modeling CLI. It exposes typed tools for strict manifold evaluation, verified
geometry export, deterministic PNG rendering, artifact inspection, and bounded
source creation through the shared DCC-MCP runtime and gateway.

<!-- dcc-mcp-coverage-pointer:start -->
<!-- Generated from dcc-mcp-catalog.yml by scripts/generate_adapter_pointer.py in dcc-mcp/dcc-mcp-core. Do not edit by hand. -->
## Part of the DCC-MCP host matrix

**dcc-mcp-forma3d** — Forma adapter for strict headless geometry evaluation,
verified export, and deterministic rendering.

It is one of the DCC-MCP host adapters. Every adapter speaks the same MCP
protocol and builds on the same core runtime contract; each one exposes the
tools its own host needs on top of that.

- [All host adapters and install metadata](https://dcc-mcp.github.io/ecosystem)
- [Host matrix on the core README](https://github.com/dcc-mcp/dcc-mcp-core#readme)
- [Showcase](https://dcc-mcp.github.io/showcase)

This block is generated from the catalog entry in
[`dcc-mcp-catalog.yml`](https://github.com/dcc-mcp/dcc-mcp-core/blob/main/dcc-mcp-catalog.yml).
Re-run the generator after changing the catalog.
<!-- dcc-mcp-coverage-pointer:end -->

## Capabilities

- Discover an external `forma` CLI, verify its version against a pinned
  compatibility matrix, and refuse unverified hosts explicitly.
- Evaluate inline Forma-Pipe scripts with strict watertight-manifold
  verification and return a machine-readable observation.
- Export GLB, OBJ, STL, 3MF, STEP, or BLEND artifacts via atomic staging and a
  read-back that proves size and SHA-256 integrity.
- Render deterministic studio preview PNGs (seven views, bounded size) with the
  same read-back guarantee.
- Inspect GLB/OBJ/STL artifacts for invariants and compiled CAD facts.
- Create bounded self-contained `.forma` source files inside configured roots
  with exact-byte verification.

The adapter does not accept arbitrary CLI flags or raw file includes. All
scripts are inline, bounded, and passed to the CLI on standard input.

## Requirements

- Python 3.7+ (supported through 3.13; the 3.7 floor is retained until
  2026-12-31)
- `dcc-mcp-core` 0.22.2+
- A Forma `0.4.x` CLI installed separately

Supported host versions are declared in `compat_matrix.json` and enforced before
any tool runs. A host outside the matrix is refused with an explicit error code
rather than run unverified. `dcc-mcp-forma3d doctor --json` reports the version
found together with that verdict.

## Runtime boundary

Forma is a native CLI, not a Python host and has no embedded interpreter for the
adapter to run inside. The adapter is a Python process that supervises a `forma`
child process:

```text
host side (this adapter)               Forma side (child process)
-----------------------------------    ---------------------------------
external Python 3.7+                   `forma` CLI executable
dcc_mcp_forma3d.bridge                 --version / --help probes
dcc_mcp_forma3d._process               one supervised process tree per call
dcc_mcp_forma3d.write_contract         stage -> verify -> commit -> read back
```

The adapter never bundles the GPL-3.0 Forma binary and remains MIT-licensed.

## Configuration

| Variable | Purpose |
|---|---|
| `DCC_MCP_FORMA3D_EXECUTABLE` | Path to the external `forma` executable |
| `DCC_MCP_FORMA3D_ALLOWED_ROOTS` | `os.pathsep`-separated roots for source/output paths |
| `DCC_MCP_FORMA3D_PORT` | MCP/HTTP port (overridable with `--port`) |
| `DCC_MCP_FORMA3D_RECEIPT` | Install-SOP receipt path |

Run `dcc-mcp-forma3d doctor --json` to verify the installation.

## MCP surface

Forma ships its own `forma-mcp` server. This adapter wraps the CLI and does not
start a second MCP server by default; bridging `forma-mcp` is an optional future
mode. The adapter's value is inclusion in the unified DCC-MCP gateway,
`dccmcp` discovery, catalog, and Skills-over-MCP ecosystem alongside the other
hosts.
