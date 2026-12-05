"""Download the pinned Olist CSVs and prove they are the same bytes.

Stdlib only (urllib), no key, no account, no spend.
"""
from __future__ import annotations

import hashlib
import json
import urllib.request
from pathlib import Path

from .load import read_source_manifest

USER_AGENT = "margin-radar/0.1 (open data fetch)"


def download_file(url: str, destination: Path) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    digest = hashlib.sha256()
    destination.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(request, timeout=120) as response, open(destination, "wb") as handle:
        while True:
            chunk = response.read(1 << 20)
            if not chunk:
                break
            digest.update(chunk)
            handle.write(chunk)
    return digest.hexdigest()


def fetch(data_dir: Path, force: bool = False) -> list[dict]:
    """Download every file in data/source.json, skipping ones already correct."""
    data_dir = Path(data_dir)
    manifest_path = data_dir / "source.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"no source manifest at {manifest_path}")
    manifest = json.loads(manifest_path.read_text())
    results = []
    for entry in manifest["files"]:
        target = data_dir / entry["name"]
        if target.exists() and not force:
            actual = hashlib.sha256(target.read_bytes()).hexdigest()
            if actual == entry["sha256"]:
                results.append({"name": entry["name"], "status": "present", "sha256": actual})
                continue
        actual = download_file(entry["url"], target)
        status = "downloaded" if actual == entry["sha256"] else "HASH MISMATCH"
        results.append({"name": entry["name"], "status": status, "sha256": actual})
    return results
