# Install

## Prerequisites

- Python 3.7+ (supported through 3.13; Python 3.7 floor retained until 2026-12-31)
- An external Sculta `0.4.x` CLI

Install Sculta by either method:

- Zero-install npm build (cross-platform): `npx -y sculta-3d --version`
- Native Rust build: clone the upstream Sculta repository and run
  `cargo build --release`, then use the resulting `sculta` binary.

This adapter never installs, bundles, or caches Sculta itself.

## Install the adapter

```sh
python -m pip install dcc-mcp-sculta
```

## Configure

```sh
export DCC_MCP_SCULTA_EXECUTABLE=/path/to/sculta
export DCC_MCP_SCULTA_ALLOWED_ROOTS=/path/to/workspace:/another/root
```

On Windows, `DCC_MCP_SCULTA_ALLOWED_ROOTS` entries are separated by `;`.

## Verify

```sh
dcc-mcp-sculta doctor --json
```

The report names the exact Sculta version found and whether it is inside the
verified compatibility matrix. A host outside the matrix is refused explicitly
and the report lists the supported ranges and a next step. `status`, `install`,
`verify`, `upgrade`, and `uninstall` share the same stable result envelope.
