"""Download the official Stockfish release for this OS into engines/.

  python scripts/get_stockfish.py            # latest release
  python scripts/get_stockfish.py --tag sf_19

Source: https://github.com/official-stockfish/Stockfish/releases (GPL-3.0).
Uses the "universal" builds, which pick the fastest instruction set your CPU
supports at runtime. Standard library only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import shutil
import stat
import sys
import tarfile
import tempfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API = "https://api.github.com/repos/official-stockfish/Stockfish/releases"
HEADERS = {"User-Agent": "chess-bot-starter", "Accept": "application/vnd.github+json"}


def wanted_tokens() -> tuple[str, str]:
    system = {"win32": "windows", "darwin": "macos"}.get(sys.platform, "linux")
    machine = platform.machine().lower()
    if system == "macos":
        return system, "universal"
    arch = "arm64" if machine in ("arm64", "aarch64") else "x86-64"
    return system, arch


def pick_asset(assets: list[dict]) -> dict:
    system, arch = wanted_tokens()
    cands = [a for a in assets if system in a["name"] and arch in a["name"]]
    cands.sort(key=lambda a: ("universal" not in a["name"], a["name"]))
    if not cands:
        names = "\n  ".join(a["name"] for a in assets)
        sys.exit(f"No Stockfish build found for {system}/{arch}. Assets:\n  {names}\n"
                 "Download one manually into engines/ (see README).")
    return cands[0]


def fetch(url: str, dest: Path | None = None):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=60) as resp:
        if dest is None:
            return resp.read()
        with open(dest, "wb") as f:
            shutil.copyfileobj(resp, f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", help="release tag, e.g. sf_19 (default: latest)")
    args = ap.parse_args()

    url = f"{API}/tags/{args.tag}" if args.tag else f"{API}/latest"
    release = json.loads(fetch(url))
    asset = pick_asset(release["assets"])
    print(f"Stockfish {release['tag_name']}: {asset['name']} ({asset['size'] / 1e6:.0f} MB)")

    engines = ROOT / "engines"
    engines.mkdir(exist_ok=True)
    exe_name = "stockfish.exe" if sys.platform == "win32" else "stockfish"

    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / asset["name"]
        fetch(asset["browser_download_url"], archive)
        print("sha256", hashlib.sha256(archive.read_bytes()).hexdigest())
        out = Path(tmp) / "x"
        if asset["name"].endswith(".zip"):
            with zipfile.ZipFile(archive) as z:
                z.extractall(out)
        else:
            with tarfile.open(archive) as t:
                try:
                    t.extractall(out, filter="data")
                except TypeError:  # Python without extraction filters
                    t.extractall(out)
        binaries = [p for p in out.rglob("stockfish*") if p.is_file()
                    and p.suffix in ("", ".exe") and p.stat().st_size > 1_000_000]
        if not binaries:
            sys.exit("Could not find the Stockfish binary inside the archive.")
        binary = max(binaries, key=lambda p: p.stat().st_size)
        target = engines / exe_name
        shutil.copy2(binary, target)
        target.chmod(target.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        for lic in out.rglob("Copying.txt"):
            shutil.copy2(lic, engines / "STOCKFISH_LICENSE_GPL3.txt")
            break

    print(f"Installed {target}")
    print("Try:  python run_match.py --bot greedy --opponent stockfish --skill 0 --games 10")


if __name__ == "__main__":
    main()
