#!/usr/bin/env python3
"""R-211 receipt-audit skeleton: fetch a public source's release asset,
compare the source's claimed sha256 digest against locally computed bytes hash,
and append a hash-chained verdict record.

Local dry-run mode uses plain HTTPS to the public registry API. In the Sprite, a
Sprites connector will replace the direct fetch (keys never land in
the Sprite); the audit/verdict logic stays identical.
"""
import hashlib, json, sys, urllib.request
from datetime import datetime, timezone
from pathlib import Path

PACKAGE = "idna"                  # public registry source under audit (PyPI)
LEDGER = Path(__file__).resolve().parent.parent / "runs" / "verdict-ledger.jsonl"

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "r211-receipt-audit/0.1"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()

def main():
    rel = json.loads(get(f"https://pypi.org/pypi/{PACKAGE}/json"))
    ver = rel["info"]["version"]
    asset = next(f for f in rel["releases"][ver] if f["filename"].endswith(".whl"))
    claimed = asset["digests"]["sha256"]
    blob = get(asset["url"])
    computed = hashlib.sha256(blob).hexdigest()
    verdict = "MATCH" if claimed and claimed == computed else ("UNVERIFIABLE" if not claimed else "MISMATCH")
    prev = ""
    if LEDGER.exists() and LEDGER.stat().st_size:
        prev = json.loads(LEDGER.read_text().strip().splitlines()[-1])["record_hash"]
    rec = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "source": f"pypi.org/project/{PACKAGE}",
        "release": ver,
        "asset": asset["filename"],
        "asset_bytes": len(blob),
        "claimed_sha256": claimed or None,
        "computed_sha256": computed,
        "verdict": verdict,
        "prev_hash": prev,
    }
    rec["record_hash"] = hashlib.sha256(
        json.dumps(rec, sort_keys=True).encode()).hexdigest()
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with LEDGER.open("a") as f:
        f.write(json.dumps(rec) + "\n")
    print(json.dumps(rec, indent=2))
    return 0 if verdict == "MATCH" else 1

if __name__ == "__main__":
    sys.exit(main())
