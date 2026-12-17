import random
import unittest
from pathlib import Path

from nochmal.engine import (COLORS, COLS, ROWS, START_COL, START_JOKERS, PASS, Board, Move,
                            State, play_game)
from nochmal.policies import greedy_policy, random_policy
from nochmal.viewer import record_game, render_html

BOARDS = Path(__file__).resolve().parent.parent / "boards"
PLACEHOLDER = BOARDS / "placeholder.txt"
STANDARD = BOARDS / "standard.txt"

# Small hand-made test board: column H (index 7) is blue,
# everything left of it green, right of it yellow; one star in the top right corner.
ROW = "g g g g g g g b y y y y y y y"
TEXT = "\n".join([ROW.replace("y y y y y y y", "y y y y y y Y")] + [ROW] * 6)


class Rules(unittest.TestCase):
    def setUp(self):
        self.board = Board(TEXT)

    def test_board_is_loaded(self):
        self.assertEqual(self.board.color[0][START_COL], "b")
        self.assertTrue(self.board.star[0][14])
        self.assertFalse(self.board.star[1][14])

    def test_wrong_format_is_rejected(self):
        with self.assertRaises(ValueError):
            Board("g g g")

    def test_first_move_only_in_column_h(self):
        s = State(self.board)
        moves = s.legal_moves(["g", "g", "g"], [1, 1, 1])
        self.assertEqual(moves, [PASS])  # green is not in column H
        moves = s.legal_moves(["b", "b", "b"], [2, 2, 2])
        self.assertEqual(len(moves), 1 + 6)  # 6 vertical pairs in column H
        for m in moves[1:]:
            self.assertTrue(all(c == START_COL for _, c in m.cells))

    def test_group_must_be_connected_and_adjacent(self):
        s = State(self.board)
        s.apply(Move(frozenset({(0, START_COL)}), 0))
        for m in s.legal_moves(["y"] * 3, [2] * 3)[1:]:
            cells = sorted(m.cells)
            self.assertTrue(any(c == START_COL + 1 and r == 0 for r, c in cells),
                            f"not adjacent: {cells}")

    def test_joker_costs(self):
        s = State(self.board)
        moves = s.legal_moves(["?", "g", "g"], ["?", 5, 5])
        # blue only via the color joker, a single cell only via the number joker -> 2 jokers
        single = [m for m in moves if len(m.cells) == 1]
        self.assertTrue(single)
        self.assertTrue(all(m.jokers_used == 2 for m in single))
        five = [m for m in moves if len(m.cells) == 5]
        self.assertTrue(all(m.jokers_used == 1 for m in five))

    def test_no_jokers_left(self):
        s = State(self.board, jokers=0)
        self.assertEqual(s.legal_moves(["?"] * 3, ["?"] * 3), [PASS])

    def test_scoring(self):
        s = State(self.board)
        # start: 8 jokers, one open star
        self.assertEqual(s.score(), START_JOKERS - 2)
        s.marked = {(r, START_COL) for r in range(ROWS)}
        # column H complete (+1) and color blue complete (+5)
        self.assertEqual(s.completed_columns(), [START_COL])
        self.assertEqual(s.completed_colors(), ["b"])
        self.assertEqual(s.score(), 1 + 5 + START_JOKERS - 2)
        s.marked.add((0, 14))
        self.assertEqual(s.score(), 1 + 5 + START_JOKERS)

    def test_game_ends_after_two_colors(self):
        s = State(self.board)
        self.assertFalse(s.game_over())
        s.marked = {(r, c) for r in range(ROWS) for c in range(START_COL, COLS)}
        self.assertTrue(s.game_over())

    def test_comment_lines_are_ignored(self):
        board = Board("# a comment\n" + TEXT)
        self.assertEqual(board.color[0][START_COL], "b")

    def test_full_games_run(self):
        rng = random.Random(0)
        for path in (PLACEHOLDER, STANDARD):
            board = Board.load(path)
            for policy in (random_policy, greedy_policy):
                score = play_game(board, policy, rng)
                self.assertIsInstance(score, int)


class StandardBoard(unittest.TestCase):
    """Structure of the real board, used to derive the cells hidden on the photo."""

    def setUp(self):
        self.board = Board.load(STANDARD)

    def test_each_color_has_one_block_of_each_size_1_to_6(self):
        for col in COLORS:
            sizes = sorted(len(reg) for reg in self.board.regions
                           if self.board.color[next(iter(reg))[0]][next(iter(reg))[1]] == col)
            self.assertEqual(sizes, [1, 2, 3, 4, 5, 6], col)

    def test_one_star_per_column(self):
        for c in range(COLS):
            self.assertEqual(sum(self.board.star[r][c] for r in range(ROWS)), 1, c)


class Viewer(unittest.TestCase):
    def test_replay_html_contains_every_round(self):
        board = Board.load(STANDARD)
        steps = record_game(board, greedy_policy, random.Random(0))
        self.assertEqual(steps[0]["round"], 0)
        self.assertEqual(steps[-1]["round"], len(steps) - 1)
        html = render_html(board, steps, "test")
        self.assertIn("<!DOCTYPE html>", html)
        self.assertNotIn("__DATA__", html)


if __name__ == "__main__":
    unittest.main()
