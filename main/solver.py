"""Bidirectional BFS: shortest jump sequence to any one-peg position."""

from __future__ import annotations

from collections import deque
from typing import Dict, List, Optional

from board import (
    Board,
    Move,
    HOLE_COORDS,
    apply_packed,
    is_won,
    is_won_packed,
    legal_moves_packed,
    pack,
    predecessors_packed,
)


def solve(board: Board) -> Optional[List[Move]]:
    """
    Shortest list of moves to a winning state (exactly one peg), or None.
    Uses bidirectional BFS so full-board starts finish in seconds, not minutes.
    """
    if is_won(board):
        return []

    start = pack(board)
    goal_masks = [1 << i for i in range(len(HOLE_COORDS))]

    q_forward: deque[int] = deque([start])
    q_back: deque[int] = deque(goal_masks)

    prev_f: Dict[int, Optional[int]] = {start: None}
    move_f: Dict[int, Optional[Move]] = {start: None}

    prev_b: Dict[int, Optional[int]] = {g: None for g in goal_masks}
    toward_goal: Dict[int, Optional[Move]] = {g: None for g in goal_masks}

    seen_f = {start}
    seen_b = set(goal_masks)

    def path_from_start(meet: int) -> List[Move]:
        out: List[Move] = []
        k = meet
        while prev_f[k] is not None:
            m = move_f[k]
            if m is not None:
                out.append(m)
            k = prev_f[k]  # type: ignore[assignment]
        out.reverse()
        return out

    def path_to_goal(meet: int) -> List[Move]:
        out: List[Move] = []
        k = meet
        while not is_won_packed(k):
            m = toward_goal[k]
            if m is None:
                return []
            out.append(m)
            k = apply_packed(k, m)
        return out

    def unite(meet: int) -> List[Move]:
        return path_from_start(meet) + path_to_goal(meet)

    while q_forward and q_back:
        # Forward layer
        nf = len(q_forward)
        for _ in range(nf):
            cur = q_forward.popleft()
            if cur in seen_b:
                return unite(cur)
            for mv in legal_moves_packed(cur):
                nxt = apply_packed(cur, mv)
                if nxt not in seen_f:
                    seen_f.add(nxt)
                    prev_f[nxt] = cur
                    move_f[nxt] = mv
                    q_forward.append(nxt)
                    if nxt in seen_b:
                        return unite(nxt)

        # Backward layer (predecessors = states one peg closer to start)
        nb = len(q_back)
        for _ in range(nb):
            cur = q_back.popleft()
            if cur in seen_f:
                return unite(cur)
            for pred, mv in predecessors_packed(cur):
                if pred not in seen_b:
                    seen_b.add(pred)
                    prev_b[pred] = cur
                    toward_goal[pred] = mv
                    q_back.append(pred)
                    if pred in seen_f:
                        return unite(pred)

    return None
