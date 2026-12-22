"""One command that says whether a bot is safe to measure and to put online.

  python scripts/validate_bot.py mybot
  python scripts/validate_bot.py mybot --bot-arg depth=3 --bot-time 0.5 --json

Checks: registered, legal moves on tricky positions, board left untouched, full games without a
crash, time budget respected in every move, plays through the UCI wrapper (what Lichess uses).
Exit code 0 = PASS, 1 = FAIL. This is about correctness, not strength: for strength use
run_match.py. Takes about a minute at the default settings.
"""
from __future__ import annotations

import argparse
import json
import random
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import chess  # noqa: E402

from bots import BOTS, make_bot, parse_bot_args  # noqa: E402
from run_match import play_game, random_opening  # noqa: E402

POSITIONS = {
    "start": chess.STARTING_FEN,
    "castling both sides": "r3k2r/pppq1ppp/2npbn2/2b1p3/2B1P3/2NPBN2/PPPQ1PPP/R3K2R w KQkq - 0 1",
    "must answer check": "rnbqkbnr/ppp2ppp/8/1B1pp3/4P3/8/PPPP1PPP/RNBQK1NR b KQkq - 1 3",
    "only one legal move": "k7/8/8/8/8/8/1r6/K6r w - - 0 1",
    "en passant": "rnbqkbnr/ppp1p1pp/8/3pPp2/8/8/PPPP1PPP/RNBQKBNR w KQkq f6 0 3",
    "promotion": "8/P6k/8/8/8/8/8/K7 w - - 0 1",
    "black promotes": "k7/8/8/8/8/8/p6K/8 b - - 0 1",
}


def check_positions(new_bot, budget):
    for label, fen in POSITIONS.items():
        bot, board = new_bot(), chess.Board(fen)
        bot.time_budget = budget
        before = (board.fen(), len(board.move_stack))
        move = bot.choose_move(board)
        if move not in chess.Board(fen).legal_moves:
            return False, f"illegal move {move} in '{label}' ({fen})"
        if (board.fen(), len(board.move_stack)) != before:
            return False, f"board modified in '{label}': undo every push, or search on board.copy()"
    return True, f"{len(POSITIONS)} positions"


def check_games(new_bot, budget, games, think):
    rng, score = random.Random(1), 0.0
    bot, rival = new_bot(), make_bot("random", seed=1)
    rival.name = "random (validator)"  # keeps the timings apart when validating "random" itself
    opening = []
    for i in range(games):
        if i % 2 == 0:
            opening = random_opening(rng, 4)
        white, black = (bot, rival) if i % 2 == 0 else (rival, bot)
        _, result = play_game(white, black, opening, 200, budget, think)
        won = {"1-0": 1.0, "0-1": 0.0}.get(result, 0.5)
        score += won if i % 2 == 0 else 1 - won
    return True, f"{games} games finished, scored {score:g}/{games} against random moves"


def check_time(name, budget, think):
    times = think.get(name, [])
    limit = budget * 1.25 + 0.05  # small overruns are absorbed by the UCI wrapper's safety margin
    worst = max(times)
    detail = f"slowest of {len(times)} moves: {1000 * worst:.0f} ms, budget {1000 * budget:.0f} ms"
    return worst <= limit, detail if worst <= limit else detail + ". Stop searching at self.time_budget"


def check_uci(name, bot_args, moves=6):
    cmd = [sys.executable, str(ROOT / "uci_engine.py"), "--bot", name]
    for a in bot_args:
        cmd += ["--bot-arg", a]
    board = chess.Board()
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        for _ in range(moves):
            line = "position startpos" + (" moves " + " ".join(m.uci() for m in board.move_stack) if board.move_stack else "")
            proc.stdin.write(f"{line}\ngo wtime 10000 btime 10000 winc 100 binc 100\n")
            proc.stdin.flush()
            answer = proc.stdout.readline().split()
            if len(answer) < 2 or answer[0] != "bestmove":
                proc.kill()
                return False, "no bestmove; " + proc.stderr.read().strip()[-300:]
            board.push_uci(answer[1])
        return True, f"{moves} moves played over UCI"
    finally:
        if proc.poll() is None:
            proc.kill()
        proc.wait()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("bot")
    ap.add_argument("--bot-arg", action="append", default=[], metavar="KEY=VALUE")
    ap.add_argument("--bot-time", type=float, default=0.2, help="seconds per move")
    ap.add_argument("--games", type=int, default=6)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if args.bot not in BOTS:
        sys.exit(f"FAIL: no bot named '{args.bot}'. Registered: {', '.join(BOTS)}. "
                 "The file must be in bots/, not start with '_', and set a unique name.")

    options, think = parse_bot_args(args.bot_arg), {}

    def new_bot():
        return make_bot(args.bot, seed=1, **options)

    steps = [
        ("legal moves, board untouched", lambda: check_positions(new_bot, args.bot_time)),
        ("full games", lambda: check_games(new_bot, args.bot_time, args.games, think)),
        ("time budget", lambda: check_time(args.bot, args.bot_time, think)),
        ("UCI wrapper", lambda: check_uci(args.bot, args.bot_arg)),
    ]
    rows = []
    for label, step in steps:
        if label == "time budget" and not think.get(args.bot):
            ok, detail = False, "no timings: the games did not run"
        else:
            try:
                ok, detail = step()
            except Exception as e:  # noqa: BLE001 - the bot's bug is the finding
                ok, detail = False, f"{type(e).__name__}: {e}"
        rows.append({"check": label, "ok": ok, "detail": detail})
        if not args.json:
            print(f"[{'PASS' if ok else 'FAIL'}] {label}: {detail}", flush=True)
    passed = all(r["ok"] for r in rows)
    if args.json:
        print(json.dumps({"bot": args.bot, "pass": passed, "checks": rows}, indent=2))
    else:
        print(f"\n{'PASS' if passed else 'FAIL'}: {args.bot}"
              + (". Next: measure strength with run_match.py (AGENTS.md, stage 4)" if passed else ""))
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
