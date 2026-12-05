"""International draughts rules engine (app.services.games.checkers.rules): geometry, simple moves, mandatory and majority captures, flying kings,
promotion, game end, draw rules, and a property test over random games."""

import random
import unittest

from app.services.games.checkers import rules
from app.services.games.checkers.rules import START_BOARD, _square as sq, apply_move, find_move, legal_moves, notation, outcome


def put(**pieces) -> str:
    """Board from {"r5c4": "w", ...} (row / column of the square)."""
    cells = ["."] * 50
    for key, piece in pieces.items():
        r, c = key[1:].split("c")
        n = sq(int(r), int(c))
        assert n is not None, key
        cells[n] = piece
    return "".join(cells)


def paths(board, color):
    return [m.path for m in legal_moves(board, color)]


class TestGeometry(unittest.TestCase):
    def test_squares_and_corners(self):
        self.assertEqual((rules._row(0), rules._col(0)), (0, 1))
        self.assertEqual((rules._row(5), rules._col(5)), (1, 0))
        self.assertEqual((rules._row(45), rules._col(45)), (9, 0))
        self.assertEqual((rules._row(49), rules._col(49)), (9, 8))
        self.assertIsNone(sq(0, 0))  # light square
        self.assertEqual(sq(9, 0), 45)
        self.assertEqual(len(START_BOARD), 50)
        self.assertEqual(rules.count(START_BOARD), {"w": 20, "W": 0, "b": 20, "B": 0})

    def test_every_square_has_consistent_diagonals(self):
        for n in range(50):
            for d, ray in enumerate(rules.RAYS[n]):
                dr, dc = rules._DIRS[d]
                for k, s in enumerate(ray, start=1):
                    self.assertEqual((rules._row(s), rules._col(s)), (rules._row(n) + dr * k, rules._col(n) + dc * k))


class TestSimpleMoves(unittest.TestCase):
    def test_start_position_has_nine_moves_each_and_no_capture(self):
        for color in ("w", "b"):
            moves = legal_moves(START_BOARD, color)
            self.assertEqual(len(moves), 9)
            self.assertFalse(any(m.is_capture for m in moves))

    def test_man_moves_forward_only(self):
        board = put(r5c4="w")
        self.assertEqual(sorted(paths(board, "w")), sorted([(sq(5, 4), sq(4, 3)), (sq(5, 4), sq(4, 5))]))
        board = put(r4c3="b")
        self.assertEqual(sorted(paths(board, "b")), sorted([(sq(4, 3), sq(5, 2)), (sq(4, 3), sq(5, 4))]))

    def test_blocked_man_has_no_move(self):
        board = put(r5c4="w", r4c3="w", r4c5="w", r3c2="w", r3c6="w")
        self.assertNotIn((sq(5, 4), sq(4, 3)), paths(board, "w"))
        self.assertNotIn((sq(5, 4), sq(4, 5)), paths(board, "w"))

    def test_flying_king_moves_along_whole_diagonals(self):
        board = put(r9c0="W")
        self.assertEqual(len(legal_moves(board, "w")), 9)
        blocked = put(r9c0="W", r6c3="w")
        self.assertEqual(len(legal_moves(blocked, "w")) - len([m for m in legal_moves(blocked, "w") if m.path[0] == sq(6, 3)]), 2)  # (8,1) (7,2) only


class TestCaptures(unittest.TestCase):
    def test_capture_is_mandatory(self):
        board = put(r5c4="w", r4c3="b", r9c0="w")
        moves = legal_moves(board, "w")
        self.assertEqual([m.path for m in moves], [(sq(5, 4), sq(3, 2))])
        self.assertEqual(moves[0].captured, (sq(4, 3),))

    def test_man_captures_backwards(self):
        board = put(r5c4="w", r6c5="b")
        self.assertEqual(paths(board, "w"), [(sq(5, 4), sq(7, 6))])

    def test_no_capture_when_landing_is_occupied(self):
        board = put(r5c4="w", r4c3="b", r3c2="b")
        self.assertTrue(all(not m.is_capture for m in legal_moves(board, "w")))

    def test_majority_rule_forces_the_longest_sequence(self):
        board = put(r7c2="w", r6c3="b", r4c5="b", r9c8="w", r8c7="b")
        moves = legal_moves(board, "w")
        self.assertTrue(all(len(m.captured) == 2 for m in moves))
        self.assertEqual([m.path for m in moves], [(sq(7, 2), sq(5, 4), sq(3, 6))])

    def test_multiple_capture_continues_and_removes_all_pieces(self):
        board = put(r7c2="w", r6c3="b", r4c5="b")
        move = find_move(board, "w", [sq(7, 2), sq(5, 4), sq(3, 6)])
        self.assertIsNotNone(move)
        after = apply_move(board, move)
        self.assertEqual(rules.count(after), {"w": 1, "W": 0, "b": 0, "B": 0})
        self.assertEqual(after[sq(3, 6)], "w")

    def test_a_partial_sequence_is_not_a_legal_move(self):
        board = put(r7c2="w", r6c3="b", r4c5="b")
        self.assertIsNone(find_move(board, "w", [sq(7, 2), sq(5, 4)]))

    def test_captured_piece_stays_until_the_end_and_cannot_be_jumped_twice(self):
        # a ring of four black men around the white man: the man can take all four, each once, ending where it started
        board = put(r5c4="w", r4c3="b", r2c3="b", r2c5="b", r4c5="b")
        moves = legal_moves(board, "w")
        self.assertTrue(moves)
        for m in moves:
            self.assertEqual(len(set(m.captured)), len(m.captured))
        self.assertEqual(max(len(m.captured) for m in moves), 4)

    def test_flying_king_chooses_any_landing_square_behind_the_piece(self):
        board = put(r9c0="W", r6c3="b")
        moves = legal_moves(board, "w")
        self.assertEqual(sorted(m.path[-1] for m in moves), sorted(sq(r, 9 - r) for r in range(0, 6)))
        self.assertTrue(all(m.captured == (sq(6, 3),) for m in moves))

    def test_flying_king_cannot_jump_two_pieces_in_a_row_or_its_own(self):
        board = put(r9c0="W", r6c3="b", r5c4="b")
        self.assertTrue(all(not m.is_capture for m in legal_moves(board, "w")))
        # the own man blocks the king's diagonal; only that man can (and must) capture
        own = put(r9c0="W", r6c3="w", r5c4="b")
        self.assertEqual({m.path[0] for m in legal_moves(own, "w")}, {sq(6, 3)})
        self.assertTrue(all(m.is_capture for m in legal_moves(own, "w")))

    def test_king_continues_capturing_in_another_direction(self):
        board = put(r9c0="W", r6c3="b", r4c3="b")
        moves = legal_moves(board, "w")
        self.assertTrue(all(len(m.captured) == 2 for m in moves))
        self.assertIn(sq(5, 4), [m.path[1] for m in moves])


