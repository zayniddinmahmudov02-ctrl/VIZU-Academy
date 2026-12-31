"""Shashka bot: picks a move for the computer side. Pure (no database); `matches._bot_move` calls it under the match row lock, so the search time per move
is capped (`TIME_BUDGET_S`). The pause the student sees before the move is separate (`config.BOT_THINK_S`).

Levels (the student chooses): 1 oson (easy) — often a random legal move, otherwise the best one-ply move; 2 o'rta (medium) — a 3-ply search that picks
randomly among near-equal moves; 3 qiyin (hard) — iterative deepening alpha-beta up to 8 plies inside the time cap. Evaluation: material (king 3 men),
advancement of men, centre control and a small bonus for keeping the back row. Captures are mandatory, so the rules module only offers those."""

from __future__ import annotations

import random
import time

from app.services.games.checkers import rules

LEVELS = (1, 2, 3)
TIME_BUDGET_S = {1: 0.05, 2: 0.35, 3: 0.8}
MAX_DEPTH = {1: 1, 2: 3, 3: 8}
RANDOM_MOVE_CHANCE = {1: 0.5, 2: 0.0, 3: 0.0}
TOLERANCE = {1: 0, 2: 30, 3: 0}  # centipawns: moves within this of the best are equally good (medium picks one at random)
WIN = 100_000


class _Timeout(Exception):
    pass


def _evaluate(board: str, color: str) -> int:
    """Score of `board` from `color`'s point of view (positive = good for `color`)."""
    size = rules.size_of(board)
    half = size // 2
    score = 0
    for n, piece in enumerate(board):
        if piece == ".":
            continue
        side = rules.owner(piece)
        row, col = n // half, rules._col(n, size)
        if piece.isupper():
            value = 300
            value += 6 - abs(col - (size - 1) / 2) - abs(row - (size - 1) / 2)  # kings like the centre
        else:
            progress = (size - 1 - row) if side == "w" else row
            value = 100 + progress * 4
            if 2 <= col <= size - 3:
                value += 3
            if progress == 0:
                value += 5  # back-row defender
        score += value if side == color else -value
    return int(score)


def _search(board: str, color: str, depth: int, alpha: int, beta: int, ply: int, deadline: float) -> int:
    """Negamax with alpha-beta; the score is for the side to move (`color`)."""
    if time.monotonic() > deadline:
        raise _Timeout
    moves = rules.legal_moves(board, color)
    if not moves:
        return -WIN + ply
    if depth <= 0:
        return _evaluate(board, color)
    best = -WIN
    for m in moves:
        score = -_search(rules.apply_move(board, m), rules.other(color), depth - 1, -beta, -alpha, ply + 1, deadline)
        if score > best:
            best = score
        alpha = max(alpha, score)
        if alpha >= beta:
            break
    return best


def choose(board: str, color: str, level: int, rng: random.Random | None = None) -> rules.Move | None:
    """The bot's move for `color`, or None when it has no legal move."""
    rng = rng or random.Random()
    moves = rules.legal_moves(board, color)
    if not moves:
        return None
    level = level if level in LEVELS else 2
    if len(moves) == 1:
        return moves[0]
    if rng.random() < RANDOM_MOVE_CHANCE[level]:
        return rng.choice(moves)
    deadline = time.monotonic() + TIME_BUDGET_S[level]
    rng.shuffle(moves)
    best_moves = moves
    for depth in range(1, MAX_DEPTH[level] + 1):
        scored: list[tuple[int, rules.Move]] = []
        try:
            alpha = -WIN
            for m in moves:
                score = -_search(rules.apply_move(board, m), rules.other(color), depth - 1, -WIN, -alpha, 1, deadline)
                scored.append((score, m))
                alpha = max(alpha, score - TOLERANCE[level])
        except _Timeout:
            break  # keep the last completed depth
        top = max(s for s, _ in scored)
        best_moves = [m for s, m in scored if s >= top - TOLERANCE[level]]
        moves = [m for _, m in sorted(scored, key=lambda t: -t[0])]  # the best first: better pruning on the next depth
        if top >= WIN - 100 or top <= -WIN + 100:
            break  # a forced win / loss: deeper search changes nothing
    return rng.choice(best_moves)
