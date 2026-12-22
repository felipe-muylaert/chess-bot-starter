"""Read a bot's public Lichess rating and say whether it can be trusted yet.

  python scripts/lichess_rating.py maia1
  python scripts/lichess_rating.py MyNameBot --json

Uses the public endpoint https://lichess.org/api/user/{username}: no account, no token.
Lichess calls a rating provisional while its deviation (rd) is 110 or more.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.request

SPEEDS = ("bullet", "blitz", "rapid", "classical")
PROVISIONAL_RD = 110


def summarize(user: dict) -> dict:
    rows = []
    for speed in SPEEDS:
        p = user.get("perfs", {}).get(speed)
        if not p or not p.get("games"):
            continue
        rating, rd = p["rating"], p["rd"]
        rows.append({"speed": speed, "rating": rating, "low": rating - 2 * rd, "high": rating + 2 * rd,
                     "rd": rd, "games": p["games"], "established": rd < PROVISIONAL_RD and not p.get("prov")})
    return {"username": user.get("username"), "is_bot": user.get("title") == "BOT", "ratings": rows}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("username")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]{2,30}", args.username):
        sys.exit("That is not a valid Lichess username.")
    req = urllib.request.Request(f"https://lichess.org/api/user/{args.username}",
                                 headers={"User-Agent": "chess-bot-starter", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            info = summarize(json.load(r))
    except urllib.error.HTTPError as e:
        sys.exit("No such Lichess user." if e.code == 404 else
                 f"Lichess answered HTTP {e.code}" + (": wait a minute before retrying." if e.code == 429 else "."))
    if args.json:
        print(json.dumps(info, indent=2))
        return
    print(f"{info['username']}: {'BOT account' if info['is_bot'] else 'NOT a BOT account'}")
    for r in info["ratings"]:
        verdict = "established" if r["established"] else "PROVISIONAL, keep playing"
        print(f"  {r['speed']:10s} {r['rating']}  [{r['low']}, {r['high']}]  {r['games']} rated games  {verdict}")
    if not info["ratings"]:
        print("  no rated games yet")


if __name__ == "__main__":
    main()
