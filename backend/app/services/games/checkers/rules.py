"""Draughts rules engine — pure, no database, no HTTP: every function takes a board and returns a result. Two variants, chosen by the board length:

* **Shashka (8x8, 32 characters)** — Russian draughts, the game students play: 12 pieces (3 rows) each. Men move one square diagonally forward and
  capture forwards AND backwards; kings ("flying") move and capture along a whole diagonal. Capturing is mandatory, but the player may choose any
  capture sequence (no majority rule) and must play it to the end; a man that reaches the last row during a capture becomes a king at once and
  continues as a king. Captured pieces stay on the board until the move ends and cannot be jumped twice. A player with no legal move loses.
* **International draughts (10x10, 50 characters, FMJD)** — the first edition (matches already played keep their replays): 20 pieces each and the
  majority rule (the sequence that captures the most pieces must be played); a man that only passes the back row during a capture does not promote.

Board string: one character per dark square, `.` empty, `w` white man, `W` white king, `b` black man, `B` black king. Square n sits in row
n // (size / 2); row 0 is Black's back row at the top and the bottom-left corner is a dark square. White starts at the bottom and moves up (towards
row 0), Black starts at the top and moves down. Shashka: white 20..31, black 0..11, notation a1..h8 (a1 = bottom-left).
Draws (docs/GAMES_CHECKERS.md): threefold repetition (same position, same side to move) and only king moves without a capture for a number of plies
(Shashka 30, international 50); plus agreement and the rating rules in the service."""

from __future__ import annotations

from collections import Counter
from typing import NamedTuple

START_BOARD_10 = "b" * 20 + "." * 10 + "w" * 20
START_BOARD_8 = "b" * 12 + "." * 8 + "w" * 12
START_BOARD = START_BOARD_10  # the first edition's board (kept for old replays and existing callers)
KINGS_ONLY_DRAW_PLIES = 50
KINGS_ONLY_DRAW_PLIES_8 = 30
SHASHKA = 32  # board length of the 8x8 game
INTERNATIONAL = 50  # board length of the 10x10 game
_DIRS = ((-1, -1), (-1, 1), (1, -1), (1, 1))


class Move(NamedTuple):
    path: tuple[int, ...]  # from, landing 1, landing 2, ...
    captured: tuple[int, ...]  # squares of the captured pieces in capture order (empty for a simple move)

    @property
    def is_capture(self) -> bool:
        return bool(self.captured)


def size_of(board: str | int) -> int:
    """Squares per side: 8 for a 32 character board, 10 for 50 (also accepts the length)."""
    n = board if isinstance(board, int) else len(board)
    return 8 if n == SHASHKA else 10


def start_board(size: int = 8) -> str:
    return START_BOARD_8 if size == 8 else START_BOARD_10


def _row(n: int, size: int = 10) -> int:
    return n // (size // 2)


