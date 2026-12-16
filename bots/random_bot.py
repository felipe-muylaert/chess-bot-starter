"""The floor: a uniformly random legal move. Any real bot should beat it ~100%."""
import random

from .base import Bot


class RandomBot(Bot):
    name = "random"

    def __init__(self, seed=None, **options):
        super().__init__(seed=seed, **options)
        self.rng = random.Random(seed)

    def choose_move(self, board):
        return self.rng.choice(list(board.legal_moves))
