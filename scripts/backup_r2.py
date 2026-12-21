#!/usr/bin/env python3
"""Download a verified local backup of the public R2 PoC archive."""
import argparse
import hashlib
import json
import os
import sys
import urllib.request
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from r2_storage import R2Client, load_config


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dest", default=os.path.expanduser("~/0daynews-pocs-backup"))
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()
    cfg = load_config()
    client = R2Client(cfg)
    if not client.configured or not client.public_base:
        print("R2 not configured or R2_PUBLIC_BASE_URL missing", file=sys.stderr)
        return 1
    keys = [k for k in client.list_objects("archive/pocs/") if not k.endswith("/")]
    dest = Path(args.dest)
    manifest = {}
    def one(key):
        target = dest / key
        target.parent.mkdir(parents=True, exist_ok=True)
        url = client.public_url(key)
        req = urllib.request.Request(url, headers={"User-Agent": "0dayNews backup"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = resp.read()
        if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() == hashlib.sha256(data).hexdigest():
            return key, len(data), "skip"
        target.write_bytes(data)
        return key, len(data), "download"
    counts = {"download": 0, "skip": 0, "fail": 0}
    total = 0
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
        for key, size, status in ex.map(one, keys):
            counts[status] += 1
            total += size
            manifest[key] = {"size": size, "sha256": hashlib.sha256((dest / key).read_bytes()).hexdigest()}
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "manifest.json").write_text(json.dumps({"objects": manifest, "count": len(manifest)}, ensure_ascii=False, indent=2) + "\n")
    print(f"Backup R2 in {dest}: {len(keys)} oggetti, {total/1024/1024:.1f} MB, {counts}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