def _col(n: int, size: int = 10) -> int:
    return 2 * (n % (size // 2)) + (1 if _row(n, size) % 2 == 0 else 0)


def _square(r: int, c: int, size: int = 10) -> int | None:
    if not (0 <= r < size and 0 <= c < size) or (r + c) % 2 == 0:
        return None
    return r * (size // 2) + c // 2


def _build_rays(size: int) -> tuple[tuple[tuple[int, ...], ...], ...]:
    return tuple(
        tuple(
            tuple(sq for k in range(1, size) if (sq := _square(_row(n, size) + dr * k, _col(n, size) + dc * k, size)) is not None)
            for dr, dc in _DIRS
        )
        for n in range(size * size // 2)
    )


# RAYS[n][d] = the squares from n outwards in direction d (excluding n); RAYS is the 10x10 table, _RAYS_BY_LEN picks by board length
RAYS: tuple[tuple[tuple[int, ...], ...], ...] = _build_rays(10)
RAYS_8: tuple[tuple[tuple[int, ...], ...], ...] = _build_rays(8)
_RAYS_BY_LEN = {INTERNATIONAL: RAYS, SHASHKA: RAYS_8}


def other(color: str) -> str:
    return "b" if color == "w" else "w"


def owner(piece: str) -> str:
    return piece.lower()


def forward_dirs(color: str) -> tuple[int, ...]:
    """Indices into _DIRS that point forward: white moves up (row decreases), black down."""
    return (0, 1) if color == "w" else (2, 3)


def promotion_row(color: str, size: int = 10) -> int:
    return 0 if color == "w" else size - 1


def validate_board(board: str) -> bool:
    return isinstance(board, str) and len(board) in (SHASHKA, INTERNATIONAL) and all(ch in ".wWbB" for ch in board)


# ── move generation ──────────────────────────────────────────────────────────


def _captures_from(board: list[str], origin: int, color: str, king: bool, taken: tuple[int, ...], path: tuple[int, ...]) -> list[Move]:
    """All complete capture sequences continuing from `path[-1]`. `board` still holds the captured pieces (they block); the moving piece's origin is empty.
    Shashka: a man that lands on the last row turns into a king for the rest of the sequence, and when a king has a landing square that allows
    another capture it must choose among those."""
    rays = _RAYS_BY_LEN[len(board)]
    size = size_of(len(board))
    russian = size == 8
    here = path[-1]
    found: list[Move] = []
    for d in range(4):
        ray = rays[here][d]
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
        options: list[tuple[list[Move], Move]] = []
        for land in landings:
            new_taken, new_path = taken + (victim,), path + (land,)
            becomes_king = king or (russian and _row(land, size) == promotion_row(color, size))
            deeper = _captures_from(board, origin, color, becomes_king, new_taken, new_path)
            options.append((deeper, Move(new_path, new_taken)))
        if russian and any(deeper for deeper, _ in options):
            options = [o for o in options if o[0]]
        for deeper, finished in options:
            found.extend(deeper if deeper else [finished])
    return found


def legal_moves(board: str, color: str) -> list[Move]:
    """Every legal move of `color` (international: majority capture rule applied; Shashka: any capture sequence, played to its end)."""
    rays = _RAYS_BY_LEN[len(board)]
    cells = list(board)
    captures: list[Move] = []
    for n, piece in enumerate(cells):
        if piece == "." or owner(piece) != color:
            continue
        cells[n] = "."  # the piece has left its square
        captures.extend(_captures_from(cells, n, color, piece.isupper(), (), (n,)))
        cells[n] = piece
    if captures:
        if len(board) == INTERNATIONAL:
            best = max(len(m.captured) for m in captures)
            unique = {m.path: m for m in captures if len(m.captured) == best}
        else:
            unique = {m.path: m for m in captures}
        return sorted(unique.values())
    simple: list[Move] = []
    for n, piece in enumerate(cells):
        if piece == "." or owner(piece) != color:
            continue
        if piece.isupper():
            for d in range(4):
                for sq in rays[n][d]:
                    if cells[sq] != ".":
                        break
                    simple.append(Move((n, sq), ()))
        else:
            for d in forward_dirs(color):
                if rays[n][d] and cells[rays[n][d][0]] == ".":
                    simple.append(Move((n, rays[n][d][0]), ()))
    return sorted(simple)


def find_move(board: str, color: str, path: list[int] | tuple[int, ...]) -> Move | None:
    want = tuple(path)
    for m in legal_moves(board, color):
        if m.path == want:
            return m
    return None


def apply_move(board: str, move: Move) -> str:
    cells = list(board)
    size = size_of(len(board))
    start, end = move.path[0], move.path[-1]
    piece = cells[start]
    cells[start] = "."
    for sq in move.captured:
        cells[sq] = "."
    if piece.islower():
        # international: only the square where the move ends counts; Shashka: touching the last row at any landing makes a king
        landings = move.path[1:] if size == 8 else (end,)
        if any(_row(sq, size) == promotion_row(piece, size) for sq in landings):
            piece = piece.upper()
    cells[end] = piece
    return "".join(cells)


def square_name(n: int, size: int = 8) -> str:
    """Shashka: `a1`..`h8` (a1 bottom-left); international: the FMJD number 1..50."""
    if size == 8:
        return "abcdefgh"[_col(n, 8)] + str(8 - _row(n, 8))
    return str(n + 1)


def notation(move: Move, size: int = 10) -> str:
    """Shashka `c3-d4` / `c3xe5`; international FMJD `32-28` / `28x19x10` (numbers 1..50)."""
    sep = "x" if move.captured else "-"
    return sep.join(square_name(sq, size) for sq in move.path)


def moves_with_captures_info(board: str, color: str) -> list[dict]:
    return [{"path": list(m.path), "captured": list(m.captured)} for m in legal_moves(board, color)]


# ── position state: repetition, kings-only counter, result ───────────────────


def position_key(board: str, to_move: str) -> str:
    return f"{board}{to_move}"


def is_quiet(board_before: str, move: Move) -> bool:
    """True when a move is a king move without capture (the only kind that counts for the kings-only draw rule)."""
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
    if quiet >= (KINGS_ONLY_DRAW_PLIES_8 if len(board) == SHASHKA else KINGS_ONLY_DRAW_PLIES):
        return "draw", "kings_rule"
    return None, None
