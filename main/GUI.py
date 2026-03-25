"""Tkinter UI: play peg solitaire or step through a BFS solution."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox
from typing import List, Optional, Tuple

from board import (
    CENTER,
    Board,
    Move,
    apply_move,
    copy_board,
    create_board,
    is_in_center_only_win,
    is_stuck,
    is_won,
    legal_moves,
    peg_count,
)
from solver import solve

CELL = 52
PAD = 24
GRID = 7


def move_with_label(move: Move) -> str:
    r, c, dr, dc = move
    if dr == -1 and dc == 0:
        d = "up"
    elif dr == 1 and dc == 0:
        d = "down"
    elif dr == 0 and dc == -1:
        d = "left"
    else:
        d = "right"
    return f"({r},{c}) {d}"


class MarbleSolitaireGUI:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Marble Solitaire")
        self.board: Board = create_board()
        self.selected: Optional[Tuple[int, int]] = None
        self.solution_moves: List[Move] = []
        self.solution_index = 0
        self.auto_solve_job: Optional[str] = None

        self.status = tk.StringVar(value="Select a peg, then use arrows or direction buttons.")
        self.mode = tk.StringVar(value="play")

        top = tk.Frame(root)
        top.pack(fill=tk.X, padx=8, pady=6)
        tk.Label(top, textvariable=self.status, wraplength=520, justify=tk.LEFT).pack(
            anchor=tk.W
        )

        mode_row = tk.Frame(root)
        mode_row.pack(fill=tk.X, padx=8, pady=2)
        tk.Label(mode_row, text="Mode:").pack(side=tk.LEFT)
        tk.Radiobutton(
            mode_row,
            text="Play",
            variable=self.mode,
            value="play",
            command=self._on_mode_change,
        ).pack(side=tk.LEFT, padx=(6, 0))
        tk.Radiobutton(
            mode_row,
            text="Watch solver",
            variable=self.mode,
            value="solve",
            command=self._on_mode_change,
        ).pack(side=tk.LEFT, padx=(6, 0))

        self.canvas = tk.Canvas(
            root,
            width=PAD * 2 + CELL * GRID,
            height=PAD * 2 + CELL * GRID,
            bg="#2d4a3e",
            highlightthickness=0,
        )
        self.canvas.pack(padx=8, pady=8)
        self.canvas.bind("<Button-1>", self._on_click)
        self.root.bind("<Up>", lambda e: self._try_direction(-1, 0))
        self.root.bind("<Down>", lambda e: self._try_direction(1, 0))
        self.root.bind("<Left>", lambda e: self._try_direction(0, -1))
        self.root.bind("<Right>", lambda e: self._try_direction(0, 1))

        ctrl = tk.Frame(root)
        ctrl.pack(fill=tk.X, padx=8, pady=6)

        dirf = tk.LabelFrame(ctrl, text="Jump direction (peg selected)")
        dirf.pack(fill=tk.X, pady=(0, 6))
        db = tk.Frame(dirf)
        db.pack(pady=4)
        tk.Button(db, text="↑", width=3, command=lambda: self._try_direction(-1, 0)).grid(
            row=0, column=1, padx=2, pady=2
        )
        tk.Button(db, text="←", width=3, command=lambda: self._try_direction(0, -1)).grid(
            row=1, column=0, padx=2, pady=2
        )
        tk.Button(db, text="→", width=3, command=lambda: self._try_direction(0, 1)).grid(
            row=1, column=2, padx=2, pady=2
        )
        tk.Button(db, text="↓", width=3, command=lambda: self._try_direction(1, 0)).grid(
            row=2, column=1, padx=2, pady=2
        )

        btn_row = tk.Frame(ctrl)
        btn_row.pack(fill=tk.X)
        tk.Button(btn_row, text="New game", command=self._new_game).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        tk.Button(btn_row, text="Find solution (BFS)", command=self._find_solution).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        tk.Button(btn_row, text="Step one", command=self._step_solution).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        tk.Button(btn_row, text="Auto-play solution", command=self._toggle_auto).pack(
            side=tk.LEFT, padx=(0, 6)
        )

        self._draw()

    def _on_mode_change(self) -> None:
        self._cancel_auto()
        if self.mode.get() == "play":
            self.status.set("Play mode: select a peg, then jump.")
        else:
            self.status.set("Solver mode: use Find solution, then Step or Auto-play.")
        self._draw()

    def _cancel_auto(self) -> None:
        if self.auto_solve_job is not None:
            self.root.after_cancel(self.auto_solve_job)
            self.auto_solve_job = None

    def _new_game(self) -> None:
        self._cancel_auto()
        self.board = create_board()
        self.selected = None
        self.solution_moves = []
        self.solution_index = 0
        self.status.set("New game. Pegs: 32. Center is empty.")
        self._draw()

    def _find_solution(self) -> None:
        self._cancel_auto()
        self.mode.set("solve")
        path = solve(self.board)
        if path is None:
            self.solution_moves = []
            self.solution_index = 0
            messagebox.showinfo(
                "Solver",
                "No solution from this position to exactly one peg remaining.",
            )
            self.status.set("This position may be unsolvable to one peg.")
        else:
            self.solution_moves = path
            self.solution_index = 0
            self.status.set(
                f"BFS: shortest solution uses {len(path)} jumps. "
                "Use Step one or Auto-play solution."
            )
        self._draw()

    def _step_solution(self) -> None:
        if self.solution_index >= len(self.solution_moves):
            self.status.set("End of solution trail (or run Find solution first).")
            return
        move = self.solution_moves[self.solution_index]
        self.board = apply_move(self.board, move)
        self.solution_index += 1
        self.selected = None
        self._refresh_status_after_move()
        if self.solution_index < len(self.solution_moves):
            self.status.set(
                f"Applied {self.solution_index}/{len(self.solution_moves)}: "
                f"{move_with_label(move)}"
            )
        self._draw()

    def _toggle_auto(self) -> None:
        if self.auto_solve_job is not None:
            self._cancel_auto()
            self.status.set("Auto-play stopped.")
            return
        if not self.solution_moves:
            self._find_solution()
        if not self.solution_moves:
            return

        def tick() -> None:
            if self.solution_index >= len(self.solution_moves):
                self.auto_solve_job = None
                self.status.set("Auto-play finished.")
                return
            self._step_solution()
            if not is_won(self.board) and self.solution_index < len(self.solution_moves):
                self.auto_solve_job = self.root.after(650, tick)
            else:
                self.auto_solve_job = None

        self.auto_solve_job = self.root.after(400, tick)

    def _cell_at_pixel(self, x: float, y: float) -> Optional[Tuple[int, int]]:
        """Return (row,col) for playable hole under click, or None."""
        for r in range(GRID):
            for c in range(GRID):
                cx = PAD + c * CELL + CELL // 2
                cy = PAD + r * CELL + CELL // 2
                if (cx - x) ** 2 + (cy - y) ** 2 <= (CELL // 2 - 4) ** 2:
                    if self.board[r][c] is not None:
                        return (r, c)
        return None

    def _on_click(self, event: tk.Event) -> None:
        if self.mode.get() != "play":
            return
        hit = self._cell_at_pixel(event.x, event.y)
        if hit is None:
            self.selected = None
            self._draw()
            return
        r, c = hit
        if self.board[r][c] is True:
            self.selected = (r, c)
            self.status.set(f"Selected peg at ({r},{c}). Choose a jump direction.")
        else:
            self.selected = None
            self.status.set("Select a peg (filled marble), not an empty hole.")
        self._draw()

    def _try_direction(self, dr: int, dc: int) -> None:
        if self.mode.get() != "play":
            return
        if self.selected is None:
            self.status.set("Select a peg first.")
            return
        r, c = self.selected
        move = (r, c, dr, dc)
        if move not in legal_moves(self.board):
            self.status.set(f"Illegal jump from ({r},{c}) in that direction.")
            self._draw()
            return
        self.board = apply_move(self.board, move)
        self.selected = None
        self.solution_moves = []
        self.solution_index = 0
        self._refresh_status_after_move()
        self._draw()

    def _refresh_status_after_move(self) -> None:
        n = peg_count(self.board)
        if is_won(self.board):
            if is_in_center_only_win(self.board):
                self.status.set("You won — one peg in the center.")
            else:
                self.status.set("You won — one peg left (not in center).")
        elif is_stuck(self.board):
            self.status.set(f"Stuck: no legal moves. Pegs left: {n}.")
        else:
            self.status.set(f"Pegs left: {n}. Keep jumping.")

    def _draw(self) -> None:
        self.canvas.delete("all")
        for r in range(GRID):
            for c in range(GRID):
                v = self.board[r][c]
                cx = PAD + c * CELL + CELL // 2
                cy = PAD + r * CELL + CELL // 2
                rad = CELL // 2 - 6
                if v is None:
                    continue
                slot_outline = "#1a3028"
                self.canvas.create_oval(
                    cx - rad - 2,
                    cy - rad - 2,
                    cx + rad + 2,
                    cy + rad + 2,
                    outline=slot_outline,
                    width=1,
                    fill="#243d32",
                )
                if v is False:
                    self.canvas.create_oval(
                        cx - rad // 2,
                        cy - rad // 2,
                        cx + rad // 2,
                        cy + rad // 2,
                        outline="#4a6a5c",
                        width=1,
                        fill="#2d4a3e",
                    )
                else:
                    self.canvas.create_oval(
                        cx - rad + 2,
                        cy - rad + 2,
                        cx + rad - 2,
                        cy + rad - 2,
                        outline="#8b7355",
                        width=2,
                        fill="#c4a574",
                    )

                if self.selected == (r, c) and self.mode.get() == "play":
                    self.canvas.create_oval(
                        cx - rad - 4,
                        cy - rad - 4,
                        cx + rad + 4,
                        cy + rad + 4,
                        outline="#f4e04d",
                        width=3,
                    )

                if (r, c) == CENTER:
                    self.canvas.create_text(cx, cy, text="·", fill="#5a7a6c", font=("Sans", 14))


def run_app() -> None:
    root = tk.Tk()
    MarbleSolitaireGUI(root)
    root.mainloop()
