"""Run any bot as a UCI chess engine (talks over stdin/stdout).

UCI is the standard engine protocol, so this lets your bot play in:
  * chess GUIs (Cute Chess, Arena, BanksiaGUI, En Croissant ...)
  * engine-vs-engine testers (fastchess, cutechess-cli)
  * lichess-bot, to play online (see docs/lichess.md)

  python uci_engine.py --bot alphabeta --bot-arg max_depth=20

Tools that need a single executable can use the wrappers `uci_engine.bat`
(Windows) or `uci_engine.sh` (macOS/Linux). The bot can also be picked with
UCI options, which is handy in GUIs and lichess-bot:
  setoption name Bot value alphabeta
  setoption name BotArgs value depth=4

Time: the clock from `go wtime/btime/winc/binc` (or `go movetime`) is turned
into bot.time_budget = time_left/30 + 0.8*increment, capped to keep a safety
margin. Bots that ignore time_budget may lose on time in fast games.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import chess  # noqa: E402

from bots import BOTS, make_bot, parse_bot_args  # noqa: E402


def time_budget(board: chess.Board, tokens: list[str]) -> float | None:
    args = {}
    for i, tok in enumerate(tokens):
        if tok in ("wtime", "btime", "winc", "binc", "movetime") and i + 1 < len(tokens):
            args[tok] = int(tokens[i + 1]) / 1000
    if "movetime" in args:
        return max(0.01, args["movetime"] - 0.05)
    left = args.get("wtime" if board.turn == chess.WHITE else "btime")
    if left is None:
        return None  # "go infinite" / "go depth N": no clock
    inc = args.get("winc" if board.turn == chess.WHITE else "binc", 0.0)
    return max(0.01, min(left / 30 + 0.8 * inc, left / 4 - 0.05))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bot", default="alphabeta", choices=sorted(BOTS))
    ap.add_argument("--bot-arg", action="append", default=[], metavar="KEY=VALUE")
    args = ap.parse_args()

    bot_name, bot_args = args.bot, " ".join(args.bot_arg)
    bot = make_bot(bot_name, **parse_bot_args(bot_args))
    board = chess.Board()

    def send(line: str):
        sys.stdout.write(line + "\n")
        sys.stdout.flush()

    for raw in sys.stdin:
        tokens = raw.strip().split()
        if not tokens:
            continue
        cmd = tokens[0]
        if cmd == "uci":
            send(f"id name {bot.name} (chess-bot-starter)")
            send("id author chess-bot-starter")
            send(f"option name Bot type combo default {bot_name} " + " ".join(f"var {n}" for n in BOTS))
            send(f"option name BotArgs type string default {bot_args or '<empty>'}")
            send("uciok")
        elif cmd == "isready":
            send("readyok")
        elif cmd == "setoption" and "name" in tokens:
            rest = " ".join(tokens[tokens.index("name") + 1:])
            name, _, value = rest.partition(" value ")
            if name.strip().lower() == "bot" and value.strip() in BOTS:
                bot_name = value.strip()
            elif name.strip().lower() == "botargs":
                bot_args = "" if value.strip() == "<empty>" else value.strip()
            bot = make_bot(bot_name, **parse_bot_args(bot_args))
        elif cmd == "ucinewgame":
            board = chess.Board()
            bot.new_game()
        elif cmd == "position":
            if len(tokens) > 1 and tokens[1] == "startpos":
                board, rest = chess.Board(), tokens[2:]
            elif len(tokens) > 1 and tokens[1] == "fen":
                end = tokens.index("moves") if "moves" in tokens else len(tokens)
                board, rest = chess.Board(" ".join(tokens[2:end])), tokens[end:]
            else:
                continue
            if rest and rest[0] == "moves":
                for uci in rest[1:]:
                    board.push_uci(uci)
        elif cmd == "go":
            bot.time_budget = time_budget(board, tokens[1:])
            move = bot.choose_move(board.copy())
            send(f"bestmove {move.uci()}")
        elif cmd == "quit":
            break
        # "stop", "ponderhit", "debug": ignored (search is synchronous)


if __name__ == "__main__":
    main()
