"""Game rules for the solo mode of the dice game "Noch mal!".

A board is a text file with 7 rows of 15 cells (columns A-O), cells separated by spaces.
Colors: g=green, y=yellow, b=blue, p=pink, o=orange. Uppercase letter = cell with a star.
Lines starting with "#" are comments.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

ROWS, COLS = 7, 15
START_COL = 7  # column H
COLORS = "gybpo"
JOKER = "?"
COLOR_FACES = list(COLORS) + [JOKER]
NUMBER_FACES = [1, 2, 3, 4, 5, JOKER]
COLUMN_POINTS_FIRST = [5, 3, 3, 3, 2, 2, 2, 1, 2, 2, 2, 3, 3, 3, 5]
COLUMN_POINTS_LATER = [3, 2, 2, 2, 1, 1, 1, 0, 1, 1, 1, 2, 2, 2, 3]
COLOR_POINTS_FIRST, COLOR_POINTS_LATER = 5, 3
STAR_PENALTY = 2
START_JOKERS = 8
SOLO_ROUNDS = 30

Cell = tuple[int, int]  # (row, column)


class Board:
    def __init__(self, text: str):
        lines = [l.replace(" ", "") for l in text.strip().splitlines()
                 if l.strip() and not l.lstrip().startswith("#")]
        if len(lines) != ROWS or any(len(l) != COLS for l in lines):
            raise ValueError(f"A board needs {ROWS} rows with {COLS} cells each")
        self.color = [[ch.lower() for ch in l] for l in lines]
        self.star = [[ch.isupper() for ch in l] for l in lines]
        for r in range(ROWS):
            for c in range(COLS):
                if self.color[r][c] not in COLORS:
                    raise ValueError(f"Unknown color {self.color[r][c]!r} in row {r + 1}")
        self.regions = self._find_regions()

    @classmethod
    def load(cls, path: str | Path) -> "Board":
        return cls(Path(path).read_text(encoding="utf-8"))

    def cells_of_color(self, col: str) -> list[Cell]:
        return [(r, c) for r in range(ROWS) for c in range(COLS) if self.color[r][c] == col]

    def _find_regions(self) -> list[frozenset[Cell]]:
        """Maximal connected areas of one color (the colored blocks on the pad)."""
        seen, regions = set(), []
        for r in range(ROWS):
            for c in range(COLS):
                if (r, c) in seen:
                    continue
                stack, reg = [(r, c)], set()
                while stack:
                    cell = stack.pop()
                    if cell in reg:
                        continue
                    reg.add(cell)
                    for n in neighbors(cell):
                        if self.color[n[0]][n[1]] == self.color[r][c] and n not in reg:
                            stack.append(n)
                seen |= reg
                regions.append(frozenset(reg))
        return regions


def neighbors(cell: Cell):
    r, c = cell
    for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nr, nc = r + dr, c + dc
        if 0 <= nr < ROWS and 0 <= nc < COLS:
            yield nr, nc


@dataclass(frozen=True)
class Move:
    cells: frozenset[Cell]
    jokers_used: int


PASS = Move(frozenset(), 0)


@dataclass
class State:
    board: Board
    marked: set[Cell] = field(default_factory=set)
    jokers: int = START_JOKERS
    round: int = 0

    # --- move generation ------------------------------------------------
    def legal_moves(self, color_dice: list[str], number_dice: list) -> list[Move]:
        """All legal moves (including passing) for one roll.

        In solo mode any color die may be combined with any number die.
        Using a joker die costs one "!" box.
        """
        color_cost = {}
        for f in color_dice:
            for col in (COLORS if f == JOKER else f):
                cost = 1 if f == JOKER else 0
                color_cost[col] = min(color_cost.get(col, 9), cost)
        number_cost = {}
        for f in number_dice:
            for n in (range(1, 6) if f == JOKER else [f]):
                cost = 1 if f == JOKER else 0
                number_cost[n] = min(number_cost.get(n, 9), cost)

        best: dict[frozenset[Cell], int] = {}
        for col, cc in color_cost.items():
            for n, nc in number_cost.items():
                cost = cc + nc
                if cost > self.jokers:
                    continue
                for group in self.groups(col, n):
                    if cost < best.get(group, 9):
                        best[group] = cost
        return [PASS] + [Move(g, c) for g, c in best.items()]

    def groups(self, col: str, n: int):
        """Connected groups of n free cells of color col that touch an already
        marked cell or lie in column H."""
        for reg in self.board.regions:
            r0, c0 = next(iter(reg))
            if self.board.color[r0][c0] != col:
                continue
            free = {cell for cell in reg if cell not in self.marked}
            if len(free) < n:
                continue
            # grow connected subsets one cell at a time
            layer = {frozenset([cell]) for cell in free}
            for _ in range(n - 1):
                layer = {g | {nb} for g in layer for cell in g for nb in neighbors(cell)
                         if nb in free and nb not in g}
            for group in layer:
                if self._anchored(group):
                    yield group

    def _anchored(self, group: frozenset[Cell]) -> bool:
        return any(c == START_COL or any(nb in self.marked for nb in neighbors((r, c)))
                   for r, c in group)

    # --- applying moves / scoring ----------------------------------------
    def apply(self, move: Move) -> None:
        assert move.jokers_used <= self.jokers
        assert not (move.cells & self.marked)
        self.marked |= move.cells
        self.jokers -= move.jokers_used
        self.round += 1

    def copy(self) -> "State":
        return State(self.board, set(self.marked), self.jokers, self.round)

    def completed_columns(self) -> list[int]:
        return [c for c in range(COLS) if all((r, c) in self.marked for r in range(ROWS))]

    def completed_colors(self) -> list[str]:
        return [col for col in COLORS
                if (cells := self.board.cells_of_color(col))
                and all(cell in self.marked for cell in cells)]

    def open_stars(self) -> int:
        return sum(1 for r in range(ROWS) for c in range(COLS)
                   if self.board.star[r][c] and (r, c) not in self.marked)

    def score_breakdown(self) -> dict[str, int]:
        """Solo scoring: you are always first, so you get the full points."""
        return {
            "columns": sum(COLUMN_POINTS_FIRST[c] for c in self.completed_columns()),
            "colors": COLOR_POINTS_FIRST * len(self.completed_colors()),
            "jokers": self.jokers,
            "stars": -STAR_PENALTY * self.open_stars(),
        }

    def score(self) -> int:
        return sum(self.score_breakdown().values())

    def game_over(self, rounds: int = SOLO_ROUNDS) -> bool:
        return self.round >= rounds or len(self.completed_colors()) >= 2


Policy = Callable[[State, list[Move], random.Random], Move]


def roll(rng: random.Random) -> tuple[list[str], list]:
    return ([rng.choice(COLOR_FACES) for _ in range(3)],
            [rng.choice(NUMBER_FACES) for _ in range(3)])


def play_game(board: Board, policy: Policy, rng: random.Random,
              rounds: int = SOLO_ROUNDS) -> int:
    state = State(board)
    while not state.game_over(rounds):
        moves = state.legal_moves(*roll(rng))
        state.apply(policy(state, moves, rng))
    return state.score()