class TestPromotion(unittest.TestCase):
    def test_man_promotes_when_the_move_ends_on_the_back_row(self):
        board = put(r1c2="w")
        move = find_move(board, "w", [sq(1, 2), sq(0, 3)])
        self.assertEqual(apply_move(board, move)[sq(0, 3)], "W")
        black = put(r8c3="b")
        move = find_move(black, "b", [sq(8, 3), sq(9, 4)])
        self.assertEqual(apply_move(black, move)[sq(9, 4)], "B")

    def test_man_passing_the_back_row_during_a_capture_does_not_promote(self):
        board = put(r2c1="w", r1c2="b", r1c4="b")
        move = find_move(board, "w", [sq(2, 1), sq(0, 3), sq(2, 5)])
        self.assertIsNotNone(move)
        self.assertEqual(apply_move(board, move)[sq(2, 5)], "w")

    def test_capture_ending_on_the_back_row_promotes(self):
        board = put(r2c1="w", r1c2="b")
        move = find_move(board, "w", [sq(2, 1), sq(0, 3)])
        self.assertEqual(apply_move(board, move)[sq(0, 3)], "W")


class TestGameEnd(unittest.TestCase):
    def test_no_legal_move_loses(self):
        board = put(r0c1="w", r9c0="b")
        self.assertEqual(outcome(board, "w", 0, 1), ("b", "no_moves"))
        self.assertEqual(outcome(put(), "b", 0, 1), ("w", "no_moves"))

    def test_threefold_repetition_and_kings_rule_are_draws(self):
        board = put(r9c0="W", r0c1="B")
        self.assertEqual(outcome(board, "w", 0, 3), ("draw", "repetition"))
        self.assertEqual(outcome(board, "w", rules.KINGS_ONLY_DRAW_PLIES, 1), ("draw", "kings_rule"))
        self.assertEqual(outcome(board, "w", 10, 2), (None, None))

    def test_quiet_counter_counts_only_king_moves_without_capture(self):
        board = put(r9c0="W", r5c4="w")
        king_move = find_move(board, "w", [sq(9, 0), sq(8, 1)])
        man_move = find_move(board, "w", [sq(5, 4), sq(4, 3)])
        self.assertEqual(rules.next_quiet_count(7, board, king_move), 8)
        self.assertEqual(rules.next_quiet_count(7, board, man_move), 0)

    def test_notation(self):
        self.assertEqual(notation(rules.Move((31, 27), ())), "32-28")
        self.assertEqual(notation(rules.Move((27, 18, 9), (22, 13))), "28x19x10")


class TestRandomGames(unittest.TestCase):
    def test_random_playouts_keep_the_board_consistent(self):
        rng = random.Random(20261206)
        finished = 0
        for _ in range(25):
            board, color, quiet = START_BOARD, "w", 0
            seen = {rules.position_key(board, color): 1}
            for _ply in range(300):
                moves = legal_moves(board, color)
                if not moves:
                    finished += 1
                    break
                self.assertEqual(len({m.path for m in moves}), len(moves))
                if any(m.is_capture for m in moves):
                    self.assertTrue(all(m.is_capture for m in moves))
                    self.assertEqual(len({len(m.captured) for m in moves}), 1)  # majority rule: one length only
                move = rng.choice(moves)
                before = rules.count(board)
                after = apply_move(board, move)
                self.assertTrue(rules.validate_board(after))
                total_before, total_after = sum(before.values()), sum(rules.count(after).values())
                self.assertEqual(total_before - total_after, len(move.captured))
                self.assertEqual(len(set(move.captured)), len(move.captured))
                for victim in move.captured:
                    self.assertNotEqual(rules.owner(board[victim]), color)
                quiet = rules.next_quiet_count(quiet, board, move)
                board, color = after, rules.other(color)
                key = rules.position_key(board, color)
                seen[key] = seen.get(key, 0) + 1
                result, _ = outcome(board, color, quiet, seen[key])
                if result:
                    finished += 1
                    break
        self.assertGreater(finished, 0)


if __name__ == "__main__":
    unittest.main()
