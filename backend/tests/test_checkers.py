"""Shashka (online Russian draughts 8x8): Elo and ranks, the motivation words, the API contract, and — against PostgreSQL (VIZU_WB_TEST_DB_URL = a migrated test
database) — matchmaking, private rooms, server-side move validation, one stored card per valid move, clocks, resign / draw / timeout / abandon, the
rating update (exactly once), leaderboards and the admin rules, game lengths 3 / 5 / 7, the daily limit and bot games. The rules engine itself is covered by test_checkers_rules."""

import os
import threading
import unittest
import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from fastapi import HTTPException

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")


class TestConfig(unittest.TestCase):
    def test_elo_is_symmetric_and_bounded(self):
        from app.services.games.checkers import config

        self.assertAlmostEqual(config.expected_score(1000, 1000), 0.5)
        self.assertGreater(config.expected_score(1200, 1000), 0.7)
        self.assertEqual(config.new_rating(1000, 1000, 1.0, 24), 1012)
        self.assertEqual(config.new_rating(1000, 1000, 0.0, 24), 988)
        self.assertEqual(config.new_rating(1000, 1000, 0.5, 24), 1000)  # equal players drawing: nothing moves
        self.assertGreater(config.new_rating(1000, 1400, 0.5, 24), 1000)  # a draw against a stronger player gains
        self.assertLess(config.new_rating(1400, 1000, 0.5, 24), 1400)
        self.assertEqual(config.new_rating(105, 105, 0.0, 64), config.RATING_FLOOR)  # a loss never drops below the floor
        cfg = config.DEFAULTS
        self.assertEqual((config.k_for(0, cfg), config.k_for(9, cfg), config.k_for(10, cfg)), (40, 40, 24))

    def test_rank_names(self):
        from app.services.games.checkers import config

        names = [(r, config.rank_for(r)["name"]) for r in (100, 899, 900, 1000, 1100, 1300, 1500, 1699, 1700, 2600)]
        self.assertEqual([n for _, n in names], ["Anfänger", "Anfänger", "Amateur", "Amateur", "Fortgeschritten", "Experte", "Meister", "Meister", "Großmeister", "Großmeister"])
        self.assertIsNone(config.rank_for(2000)["next_at"])
        self.assertEqual(config.rank_for(1000)["next_at"], 1100)

    def test_settings_have_sane_ranges(self):
        from app.services.games.checkers import config

        for key, (default, lo, hi, _) in config.SETTINGS.items():
            self.assertTrue(lo <= default <= hi, key)
        self.assertEqual(config.DEFAULTS["vocab_card_ms"], 2500)
        self.assertEqual([config.match_window(s) for s in (0, 9, 10, 24, 25, 99)], [100, 100, 250, 250, None, None])


class TestVocabulary(unittest.TestCase):
    def test_shipped_words_are_complete_and_clean(self):
        from app.services.games.checkers import vocab

        words = vocab.shipped_words()
        self.assertGreaterEqual(len(words), 50)
        self.assertEqual(len({w["german"].lower() for w in words}), len(words))
        for w in words:
            with self.subTest(word=w["german"]):
                self.assertTrue(w["german"].strip() and w["uzbek"].strip())
                self.assertIn(w["level"], vocab.LEVELS)
                self.assertIn(w["kind"], vocab.KINDS)
                self.assertTrue(w["german"][0].isupper())
                self.assertFalse(any(c in w["german"] + w["uzbek"] for c in "<>{}"))
                self.assertLessEqual(len(w["german"]), 80)
        by = {w["german"]: w["uzbek"] for w in words}
        for de, uz in (("Durchhalten", "Davom etish, taslim bo‘lmaslik"), ("Geduld", "Sabr"), ("Strategie", "Strategiya"), ("Mut", "Jasorat"), ("Konzentration", "Diqqatni jamlash"),
                       ("Erfolg", "Muvaffaqiyat"), ("Weiter", "Davom et!"), ("Stark", "Kuchli"), ("Gewinnen", "G‘alaba qozonmoq"), ("Denken", "Fikrlamoq")):
            self.assertEqual(by.get(de), uz)
        self.assertEqual(set(w["level"] for w in words), set(vocab.LEVELS))

    def test_pick_is_deterministic_and_does_not_repeat_in_a_cycle(self):
        from app.services.games.checkers import vocab

        cards = [{"id": None, "german": f"W{i}", "uzbek": "x"} for i in range(30)]
        match_id = uuid.uuid4()
        with patch.object(vocab, "pool", return_value=cards):
            seq = [vocab.pick(None, match_id, ply)["german"] for ply in range(1, 31)]
            again = [vocab.pick(None, match_id, ply)["german"] for ply in range(1, 31)]
            other = [vocab.pick(None, uuid.uuid4(), ply)["german"] for ply in range(1, 31)]
            wrap = [vocab.pick(None, match_id, ply)["german"] for ply in range(31, 61)]
        self.assertEqual(seq, again)
        self.assertEqual(len(set(seq)), 30)  # every word once before any repeats
        self.assertNotEqual(seq, other)
        self.assertEqual(seq, wrap)  # the cycle restarts; a card is never the same as the previous one
        self.assertNotEqual(seq[-1], wrap[0])


