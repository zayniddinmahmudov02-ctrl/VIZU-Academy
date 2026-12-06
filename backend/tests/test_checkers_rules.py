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


def sq8(r, c):
    n = rules._square(r, c, 8)
    assert n is not None, (r, c)
    return n


def put8(**pieces) -> str:
    cells = ["."] * 32
    for key, piece in pieces.items():
        r, c = key[1:].split("c")
        cells[sq8(int(r), int(c))] = piece
    return "".join(cells)


class TestShashka(unittest.TestCase):
    """Russian draughts 8x8 (the 32 character board): 3 rows of pieces, no majority rule, a man that reaches the last row during a capture continues as a king."""

    def test_geometry_and_start_position(self):
        self.assertEqual(len(rules.START_BOARD_8), 32)
        self.assertEqual(rules.count(rules.START_BOARD_8), {"w": 12, "W": 0, "b": 12, "B": 0})
        self.assertEqual(rules.START_BOARD_8, "b" * 12 + "." * 8 + "w" * 12)
        self.assertEqual((rules.size_of(rules.START_BOARD_8), rules.size_of(rules.START_BOARD)), (8, 10))
        self.assertEqual((rules._row(31, 8), rules._col(31, 8), rules._row(0, 8), rules._col(0, 8)), (7, 6, 0, 1))
        self.assertEqual((sq8(7, 0), sq8(0, 1)), (28, 0))  # bottom-left a1 is a dark square
        self.assertTrue(rules.validate_board(rules.START_BOARD_8) and rules.validate_board(START_BOARD) and not rules.validate_board("w" * 31))
        for color in ("w", "b"):
            self.assertEqual(len(legal_moves(rules.START_BOARD_8, color)), 7)
        for n in range(32):
            for d, ray in enumerate(rules.RAYS_8[n]):
                dr, dc = rules._DIRS[d]
                for k, s in enumerate(ray, start=1):
                    self.assertEqual((rules._row(s, 8), rules._col(s, 8)), (rules._row(n, 8) + dr * k, rules._col(n, 8) + dc * k))

    def test_notation_uses_algebraic_squares(self):
        self.assertEqual(rules.square_name(28, 8), "a1")
        self.assertEqual(rules.square_name(3, 8), "h8")
        self.assertEqual(rules.notation(rules.Move((sq8(5, 2), sq8(4, 3)), ()), 8), "c3-d4")
        self.assertEqual(rules.notation(rules.Move((sq8(7, 0), sq8(5, 2)), (sq8(6, 1),)), 8), "a1xc3")
        self.assertEqual(rules.notation(rules.Move((31, 27), ())), "32-28")  # the first edition keeps its numbers

    def test_man_captures_backwards_and_capture_is_mandatory(self):
        board = put8(r5c2="w", r6c3="b", r7c0="w")
        self.assertEqual(paths(board, "w"), [(sq8(5, 2), sq8(7, 4))])

    def test_there_is_no_majority_rule_the_player_may_choose_a_shorter_capture(self):
        # the white man at r5c2 can take one piece (b at r4c1 -> r3c0) or two (r4c3 -> r3c4 then r2c3.. -> r1c2)
        board = put8(r5c2="w", r4c1="b", r4c3="b", r2c3="b")
        moves = legal_moves(board, "w")
        self.assertEqual(sorted(len(m.captured) for m in moves), [1, 2])

    def test_a_capture_must_be_played_to_the_end(self):
        board = put8(r7c2="w", r6c3="b", r4c5="b")
        self.assertEqual(paths(board, "w"), [(sq8(7, 2), sq8(5, 4), sq8(3, 6))])
        self.assertIsNone(find_move(board, "w", [sq8(7, 2), sq8(5, 4)]))

    def test_man_reaching_the_last_row_during_a_capture_becomes_a_king_and_continues(self):
        board = put8(r2c1="w", r1c2="b", r2c5="b")
        moves = legal_moves(board, "w")
        self.assertEqual([m.path for m in moves], [(sq8(2, 1), sq8(0, 3), sq8(3, 6)), (sq8(2, 1), sq8(0, 3), sq8(4, 7))])  # the king may land behind the piece
        self.assertEqual(apply_move(board, moves[0])[sq8(3, 6)], "W")  # international rules would keep a man here (tested above)
        # a man that just walks onto the last row is promoted too
        walk = find_move(put8(r1c2="w"), "w", [sq8(1, 2), sq8(0, 3)])
        self.assertEqual(apply_move(put8(r1c2="w"), walk)[sq8(0, 3)], "W")

    def test_flying_king_must_choose_a_landing_square_that_allows_the_next_capture(self):
        board = put8(r7c0="W", r5c2="b", r3c2="b")
        moves = legal_moves(board, "w")
        self.assertTrue(moves)
        self.assertTrue(all(len(m.captured) == 2 for m in moves))
        self.assertEqual({m.path[1] for m in moves}, {sq8(4, 3)})

    def test_king_moves_along_whole_diagonals(self):
        self.assertEqual(len(legal_moves(put8(r7c0="W"), "w")), 7)

    def test_kings_only_draw_after_30_plies_and_threefold_repetition(self):
        board = put8(r7c0="W", r0c1="B")
        self.assertEqual(outcome(board, "w", 29, 1), (None, None))
        self.assertEqual(outcome(board, "w", rules.KINGS_ONLY_DRAW_PLIES_8, 1), ("draw", "kings_rule"))
        self.assertEqual(outcome(board, "w", 0, 3), ("draw", "repetition"))
        self.assertEqual(outcome(put8(r7c0="w"), "b", 0, 1), ("w", "no_moves"))

    def test_random_playouts_keep_the_board_consistent(self):
        rng = random.Random(8)
        finished = 0
        for _ in range(25):
            board, color, quiet = rules.START_BOARD_8, "w", 0
            seen = {rules.position_key(board, color): 1}
            for _ply in range(300):
                moves = legal_moves(board, color)
                if not moves:
                    finished += 1
                    break
                self.assertEqual(len({m.path for m in moves}), len(moves))
                if any(m.is_capture for m in moves):
                    self.assertTrue(all(m.is_capture for m in moves))
                move = rng.choice(moves)
                after = apply_move(board, move)
                self.assertTrue(rules.validate_board(after))
                self.assertEqual(sum(rules.count(board).values()) - sum(rules.count(after).values()), len(move.captured))
                self.assertEqual(len(set(move.captured)), len(move.captured))
                quiet = rules.next_quiet_count(quiet, board, move)
                board, color = after, rules.other(color)
                key = rules.position_key(board, color)
                seen[key] = seen.get(key, 0) + 1
                if outcome(board, color, quiet, seen[key])[0]:
                    finished += 1
                    break
        self.assertGreater(finished, 0)


