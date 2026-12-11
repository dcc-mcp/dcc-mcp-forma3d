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
`dcc-mcp-sculta`. Install receipts also moved from `forma3d.json` to `sculta.json`
under `~/.dcc-mcp/receipts/` (or the path in `DCC_MCP_SCULTA_RECEIPT`).

To keep the existing installation in place, migrate the receipt **before**
running any other lifecycle command. `migrate` is the only operation that reads
the legacy receipt; `status` and `upgrade` only look at the current one and
report `receipt_missing` until migration has produced it. Migration validates
the receipt schema, identity and owner (`dcc_type`) and refuses a foreign or
malformed receipt:

```sh
dcc-mcp-sculta migrate --yes
dcc-mcp-sculta status --json
dcc-mcp-sculta upgrade --yes
```

The legacy receipt is found next to the current one with the name `forma3d.json`.
If the former adapter used `DCC_MCP_FORMA3D_RECEIPT` to point at a custom
location, copy that file to `forma3d.json` beside the new receipt first (or pass
the new location with `--receipt`, with the legacy file beside it):

```sh
# Only needed when the former receipt used a custom path or name:
cp /path/to/custom/legacy-receipt.json ~/.dcc-mcp/receipts/forma3d.json
dcc-mcp-sculta migrate --yes
```

If you prefer a clean separation instead of an in-place upgrade, uninstall the
former lifecycle first so its receipt is removed, then install this one:

```sh
python -m dcc_mcp_forma3d.doctor uninstall --yes   # removes the former receipt
python -m pip uninstall -y dcc-mcp-forma3d
python -m pip install dcc-mcp-sculta
dcc-mcp-sculta install --yes
```

Both paths preserve the ownership check: a receipt belonging to another host or
written by an unrecognised version is never accepted silently.
