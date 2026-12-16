"""A beginner: looks 2 plies deep (my move, your best reply) and counts material.

Plays mate-in-1, doesn't hang pieces one move deep, knows nothing else.
Weaker than Stockfish's lowest "Skill Level" (1 win in 10 games vs Skill 0).
"""
import random

import chess

from .base import Bot

PIECE_VALUES = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3,
                chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 0}


def material(board: chess.Board, color: chess.Color) -> int:
    """Material balance from `color`'s point of view, in pawns."""
    return sum(v * (len(board.pieces(p, color)) - len(board.pieces(p, not color)))
               for p, v in PIECE_VALUES.items())


class GreedyBot(Bot):
    name = "greedy"

    def __init__(self, seed=None, **options):
        super().__init__(seed=seed, **options)
        self.rng = random.Random(seed)

    def choose_move(self, board):
        me = board.turn
        best_score, best_moves = None, []
        for move in board.legal_moves:
            board.push(move)
            if board.is_checkmate():
                board.pop()
                return move
            # assume the opponent replies with whatever is worst for us
            worst = None
            for reply in board.legal_moves:
                board.push(reply)
                score = -1000 if board.is_checkmate() else material(board, me)
                board.pop()
                worst = score if worst is None else min(worst, score)
            if worst is None:  # opponent has no moves: stalemate
                worst = 0
            board.pop()
            if best_score is None or worst > best_score:
                best_score, best_moves = worst, [move]
            elif worst == best_score:
                best_moves.append(move)
        return self.rng.choice(best_moves)
