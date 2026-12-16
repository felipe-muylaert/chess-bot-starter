"""A classic engine in ~200 lines: negamax + alpha-beta pruning + quiescence
search + piece-square tables, with iterative deepening under a time budget.

This is the "real" baseline to beat. It is deliberately simple and readable:
no transposition table, no null-move, no fancy evaluation. Each of those is a
good first improvement (see README, "Ideas to try").

Options (command line: --bot-arg key=value):
  depth=3        fixed search depth when there is no time budget
  max_depth=30   depth cap when searching under a time budget
"""
from __future__ import annotations

import time

import chess

from .base import Bot

# Material in centipawns (1 pawn = 100).
VALUES = {chess.PAWN: 100, chess.KNIGHT: 320, chess.BISHOP: 330,
          chess.ROOK: 500, chess.QUEEN: 900, chess.KING: 0}
ORDER_VALUES = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3,
                chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 10}

# Piece-square tables, written from White's side with rank 8 on top
# (index 0 = a8). Values: Tomasz Michniewski's "Simplified Evaluation Function".
PST = {
    chess.PAWN: [
        0, 0, 0, 0, 0, 0, 0, 0,
        50, 50, 50, 50, 50, 50, 50, 50,
        10, 10, 20, 30, 30, 20, 10, 10,
        5, 5, 10, 25, 25, 10, 5, 5,
        0, 0, 0, 20, 20, 0, 0, 0,
        5, -5, -10, 0, 0, -10, -5, 5,
        5, 10, 10, -20, -20, 10, 10, 5,
        0, 0, 0, 0, 0, 0, 0, 0],
    chess.KNIGHT: [
        -50, -40, -30, -30, -30, -30, -40, -50,
        -40, -20, 0, 0, 0, 0, -20, -40,
        -30, 0, 10, 15, 15, 10, 0, -30,
        -30, 5, 15, 20, 20, 15, 5, -30,
        -30, 0, 15, 20, 20, 15, 0, -30,
        -30, 5, 10, 15, 15, 10, 5, -30,
        -40, -20, 0, 5, 5, 0, -20, -40,
        -50, -40, -30, -30, -30, -30, -40, -50],
    chess.BISHOP: [
        -20, -10, -10, -10, -10, -10, -10, -20,
        -10, 0, 0, 0, 0, 0, 0, -10,
        -10, 0, 5, 10, 10, 5, 0, -10,
        -10, 5, 5, 10, 10, 5, 5, -10,
        -10, 0, 10, 10, 10, 10, 0, -10,
        -10, 10, 10, 10, 10, 10, 10, -10,
        -10, 5, 0, 0, 0, 0, 5, -10,
        -20, -10, -10, -10, -10, -10, -10, -20],
    chess.ROOK: [
        0, 0, 0, 0, 0, 0, 0, 0,
        5, 10, 10, 10, 10, 10, 10, 5,
        -5, 0, 0, 0, 0, 0, 0, -5,
        -5, 0, 0, 0, 0, 0, 0, -5,
        -5, 0, 0, 0, 0, 0, 0, -5,
        -5, 0, 0, 0, 0, 0, 0, -5,
        -5, 0, 0, 0, 0, 0, 0, -5,
        0, 0, 0, 5, 5, 0, 0, 0],
    chess.QUEEN: [
        -20, -10, -10, -5, -5, -10, -10, -20,
        -10, 0, 0, 0, 0, 0, 0, -10,
        -10, 0, 5, 5, 5, 5, 0, -10,
        -5, 0, 5, 5, 5, 5, 0, -5,
        0, 0, 5, 5, 5, 5, 0, -5,
        -10, 5, 5, 5, 5, 5, 0, -10,
        -10, 0, 5, 0, 0, 0, 0, -10,
        -20, -10, -10, -5, -5, -10, -10, -20],
    chess.KING: [  # middlegame: stay castled
        -30, -40, -40, -50, -50, -40, -40, -30,
        -30, -40, -40, -50, -50, -40, -40, -30,
        -30, -40, -40, -50, -50, -40, -40, -30,
        -30, -40, -40, -50, -50, -40, -40, -30,
        -20, -30, -30, -40, -40, -30, -30, -20,
        -10, -20, -20, -20, -20, -20, -20, -10,
        20, 20, 0, 0, 0, 0, 20, 20,
        20, 30, 10, 0, 0, 10, 30, 20],
}
KING_ENDGAME = [  # endgame: walk to the centre
    -50, -40, -30, -20, -20, -30, -40, -50,
    -30, -20, -10, 0, 0, -10, -20, -30,
    -30, -10, 20, 30, 30, 20, -10, -30,
    -30, -10, 30, 40, 40, 30, -10, -30,
    -30, -10, 30, 40, 40, 30, -10, -30,
    -30, -10, 20, 30, 30, 20, -10, -30,
    -30, -30, 0, 0, 0, 0, -30, -30,
    -50, -30, -30, -30, -30, -30, -30, -50]

MATE = 100_000
INF = 10 * MATE


