"""International draughts (Dame, 10x10) — the pure rules engine. No database, no HTTP: every function takes a board and returns a result.

Board: a 50 character string, one character per dark square (index 0..49, notation number = index + 1, row 0 = Black's back row at the top):
`.` empty, `w` white man, `W` white king, `b` black man, `B` black king. Square n sits in row n // 5 and column 2 * (n % 5) + (1 if the row is even
else 0), so the bottom-left corner (row 9, column 0) is a dark square. White starts on 30..49 and moves up (towards row 0), Black on 0..19 and moves down.

Rules (FMJD): men move one square diagonally forward and capture forwards and backwards; kings ("flying") move and capture along a whole diagonal,
landing on any free square behind the captured piece; capturing is mandatory and the sequence with the most captured pieces must be played
(majority rule); a piece cannot be captured twice in one move and captured pieces stay on the board until the move ends; a man that only passes the
back row during a capture does not promote, it promotes when the move ends there. A player with no legal move loses.
Draws (documented in docs/GAMES_CHECKERS.md): threefold repetition (same position, same side to move) and 25 moves by each side
(50 plies) with only king moves and no capture; plus agreement and the rating rules in the service."""

from __future__ import annotations

from collections import Counter
from typing import NamedTuple

START_BOARD = "b" * 20 + "." * 10 + "w" * 20
KINGS_ONLY_DRAW_PLIES = 50
_DIRS = ((-1, -1), (-1, 1), (1, -1), (1, 1))


class Move(NamedTuple):
    path: tuple[int, ...]  # from, landing 1, landing 2, ...
    captured: tuple[int, ...]  # squares of the captured pieces in capture order (empty for a simple move)

    @property
    def is_capture(self) -> bool:
        return bool(self.captured)


def _row(n: int) -> int:
    return n // 5


def _col(n: int) -> int:
    return 2 * (n % 5) + (1 if _row(n) % 2 == 0 else 0)


def _square(r: int, c: int) -> int | None:
    if not (0 <= r < 10 and 0 <= c < 10) or (r + c) % 2 == 0:
        return None
    return r * 5 + c // 2


# RAYS[n][d] = the squares from n outwards in direction d (excluding n)
RAYS: tuple[tuple[tuple[int, ...], ...], ...] = tuple(
    tuple(
        tuple(
            sq for k in range(1, 10) if (sq := _square(_row(n) + dr * k, _col(n) + dc * k)) is not None
        )
        for dr, dc in _DIRS
    )
    for n in range(50)
)


def other(color: str) -> str:
    return "b" if color == "w" else "w"


def owner(piece: str) -> str:
    return piece.lower()


def forward_dirs(color: str) -> tuple[int, ...]:
    """Indices into _DIRS that point forward: white moves up (row decreases), black down."""
    return (0, 1) if color == "w" else (2, 3)


def promotion_row(color: str) -> int:
    return 0 if color == "w" else 9


def validate_board(board: str) -> bool:
    return isinstance(board, str) and len(board) == 50 and all(ch in ".wWbB" for ch in board)


# ── move generation ──────────────────────────────────────────────────────────


def _captures_from(board: list[str], origin: int, color: str, king: bool, taken: tuple[int, ...], path: tuple[int, ...]) -> list[Move]:
    """All complete capture sequences continuing from `path[-1]`. `board` still holds the captured pieces (they block); the moving piece's origin is empty."""
    here = path[-1]
    found: list[Move] = []
    for d in range(4):
        ray = RAYS[here][d]
        if not ray:
            continue
        if king:
            i = 0
            while i < len(ray) and board[ray[i]] == ".":
                i += 1
            if i >= len(ray):
                continue
            victim = ray[i]
            landings = []
            j = i + 1
            while j < len(ray) and board[ray[j]] == ".":
                landings.append(ray[j])
                j += 1
        else:
            if len(ray) < 2:
                continue
            victim = ray[0]
            landings = [ray[1]] if board[ray[1]] == "." else []
        if board[victim] == "." or owner(board[victim]) == color or victim in taken or not landings:
            continue
        for land in landings:
            new_taken, new_path = taken + (victim,), path + (land,)
            deeper = _captures_from(board, origin, color, king, new_taken, new_path)
            found.extend(deeper if deeper else [Move(new_path, new_taken)])
    return found


def legal_moves(board: str, color: str) -> list[Move]:
    """Every legal move of `color` (majority capture rule applied)."""
    cells = list(board)
    captures: list[Move] = []
    for n, piece in enumerate(cells):
        if piece == "." or owner(piece) != color:
            continue
        cells[n] = "."  # the piece has left its square
        captures.extend(_captures_from(cells, n, color, piece.isupper(), (), (n,)))
        cells[n] = piece
    if captures:
        best = max(len(m.captured) for m in captures)
        unique = {m.path: m for m in captures if len(m.captured) == best}
        return sorted(unique.values())
    simple: list[Move] = []
    for n, piece in enumerate(cells):
        if piece == "." or owner(piece) != color:
            continue
        if piece.isupper():
            for d in range(4):
                for sq in RAYS[n][d]:
                    if cells[sq] != ".":
                        break
                    simple.append(Move((n, sq), ()))
        else:
            for d in forward_dirs(color):
                if RAYS[n][d] and cells[RAYS[n][d][0]] == ".":
                    simple.append(Move((n, RAYS[n][d][0]), ()))
    return sorted(simple)


def find_move(board: str, color: str, path: list[int] | tuple[int, ...]) -> Move | None:
    want = tuple(path)
    for m in legal_moves(board, color):
        if m.path == want:
            return m
    return None


def apply_move(board: str, move: Move) -> str:
    cells = list(board)
    start, end = move.path[0], move.path[-1]
    piece = cells[start]
    cells[start] = "."
    for sq in move.captured:
        cells[sq] = "."
    if piece.islower() and _row(end) == promotion_row(piece):
        piece = piece.upper()
    cells[end] = piece
    return "".join(cells)


def notation(move: Move) -> str:
    """FMJD notation: `32-28` for a move, `28x19x10` for a capture (numbers 1..50)."""
    sep = "x" if move.captured else "-"
    return sep.join(str(sq + 1) for sq in move.path)


def moves_with_captures_info(board: str, color: str) -> list[dict]:
    return [{"path": list(m.path), "captured": list(m.captured)} for m in legal_moves(board, color)]


# ── position state: repetition, kings-only counter, result ───────────────────


def position_key(board: str, to_move: str) -> str:
    return f"{board}{to_move}"


def is_quiet(board_before: str, move: Move) -> bool:
    """True when a move is a king move without capture (the only kind that counts for the 25-move rule)."""
    return not move.captured and board_before[move.path[0]].isupper()


def next_quiet_count(quiet: int, board_before: str, move: Move) -> int:
    return quiet + 1 if is_quiet(board_before, move) else 0


def count(board: str) -> dict[str, int]:
    c = Counter(board)
    return {"w": c["w"], "W": c["W"], "b": c["b"], "B": c["B"]}


def outcome(board: str, to_move: str, quiet: int, repetitions: int) -> tuple[str | None, str | None]:
    """(result, reason) after a move: result is `w`, `b`, `draw` or None while the game goes on.
    `to_move` is the side that must move now, `quiet` the number of consecutive king-only plies, `repetitions` how often this position occurred."""
    if not legal_moves(board, to_move):
        return other(to_move), "no_moves"
    if repetitions >= 3:
        return "draw", "repetition"
    if quiet >= KINGS_ONLY_DRAW_PLIES:
        return "draw", "kings_rule"
    return None, None
