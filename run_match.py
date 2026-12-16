"""Play a match between your bot and Stockfish (at limited strength) or another
bot, and estimate the Elo difference with a 95% interval.

Examples
--------
  python run_match.py --list
  python run_match.py --bot greedy --opponent random --games 20
  python run_match.py --bot alphabeta --bot-time 0.5 --opponent stockfish --elo 1320 1500 --games 40
  python run_match.py --bot alphabeta --bot-arg depth=2 --opponent greedy --games 20

Games are played in pairs: the same random opening twice with colours swapped,
which cancels most of the luck of the opening. The output is a W/D/L count, an
Elo difference with a 95% interval and, against Stockfish, a rough "performance
rating" (Stockfish's UCI_Elo + the difference).
"""
from __future__ import annotations

import argparse
import math
import random
import statistics
import sys
import time
from datetime import date
from pathlib import Path

import chess
import chess.engine
import chess.pgn

from bots import BOTS, make_bot, parse_bot_args

ROOT = Path(__file__).resolve().parent
DEFAULT_STOCKFISH = ROOT / "engines" / ("stockfish.exe" if sys.platform == "win32" else "stockfish")


# ------------------------------------------------------------------ statistics
def elo_from_score(score: float) -> float:
    score = min(max(score, 1e-3), 1 - 1e-3)
    return -400 * math.log10(1 / score - 1)


def elo_interval(results: list[float]) -> tuple[float, float, float]:
    """Elo difference and 95% interval from per-game scores (1 / 0.5 / 0)."""
    n = len(results)
    mean = sum(results) / n
    sd = statistics.pstdev(results) if n > 1 else 0.5
    half = 1.96 * sd / math.sqrt(n)
    return elo_from_score(mean), elo_from_score(mean - half), elo_from_score(mean + half)


# ------------------------------------------------------------------- players
class StockfishPlayer:
    """Stockfish behind the same choose_move() interface as a bot."""

    def __init__(self, path: Path, elo: int | None, movetime: float, skill: int | None = None):
        path = Path(path)
        if not path.is_absolute():
            path = ROOT / path
        if not path.exists():
            sys.exit(f"Stockfish not found at {path}\nRun:  python scripts/get_stockfish.py")
        self.engine = chess.engine.SimpleEngine.popen_uci(str(path))
        opts = {"Threads": 1, "Hash": 64}
        if elo is not None:
            opts.update({"UCI_LimitStrength": True, "UCI_Elo": elo})
        if skill is not None:
            opts["Skill Level"] = skill
        self.engine.configure({k: v for k, v in opts.items() if k in self.engine.options})
        self.limit = chess.engine.Limit(time=movetime)
        self.name = f"stockfish-elo{elo}" if elo else (f"stockfish-skill{skill}" if skill is not None else "stockfish")
        self.time_budget = None

    def new_game(self):
        pass

    def choose_move(self, board):
        return self.engine.play(board, self.limit).move

    def report(self):
        return None

    def close(self):
        self.engine.quit()


# ---------------------------------------------------------------------- games
def random_opening(rng: random.Random, plies: int) -> list[chess.Move]:
    board, moves = chess.Board(), []
    for _ in range(plies):
        legal = list(board.legal_moves)
        if not legal:
            break
        move = rng.choice(legal)
        moves.append(move)
        board.push(move)
    return moves


def play_game(white, black, opening, max_plies, bot_time, think):
    board = chess.Board()
    for move in opening:
        board.push(move)
    white.new_game()
    black.new_game()
    while not board.is_game_over(claim_draw=True) and board.ply() < max_plies:
        player = white if board.turn == chess.WHITE else black
        player.time_budget = bot_time
        t0 = time.perf_counter()
        move = player.choose_move(board.copy())  # a copy: a buggy bot can't corrupt the game
        think.setdefault(player.name, []).append(time.perf_counter() - t0)
        if move not in board.legal_moves:
            raise RuntimeError(f"{player.name} returned illegal move {move} in position {board.fen()}")
        board.push(move)
    result = board.result(claim_draw=True)
    return board, ("1/2-1/2" if result == "*" else result)  # "*" = stopped at max_plies


def save_pgn(path: Path, board, white, black, result, rnd):
    game = chess.pgn.Game.from_board(board)
    game.headers.update({"Event": "local match", "Date": date.today().strftime("%Y.%m.%d"),
                         "Round": str(rnd), "White": white, "Black": black, "Result": result})
    with open(path, "a", encoding="utf-8") as f:
        print(game, file=f, end="\n\n")