class TestApiContract(unittest.TestCase):
    def test_routes_are_mounted_twice_and_guarded(self):
        try:
            from fastapi.testclient import TestClient
        except Exception:  # pragma: no cover
            self.skipTest("httpx missing")
        from app.main import app

        client = TestClient(app)
        mid = uuid.uuid4()
        for path in ("/games/checkers/home", "/games/checkers/me", "/games/checkers/leaderboard", "/games/checkers/matches/current", f"/games/checkers/matches/{mid}",
                     f"/games/checkers/matches/{mid}/replay", "/admin/games/checkers/overview", "/admin/games/checkers/words", "/admin/games/checkers/settings"):
            for prefix in ("", "/api/v1"):
                with self.subTest(path=prefix + path):
                    self.assertEqual(client.get(prefix + path).status_code, 401)
        for path, body in (("/games/checkers/queue", None), ("/games/checkers/rooms", None), ("/games/checkers/bot", {"level": 1}), ("/games/checkers/rooms/join", {"code": "ABCDEF"}),
                           (f"/games/checkers/matches/{mid}/move", {"ply": 0, "path": [31, 27]}), (f"/games/checkers/matches/{mid}/resign", None),
                           (f"/games/checkers/matches/{mid}/draw/offer", None), (f"/games/checkers/matches/{mid}/report", {"reason": "other"})):
            with self.subTest(path=path):
                self.assertEqual(client.post("/api/v1" + path, json=body).status_code, 401)
        self.assertEqual(client.put("/api/v1/admin/games/checkers/settings", json={"values": {"k_factor": 20}}).status_code, 401)
        self.assertEqual(client.post("/api/v1/admin/games/checkers/words", json={"german": "X", "uzbek": "Y"}).status_code, 401)

    def test_bodies_reject_client_supplied_results(self):
        from pydantic import ValidationError

        from app.api.games.router import MoveIn, ReportIn, RoomJoinIn

        for bad in ({"ply": 0, "path": [31, 27], "winner": "w"}, {"ply": 0, "path": [31, 27], "rating": 3000}, {"ply": 0, "path": [31, 27], "board": "w" * 50},
                    {"ply": -1, "path": [31, 27]}, {"ply": 0, "path": [31]}):
            with self.subTest(bad=bad), self.assertRaises(ValidationError):
                MoveIn(**bad)
        with self.assertRaises(HTTPException):
            MoveIn(ply=0, path=[31, 99]).squares()
        with self.assertRaises(ValidationError):
            ReportIn(reason="cheating", user_id="x")
        with self.assertRaises(ValidationError):
            RoomJoinIn(code="ABCDEF", rating=1)

    def test_start_bodies_accept_only_the_offered_lengths_and_levels(self):
        from pydantic import ValidationError

        from app.api.games.router import BotIn, StartIn

        self.assertEqual((StartIn().minutes, StartIn(minutes=7).minutes, BotIn(level=3, minutes=3).level), (None, 7, 3))
        for bad in ({"minutes": 4}, {"minutes": 60}, {"minutes": 5, "rated": True}):
            with self.subTest(bad=bad), self.assertRaises(ValidationError):
                StartIn(**bad)
        for bad in ({"level": 0}, {"level": 4}, {"minutes": 5}, {"level": 1, "board": "w" * 32}):
            with self.subTest(bad=bad), self.assertRaises(ValidationError):
                BotIn(**bad)


