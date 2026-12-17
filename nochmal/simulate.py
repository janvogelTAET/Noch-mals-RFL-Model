"""Compare players over many solo games.

Usage: python -m nochmal.simulate [--board boards/standard.txt] [--games 200]
"""
import argparse
import random
import statistics
import time

from .engine import Board, play_game
from .policies import POLICIES


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--board", default="boards/standard.txt")
    parser.add_argument("--games", type=int, default=200)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--players", nargs="+", default=list(POLICIES), choices=list(POLICIES))
    args = parser.parse_args()

    board = Board.load(args.board)
    for name in args.players:
        rng, start = random.Random(args.seed), time.time()
        scores = [play_game(board, POLICIES[name], rng) for _ in range(args.games)]
        print(f"{name:7s} mean {statistics.mean(scores):6.2f}  std {statistics.stdev(scores):5.2f}  "
              f"min {min(scores):4d}  max {max(scores):4d}  "
              f"({args.games / (time.time() - start):.0f} games/s)")


if __name__ == "__main__":
    main()
