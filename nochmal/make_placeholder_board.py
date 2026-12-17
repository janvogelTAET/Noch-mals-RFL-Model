"""Generate a random PLACEHOLDER board (not the real "Noch mal!" board).

Blocks of 1-6 cells, neighboring blocks never share a color, one star per column.
Usage: python -m nochmal.make_placeholder_board [--out boards/placeholder.txt] [--seed 42]
"""
import argparse
import random

from .engine import COLORS, COLS, ROWS, neighbors


def generate(rng: random.Random) -> str:
    region, rid = {}, 0
    for cell in [(r, c) for r in range(ROWS) for c in range(COLS)]:
        if cell in region:
            continue
        size = rng.randint(1, 6)
        reg = [cell]
        region[cell] = rid
        while len(reg) < size:
            candidates = [n for x in reg for n in neighbors(x) if n not in region]
            if not candidates:
                break
            n = rng.choice(candidates)
            region[n] = rid
            reg.append(n)
        rid += 1

    color = {}
    for i in range(rid):
        used_by_neighbors = {color[region[n]] for cell, r in region.items() if r == i
                             for n in neighbors(cell) if region[n] != i and region[n] in color}
        color[i] = rng.choice([c for c in COLORS if c not in used_by_neighbors])

    stars = {(rng.randrange(ROWS), c) for c in range(COLS)}
    return "".join(
        " ".join(color[region[(r, c)]].upper() if (r, c) in stars else color[region[(r, c)]]
                 for c in range(COLS)) + "\n"
        for r in range(ROWS))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", default="boards/placeholder.txt")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(generate(random.Random(args.seed)))


if __name__ == "__main__":
    main()