class TestBot(unittest.TestCase):
    def test_every_level_returns_a_legal_move_and_none_without_moves(self):
        from app.services.games.checkers import bot

        board = rules.START_BOARD_8
        for level in (1, 2, 3):
            move = bot.choose(board, "w", level, random.Random(level))
            self.assertIn(move.path, [m.path for m in legal_moves(board, "w")])
        self.assertIsNone(bot.choose(put8(r7c0="w"), "b", 3))

    def test_the_bot_plays_the_mandatory_capture_at_every_level(self):
        from app.services.games.checkers import bot

        # white to move must capture (b at r4c3); only one capture: the bot plays it
        board = put8(r5c2="w", r4c3="b", r7c6="w", r0c1="b")
        for level in (1, 2, 3):
            self.assertEqual(bot.choose(board, "w", level, random.Random(1)).captured, (sq8(4, 3),))

    def test_hard_bot_beats_the_easy_bot(self):
        from app.services.games.checkers import bot

        wins = {"hard": 0, "easy": 0}
        for g in range(2):  # the hard bot plays white once and black once
            board, color, quiet, rng = rules.START_BOARD_8, "w", 0, random.Random(g)
            hard_color = "b" if g % 2 else "w"
            seen = {}
            for _ in range(250):
                move = bot.choose(board, color, 3 if color == hard_color else 1, rng)
                if move is None:
                    wins["hard" if color != hard_color else "easy"] += 1
                    break
                quiet = rules.next_quiet_count(quiet, board, move)
                board, color = rules.apply_move(board, move), rules.other(color)
                key = rules.position_key(board, color)
                seen[key] = seen.get(key, 0) + 1
                result, _ = outcome(board, color, quiet, seen[key])
                if result:
                    if result != "draw":
                        wins["hard" if result == hard_color else "easy"] += 1
                    break
        self.assertGreater(wins["hard"], wins["easy"])


if __name__ == "__main__":
    unittest.main()