def run_series(bot, opponent, args, rng, pgn_out):
    results, wdl, think = [], [0, 0, 0], {}
    opening = []
    for i in range(args.games):
        if i % 2 == 0:
            opening = random_opening(rng, args.opening_plies)
        bot_white = i % 2 == 0
        white, black = (bot, opponent) if bot_white else (opponent, bot)
        board, result = play_game(white, black, opening, args.max_plies, args.bot_time, think)
        score = {"1-0": 1.0, "0-1": 0.0}.get(result, 0.5)
        score = score if bot_white else 1 - score
        results.append(score)
        wdl[0 if score == 1 else 2 if score == 0 else 1] += 1
        if not args.quiet:
            print(f"  game {i + 1:3d}: {bot.name} as {'White' if bot_white else 'Black'}  "
                  f"{result:8s} ({board.ply()} plies)")
        if pgn_out:
            save_pgn(pgn_out, board, white.name, black.name, result, i + 1)
    return results, wdl, think


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--list", action="store_true", help="list available bots and exit")
    ap.add_argument("--bot", default="greedy", help="your bot (see --list)")
    ap.add_argument("--bot-arg", action="append", default=[], metavar="KEY=VALUE",
                    help="option passed to your bot, repeatable (e.g. --bot-arg depth=3)")
    ap.add_argument("--bot-time", type=float, default=None,
                    help="seconds per move given to bots as time_budget (default: none)")
    ap.add_argument("--opponent", default="random", help="'stockfish' or a bot name")
    ap.add_argument("--opponent-arg", action="append", default=[], metavar="KEY=VALUE")
    ap.add_argument("--stockfish", default=str(DEFAULT_STOCKFISH), help="path to the Stockfish binary")
    ap.add_argument("--elo", type=int, nargs="+", default=[1320],
                    help="Stockfish UCI_Elo level(s), 1320..3190 (one series per level)")
    ap.add_argument("--skill", type=int, nargs="+", default=None,
                    help="use Stockfish 'Skill Level' 0..20 instead of --elo (goes below 1320)")
    ap.add_argument("--movetime", type=float, default=0.1, help="Stockfish seconds per move")
    ap.add_argument("--games", type=int, default=20, help="games per level (even number)")
    ap.add_argument("--opening-plies", type=int, default=4, help="random plies before play starts")
    ap.add_argument("--max-plies", type=int, default=300, help="count as a draw after this many plies")
    ap.add_argument("--pgn-out", default=str(ROOT / "results" / "games.pgn"), help="'none' to skip")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--quiet", action="store_true", help="only print the summary")
    args = ap.parse_args()

    if args.list:
        for name, cls in BOTS.items():
            doc = (sys.modules[cls.__module__].__doc__ or "").strip().splitlines()
            print(f"  {name:12s} {doc[0] if doc else ''}")
        return

    rng = random.Random(args.seed)
    bot = make_bot(args.bot, seed=args.seed, **parse_bot_args(args.bot_arg))
    pgn_out = None if args.pgn_out.lower() == "none" else Path(args.pgn_out)
    if pgn_out:
        pgn_out.parent.mkdir(parents=True, exist_ok=True)

    if args.opponent == "stockfish":
        levels = [("skill", s) for s in args.skill] if args.skill else [("elo", e) for e in args.elo]
    else:
        levels = [(None, None)]

    summary = []
    for kind, level in levels:
        if args.opponent == "stockfish":
            opponent = StockfishPlayer(args.stockfish, level if kind == "elo" else None,
                                       args.movetime, level if kind == "skill" else None)
        else:
            opponent = make_bot(args.opponent, seed=args.seed + 1, **parse_bot_args(args.opponent_arg))
            if opponent.name == bot.name:
                opponent.name += "-2"
        print(f"\n{bot.name} vs {opponent.name}: {args.games} games")
        try:
            results, wdl, think = run_series(bot, opponent, args, rng, pgn_out)
        finally:
            if hasattr(opponent, "close"):
                opponent.close()
        diff, lo, hi = elo_interval(results)
        score = sum(results) / len(results)
        line = (f"{opponent.name:20s} W/D/L {wdl[0]}/{wdl[1]}/{wdl[2]}  score {score:.2f}  "
                f"Elo diff {diff:+.0f} [{lo:+.0f}, {hi:+.0f}]")
        if kind == "elo" and 0 < score < 1:
            line += f"  -> your bot ~{level + diff:.0f} [{level + lo:.0f}, {level + hi:.0f}]"
        elif score in (0, 1):
            line += "  (all wins/losses: pick an opponent closer to your level)"
        times = think.get(bot.name, [0])
        line += f"  | {1000 * statistics.mean(times):.0f} ms/move avg, {1000 * max(times):.0f} max"
        summary.append(line)

    print("\n=== summary ===")
    print("\n".join(summary))
    if bot.report():
        print(bot.report())
    print("Intervals are wide with few games: ~200 games per level gets you about +-50 Elo.")
    if pgn_out:
        print(f"Games saved to {pgn_out} (open in any chess GUI or paste into lichess.org/paste)")


if __name__ == "__main__":
    main()
