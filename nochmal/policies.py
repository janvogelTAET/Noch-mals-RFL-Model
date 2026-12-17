"""Baseline players that a learning agent has to beat."""
from __future__ import annotations

import random

from .engine import Move, State


def random_policy(state: State, moves: list[Move], rng: random.Random) -> Move:
    """Picks any legal move (including passing) uniformly at random."""
    return rng.choice(moves)


def greedy_policy(state: State, moves: list[Move], rng: random.Random) -> Move:
    """Picks the move with the highest immediate score gain;
    ties go to the move marking more cells, then to chance."""
    def value(m: Move):
        s = state.copy()
        s.apply(m)
        return (s.score(), len(m.cells), rng.random())
    return max(moves, key=value)


POLICIES = {"random": random_policy, "greedy": greedy_policy}
