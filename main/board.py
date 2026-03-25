"""English peg solitaire board: geometry, moves, win/lose."""

from __future__ import annotations

from copy import deepcopy
from typing import List, Optional, Tuple

# Grid cell: None = not a hole; False = empty; True = peg
Hole = Optional[bool]

Board = List[List[Hole]]

# English board: 33 holes (not the 37-hole / “European” cross)
_PLAYABLE_CELL: Tuple[Tuple[int, int], ...] = (
    (0, 2),
    (0, 3),
    (0, 4),
    (1, 2),
    (1, 3),
    (1, 4),
    (2, 0),
    (2, 1),
    (2, 2),
    (2, 3),
    (2, 4),
    (2, 5),
    (2, 6),
    (3, 0),
    (3, 1),
    (3, 2),
    (3, 3),
    (3, 4),
    (3, 5),
    (3, 6),
    (4, 0),
    (4, 1),
    (4, 2),
    (4, 3),
    (4, 4),
    (4, 5),
    (4, 6),
    (5, 2),
    (5, 3),
    (5, 4),
    (6, 2),
    (6, 3),
    (6, 4),
)

_PLAYABLE_SET = frozenset(_PLAYABLE_CELL)

_LAYOUT: Tuple[Tuple[Optional[int], ...], ...] = tuple(
    tuple(1 if (r, c) in _PLAYABLE_SET else None for c in range(7)) for r in range(7)
)

CENTER = (3, 3)

# Same order as above → bit index for packed state (33 bits)
HOLE_COORDS: List[Tuple[int, int]] = list(_PLAYABLE_CELL)
_BIT_AT: List[List[Optional[int]]] = [[None] * 7 for _ in range(7)]
for _bit_i, (_br, _bc) in enumerate(HOLE_COORDS):
    _BIT_AT[_br][_bc] = _bit_i

# Directions: (dr, dc) — up, down, left, right in row/col indices
DIRS: Tuple[Tuple[int, int], ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))

# Move: peg at (r, c) jumps in direction (dr, dc)
Move = Tuple[int, int, int, int]


def create_board() -> Board:
    """Return standard start: full except center empty."""
    b: Board = []
    for r in range(7):
        row: List[Hole] = []
        for c in range(7):
            if _LAYOUT[r][c] is None:
                row.append(None)
            else:
                row.append(True)
        b.append(row)
    r0, c0 = CENTER
    b[r0][c0] = False
    return b


def copy_board(board: Board) -> Board:
    return deepcopy(board)


def is_hole(board: Board, r: int, c: int) -> bool:
    return 0 <= r < 7 and 0 <= c < 7 and board[r][c] is not None


def peg_count(board: Board) -> int:
    n = 0
    for r in range(7):
        for c in range(7):
            v = board[r][c]
            if v is True:
                n += 1
    return n


def is_won(board: Board) -> bool:
    """Classic win: exactly one peg left (ideally center)."""
    return peg_count(board) == 1


def is_in_center_only_win(board: Board) -> bool:
    r, c = CENTER
    return is_won(board) and board[r][c] is True


def legal_moves(board: Board) -> List[Move]:
    """All jumps: from (r,c) over neighbor in direction (dr,dc)."""
    moves: List[Move] = []
    for r in range(7):
        for c in range(7):
            if board[r][c] is not True:
                continue
            for dr, dc in DIRS:
                r1, c1 = r + dr, c + dc
                r2, c2 = r + 2 * dr, c + 2 * dc
                if not is_hole(board, r1, c1) or not is_hole(board, r2, c2):
                    continue
                if board[r1][c1] is not True:
                    continue
                if board[r2][c2] is not False:
                    continue
                moves.append((r, c, dr, dc))
    return moves


def apply_move(board: Board, move: Move) -> Board:
    """Return new board after one legal jump (does not validate legality)."""
    r, c, dr, dc = move
    r1, c1 = r + dr, c + dc
    r2, c2 = r + 2 * dr, c + 2 * dc
    b = copy_board(board)
    b[r][c] = False
    b[r1][c1] = False
    b[r2][c2] = True
    return b


def has_legal_move(board: Board) -> bool:
    return len(legal_moves(board)) > 0


def is_stuck(board: Board) -> bool:
    """No moves left and not won — dead end."""
    return not is_won(board) and not has_legal_move(board)


