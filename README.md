# Noch mal! – Reinforcement Learning

Teaching a reinforcement learning agent which decisions are best in the roll-and-write
dice game *Noch mal!* (Schmidt Spiele).

This repository currently contains the game engine for the **solo mode**, the standard
board, two baseline players, an HTML replay viewer and tests. The learning agent comes next.

## Project layout

```
nochmal/
  engine.py                 game rules: board, legal moves, scoring
  policies.py               baseline players (random, greedy)
  simulate.py               compare players over many games
  viewer.py                 write one game as an interactive HTML replay
  make_placeholder_board.py generate a random placeholder board
boards/
  standard.txt              the standard board (transcribed from a photo, see below)
  placeholder.txt           random placeholder board, for experiments only
tests/
  test_engine.py            rule, board and viewer tests
output/                     generated replays (ignored by git)
```

## Requirements

Python 3.10 or newer. The engine only uses the standard library.

## Usage

Run the tests:

```
python -m unittest
```

Watch a game in the browser (step through rounds, play/pause, arrow keys):

```
python -m nochmal.viewer --player greedy --seed 1 --open
```

This writes `output/game.html`, a single self-contained file.

Compare the baseline players:

```
python -m nochmal.simulate --games 200
```

Regenerate the placeholder board:

```
python -m nochmal.make_placeholder_board --out boards/placeholder.txt --seed 42
```

## Board format

A board is a text file with 7 rows of 15 cells (columns A–O), separated by spaces.
Lines starting with `#` are comments.

| Letter | Color  |
|--------|--------|
| `g`    | green  |
| `y`    | yellow |
| `b`    | blue   |
| `p`    | pink   |
| `o`    | orange |

An uppercase letter marks a cell with a star, e.g. `G` is a green cell with a star.

## The standard board

`boards/standard.txt` was transcribed from a product photo. Most cells were read
directly. Ten cells were hidden under a pen, and two stars were hidden under crosses.
They were derived from two properties of the board, which the visible part shows:

- every color has exactly one block of each size 1, 2, 3, 4, 5 and 6 (21 cells per color),
- every column has exactly one star.

The tests check both properties. The derived cells are listed in the file header and
should still be checked against a real pad.

## Rules as implemented (solo mode)

- Each turn three color dice (5 colors + joker) and three number dice (1–5 + joker) are rolled.
- Any color die may be combined with any number die. Passing is allowed.
- The marked cells must all have the chosen color, form one connected group of exactly
  the chosen size, and touch column H or an already marked cell.
- Using a joker die costs one of the 8 joker boxes; the engine always uses the
  cheapest way to make a move.
- Scoring: completed columns (5-3-3-3-2-2-2-1-2-2-2-3-3-3-5), +5 per completed color,
  +1 per unused joker, −2 per unmarked star.
- The game ends after 30 rounds or once two colors are complete.

Open questions to verify against the rule book: the exact solo game length and
end condition, and the faces of the number dice.

## Baseline results (standard board, 200 games each)

| Player | Mean score | Best |
|--------|-----------:|-----:|
| random |      −14.9 |   −3 |
| greedy |      +17.2 |   33 |

## Roadmap

1. Train an agent that scores the state *after* each move (afterstate value learning,
   TD learning with a small PyTorch network).
2. Speed up the engine (bitboards) for millions of games.
3. Multiplayer with self-play.
