#!/usr/bin/env python3
"""R-211 receipt-audit, GitHub-connector mode: inside the Sprite, call the
GitHub API through the Sprites connector gateway (credentials stay in the
gateway; the Sprite never sees a token), fetch a release asset's
API-declared sha256 digest, download the asset bytes through the same
gateway, compute the hash locally, and append a hash-chained verdict
record. Audit logic identical to the PyPI skeleton; only the transport
and source differ.
"""
import hashlib, json, os, sys, urllib.request
from datetime import datetime, timezone
from pathlib import Path

GATEWAY = os.environ.get("SPRITES_GITHUB_GATEWAY", "")
if not GATEWAY:
    sys.exit("SPRITES_GITHUB_GATEWAY is not set: point it at your Sprites "
             "GitHub connector gateway base URL inside the Sprite.")
REPO = "superfly/flyctl"          # public source under audit (GitHub releases)
LEDGER = Path(__file__).resolve().parent.parent / "runs" / "verdict-ledger.jsonl"

def get(url, accept=None):
    headers = {"User-Agent": "r211-receipt-audit/0.2"}
    if accept:
        headers["Accept"] = accept
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()

def main():
    me = json.loads(get(f"{GATEWAY}/user"))
    rel = json.loads(get(f"{GATEWAY}/repos/{REPO}/releases/latest"))
    ver = rel["tag_name"]
    asset = next(a for a in rel["assets"]
                 if a["name"].endswith("checksums.txt") and a.get("digest"))
    claimed = asset["digest"].split(":", 1)[1]  # "sha256:<hex>"
    blob = get(f"{GATEWAY}/repos/{REPO}/releases/assets/{asset['id']}",
               accept="application/octet-stream")
    computed = hashlib.sha256(blob).hexdigest()
    verdict = "MATCH" if claimed == computed else "MISMATCH"
    prev = ""
    if LEDGER.exists() and LEDGER.stat().st_size:
        prev = json.loads(LEDGER.read_text().strip().splitlines()[-1])["record_hash"]
    rec = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "source": f"github.com/{REPO}",
        "release": ver,
        "asset": asset["name"],
        "asset_bytes": len(blob),
        "claimed_sha256": claimed,
        "computed_sha256": computed,
        "verdict": verdict,
        "via": "sprites-connector:github",
        "connector_account": me.get("login"),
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
