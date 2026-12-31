#!/usr/bin/env python3
"""Resolve the latest CrealityPrint Linux x86_64 AppImage release and pin it in the manifest.

Runs on GitHub Actions (GITHUB_TOKEN available) or locally (unauthenticated API,
lower rate limit). Tracks GitHub releases including pre-releases, matching the
behaviour of the FlatPark packaging this repo was initially based on: Creality
publishes finished Linux builds as pre-releases before promoting them.
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import re
import sys
import urllib.request

UPSTREAM = "CrealityOfficial/CrealityPrint"
MANIFEST = pathlib.Path("flatpak/io.github.crealityofficial.CrealityPrint.yml")
VERSION_FILE = pathlib.Path("VERSION")

HEADERS = {
    "Accept": "application/vnd.github+json",
    "User-Agent": "crealityprint-flatpak-updater",
}
token = os.environ.get("GITHUB_TOKEN")
if token:
    HEADERS["Authorization"] = f"Bearer {token}"


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=120) as resp:
        return resp.read()


def main() -> int:
    releases = json.loads(fetch(f"https://api.github.com/repos/{UPSTREAM}/releases?per_page=30"))

    candidates = []
    for rel in releases:
        if rel.get("draft"):
            continue
        tag = rel.get("tag_name", "").lstrip("vV")
        if not re.fullmatch(r"\d+(?:\.\d+)*", tag):
            continue
        candidates.append((tuple(int(p) for p in tag.split(".")), rel))
    if not candidates:
        print("No versioned CrealityPrint release found", file=sys.stderr)
        return 1

    _, rel = max(candidates, key=lambda item: item[0])
    tag = rel["tag_name"].lstrip("vV")

    assets = []
    for asset in rel.get("assets", []):
        m = re.fullmatch(
            r"CrealityPrint-V(\d+(?:\.\d+)+)-x86_64-Release\.AppImage", asset["name"]
        )
        if not m:
            continue
        version = m.group(1)
        if not version.startswith(tag + "."):
            continue
        build = int(version.rsplit(".", 1)[1])
        assets.append((build, version, asset))
    if not assets:
        print(
            f"{rel['tag_name']} has no CrealityPrint-V{tag}.<build>-x86_64-Release.AppImage "
            "(not uploaded yet or renamed)",
            file=sys.stderr,
        )
        return 1

    _, version, asset = max(assets, key=lambda item: item[0])
    url = asset["browser_download_url"]
    size = int(asset["size"])

    digest = asset.get("digest") or ""
    if digest.startswith("sha256:"):
        sha256 = digest.split(":", 1)[1]
    else:
        print("No GitHub asset digest; downloading AppImage to hash it", file=sys.stderr)
        h = hashlib.sha256()
        req = urllib.request.Request(url, headers={"User-Agent": "crealityprint-flatpak-updater"})
        with urllib.request.urlopen(req, timeout=900) as resp:
            for chunk in iter(lambda: resp.read(1 << 20), b""):
                h.update(chunk)
        sha256 = h.hexdigest()

    block = (
        "# BEGIN MANAGED EXTRA-DATA\n"
        "      - type: extra-data\n"
        "        filename: crealityprint.AppImage\n"
        "        only-arches:\n"
        "          - x86_64\n"
        f"        url: {url}\n"
        f"        sha256: {sha256}\n"
        f"        size: {size}\n"
        "      # END MANAGED EXTRA-DATA"
    )
    text = MANIFEST.read_text()
    new_text, count = re.subn(
        r"^[ \t]*# BEGIN MANAGED EXTRA-DATA\n.*?^[ \t]*# END MANAGED EXTRA-DATA",
        block,
        text,
        flags=re.S | re.M,
    )
    if count != 1:
        print("Managed extra-data block not found exactly once", file=sys.stderr)
        return 1
    if new_text != text:
        MANIFEST.write_text(new_text)

    published = (rel.get("published_at") or "")[:10]
    version_line = f"{version} (released {published})\n"
    if not VERSION_FILE.exists() or VERSION_FILE.read_text() != version_line:
        VERSION_FILE.write_text(version_line)

    print(f"Resolved CrealityPrint {version} ({published})")
    print(f"url={url}")
    print(f"sha256={sha256} size={size}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
