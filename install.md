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

## Upgrading from the former Forma adapter

The distribution and module were renamed from `dcc-mcp-forma3d` to
`dcc-mcp-sculta`. Install receipts also moved from `forma.json` to `sculta.json`
under `~/.dcc-mcp/receipts/` (or the path in `DCC_MCP_SCULTA_RECEIPT`).
`status` and `upgrade` read a legacy `forma.json` receipt as a fallback when no
`sculta.json` exists, so an existing installation can be inspected and
upgraded in place. The fallback still validates the receipt identity, schema
version and owner (`dcc_type`); a foreign or malformed receipt is refused.

To move the receipt permanently, upgrade once so the current receipt is
rewritten under the new name:

```sh
dcc-mcp-sculta upgrade --yes
dcc-mcp-sculta status --json
```

If you prefer a clean separation instead of an in-place upgrade, uninstall the
former adapter first, then install this one:

```sh
python -m pip uninstall -y dcc-mcp-forma3d
python -m pip install dcc-mcp-sculta
dcc-mcp-sculta install --yes
```

Both paths preserve the ownership check: a receipt belonging to another host or
written by an unrecognised version is never accepted silently.
