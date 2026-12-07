# Install

## Prerequisites

- Python 3.7+ (supported through 3.13; Python 3.7 floor retained until 2026-12-31)
- An external Forma `0.4.x` CLI

Install Forma by either method:

- Zero-install npm build (cross-platform): `npx -y forma-3d --version`
- Native Rust build: clone the upstream Forma repository and run
  `cargo build --release`, then use the resulting `forma` binary.

This adapter never installs, bundles, or caches Forma itself.

## Install the adapter

```sh
python -m pip install dcc-mcp-forma3d
```

## Configure

```sh
export DCC_MCP_FORMA3D_EXECUTABLE=/path/to/forma
export DCC_MCP_FORMA3D_ALLOWED_ROOTS=/path/to/workspace:/another/root
```

On Windows, `DCC_MCP_FORMA3D_ALLOWED_ROOTS` entries are separated by `;`.

## Verify

```sh
dcc-mcp-forma3d doctor --json
```

The report names the exact Forma version found and whether it is inside the
verified compatibility matrix. A host outside the matrix is refused explicitly
and the report lists the supported ranges and a next step. `status`, `install`,
`verify`, `upgrade`, and `uninstall` share the same stable result envelope.
