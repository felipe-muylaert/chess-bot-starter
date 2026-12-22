"""Checks every registered bot automatically. Run:  python -m pytest -q

A new bot in bots/ is picked up by these tests with no extra work: it must
return legal moves, leave the board untouched, and respect a time budget.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

import chess
import pytest

from bots import BOTS, make_bot, parse_bot_args
from bots.base import Bot
from run_match import elo_from_score

ROOT = Path(__file__).resolve().parent.parent

POSITIONS = {
    "start": chess.STARTING_FEN,
    "middlegame": "r1bq1rk1/pp2bppp/2n1pn2/3p4/2PP4/2N1PN2/PP3PPP/R2QKB1R w KQ - 0 9",
    "in_check": "rnbqkbnr/ppp2ppp/8/1B1pp3/4P3/8/PPPP1PPP/RNBQK1NR b KQkq - 1 3",
    "one_legal_move": "k7/8/8/8/8/8/1r6/K6r w - - 0 1",
    "endgame": "8/5k2/8/3K4/8/8/4P3/8 w - - 0 1",
    "promotion": "8/P6k/8/8/8/8/8/K7 w - - 0 1",
}


@pytest.mark.parametrize("bot_name", list(BOTS))
@pytest.mark.parametrize("pos", list(POSITIONS))
def test_bot_returns_legal_move_and_leaves_board_alone(bot_name, pos):
    bot = make_bot(bot_name, seed=1)
    bot.time_budget = 0.5
    board = chess.Board(POSITIONS[pos])
    before = (board.fen(), len(board.move_stack))
    move = bot.choose_move(board)
    assert isinstance(move, chess.Move), f"{bot_name} returned {move!r}"
    assert move in board.legal_moves, f"{bot_name} played illegal {move} in {pos}"
    assert (board.fen(), len(board.move_stack)) == before, f"{bot_name} modified the board"


@pytest.mark.parametrize("bot_name", list(BOTS))
def test_bot_respects_time_budget(bot_name):
    bot = make_bot(bot_name, seed=1)
    bot.time_budget = 0.3
    t0 = time.perf_counter()
    bot.choose_move(chess.Board(POSITIONS["middlegame"]))
    assert time.perf_counter() - t0 < 2.0, f"{bot_name} ignored a 0.3 s budget"


@pytest.mark.parametrize("bot_name", ["greedy", "alphabeta"])
def test_finds_mate_in_one(bot_name):
    board = chess.Board("6k1/5ppp/8/8/8/8/5PPP/3R2K1 w - - 0 1")
    assert make_bot(bot_name, seed=1).choose_move(board) == chess.Move.from_uci("d1d8")


@pytest.mark.parametrize("bot_name", ["greedy", "alphabeta"])
def test_takes_hanging_queen(bot_name):
    board = chess.Board("4k3/8/8/3q4/8/8/8/3RK3 w - - 0 1")
    assert make_bot(bot_name, seed=1).choose_move(board) == chess.Move.from_uci("d1d5")


def test_parse_bot_args():
    assert parse_bot_args(["depth=3", "x=0.5", "flag=true", "path=a=b"]) == \
        {"depth": 3, "x": 0.5, "flag": True, "path": "a=b"}
    assert parse_bot_args("depth=2 name=foo") == {"depth": 2, "name": "foo"}


def test_elo_formula():
    assert elo_from_score(0.5) == pytest.approx(0)
    assert elo_from_score(0.76) == pytest.approx(200, abs=3)


def test_uci_engine_answers():
    commands = "uci\nisready\nsetoption name BotArgs value depth=2\nposition startpos moves e2e4\ngo wtime 10000 btime 10000\nquit\n"
    out = subprocess.run([sys.executable, str(ROOT / "uci_engine.py"), "--bot", "alphabeta"],
                         input=commands, capture_output=True, text=True, timeout=60).stdout
    assert "uciok" in out and "readyok" in out
    best = [line for line in out.splitlines() if line.startswith("bestmove")]
    assert best, out
    board = chess.Board()
    board.push_uci("e2e4")
    assert chess.Move.from_uci(best[0].split()[1]) in board.legal_moves


def run_script(*args):
    return subprocess.run([sys.executable, *args], cwd=ROOT, capture_output=True, text=True, timeout=120)


def test_check_setup_reports_ready():
    result = run_script("scripts/check_setup.py", "--json")
    report = json.loads(result.stdout)
    assert result.returncode == 0 and report["ready"], result.stdout


def test_validate_bot_passes_a_good_bot_and_rejects_an_unknown_one():
    good = run_script("scripts/validate_bot.py", "greedy", "--games", "2", "--json")
    assert good.returncode == 0 and json.loads(good.stdout)["pass"], good.stdout + good.stderr
    assert run_script("scripts/validate_bot.py", "no_such_bot").returncode == 1


def test_validator_catches_illegal_moves_board_changes_and_slow_moves():
    sys.path.insert(0, str(ROOT / "scripts"))
    from validate_bot import check_positions, check_time

    class Illegal(Bot):
        def choose_move(self, board):
            return chess.Move.from_uci("a1a1")

    class Messy(Bot):
        def choose_move(self, board):
            move = next(iter(board.legal_moves))
            board.push(move)
            return move

    assert "illegal" in check_positions(Illegal, 0.1)[1]
    assert "board modified" in check_positions(Messy, 0.1)[1]
    assert check_time("x", 0.2, {"x": [0.1, 0.2]})[0] and not check_time("x", 0.2, {"x": [0.1, 0.9]})[0]


def test_lichess_rating_knows_what_is_provisional():
    sys.path.insert(0, str(ROOT / "scripts"))
    from lichess_rating import summarize

    perf = {"games": 5, "rating": 2400, "rd": 200, "prog": 0, "prov": True}
    info = summarize({"username": "b", "title": "BOT", "perfs": {
        "blitz": perf, "rapid": {"games": 80, "rating": 1500, "rd": 60, "prog": 0},
        "bullet": {"games": 0, "rating": 3000, "rd": 500, "prog": 0, "prov": True}}})
    assert [(r["speed"], r["established"]) for r in info["ratings"]] == [("blitz", False), ("rapid", True)]