def pack(board: Board) -> int:
    """33-bit int: one bit per hole, row-major, 1 = peg."""
    x = 0
    for i, (r, c) in enumerate(HOLE_COORDS):
        if board[r][c] is True:
            x |= 1 << i
    return x


def unpack(x: int) -> Board:
    b: Board = []
    for r in range(7):
        row: List[Hole] = []
        for c in range(7):
            if _LAYOUT[r][c] is None:
                row.append(None)
            else:
                row.append(False)
        b.append(row)
    for i, (r, c) in enumerate(HOLE_COORDS):
        if (x >> i) & 1:
            b[r][c] = True
    return b


def peg_count_packed(x: int) -> int:
    return x.bit_count()


def is_won_packed(x: int) -> bool:
    return x.bit_count() == 1


def legal_moves_packed(packed: int) -> List[Move]:
    """Legal jumps on packed state (fast path for BFS)."""
    moves: List[Move] = []
    for r, c in HOLE_COORDS:
        i0 = _BIT_AT[r][c]
        assert i0 is not None
        if not (packed >> i0) & 1:
            continue
        for dr, dc in DIRS:
            r1, c1 = r + dr, c + dc
            r2, c2 = r + 2 * dr, c + 2 * dc
            if r2 < 0 or r2 > 6 or c2 < 0 or c2 > 6:
                continue
            i1 = _BIT_AT[r1][c1]
            i2 = _BIT_AT[r2][c2]
            if i1 is None or i2 is None:
                continue
            if not (packed >> i1) & 1:
                continue
            if (packed >> i2) & 1:
                continue
            moves.append((r, c, dr, dc))
    return moves


def apply_packed(packed: int, move: Move) -> int:
    """Apply jump to packed state (must be legal)."""
    r, c, dr, dc = move
    r1, c1 = r + dr, c + dc
    r2, c2 = r + 2 * dr, c + 2 * dc
    i0 = _BIT_AT[r][c]
    i1 = _BIT_AT[r1][c1]
    i2 = _BIT_AT[r2][c2]
    assert i0 is not None and i1 is not None and i2 is not None
    p = packed
    p &= ~(1 << i0)
    p &= ~(1 << i1)
    p |= 1 << i2
    return p


def predecessors_packed(packed: int) -> List[Tuple[int, Move]]:
    """
    Pairs (pred, move) where move is a forward jump from pred and
    apply_packed(pred, move) == packed (pred has one more peg).
    """
    out: List[Tuple[int, Move]] = []
    for r, c in HOLE_COORDS:
        i_t = _BIT_AT[r][c]
        assert i_t is not None
        if not (packed >> i_t) & 1:
            continue
        for dr, dc in DIRS:
            r_f, c_f = r - 2 * dr, c - 2 * dc
            r_m, c_m = r - dr, c - dc
            if r_f < 0 or r_f > 6 or c_f < 0 or c_f > 6:
                continue
            i_f = _BIT_AT[r_f][c_f]
            i_m = _BIT_AT[r_m][c_m]
            if i_f is None or i_m is None:
                continue
            if (packed >> i_f) & 1:
                continue
            if (packed >> i_m) & 1:
                continue
            pred = packed | (1 << i_f) | (1 << i_m)
            pred &= ~(1 << i_t)
            out.append((pred, (r_f, c_f, dr, dc)))
    return out


def freeze(board: Board) -> Tuple[Tuple[int, ...], ...]:
    """Hashable 7x7 encoding (-1 none, 0 empty, 1 peg); prefer pack() for speed."""
    rows: List[Tuple[int, ...]] = []
    for r in range(7):
        row: List[int] = []
        for c in range(7):
            v = board[r][c]
            if v is None:
                row.append(-1)
            elif v is False:
                row.append(0)
            else:
                row.append(1)
        rows.append(tuple(row))
    return tuple(rows)


def thaw(key: Tuple[Tuple[int, ...], ...]) -> Board:
    b: Board = []
    for r in range(7):
        row: List[Hole] = []
        for c in range(7):
            x = key[r][c]
            if x == -1:
                row.append(None)
            elif x == 0:
                row.append(False)
            else:
                row.append(True)
        b.append(row)
    return b