class TimeUp(Exception):
    pass


def evaluate(board: chess.Board) -> int:
    """Static evaluation in centipawns from the side to move's point of view."""
    pieces = board.piece_map()
    non_pawn = sum(VALUES[p.piece_type] for p in pieces.values()
                   if p.piece_type not in (chess.PAWN, chess.KING))
    endgame = non_pawn <= 2600
    score = 0
    for square, piece in pieces.items():
        if piece.piece_type == chess.KING and endgame:
            table = KING_ENDGAME
        else:
            table = PST[piece.piece_type]
        if piece.color == chess.WHITE:
            score += VALUES[piece.piece_type] + table[square ^ 56]
        else:
            score -= VALUES[piece.piece_type] + table[square]
    return score if board.turn == chess.WHITE else -score


class AlphaBetaBot(Bot):
    name = "alphabeta"

    def __init__(self, seed=None, depth=3, max_depth=30, **options):
        super().__init__(seed=seed, **options)
        self.depth = int(depth)
        self.max_depth = int(max_depth)
        self.nodes = 0
        self.deadline: float | None = None
        self._stats_nodes = 0
        self._stats_time = 0.0
        self._stats_depths: list[int] = []

    # ------------------------------------------------------------- interface
    def choose_move(self, board):
        board = board.copy()  # keep the caller's board untouched (stack kept for repetitions)
        start = time.perf_counter()
        self.nodes = 0
        if self.time_budget is None:
            self.deadline, limit = None, self.depth
        else:
            self.deadline, limit = start + 0.95 * self.time_budget, self.max_depth

        moves = self._order(board, list(board.legal_moves))
        best, reached = moves[0], 0
        for depth in range(1, limit + 1):
            try:
                score, move = self._root(board, depth, moves)
            except TimeUp:
                break
            best, reached = move, depth
            moves.remove(move)
            moves.insert(0, move)  # search the best move first next iteration
            if abs(score) > MATE - 1000:
                break  # found a forced mate (or are being mated): no need to go deeper
            if self.deadline and time.perf_counter() - start > 0.5 * (self.deadline - start):
                break  # the next, deeper iteration would very likely not finish

        self._stats_nodes += self.nodes
        self._stats_time += time.perf_counter() - start
        self._stats_depths.append(reached)
        return best

    def report(self):
        if not self._stats_depths:
            return None
        nps = self._stats_nodes / max(self._stats_time, 1e-9)
        avg_depth = sum(self._stats_depths) / len(self._stats_depths)
        return f"alphabeta: avg depth {avg_depth:.1f}, {nps:,.0f} nodes/s"

    # ---------------------------------------------------------------- search
    def _tick(self):
        self.nodes += 1
        if self.deadline is not None and self.nodes % 512 == 0 and time.perf_counter() > self.deadline:
            raise TimeUp

    def _root(self, board, depth, moves):
        alpha, best = -INF, moves[0]
        for move in moves:
            board.push(move)
            score = -self._search(board, depth - 1, -INF, -alpha, 1)
            board.pop()
            if score > alpha:
                alpha, best = score, move
        return alpha, best

    def _search(self, board, depth, alpha, beta, ply):
        self._tick()
        legal = list(board.legal_moves)
        if not legal:
            return -MATE + ply if board.is_check() else 0  # checkmate / stalemate
        if board.halfmove_clock >= 100 or board.is_insufficient_material() or board.is_repetition(2):
            return 0
        if depth <= 0:
            return self._quiesce(board, alpha, beta, 0)
        for move in self._order(board, legal):
            board.push(move)
            score = -self._search(board, depth - 1, -beta, -alpha, ply + 1)
            board.pop()
            if score >= beta:
                return beta  # opponent won't allow this line: prune the rest
            if score > alpha:
                alpha = score
        return alpha

    def _quiesce(self, board, alpha, beta, qdepth):
        """Keep searching captures only, so we never stop in the middle of an exchange."""
        self._tick()
        stand_pat = evaluate(board)
        if stand_pat >= beta:
            return beta
        alpha = max(alpha, stand_pat)
        if qdepth >= 8:
            return alpha
        for move in self._order(board, list(board.generate_legal_captures())):
            board.push(move)
            score = -self._quiesce(board, -beta, -alpha, qdepth + 1)
            board.pop()
            if score >= beta:
                return beta
            alpha = max(alpha, score)
        return alpha

    @staticmethod
    def _order(board, moves):
        """Good moves first = more pruning. Promotions, then captures by
        Most Valuable Victim / Least Valuable Attacker, then the rest."""
        def key(move):
            s = 0
            if move.promotion:
                s += 100 + ORDER_VALUES[move.promotion]
            if board.is_capture(move):
                victim = chess.PAWN if board.is_en_passant(move) else board.piece_type_at(move.to_square)
                s += 50 + 10 * ORDER_VALUES[victim] - ORDER_VALUES[board.piece_type_at(move.from_square)]
            return -s
        return sorted(moves, key=key)
