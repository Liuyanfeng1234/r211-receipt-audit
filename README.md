# Receipt Audit — a personal agent on a Fly.io Sprite

Built during Fly.io Hack-mas 2026.

Receipt Audit lives on a Fly.io Sprite and verifies public release
artifacts against their declared SHA-256 digests. Each check appends a
verdict record to a hash-chained ledger (`prev_hash` → `record_hash`),
so every conclusion can be recomputed later from the ledger alone.

All external calls go through a **Sprites GitHub connector**: the Sprite
calls `http://sprite.internal/v1/gateway/github/<connection-id>/...`
with the same paths as `api.github.com`, and the gateway injects the
credential. No token file ever exists inside the Sprite.

## How a run works

1. Read the latest release of a public repo (default: `superfly/flyctl`)
   through the connector gateway.
2. Take the API-declared `sha256:` digest of the checksums asset.
3. Download the asset bytes through the same gateway and hash them.
4. Verdict: `MATCH` / `MISMATCH`, appended to the hash-chained ledger.

## Verified runs (inside the Sprite, via the GitHub connector)

- 2026-12-26 — flyctl v0.5.42 checksums (595 bytes):
  claimed = computed SHA-256
  `e85148affad95e874599f1ee0a92396c134cdba6651b6d3dc177d42d40ae79b7`,
  verdict `MATCH`, ledger record hash
  `3e26578f3ac35303ea217d9b46f5dc68710fc3a36208e299d1c839f4fd10345b`.
- 2026-12-31 — flyctl v0.5.45 checksums (595 bytes):
  claimed = computed SHA-256
  `77d0b2e15f00c28054d651cfa4dcaa0584d97d1373757c0261ba21f526cc5ae9`,
  verdict `MATCH`, ledger record hash
  `d764aacc96014b87d7b7ada3624c84dc83a9cd9ef068a26722b328a63cb4efea`,
  chained from the 2026-12-26 record.

Full logs and the complete ledger (including the initial PyPI-mode run)
are in `runs/`. Every record hash recomputes from the record body, and
each record points at its predecessor.

A PyPI-registry variant (`src/receipt_audit.py`) applies the same audit
logic to package wheels.

## Run it

Set `SPRITES_GITHUB_GATEWAY` to your connector gateway base URL inside
the Sprite, then:

```bash
python3 src/receipt_audit_github.py
```
