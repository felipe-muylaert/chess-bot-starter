"""The one contract every bot follows.

A bot is a class that subclasses `Bot`, sets a unique `name`, and implements

    choose_move(self, board: chess.Board) -> chess.Move

That's it. The match runner, the UCI wrapper (chess GUIs, fastchess,
lichess-bot) and the tests all talk to bots only through this class.
"""
from __future__ import annotations

import chess


class Bot:
    #: Unique, lowercase, no spaces. This is what you type on the command line.
    name: str = ""

    def __init__(self, seed: int | None = None, **options):
        """`seed` makes random choices reproducible. Any other keyword options
        come from the command line (`--bot-arg depth=3`) or the UCI `BotArgs`
        option, already converted to int/float/bool when they look like one."""
        self.seed = seed
        self.options = options
        #: Seconds the bot may spend on the current move, or None if unlimited.
        #: Set by the harness before each call to choose_move. Optional to honour,
        #: but online games are played on a clock, so good bots respect it.
        self.time_budget: float | None = None

    def new_game(self) -> None:
        """Called before every game. Reset per-game state (caches, counters) here."""

    def choose_move(self, board: chess.Board) -> chess.Move:
        """Return a legal move for `board.turn`. Do not leave the board modified:
        if you push moves while thinking, pop them again (or work on board.copy())."""
        raise NotImplementedError

    def report(self) -> str | None:
        """Optional: a line of stats printed after a match (e.g. nodes/s, cache hits)."""
        return None
