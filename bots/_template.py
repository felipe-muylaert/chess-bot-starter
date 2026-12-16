"""TEMPLATE: copy me to start your own bot.

Fastest way:   python scripts/new_bot.py mybot
(or copy this file to bots/mybot.py and change the class name and `name`).

Files starting with "_" are not registered, so this template never shows up
as a playable bot. Your copy will, automatically.
"""
import random

import chess

from .base import Bot


class TemplateBot(Bot):
    name = "template"  # <- unique, lowercase; used as --bot template

    def __init__(self, seed=None, **options):
        super().__init__(seed=seed, **options)
        self.rng = random.Random(seed)
        # Options arrive from `--bot-arg key=value`, e.g.:
        # self.aggression = options.get("aggression", 1.0)

    def new_game(self):
        pass  # reset per-game state here

    def choose_move(self, board: chess.Board) -> chess.Move:
        # self.time_budget = seconds allowed for this move (None = no limit)
        legal = list(board.legal_moves)

        # 1. Mate in one? Take it.
        for move in legal:
            board.push(move)
            mate = board.is_checkmate()
            board.pop()
            if mate:
                return move

        # 2. Otherwise prefer captures, then checks, else anything.
        captures = [m for m in legal if board.is_capture(m)]
        if captures:
            return self.rng.choice(captures)
        checks = [m for m in legal if board.gives_check(m)]
        if checks:
            return self.rng.choice(checks)
        return self.rng.choice(legal)
