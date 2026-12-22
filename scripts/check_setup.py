"""Is this machine ready? Checks every requirement and prints the exact fix for what is missing.

  python scripts/check_setup.py           # readable report
  python scripts/check_setup.py --json    # same, for tools

Exit code 0 = ready, 1 = something REQUIRED is missing. Changes nothing, downloads nothing.
Standard library only, so it runs before anything is installed.
"""
from __future__ import annotations

import argparse
import importlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
INSTALL = "python -m pip install -r requirements.txt"


def talk_uci(cmd: list[str], script: str, timeout: float = 30) -> str:
    return subprocess.run(cmd, input=script, capture_output=True, text=True, timeout=timeout, cwd=ROOT).stdout


def check_python():
    v = sys.version_info
    return v >= (3, 10), f"{v.major}.{v.minor}.{v.micro} at {sys.executable}", "install Python 3.10+ (python.org)"


def check_venv():
    active = sys.prefix != sys.base_prefix
    return active, "active" if active else "not active (works, but a .venv keeps your system clean)", \
        "python -m venv .venv, then activate it (see AGENTS.md, stage 1)"


def check_module(name):
    try:
        return True, getattr(importlib.import_module(name), "__version__", "installed"), INSTALL
    except ImportError as e:
        return False, str(e), INSTALL


def check_bots():
    try:
        from bots import BOTS
        return True, ", ".join(BOTS), ""
    except Exception as e:  # noqa: BLE001 - any broken bot file must be reported, not crash this
        return False, f"{type(e).__name__}: {e}", "fix the file in bots/ named in the error"


def check_uci():
    try:
        out = talk_uci([sys.executable, "uci_engine.py", "--bot", "random"],
                       "uci\nisready\nposition startpos\ngo movetime 100\nquit\n")
        ok = "uciok" in out and "bestmove" in out
        return ok, "answers uci / isready / go" if ok else "no bestmove", "run: python uci_engine.py --bot random"
    except Exception as e:  # noqa: BLE001
        return False, f"{type(e).__name__}: {e}", "run: python uci_engine.py --bot random"


def check_stockfish():
    exe = ROOT / "engines" / ("stockfish.exe" if sys.platform == "win32" else "stockfish")
    fix = "python scripts/get_stockfish.py  (~80 MB download)"
    if not exe.exists():
        return False, f"not at engines/{exe.name}", fix
    try:
        out = talk_uci([str(exe)], "uci\nquit\n")
        name = next((line[8:] for line in out.splitlines() if line.startswith("id name")), "")
        return bool(name), name or "does not answer 'uci'", fix
    except Exception as e:  # noqa: BLE001
        return False, f"{type(e).__name__}: {e}", fix


# (name, required?, check). Optional ones only limit what you can do.
CHECKS = [
    ("python >= 3.10", True, check_python),
    ("virtual environment", False, check_venv),
    ("python-chess", True, lambda: check_module("chess")),
    ("pytest", True, lambda: check_module("pytest")),
    ("bots load", True, check_bots),
    ("UCI wrapper", True, check_uci),
    ("stockfish (for Elo estimates)", False, check_stockfish),
]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    rows = []
    for name, required, check in CHECKS:
        if name in ("bots load", "UCI wrapper") and any(
                r["check"] == "python-chess" and r["status"] == "MISSING" for r in rows):
            ok, detail, fix = False, "needs python-chess (see above)", INSTALL
        else:
            ok, detail, fix = check()
        rows.append({"check": name, "status": "OK" if ok else "MISSING" if required else "OPTIONAL",
                     "detail": detail, "fix": None if ok else fix})
    ready = not any(r["status"] == "MISSING" for r in rows)
    if args.json:
        print(json.dumps({"ready": ready, "checks": rows}, indent=2))
    else:
        for r in rows:
            print(f"[{r['status']:8s}] {r['check']}: {r['detail']}")
            if r["fix"]:
                print(f"{'':11s}fix: {r['fix']}")
        print("\nREADY: next, python -m pytest -q" if ready else "\nNOT READY: apply the fixes above, top to bottom")
    sys.exit(0 if ready else 1)


if __name__ == "__main__":
    main()