@unittest.skipUnless(DB_URL, "integration test: set VIZU_WB_TEST_DB_URL to a migrated test database")
class TestCheckersDb(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        from app.models.user import User

        cls.engine = create_engine(DB_URL)
        cls.Session = sessionmaker(bind=cls.engine)
        db = cls.Session()
        tag = uuid.uuid4().hex[:6]

        def user(role, name):
            u = User(email=f"ck-{name}-{tag}@test.local", username=f"ck_{name}_{tag}", password_hash="x", is_active=True, is_verified=True, is_superuser=False,
                     role=role, is_banned=False, preferred_language="uz", first_name=name.capitalize())
            db.add(u)
            return u

        cls.u = {n: user(r, n) for n, r in (("anna", "STUDENT"), ("bek", "STUDENT"), ("carl", "STUDENT"), ("editor", "CONTENT_MANAGER"), ("boss", "SUPER_ADMIN"))}
        db.commit()
        cls.ids = {k: v.id for k, v in cls.u.items()}
        db.close()

    @classmethod
    def _wipe(cls, db):
        from sqlalchemy import text

        db.execute(text("TRUNCATE checkers_moves, checkers_rating_history, checkers_reports, checkers_queue, checkers_matches, checkers_players, checkers_settings CASCADE"))
        db.execute(text("DELETE FROM audit_logs WHERE action LIKE 'checkers_%'"))
        db.commit()

    @classmethod
    def tearDownClass(cls):
        db = cls.Session()
        cls._wipe(db)
        db.close()
        cls.engine.dispose()

    def setUp(self):
        from app.models.user import User
        from app.services.games.checkers import vocab

        self.db = self.Session()
        self._wipe(self.db)
        vocab.invalidate()
        self.user = {k: self.db.get(User, v) for k, v in self.ids.items()}
        self.clock = datetime.now(timezone.utc)

    def tearDown(self):
        self.db.rollback()
        self.db.close()

    # helpers

    def _at(self, seconds=0):
        return patch("app.services.games.checkers.matches._now", return_value=self.clock + timedelta(seconds=seconds))

    def _status(self, fn, *args, **kwargs):
        with self.assertRaises(HTTPException) as ctx:
            fn(*args, **kwargs)
        return ctx.exception.status_code, str(ctx.exception.detail).split(":")[0]

    def _pair(self, a="anna", b="bek"):
        from app.services.games.checkers import matches

        with self._at(0):
            first = matches.queue(self.db, self.user[a])
            self.assertEqual(first["status"], "queued")
            second = matches.queue(self.db, self.user[b])
        self.assertEqual(second["status"], "active")
        return second["id"]

    def _colors(self, mid):
        from app.services.games.checkers import matches

        with self._at(0):
            a = matches.state(self.db, uuid.UUID(mid), self.user["anna"])
        return ("anna", "bek") if a["my_color"] == "w" else ("bek", "anna")  # (white, black)

    def _play(self, mid, plies, t=0):
        """Play `plies` legal moves (always the first legal one); returns the last view."""
        from app.services.games.checkers import matches

        view = None
        for _ in range(plies):
            white, black = self._colors(mid)
            with self._at(t):
                s = matches.state(self.db, uuid.UUID(mid), self.user["anna"])
                mover = white if s["turn"] == "w" else black
                view = matches.state(self.db, uuid.UUID(mid), self.user[mover])
                self.assertTrue(view["legal"], "the player to move has legal moves")
                view = matches.move(self.db, self.user[mover], uuid.UUID(mid), view["ply"], view["legal"][0]["path"])
            if view["status"] != "active":
                break
        return view

    def _poll(self, mid, who, t):
        from app.services.games.checkers import matches

        with self._at(t):
            return matches.state(self.db, uuid.UUID(mid), self.user[who])

    def _player(self, who):
        from app.models.checkers import CheckersPlayer

        self.db.expire_all()
        return self.db.query(CheckersPlayer).filter_by(user_id=self.ids[who]).one()

    # matchmaking and rooms

    def test_quick_match_pairs_two_waiting_players_once(self):
        from app.models.checkers import CheckersMatch, CheckersQueue
        from app.services.games.checkers import matches

        with self._at(0):
            self.assertEqual(matches.queue(self.db, self.user["anna"])["status"], "queued")
            self.assertEqual(matches.queue(self.db, self.user["anna"])["status"], "queued")  # repeating the call never doubles the entry
            self.assertEqual(self.db.query(CheckersQueue).count(), 1)
            b = matches.queue(self.db, self.user["bek"])
            self.assertEqual((b["status"], b["mode"], b["ply"], b["turn"]), ("active", "rated", 0, "w"))
            a = matches.current(self.db, self.user["anna"])
            self.assertEqual(a["id"], b["id"])
            self.assertEqual({a["my_color"], b["my_color"]}, {"w", "b"})
            # a player with an open match gets the same match back instead of a second one
            self.assertEqual(matches.queue(self.db, self.user["anna"])["id"], b["id"])
            self.assertEqual(matches.queue(self.db, self.user["bek"])["id"], b["id"])
            self.assertEqual(matches.queue(self.db, self.user["carl"])["status"], "queued")
        self.assertEqual(self.db.query(CheckersMatch).count(), 1)
        self.assertEqual(self.db.query(CheckersQueue).count(), 1)  # only carl waits

    def test_rating_window_widens_with_the_waiting_time(self):
        from app.services.games.checkers import matches

        matches.get_player(self.db, self.ids["bek"]).rating = 1400
        self.db.commit()
        with self._at(0):
            matches.queue(self.db, self.user["anna"])
            self.assertEqual(matches.queue(self.db, self.user["bek"])["status"], "queued")  # 400 apart
        with self._at(12):
            matches.queue(self.db, self.user["anna"])
            self.assertEqual(matches.queue(self.db, self.user["bek"])["status"], "queued")  # window 250
        with self._at(26):
            self.assertEqual(matches.queue(self.db, self.user["anna"])["status"], "active")  # any rating

    def test_stale_queue_entries_are_dropped(self):
        from app.models.checkers import CheckersQueue
        from app.services.games.checkers import matches

        with self._at(0):
            matches.queue(self.db, self.user["anna"])
        with self._at(60):
            self.assertEqual(matches.queue(self.db, self.user["bek"])["status"], "queued")
        self.assertEqual(self.db.query(CheckersQueue).count(), 1)

    def test_leave_queue(self):
        from app.models.checkers import CheckersQueue
        from app.services.games.checkers import matches

        with self._at(0):
            matches.queue(self.db, self.user["anna"])
            matches.leave_queue(self.db, self.user["anna"])
            self.assertEqual(self.db.query(CheckersQueue).count(), 0)
            self.assertEqual(matches.queue(self.db, self.user["bek"])["status"], "queued")

    def test_private_room_code_join_and_rules(self):
        from app.services.games.checkers import matches

        with self._at(0):
            room = matches.create_room(self.db, self.user["anna"])
            self.assertEqual((room["status"], room["mode"], len(room["room_code"])), ("waiting", "friendly", 6))
            self.assertEqual(self._status(matches.create_room, self.db, self.user["anna"]), (409, "MATCH_ALREADY_OPEN"))
            self.assertEqual(self._status(matches.join_room, self.db, self.user["anna"], room["room_code"]), (409, "OWN_ROOM"))
            self.assertEqual(self._status(matches.join_room, self.db, self.user["bek"], "ZZZZZZ"), (404, "ROOM_NOT_FOUND"))
            joined = matches.join_room(self.db, self.user["bek"], room["room_code"].lower())
            self.assertEqual((joined["status"], joined["mode"]), ("active", "friendly"))
            self.assertEqual(self._status(matches.join_room, self.db, self.user["carl"], room["room_code"]), (404, "ROOM_NOT_FOUND"))  # already full
            self.assertIsNone(matches.state(self.db, uuid.UUID(room["id"]), self.user["anna"])["room_code"])

    def test_cancel_room(self):
        from app.services.games.checkers import matches

        with self._at(0):
            room = matches.create_room(self.db, self.user["anna"])
            self.assertEqual(self._status(matches.cancel_room, self.db, self.user["bek"], uuid.UUID(room["id"])), (403, "NOT_A_PLAYER"))
            self.assertEqual(matches.cancel_room(self.db, self.user["anna"], uuid.UUID(room["id"]))["status"], "cancelled")
            self.assertIsNone(matches.current(self.db, self.user["anna"]))

    # moves

    def test_only_the_players_of_a_match_can_read_or_move(self):
        from app.services.games.checkers import matches

        mid = uuid.UUID(self._pair())
        with self._at(0):
            self.assertEqual(self._status(matches.state, self.db, mid, self.user["carl"]), (403, "NOT_A_PLAYER"))
            self.assertEqual(self._status(matches.move, self.db, self.user["carl"], mid, 0, [31, 27]), (403, "NOT_A_PLAYER"))
            self.assertEqual(self._status(matches.resign, self.db, self.user["carl"], mid), (403, "NOT_A_PLAYER"))
            self.assertEqual(self._status(matches.draw_action, self.db, self.user["carl"], mid, "offer"), (403, "NOT_A_PLAYER"))
            self.assertEqual(self._status(matches.state, self.db, uuid.uuid4(), self.user["anna"]), (404, "MATCH_NOT_FOUND"))

    def test_move_validation_turn_and_replay_protection(self):
        from app.models.checkers import CheckersMove
        from app.services.games.checkers import matches

        mid = self._pair()
        white, black = self._colors(mid)
        with self._at(0):
            s = matches.state(self.db, uuid.UUID(mid), self.user[white])
            self.assertEqual(len(s["legal"]), 7)  # Shashka 8x8: 7 first moves
            self.assertEqual(matches.state(self.db, uuid.UUID(mid), self.user[black])["legal"], [])  # the opponent gets no hints
            path = s["legal"][0]["path"]
            self.assertEqual(self._status(matches.move, self.db, self.user[black], uuid.UUID(mid), 0, path), (409, "NOT_YOUR_TURN"))
            self.assertEqual(self._status(matches.move, self.db, self.user[white], uuid.UUID(mid), 0, [0, 5]), (422, "ILLEGAL_MOVE"))
            self.assertEqual(self._status(matches.move, self.db, self.user[white], uuid.UUID(mid), 0, [path[0], path[0]]), (422, "ILLEGAL_MOVE"))
            self.assertEqual(self._status(matches.move, self.db, self.user[white], uuid.UUID(mid), 3, path), (409, "STALE_MOVE"))
            self.assertEqual(self.db.query(CheckersMove).count(), 0)  # nothing invalid was stored
            after = matches.move(self.db, self.user[white], uuid.UUID(mid), 0, path)
            self.assertEqual((after["ply"], after["turn"]), (1, "b"))
            # the very same request again (double click, network retry) changes nothing: it is no longer white's turn
            self.assertEqual(self._status(matches.move, self.db, self.user[white], uuid.UUID(mid), 0, path), (409, "NOT_YOUR_TURN"))
            self.assertEqual(self._status(matches.move, self.db, self.user[white], uuid.UUID(mid), 1, path), (409, "NOT_YOUR_TURN"))
            # black replaying an old ply number is stale
            self.assertEqual(self._status(matches.move, self.db, self.user[black], uuid.UUID(mid), 0, path), (409, "STALE_MOVE"))
        self.assertEqual(self.db.query(CheckersMove).count(), 1)

    def test_every_valid_move_stores_exactly_one_card_and_both_players_see_it(self):
        from app.models.checkers import CheckersMove
        from app.services.games.checkers import matches

        mid = self._pair()
        self._play(mid, 24)
        self.assertEqual(self.db.query(CheckersMove).filter_by(match_id=uuid.UUID(mid)).count(), 24)
        with self._at(1):
            a = matches.state(self.db, uuid.UUID(mid), self.user["anna"])
            b = matches.state(self.db, uuid.UUID(mid), self.user["bek"])
        self.assertEqual(a["moves"], b["moves"])
        self.assertEqual([m["ply"] for m in a["moves"]], list(range(1, 25)))
        german = [m["card"]["german"] for m in a["moves"]]
        self.assertTrue(all(m["card"] and m["card"]["german"] and m["card"]["uzbek"] for m in a["moves"]))
        self.assertEqual(len(set(german)), 24)  # no immediate repetition (and none at all inside one cycle of the 60 words)
        # reconnecting / polling again reads the stored cards: never a new one
        with self._at(2):
            again = matches.state(self.db, uuid.UUID(mid), self.user["anna"])
            self.assertEqual(again["moves"], a["moves"])
            newer = matches.state(self.db, uuid.UUID(mid), self.user["anna"], since=20)
        self.assertEqual([m["ply"] for m in newer["moves"]], [21, 22, 23, 24])
        self.assertEqual(newer["moves"], a["moves"][20:])
        self.assertEqual(a["settings"]["vocab_card_ms"], 2500)

    def test_a_match_is_the_same_after_a_refresh_in_a_new_session(self):
        from app.models.user import User
        from app.services.games.checkers import matches

        mid = self._pair()
        self._play(mid, 7)
        with self._at(1):
            before = matches.state(self.db, uuid.UUID(mid), self.user["bek"])
        other = self.Session()
        try:
            with self._at(1):
                after = matches.current(other, other.get(User, self.ids["bek"]))
            self.assertEqual((after["id"], after["board"], after["ply"], after["turn"]), (before["id"], before["board"], before["ply"], before["turn"]))
            self.assertEqual(after["moves"], before["moves"])
        finally:
            other.close()

    def test_double_submit_from_two_sessions_moves_once(self):
        from app.models.checkers import CheckersMove
        from app.models.user import User
        from app.services.games.checkers import matches

        mid = self._pair()
        white, _ = self._colors(mid)
        with self._at(0):
            path = matches.state(self.db, uuid.UUID(mid), self.user[white])["legal"][0]["path"]
        results = []

        def submit():
            s = self.Session()
            try:
                with self._at(0):
                    matches.move(s, s.get(User, self.ids[white]), uuid.UUID(mid), 0, path)
                results.append("ok")
            except HTTPException as e:
                results.append(str(e.detail).split(":")[0])
            finally:
                s.close()

        threads = [threading.Thread(target=submit) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(results.count("ok"), 1)
        self.assertEqual(self.db.query(CheckersMove).filter_by(match_id=uuid.UUID(mid)).count(), 1)

    # results and rating

    def test_resign_updates_the_rating_exactly_once(self):
        from app.models.checkers import CheckersMatch, CheckersRatingHistory
        from app.services.games.checkers import matches

        mid = self._pair()
        self._play(mid, 8)
        white, black = self._colors(mid)
        with self._at(5):
            res = matches.resign(self.db, self.user[black], uuid.UUID(mid))
        self.assertEqual((res["status"], res["result"]["outcome"], res["result"]["reason"]), ("finished", "loss", "resign"))
        self.assertEqual((res["result"]["rating_before"], res["result"]["rating_after"], res["result"]["rating_delta"]), (1000, 980, -20))  # K 40 for new players
        w, b = self._player(white), self._player(black)
        self.assertEqual((w.rating, b.rating, w.wins, b.losses, w.games, w.rated_games), (1020, 980, 1, 1, 1, 1))
        # settling again (a second call, a retry, a late poll) changes nothing
        m = self.db.get(CheckersMatch, uuid.UUID(mid))
        with self._at(9):
            matches._settle(self.db, m, matches.settings_store.get_all(self.db), self.clock)
            self.assertEqual(self._status(matches.resign, self.db, self.user[white], uuid.UUID(mid)), (409, "MATCH_NOT_ACTIVE"))
            matches.state(self.db, uuid.UUID(mid), self.user["anna"])
        self.assertEqual((self._player(white).rating, self._player(black).rating, self._player(white).games), (1020, 980, 1))
        self.assertEqual(self.db.query(CheckersRatingHistory).count(), 2)
        self.assertTrue(m.rating_applied)
        self.assertEqual(self._status(matches.move, self.db, self.user[white], uuid.UUID(mid), 8, [0, 1]), (409, "MATCH_NOT_ACTIVE"))

    def test_an_early_resign_is_cancelled_without_rating_change(self):
        from app.services.games.checkers import matches

        mid = self._pair()
        self._play(mid, 2)
        white, black = self._colors(mid)
        with self._at(3):
            res = matches.resign(self.db, self.user[white], uuid.UUID(mid))
        self.assertEqual((res["status"], res["result"]["outcome"]), ("cancelled", "cancelled"))
        self.assertEqual((self._player(white).rating, self._player(black).rating, self._player(white).games), (1000, 1000, 0))

    def test_friendly_games_never_change_the_rating_but_count_in_the_statistics(self):
        from app.services.games.checkers import matches

        with self._at(0):
            room = matches.create_room(self.db, self.user["anna"])
            joined = matches.join_room(self.db, self.user["bek"], room["room_code"])
        mid = joined["id"]
        self._play(mid, 8)
        white, black = self._colors(mid)
        with self._at(5):
            res = matches.resign(self.db, self.user[black], uuid.UUID(mid))
        self.assertEqual((res["result"]["outcome"], res["result"]["rated"], res["result"]["rating_delta"]), ("loss", False, None))
        self.assertEqual((self._player(white).rating, self._player(white).wins, self._player(white).games, self._player(white).rated_games), (1000, 1, 1, 0))

    def test_draw_offer_accept_decline_and_the_rating_of_a_draw(self):
        from app.services.games.checkers import matches

        mid = self._pair()
        self._player("bek").rating = 1100
        self.db.commit()
        white, black = self._colors(mid)
        with self._at(0):
            self.assertEqual(self._status(matches.draw_action, self.db, self.user[white], uuid.UUID(mid), "offer"), (409, "DRAW_TOO_EARLY"))
        self._play(mid, 8)
        with self._at(1):
            offered = matches.draw_action(self.db, self.user[white], uuid.UUID(mid), "offer")
            self.assertEqual(offered["draw_offer"], "me")
            self.assertEqual(matches.state(self.db, uuid.UUID(mid), self.user[black])["draw_offer"], "opponent")
            self.assertEqual(self._status(matches.draw_action, self.db, self.user[white], uuid.UUID(mid), "offer"), (409, "DRAW_ALREADY_OFFERED"))
            self.assertEqual(self._status(matches.draw_action, self.db, self.user[white], uuid.UUID(mid), "accept"), (409, "NO_DRAW_OFFER"))  # one cannot accept the own offer
            self.assertIsNone(matches.draw_action(self.db, self.user[black], uuid.UUID(mid), "decline")["draw_offer"])
            matches.draw_action(self.db, self.user[black], uuid.UUID(mid), "offer")
            done = matches.draw_action(self.db, self.user[white], uuid.UUID(mid), "accept")
        self.assertEqual((done["status"], done["result"]["outcome"], done["result"]["reason"]), ("finished", "draw", "agreement"))
        self.assertGreater(self._player("anna").rating, 1000)  # the weaker player gains from a draw, the stronger loses
        self.assertLess(self._player("bek").rating, 1100)
        self.assertEqual((self._player("anna").draws, self._player("bek").draws), (1, 1))

    def test_a_move_withdraws_a_pending_draw_offer(self):
        from app.services.games.checkers import matches

        mid = self._pair()
        self._play(mid, 8)
        white, black = self._colors(mid)
        with self._at(1):
            matches.draw_action(self.db, self.user[white], uuid.UUID(mid), "offer")
        view = self._play(mid, 1, t=2)  # after 8 plies white is to move: playing a move instead of waiting withdraws the standing offer
        self.assertIsNone(view["draw_offer"])

    def test_timeout_ends_the_game_for_the_player_to_move(self):
        from app.models.checkers import CheckersRatingHistory

        mid = self._pair()
        self._play(mid, 8)
        white, black = self._colors(mid)
        for t in range(50, 300, 50):  # both players keep polling (alive), only the clock of the player to move (white: 300 s + 4 × 2 s) runs out
            for who in (white, black):
                self.assertEqual(self._poll(mid, who, t)["status"], "active")
        s = self._poll(mid, "anna", 350)
        self.assertEqual((s["status"], s["result"]["reason"]), ("finished", "timeout"))
        self.assertEqual(s["result"]["outcome"], "win" if s["my_color"] == "b" else "loss")  # white was to move and ran out of time
        self.assertEqual(self.db.query(CheckersRatingHistory).count(), 2)

    def test_a_player_who_disappears_forfeits_after_the_reconnect_time(self):
        from app.services.games.checkers import matches

        mid = self._pair()
        self._play(mid, 8)
        white, black = self._colors(mid)
        with self._at(30):  # inside the window: still running, a refresh resumes the same game
            self.assertEqual(matches.state(self.db, uuid.UUID(mid), self.user[white])["status"], "active")
        with self._at(61):  # only the player who stayed polls; the other was last seen at t=0
            s = matches.state(self.db, uuid.UUID(mid), self.user[white])
            self.assertEqual((s["status"], s["result"]["reason"], s["result"]["outcome"]), ("finished", "abandon", "win"))
            gone = matches.state(self.db, uuid.UUID(mid), self.user[black])
        self.assertEqual((gone["status"], gone["result"]["outcome"]), ("finished", "loss"))
        self.assertEqual(self._player(white).wins, 1)

    def test_sweep_settles_games_nobody_polls(self):
        from app.services.games.checkers import matches

        mid = self._pair()
        self._play(mid, 8)
        with self._at(700):
            self.assertGreaterEqual(matches.sweep(self.db), 1)
            self.assertEqual(matches.state.__name__, "state")
        self.db.expire_all()
        from app.models.checkers import CheckersMatch

        self.assertEqual(self.db.get(CheckersMatch, uuid.UUID(mid)).status, "finished")

    def test_the_same_pair_gets_a_limited_number_of_rated_results_per_day(self):
        from app.models.checkers import CheckersMatch
        from app.services.games.checkers import matches

        for _ in range(5):
            self.db.add(CheckersMatch(mode="rated", status="finished", white_id=self.ids["anna"], black_id=self.ids["bek"], board="." * 50, ply=30, result="w", rated=True,
                                      rating_applied=True, finished_at=datetime.now(timezone.utc)))
        self.db.commit()
        mid = self._pair()
        self._play(mid, 8)
        white, black = self._colors(mid)
        with self._at(5):
            res = matches.resign(self.db, self.user[black], uuid.UUID(mid))
        self.assertEqual((res["result"]["outcome"], res["result"]["rated"]), ("loss", False))
        self.assertEqual((self._player("anna").rating, self._player("bek").rating), (1000, 1000))
        self.assertEqual(self._player(white).games, 1)

    # statistics

    def test_leaderboard_history_and_replay(self):
        from app.services.games.checkers import matches, stats

        mid = self._pair()
        self._play(mid, 10)
        white, black = self._colors(mid)
        with self._at(5):
            matches.resign(self.db, self.user[black], uuid.UUID(mid))
        board = stats.leaderboard(self.db, self.user[black])
        self.assertEqual([i["rating"] for i in board["items"]], [1020, 980])
        self.assertTrue(board["items"][0]["name"].lower() == white)
        self.assertEqual((board["me"]["position"], board["period"], board["top_limit"]), (2, "all", 100))
        for item in board["items"]:
            self.assertFalse({"email", "phone", "username", "user_id", "id"} & set(item))
        week = stats.leaderboard(self.db, self.user[white], "week")
        self.assertEqual([i["period_gain"] for i in week["items"]], [20, -20])
        self.assertEqual(self._status(stats.leaderboard, self.db, self.user["anna"], "year"), (422, "PERIOD_UNKNOWN"))
        carl = stats.leaderboard(self.db, self.user["carl"])
        self.assertIsNone(carl["me"]["position"])
        hist = stats.history_page(self.db, self.user[white])
        self.assertEqual((hist["total"], hist["items"][0]["outcome"], hist["items"][0]["rating_delta"], hist["items"][0]["moves"]), (1, "win", 20, 10))
        mine = stats.me(self.db, self.user[white])
        self.assertEqual((mine["rating"], mine["peak_rating"], mine["wins"], mine["position"], mine["rank"]["name"]), (1020, 1020, 1, 1, "Amateur"))
        self.assertEqual(len(mine["history"]), 1)
        replay = stats.replay(self.db, self.user[black], uuid.UUID(mid))
        self.assertEqual((len(replay["moves"]), len(replay["boards"]), replay["result"], replay["reason"]), (10, 11, "w" if replay["my_color"] == "b" else "b", "resign"))
        self.assertEqual(replay["boards"][-1], matches.state(self.db, uuid.UUID(mid), self.user[white])["board"])
        self.assertEqual(self._status(stats.replay, self.db, self.user["carl"], uuid.UUID(mid)), (404, "MATCH_NOT_FOUND"))

    def test_open_games_cannot_be_replayed_and_reports_are_private(self):
        from app.models.checkers import CheckersReport
        from app.services.games.checkers import matches, stats

        mid = self._pair()
        self.assertEqual(self._status(stats.replay, self.db, self.user["anna"], uuid.UUID(mid)), (409, "MATCH_NOT_FINISHED"))
        self.assertEqual(matches.report_match(self.db, self.user["anna"], uuid.UUID(mid), "cheating", "x" * 900)["status"], "reported")
        self.assertEqual(matches.report_match(self.db, self.user["anna"], uuid.UUID(mid), "abuse", None)["status"], "already_reported")
        self.assertEqual(self._status(matches.report_match, self.db, self.user["carl"], uuid.UUID(mid), "other", None), (404, "MATCH_NOT_FOUND"))
        self.assertEqual(len(self.db.query(CheckersReport).one().note), 500)

    # admin

    def test_admin_words_overview_and_settings(self):
        from app.models.checkers import CheckersWord
        from app.services.games.checkers import admin, settings_store, vocab

        editor, boss = self.user["editor"], self.user["boss"]
        before = admin.words(self.db, None, None, None)
        self.assertEqual((before["total"], before["active"]), (60, 60))
        w = admin.add_word(self.db, editor, {"german": "Ausdauerlauf", "uzbek": "Chidamlilik yugurishi", "level": "B2", "kind": "noun"})
        self.assertTrue(w["is_active"])
        self.assertEqual(self._status(admin.add_word, self.db, editor, {"german": "ausdauerlauf", "uzbek": "x"}), (409, "WORD_EXISTS"))
        self.assertEqual(self._status(admin.add_word, self.db, editor, {"german": "<b>Mut</b>", "uzbek": "x"}), (422, "WORD_INVALID"))
        self.assertEqual(self._status(admin.add_word, self.db, editor, {"german": "Neu1", "uzbek": "  "}), (422, "WORD_INVALID"))
        off = admin.patch_word(self.db, editor, uuid.UUID(w["id"]), {"is_active": False, "uzbek": "Chidamlilik"})
        self.assertEqual((off["is_active"], off["uzbek"]), (False, "Chidamlilik"))
        self.assertEqual(self._status(admin.patch_word, self.db, editor, uuid.uuid4(), {"uzbek": "x"}), (404, "WORD_NOT_FOUND"))
        self.assertEqual(admin.words(self.db, "ausdauer", False, None)["total"], 61)
        # inactive cards are never picked
        vocab.invalidate()
        self.assertNotIn("Ausdauerlauf", [c["german"] for c in vocab.pool(self.db)])
        # the last active card cannot be switched off
        ids = [r.id for r in self.db.query(CheckersWord).filter(CheckersWord.is_active.is_(True)).all()]
        for i in ids[:-1]:
            self.db.query(CheckersWord).filter_by(id=i).update({"is_active": False})
        self.db.commit()
        self.assertEqual(self._status(admin.patch_word, self.db, editor, ids[-1], {"is_active": False}), (409, "LAST_ACTIVE_WORD"))
        self.db.query(CheckersWord).update({"is_active": True})
        self.db.query(CheckersWord).filter_by(german="Ausdauerlauf").delete()
        self.db.commit()
        vocab.invalidate()
        # settings
        self.assertEqual(settings_store.get_all(self.db)["match_minutes"], 5)
        items = settings_store.update(self.db, boss, {"match_minutes": 7, "reconnect_seconds": 90})
        self.assertEqual({i["key"]: i["value"] for i in items}["match_minutes"], 7)
        for bad in ({"nope": 1}, {"k_factor": 500}, {"k_factor": True}):
            self.assertEqual(self._status(settings_store.update, self.db, boss, bad)[0], 422)
        self.assertEqual(settings_store.get_all(self.db)["reconnect_seconds"], 90)
        mid = self._pair()
        self.assertEqual(self.db.get(__import__("app.models.checkers", fromlist=["x"]).CheckersMatch, uuid.UUID(mid)).white_ms, 7 * 60 * 1000)  # no length chosen: the admin default (7 is one of 3 / 5 / 7)
        settings_store.update(self.db, boss, {"match_minutes": 5, "reconnect_seconds": 60})
        ov = admin.overview(self.db)
        self.assertEqual((ov["active"], ov["queue"]), (1, 0))
        listing = admin.match_list(self.db, "active", "rated", "anna", 1)
        self.assertEqual(listing["total"], 1)
        self.assertEqual(admin.match_detail(self.db, uuid.UUID(mid))["boards"], [__import__("app.services.games.checkers.rules", fromlist=["x"]).start_board(8)])
        self.assertEqual(admin.match_list(self.db, None, None, "nobody-has-this-name", 1)["total"], 0)
        self.assertEqual(admin.players(self.db, "anna", 1)["total"], 1)
        self.assertIn("short_rated", admin.suspicious(self.db))

    # Shashka: game length, daily limit, bot

    def test_quick_match_pairs_only_the_same_game_length(self):
        from app.models.checkers import CheckersQueue
        from app.services.games.checkers import matches

        with self._at(0):
            self.assertEqual(matches.queue(self.db, self.user["anna"], 3)["status"], "queued")
            self.assertEqual(matches.queue(self.db, self.user["bek"], 7)["status"], "queued")  # another length: no match
            self.assertEqual(self.db.query(CheckersQueue).count(), 2)
            m = matches.queue(self.db, self.user["carl"], 3)
        self.assertEqual((m["status"], m["time_minutes"], m["size"]), ("active", 3, 8))
        self.assertEqual(m["clock"]["white_ms"], 3 * 60 * 1000)
        self.assertEqual(len(m["board"]), 32)
        with self._at(1):
            self.assertEqual(self._status(matches.queue, self.db, self.user["anna"], 4), (422, "MINUTES_INVALID"))

    def test_private_room_uses_the_chosen_length(self):
        from app.services.games.checkers import matches

        with self._at(0):
            room = matches.create_room(self.db, self.user["anna"], 7)
            self.assertEqual(room["time_minutes"], 7)
            joined = matches.join_room(self.db, self.user["bek"], room["room_code"])
        self.assertEqual((joined["status"], joined["clock"]["white_ms"], joined["mode"]), ("active", 7 * 60 * 1000, "friendly"))

    def test_bot_match_is_unrated_and_the_bot_answers_every_move(self):
        from app.models.checkers import CheckersMove, CheckersRatingHistory
        from app.services.games.checkers import matches

        with self._at(0):
            s = matches.start_bot(self.db, self.user["anna"], 2, 3)
            self.assertEqual((s["mode"], s["my_color"], s["turn"], s["bot_level"], s["time_minutes"], s["size"]), ("bot", "w", "w", 2, 3, 8))
            self.assertTrue(s["opponent"]["is_bot"])
            self.assertEqual(self._status(matches.start_bot, self.db, self.user["anna"], 1), (409, "MATCH_ALREADY_OPEN"))
            self.assertEqual(self._status(matches.start_bot, self.db, self.user["bek"], 7), (422, "BOT_LEVEL_INVALID"))
        mid = uuid.UUID(s["id"])
        for i in range(6):
            with self._at(1 + 20 * i):
                view = matches.state(self.db, mid, self.user["anna"])
                self.assertEqual(view["turn"], "w")
                view = matches.move(self.db, self.user["anna"], mid, view["ply"], view["legal"][0]["path"])
            self.assertEqual((view["turn"], view["ply"] % 2, view["clock"]["running"]), ("b", 1, None))  # the bot is thinking
            with self._at(1 + 20 * i + 10):
                view = matches.state(self.db, mid, self.user["anna"])
            self.assertEqual((view["turn"], view["ply"] % 2), ("w", 0))  # the bot has replied: white to move again
            self.assertEqual(view["clock"]["black_ms"], 3 * 60 * 1000)  # the bot's clock never runs
        self.assertEqual(self.db.query(CheckersMove).filter_by(match_id=mid, color="b").count(), 6)
        with self._at(130):
            self.assertEqual(self._status(matches.draw_action, self.db, self.user["anna"], mid, "offer"), (409, "DRAW_NOT_AVAILABLE"))
            res = matches.resign(self.db, self.user["anna"], mid)
        self.assertEqual((res["status"], res["result"]["outcome"], res["result"]["rated"]), ("finished", "loss", False))
        player = matches.get_player(self.db, self.ids["anna"])
        self.assertEqual((player.rating, player.games, player.rated_games), (1000, 0, 0))
        self.assertEqual(self.db.query(CheckersRatingHistory).count(), 0)
        with self._at(131):
            self.assertIsNone(matches.current(self.db, self.user["anna"]))  # nothing is open any more
            self.assertEqual(self._status(matches.report_match, self.db, self.user["anna"], mid, "other", None), (404, "MATCH_NOT_FOUND"))

    def test_bot_thinks_5_to_10_seconds_longer_for_a_stronger_level(self):
        from app.services.games.checkers import config, matches

        bands = [config.BOT_THINK_S[level] for level in config.BOT_LEVELS]
        self.assertEqual(bands[0][0], 5.0)
        self.assertTrue(all(low < high for low, high in bands) and all(a[1] <= b[0] for a, b in zip(bands, bands[1:])))
        self.assertLessEqual(bands[-1][1] + 0.8 + 0.8, 10.2)  # plus one poll interval and the search: about 10 s at most
        for level, (low, high) in zip(config.BOT_LEVELS, bands):
            with self.subTest(level=level):
                start = 100 * level
                with self._at(start):
                    s = matches.start_bot(self.db, self.user["anna"], level, 7)
                    mid = uuid.UUID(s["id"])
                    matches.move(self.db, self.user["anna"], mid, 0, s["legal"][0]["path"])
                    self.assertEqual(self._status(matches.move, self.db, self.user["anna"], mid, 1, s["legal"][0]["path"]), (409, "NOT_YOUR_TURN"))
                with self._at(start + low - 0.1):
                    self.assertEqual(matches.state(self.db, mid, self.user["anna"])["ply"], 1)
                with self._at(start + high):
                    view = matches.state(self.db, mid, self.user["anna"])
                    self.assertEqual((view["ply"], view["turn"], view["clock"]["running"]), (2, "w", "w"))
                    self.assertEqual(view["clock"]["white_ms"], 7 * 60 * 1000 + 2000)  # the student's clock starts when the bot has moved
                    matches.resign(self.db, self.user["anna"], mid)

    def test_bot_match_stranger_cannot_read_and_history_hides_it(self):
        from app.services.games.checkers import matches, stats

        with self._at(0):
            s = matches.start_bot(self.db, self.user["anna"], 1, 5)
            self.assertEqual(self._status(matches.state, self.db, uuid.UUID(s["id"]), self.user["bek"]), (403, "NOT_A_PLAYER"))
            matches.resign(self.db, self.user["anna"], uuid.UUID(s["id"]))
            self.assertEqual(stats.history_page(self.db, self.user["anna"])["total"], 0)
            self.assertEqual(self._status(stats.replay, self.db, self.user["anna"], uuid.UUID(s["id"])), (404, "MATCH_NOT_FOUND"))

    def test_daily_limit_counts_own_thinking_time_and_blocks_new_games(self):
        from app.models.checkers import CheckersMove
        from app.services.games.checkers import matches, settings_store

        settings_store.update(self.db, self.user["boss"], {"daily_limit_minutes": 2})
        with self._at(0):
            s = matches.start_bot(self.db, self.user["anna"], 1, 7)
            self.assertEqual((s["daily"]["used_s"], s["daily"]["limit_s"], s["daily"]["reached"]), (0, 120, False))
        mid = uuid.UUID(s["id"])
        with self._at(100):  # 100 s of thinking before the first move
            view = matches.state(self.db, mid, self.user["anna"])
            self.assertEqual(view["daily"]["used_s"], 100)  # the running turn counts
            view = matches.move(self.db, self.user["anna"], mid, 0, view["legal"][0]["path"])
        self.assertEqual(self.db.query(CheckersMove).filter_by(match_id=mid, color="w").one().spent_ms, 100_000)
        with self._at(106):  # the bot answers; its thinking time is not the student's
            self.assertEqual(matches.state(self.db, mid, self.user["anna"])["daily"]["used_s"], 100)
        with self._at(130):  # 100 s stored + 24 s running = 124 s >= 120 s
            view = matches.state(self.db, mid, self.user["anna"])
            self.assertEqual((view["daily"]["reached"], view["daily"]["remaining_s"], view["status"]), (True, 0, "active"))  # the running game may be finished
            matches.resign(self.db, self.user["anna"], mid)
            for call in (lambda: matches.start_bot(self.db, self.user["anna"], 1, 3), lambda: matches.queue(self.db, self.user["anna"], 3),
                         lambda: matches.create_room(self.db, self.user["anna"], 3)):
                with self.assertRaises(HTTPException) as ctx:
                    call()
                self.assertEqual((ctx.exception.status_code, ctx.exception.detail), (403, "DAILY_LIMIT_REACHED"))
            matches.start_bot(self.db, self.user["bek"], 1, 3)  # other students are not affected
        with self._at(24 * 3600 + 3600):  # the next day the limit is fresh again
            self.assertFalse(matches.daily_usage(self.db, self.ids["anna"])["reached"])
        settings_store.update(self.db, self.user["boss"], {"daily_limit_minutes": 30})

    def test_daily_limit_blocks_joining_a_room_without_time(self):
        from app.services.games.checkers import matches, settings_store

        settings_store.update(self.db, self.user["boss"], {"daily_limit_minutes": 1})
        with self._at(0):
            s = matches.start_bot(self.db, self.user["bek"], 1, 3)
        with self._at(70):  # bek thinks for 70 s: the 1 minute limit is used up
            view = matches.state(self.db, uuid.UUID(s["id"]), self.user["bek"])
            matches.move(self.db, self.user["bek"], uuid.UUID(s["id"]), 0, view["legal"][0]["path"])
            matches.resign(self.db, self.user["bek"], uuid.UUID(s["id"]))
            room = matches.create_room(self.db, self.user["carl"], 5)
            self.assertEqual(self._status(matches.join_room, self.db, self.user["bek"], room["room_code"]), (403, "DAILY_LIMIT_REACHED"))
            # with a bigger limit (the admin changes it) the same student can join
            settings_store.update(self.db, self.user["boss"], {"daily_limit_minutes": 30})
            matches.join_room(self.db, self.user["bek"], room["room_code"])
        settings_store.update(self.db, self.user["boss"], {"daily_limit_minutes": 30})


if __name__ == "__main__":
    unittest.main()
