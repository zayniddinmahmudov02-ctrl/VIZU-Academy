"""Kreuzwortraetsel - Deutschland Reise: the grid generator (every shipped room is a valid crossword of exactly its six words), the shipped content (10 rooms, 60 A1 words,
no clue gives another answer away), the API guards, and - against PostgreSQL (VIZU_WB_TEST_DB_URL = a migrated test database) - the server-side answer checks, scoring,
hints, unlocking, replays (no farming), the publish rules, uploads and settings."""

import json
import os
import re
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")
SEED = Path(__file__).resolve().parents[1] / "app" / "data" / "crossword" / "rooms.json"
CITIES = ["Berlin", "München", "Hamburg", "Köln", "Frankfurt", "Dresden", "Leipzig", "Stuttgart", "Nürnberg", "Heidelberg"]
SEED_FR = SEED.with_name("rooms_fr.json")
CITIES_FR = ["Paris", "Lyon", "Marseille", "Nizza", "Straßburg", "Bordeaux", "Toulouse", "Lille", "Nantes", "Cannes"]


def seed_rooms():
    return json.loads(SEED.read_text(encoding="utf-8"))["rooms"]


def seed_rooms_fr():
    return json.loads(SEED_FR.read_text(encoding="utf-8"))["rooms"]


def pairs_of(room):
    from app.services.games.crossword import layout as L

    return [(f"{room['number']}-{i}", L.normalize_answer(w["answer"])) for i, w in enumerate(room["words"])]


class TestLayout(unittest.TestCase):
    def test_spelling_helpers(self):
        from app.services.games.crossword import layout as L

        self.assertEqual([L.normalize_answer(x) for x in ("Straße", "weiß", "Fuß", "grün", " Tür ", "Hallo!")], ["STRASSE", "WEISS", "FUSS", "GRÜN", "TÜR", "HALLO"])
        self.assertEqual([L.fold_cell(x) for x in ("ü", "Ü", "ö", "ä", "ß", "a", "A", "1", "", " ", "xy")], ["U", "U", "O", "A", "S", "A", "A", "", "", "", "X"])

    def test_every_shipped_room_is_a_valid_crossword_of_exactly_its_six_words(self):
        from app.services.games.crossword import layout as L

        groups = {}
        for room in seed_rooms():
            with self.subTest(room=room["city"]):
                words = pairs_of(room)
                layout = L.build(words)
                self.assertEqual(L.validate(layout, words), [])
                self.assertEqual(sorted(e["word_id"] for e in layout["entries"]), sorted(i for i, _ in words))  # no word dropped
                self.assertLessEqual(max(layout["rows"], layout["cols"]), 12)
                groups[room["city"]] = layout["components"]
        # A1 words are short: two rooms cannot be ONE connected grid with these exact words; they are flagged (warning), never changed
        self.assertEqual({c for c, n in groups.items() if n > 1}, {"Dresden", "Nürnberg"})
        self.assertTrue(all(n <= 2 for n in groups.values()))

    def test_the_same_words_always_give_the_same_grid(self):
        from app.services.games.crossword import layout as L

        words = pairs_of(seed_rooms()[2])
        self.assertEqual(L.build(words), L.build(list(words)))

    def test_entries_really_intersect_and_numbering_is_standard(self):
        from app.services.games.crossword import layout as L

        room = seed_rooms()[0]
        words = pairs_of(room)
        layout = L.build(words)
        by_id = dict(words)
        owner = {}
        shared = 0
        for e in layout["entries"]:
            for pos, ch in zip(L.entry_cells(e), by_id[e["word_id"]]):
                if pos in owner:
                    shared += 1
                    self.assertEqual(owner[pos], ch)
                owner[pos] = ch
        self.assertGreaterEqual(shared, len(words) - 1)  # a connected grid of n words has at least n-1 crossings
        starts = {}
        for e in layout["entries"]:
            starts.setdefault((e["row"], e["col"]), set()).add(e["number"])
        self.assertTrue(all(len(v) == 1 for v in starts.values()))  # an across and a down word starting in one cell share the number
        order = sorted(starts, key=lambda p: starts[p].copy().pop())
        self.assertEqual(order, sorted(starts))  # numbers grow left to right, top to bottom

    def test_validate_catches_broken_layouts(self):
        import copy

        from app.services.games.crossword import layout as L

        words = pairs_of(seed_rooms()[0])
        good = L.build(words)
        stale = copy.deepcopy(good)
        stale["hash"] = "0" * 16
        self.assertIn("LAYOUT_STALE", L.validate(stale, words))
        longer = copy.deepcopy(good)
        longer["entries"][0]["length"] += 1
        self.assertTrue(any(p.startswith("LAYOUT_BAD_ENTRY") for p in L.validate(longer, words)))
        clash = copy.deepcopy(good)
        for e in clash["entries"]:  # turn every across word into a down word: letters collide or unintended runs appear
            e["dir"] = "down" if e["dir"] == "across" else e["dir"]
        self.assertNotEqual(L.validate(clash, words), [])
        self.assertIn("LAYOUT_WORDS_DIFFER", L.validate(good, words[:-1]))
        self.assertEqual(L.validate({"entries": "x"}, words), ["LAYOUT_MALFORMED"])

    def test_unusable_input_is_refused_not_silently_changed(self):
        from app.services.games.crossword import layout as L

        for bad in ([("a", "HAUS")], [("a", "HAUS"), ("b", "X")], [("a", "HAUS"), ("b", "HAUS")]):
            with self.assertRaises(L.LayoutError):
                L.build(bad)

    def test_unconnectable_words_are_kept_in_separate_groups(self):
        from app.services.games.crossword import layout as L

        layout = L.build([("a", "HAUS"), ("b", "ROT")])  # no common letter
        self.assertEqual((layout["components"], len(layout["entries"])), (2, 2))
        self.assertEqual(L.validate(layout, [("a", "HAUS"), ("b", "ROT")]), [])
        self.assertEqual(L.warnings(layout), ["LAYOUT_GROUPS:2"])

    def test_public_layout_has_no_letters(self):
        from app.services.games.crossword import layout as L

        room = seed_rooms()[0]
        layout = L.build(pairs_of(room))
        clues = {f"1-{i}": {"clue": "x", "clue_type": "definition"} for i in range(6)}
        text = json.dumps(L.public_layout(layout, clues))
        for w in room["words"]:
            self.assertNotIn(w["answer"], text)
        self.assertEqual(set(L.public_layout(layout, clues)), {"rows", "cols", "entries"})


class TestShippedContent(unittest.TestCase):
    def test_ten_rooms_in_order_with_six_a1_words_each(self):
        rooms = seed_rooms()
        self.assertEqual([r["city"] for r in rooms], CITIES)
        self.assertEqual([r["number"] for r in rooms], list(range(1, 11)))
        self.assertEqual(sum(len(r["words"]) for r in rooms), 60)
        self.assertEqual(len({r["slug"] for r in rooms}), 10)

    def test_every_word_is_complete_and_spelled_consistently(self):
        from app.services.games.crossword import layout as L

        for room in seed_rooms():
            self.assertEqual(len(room["words"]), 6, room["city"])
            self.assertEqual(len({w["answer"] for w in room["words"]}), 6)
            self.assertTrue(room["intro_de"].strip() and room["intro_uz"].strip() and room["theme"].strip())
            for w in room["words"]:
                with self.subTest(word=w["answer"]):
                    self.assertEqual(w["answer"], L.normalize_answer(w["display"]))
                    self.assertEqual(w["answer"], w["answer"].upper())
                    for key in ("uz", "clue", "gap", "example_de", "example_uz"):
                        self.assertTrue(w[key].strip(), key)
                    self.assertIn("___", w["gap"])
                    self.assertIn(w["clue_type"], ("definition", "gap"))
                    self.assertTrue(w["display"][0].isupper() or w["kind"] in ("adjective", "adverb"))

    def test_both_clue_types_are_used_and_umlauts_are_in_the_grid_spelling(self):
        words = [w for r in seed_rooms() for w in r["words"]]
        self.assertEqual({w["clue_type"] for w in words}, {"definition", "gap"})
        answers = {w["answer"] for w in words}
        self.assertTrue({"TÜR", "GRÜN", "FUSS", "WEISS", "STRASSE"} <= answers)
        by = {w["answer"]: w["uz"] for w in words}
        for de, uz in (("HAUS", "Uy"), ("WASSER", "Suv"), ("SCHWARZ", "Qora"), ("BAHNHOF", "Vokzal"), ("FREUND", "Do'st"), ("OPA", "Buva"), ("OMA", "Buvi")):
            self.assertEqual(by[de], uz)

    def test_no_clue_or_hint_gives_another_answer_away(self):
        for room in seed_rooms():
            answers = [w["answer"] for w in room["words"]]
            for w in room["words"]:
                shown = " ".join([w["clue"], w["gap"], w.get("hint") or ""]).upper().replace("ß", "SS")
                for other in answers:
                    if other != w["answer"]:
                        self.assertIsNone(re.search(rf"\b{other}\b", shown), f"{room['city']}: {w['answer']} shows {other}")
                gap = w["gap"].upper()
                self.assertIsNone(re.search(rf"\b{w['answer']}\b", gap), f"{w['answer']} is in its own gap sentence")


class TestShippedContentFrance(unittest.TestCase):
    """Part 2 - Frankreich Reise: 10 French cities, A2, exactly seven words per room."""

    def test_ten_rooms_with_seven_words_each(self):
        rooms = seed_rooms_fr()
        self.assertEqual([r["city"] for r in rooms], CITIES_FR)
        self.assertEqual([r["number"] for r in rooms], list(range(11, 21)))
        self.assertEqual(sum(len(r["words"]) for r in rooms), 70)
        self.assertEqual(len({r["slug"] for r in rooms}), 10)
        self.assertTrue({r["slug"] for r in rooms}.isdisjoint({r["slug"] for r in seed_rooms()}))
        answers = [w["answer"] for r in rooms for w in r["words"]]
        self.assertEqual(len(answers), len(set(answers)))

    def test_every_word_is_complete_and_every_room_builds_a_valid_grid(self):
        from app.services.games.crossword import layout as L

        for room in seed_rooms_fr():
            self.assertEqual(len(room["words"]), 7, room["city"])
            self.assertTrue(room["intro_de"].strip() and room["intro_uz"].strip() and room["theme"].strip())
            for w in room["words"]:
                with self.subTest(word=w["answer"]):
                    self.assertEqual(w["answer"], L.normalize_answer(w["display"]))
                    for key in ("uz", "clue", "gap", "example_de", "example_uz", "hint"):
                        self.assertTrue(w[key].strip(), key)
                    self.assertIn("___", w["gap"])
                    self.assertIn(w["clue_type"], ("definition", "gap"))
                    self.assertTrue(w["display"][0].isupper() or w["kind"] in ("adjective", "adverb"))
            pairs = pairs_of(room)
            layout = L.build(pairs)
            self.assertEqual(L.validate(layout, pairs), [], room["city"])
            self.assertEqual(len(layout["entries"]), 7)

    def test_stored_layouts_match_the_words(self):
        """rooms_fr_layouts.json is seeded by the migration: it must be exactly what the grid search builds for rooms_fr.json (python -m app.scripts.crossword_fr_layouts)."""
        from app.scripts import crossword_fr_layouts as gen
        from app.services.games.crossword import layout as L

        stored = json.loads(SEED_FR.with_name("rooms_fr_layouts.json").read_text(encoding="utf-8"))
        self.assertEqual(list(stored), [r["slug"] for r in seed_rooms_fr()])
        for room in seed_rooms_fr():
            pairs = [(gen.word_id(room["slug"], w["answer"]), w["answer"]) for w in room["words"]]
            layout = stored[room["slug"]]
            self.assertEqual(layout["hash"], L.answers_hash(pairs), f"{room['city']}: run python -m app.scripts.crossword_fr_layouts")
            self.assertEqual(L.validate(layout, pairs), [])
            self.assertEqual((len(layout["entries"]), layout["components"]), (7, 1))

    def test_no_clue_or_hint_gives_another_answer_away(self):
        for room in seed_rooms_fr():
            answers = [w["answer"] for w in room["words"]]
            for w in room["words"]:
                shown = " ".join([w["clue"], w["gap"], w.get("hint") or ""]).upper().replace("ß", "SS")
                for other in answers:
                    if other != w["answer"]:
                        self.assertIsNone(re.search(rf"\b{other}\b", shown), f"{room['city']}: {w['answer']} shows {other}")
                self.assertIsNone(re.search(rf"\b{w['answer']}\b", w["gap"].upper()), f"{w['answer']} is in its own gap sentence")


class TestApiGuards(unittest.TestCase):
    def test_every_route_needs_a_login_and_admin_routes_a_role(self):
        try:
            from fastapi.testclient import TestClient
        except Exception:  # pragma: no cover
            self.skipTest("httpx missing")
        from app.main import app

        client = TestClient(app)
        aid, rid = uuid.uuid4(), uuid.uuid4()
        gets = ["/games/crossword/home", "/games/crossword/rooms/1", "/games/crossword/rooms/1/review", "/admin/games/crossword/overview", f"/admin/games/crossword/rooms/{rid}",
                "/admin/games/crossword/tracks"]
        posts = [("/games/crossword/rooms/1/start", None), ("/games/crossword/rooms/1/restart", None), (f"/games/crossword/attempts/{aid}/check", {"cells": {"0,0": "A"}}),
                 (f"/games/crossword/attempts/{aid}/hint", {"row": 0, "col": 0}), ("/admin/games/crossword/rooms", {"number": 20, "city": "X"}),
                 (f"/admin/games/crossword/rooms/{rid}/publish", None), (f"/admin/games/crossword/rooms/{rid}/unpublish", None), (f"/admin/games/crossword/rooms/{rid}/layout", None),
                 (f"/admin/games/crossword/rooms/{rid}/words", {"german": "Haus", "uz": "Uy"}), ("/admin/games/crossword/tracks/assign-all", {"track_id": None})]
        for prefix in ("", "/api/v1"):
            for path in gets:
                with self.subTest(path=prefix + path):
                    self.assertEqual(client.get(prefix + path).status_code, 401)
            for path, body in posts:
                with self.subTest(path=prefix + path):
                    self.assertEqual(client.post(prefix + path, json=body).status_code, 401)
        self.assertEqual(client.put("/api/v1/admin/games/crossword/settings", json={"values": {"enabled": False}}).status_code, 401)
        self.assertEqual(client.patch(f"/api/v1/admin/games/crossword/rooms/{rid}", json={"city": "X"}).status_code, 401)
        self.assertEqual(client.delete(f"/api/v1/admin/games/crossword/rooms/{rid}").status_code, 401)
        self.assertEqual(client.patch(f"/api/v1/admin/games/crossword/words/{rid}", json={"uz": "x"}).status_code, 401)
        self.assertEqual(client.delete(f"/api/v1/admin/games/crossword/tracks/{rid}").status_code, 401)

    def test_assets_only_serve_referenced_files(self):
        try:
            from fastapi.testclient import TestClient
        except Exception:  # pragma: no cover
            self.skipTest("httpx missing")
        if not DB_URL:
            self.skipTest("needs the test database")
        from app.main import app

        client = TestClient(app)
        for kind in ("background", "music", "word"):
            self.assertEqual(client.get(f"/api/v1/games/crossword/assets/{kind}/{'a' * 32}.webp").status_code, 404)
            self.assertEqual(client.get(f"/api/v1/games/crossword/assets/{kind}/..%2F..%2Fetc%2Fpasswd").status_code, 404)

    def test_bodies_reject_client_supplied_scores(self):
        from pydantic import ValidationError

        from app.api.games.crossword import CheckIn, HintIn

        for bad in ({"cells": {}, "score": 999}, {"cells": {}, "completed": True}, {"cells": {"0,0": "A"}, "user_id": "x"}):
            with self.subTest(bad=bad), self.assertRaises(ValidationError):
                CheckIn(**bad)
        with self.assertRaises(ValidationError):
            HintIn(row=0, col=0, letter="A")
        with self.assertRaises(ValidationError):
            HintIn(row=-1, col=0)

    def test_settings_validation_and_defaults(self):
        from app.services.games.crossword import config, settings_store

        self.assertEqual((config.DEFAULTS["points_letter"], config.DEFAULTS["points_word"], config.DEFAULTS["points_complete"], config.DEFAULTS["hint_penalty"]), (1, 5, 20, 2))
        self.assertFalse(settings_store._valid("points_letter", True))  # a bool is not an int
        self.assertFalse(settings_store._valid("points_letter", 999))
        self.assertTrue(settings_store._valid("music_mode", "random"))
        self.assertFalse(settings_store._valid("music_mode", "shuffle"))
        self.assertFalse(settings_store._valid("title", "   "))
        with patch.dict(settings_store.config.THROTTLE, {"check": (2, 10.0)}):
            settings_store._hits.clear()
            settings_store.throttle("u1", "check")
            settings_store.throttle("u1", "check")
            with self.assertRaises(HTTPException):
                settings_store.throttle("u1", "check")
            settings_store.throttle("u2", "check")  # per user


class TestAudioChecks(unittest.TestCase):
    def test_audio_is_checked_by_extension_mime_and_bytes(self):
        from app.services.games.crossword import assets

        mp3 = b"ID3\x03\x00\x00\x00\x00\x00\x00" + b"\x00" * 64
        ogg = b"OggS\x00\x02" + b"\x00" * 64
        wav = b"RIFF\x24\x00\x00\x00WAVEfmt " + b"\x00" * 32
        self.assertEqual(assets.check_audio(mp3, "a.mp3", "audio/mpeg", 10_000), ("mp3", "audio/mpeg"))
        self.assertEqual(assets.check_audio(ogg, "a.ogg", "audio/ogg", 10_000)[0], "ogg")
        self.assertEqual(assets.check_audio(wav, "a.wav", "audio/x-wav", 10_000)[0], "wav")
        self.assertEqual(assets.check_audio(mp3, None, None, 10_000)[0], "mp3")
        for data, name, mime, code in ((b"MZ\x90\x00" + b"\x00" * 60, "evil.mp3", "audio/mpeg", "AUDIO_INVALID"), (mp3, "a.wav", "audio/mpeg", "AUDIO_EXTENSION"),
                                       (mp3, "a.mp3", "text/html", "AUDIO_TYPE"), (b"", "a.mp3", None, "AUDIO_EMPTY"), (mp3 * 1000, "a.mp3", None, "AUDIO_TOO_LARGE"),
                                       (b"\x89PNG\r\n\x1a\n" + b"\x00" * 40, "a.mp3", "audio/mpeg", "AUDIO_INVALID")):
            with self.subTest(code=code), self.assertRaises(HTTPException) as cm:
                assets.check_audio(data, name, mime, 10_000)
            self.assertIn(code, str(cm.exception.detail))

    def test_m4a_is_accepted_as_audio_but_a_video_in_an_m4a_is_not(self):
        from app.services.games.crossword import assets

        def mp4(brand: bytes, handler: bytes) -> bytes:
            return b"\x00\x00\x00\x18ftyp" + brand + b"\x00\x00\x00\x00" + brand + b"\x00" * 16 + b"\x00\x00\x00\x2ahdlr\x00\x00\x00\x00\x00\x00\x00\x00" + handler + b"\x00" * 40

        m4a = mp4(b"M4A ", b"soun")
        self.assertEqual(assets.detect_audio(m4a[:16]), "m4a")
        self.assertEqual(assets.check_audio(m4a, "musik.m4a", "audio/mp4", 10_000), ("m4a", "audio/mp4"))
        self.assertEqual(assets.check_audio(m4a, "Musik.M4A", "audio/x-m4a", 10_000)[0], "m4a")
        self.assertEqual(assets.check_audio(m4a, None, "application/octet-stream", 10_000)[0], "m4a")
        self.assertEqual(assets.check_audio(mp4(b"isom", b"soun"), "a.m4a", None, 10_000)[0], "m4a")
        for data, name, mime, code in ((mp4(b"M4A ", b"vide"), "film.m4a", "audio/mp4", "AUDIO_INVALID"),  # a movie renamed to .m4a
                                       (mp4(b"qt  ", b"soun"), "a.m4a", "audio/mp4", "AUDIO_INVALID"),  # QuickTime, not in the brand list
                                       (m4a, "a.mp3", "audio/mp4", "AUDIO_EXTENSION"), (m4a, "a.m4a", "audio/mpeg", "AUDIO_TYPE"),
                                       (m4a, "a.m4a", "video/mp4", "AUDIO_TYPE"), (m4a * 1000, "a.m4a", None, "AUDIO_TOO_LARGE")):
            with self.subTest(code=code, name=name), self.assertRaises(HTTPException) as cm:
                assets.check_audio(data, name, mime, 10_000)
            self.assertIn(code, str(cm.exception.detail))
        with tempfile.TemporaryDirectory() as tmp:  # a stored m4a is served with its own type
            name = assets.store_audio(Path(tmp), m4a, "m4a")
            self.assertRegex(name, r"^[0-9a-f]{32}\.m4a$")
            self.assertEqual(assets.serve_audio(assets.audio_path(Path(tmp), name)).media_type, "audio/mp4")

    def test_stored_names_are_random_and_traversal_is_refused(self):
        from app.services.games.crossword import assets

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            name = assets.store_audio(root, b"ID3" + b"\x00" * 20, "mp3")
            self.assertRegex(name, r"^[0-9a-f]{32}\.mp3$")
            self.assertTrue(assets.audio_path(root, name).is_file())
            for bad in ("../x.mp3", "a.mp3", f"{'g' * 32}.mp3", name.replace(".mp3", ".exe"), f"{'0' * 32}.mp3"):
                with self.assertRaises(HTTPException):
                    assets.audio_path(root, bad)
            assets.delete_file(root, name)
            self.assertFalse((root / name).exists())
            assets.delete_file(root, "../../x")  # never leaves the root, never raises


@unittest.skipUnless(DB_URL, "needs a migrated test database (VIZU_WB_TEST_DB_URL)")
class TestPlayAndAdmin(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        import app.models  # noqa: F401

        cls.Session = sessionmaker(bind=create_engine(DB_URL, pool_size=10), expire_on_commit=False)
        cls.user_ids, cls.room_ids = [], []

    @classmethod
    def tearDownClass(cls):
        from sqlalchemy import delete

        from app.models.crossword import CrosswordRoom, CrosswordSetting
        from app.models.user import User

        with cls.Session() as db:
            db.execute(delete(User).where(User.id.in_(cls.user_ids)))
            db.execute(delete(CrosswordRoom).where(CrosswordRoom.id.in_(cls.room_ids)))
            db.execute(delete(CrosswordSetting))
            db.commit()

    def setUp(self):
        from app.services.games.crossword import settings_store

        settings_store._hits.clear()

    def _user(self, db, role="STUDENT"):
        from app.models.user import User

        tag = uuid.uuid4().hex[:10]
        u = User(email=f"cw-{tag}@test.local", username=f"cw_{tag}", password_hash="x", is_active=True, is_verified=True, is_superuser=False, role=role, is_banned=False,
                 preferred_language="uz")
        db.add(u)
        db.commit()
        self.user_ids.append(u.id)
        return u

    def _answers(self, db, number):
        from sqlalchemy import select

        from app.models.crossword import CrosswordRoom
        from app.services.games.crossword import puzzle

        room = db.execute(select(CrosswordRoom).where(CrosswordRoom.number == number)).scalar_one()
        layout = puzzle.ensure_layout(db, room)
        db.commit()
        return {f"{r},{c}": ch for (r, c), ch in puzzle.answer_cells(layout, puzzle.active_words(db, room.id)).items()}

    def test_a_new_student_sees_only_room_one_open(self):
        from app.services.games.crossword import play

        with self.Session() as db:
            out = play.home(db, self._user(db))
            states = [r["state"] for r in out["rooms"]]
        # each part has its own start: Berlin (part 1) and Paris (part 2) are open, everything else is locked
        self.assertEqual(states, ["current"] + ["locked"] * 9 + ["current"] + ["locked"] * 9)
        self.assertEqual([r["city"] for r in out["rooms"]], CITIES + CITIES_FR)
        self.assertEqual([r["part"] for r in out["rooms"]], [1] * 10 + [2] * 10)
        self.assertEqual({r["words_total"] for r in out["rooms"][:10]}, {6})
        self.assertEqual({r["words_total"] for r in out["rooms"][10:]}, {7})
        self.assertEqual({r["level"] for r in out["rooms"][10:]}, {"A2"})
        self.assertEqual(out["summary"], {"rooms_total": 20, "rooms_completed": 0, "total_score": 0, "best_score": 0, "completion_percent": 0, "current_room": 1})
        self.assertEqual([(p["part"], p["country"], p["level"], p["words_per_room"], p["rooms_total"], p["current_room"]) for p in out["parts"]],
                         [(1, "Deutschland", "A1", 6, 10, 1), (2, "Frankreich", "A2", 7, 10, 11)])
        self.assertEqual(out["rooms"][1]["unlock_after"], {"number": 1, "city": "Berlin"})
        self.assertNotIn("answer", json.dumps(out))

    def test_locked_rooms_cannot_be_opened_by_any_route(self):
        from app.services.games.crossword import play

        with self.Session() as db:
            u = self._user(db)
            for call in (play.start, play.room_detail, play.review):
                with self.subTest(call=call.__name__), self.assertRaises(HTTPException) as cm:
                    call(db, u, 2)
                self.assertEqual((cm.exception.status_code, cm.exception.detail), (403, "ROOM_LOCKED"))
            with self.assertRaises(HTTPException) as cm:
                play.start(db, u, 99)
            self.assertEqual(cm.exception.detail, "ROOM_NOT_FOUND")

    def test_start_never_sends_a_letter_and_resumes_the_same_attempt(self):
        from app.services.games.crossword import play

        with self.Session() as db:
            u = self._user(db)
            first = play.start(db, u, 1)
            again = play.start(db, u, 1)
        self.assertEqual(first["attempt"]["id"], again["attempt"]["id"])
        text = json.dumps(first, ensure_ascii=False)
        for w in seed_rooms()[0]["words"]:
            self.assertNotIn(w["answer"], text)
        self.assertEqual(len(first["puzzle"]["entries"]), 6)
        self.assertTrue(all(e["clue"] for e in first["puzzle"]["entries"]))
        self.assertEqual(first["attempt"]["solved"], {})

    def test_wrong_letters_score_nothing_and_correct_ones_are_verified_by_the_server(self):
        from app.services.games.crossword import play

        with self.Session() as db:
            u = self._user(db)
            answers = self._answers(db, 1)
            att = play.start(db, u, 1)["attempt"]["id"]
            key = next(iter(answers))
            wrong = "Q" if answers[key] != "Q" else "X"
            out = play.check(db, u, att, {key: wrong})
            self.assertEqual((out["correct"], out["wrong"], out["score"], out["mistakes"]), ([], [key], 0, 1))
            out = play.check(db, u, att, {key: wrong})  # the same wrong guess is not a new mistake
            self.assertEqual(out["mistakes"], 1)
            out = play.check(db, u, att, {key: answers[key].lower()})
            self.assertEqual((out["correct"], out["score"]), ([key], 1))
            out = play.check(db, u, att, {key: answers[key]})  # a cell is credited once
            self.assertEqual((out["correct"], out["score"]), ([], 1))
            self.assertEqual(play.check(db, u, att, {key: " "})["score"], 1)  # an empty cell is neither right nor wrong

    def test_umlaut_and_sharp_s_are_accepted_in_their_plain_form(self):
        from app.models.crossword import CrosswordRoom
        from app.services.games.crossword import play

        with self.Session() as db:
            u = self._user(db)
            for number in (2, 6):  # TÜR and GRÜN: Ü is one cell and U is accepted
                db.add(__import__("app.models.crossword", fromlist=["CrosswordProgress"]).CrosswordProgress(user_id=u.id, room_id=db.execute(
                    __import__("sqlalchemy").select(CrosswordRoom.id).where(CrosswordRoom.number == number - 1)).scalar_one(), status="completed", best_score=1, completions=1, attempts=1))
            db.commit()
            answers = self._answers(db, 2)
            att = play.start(db, u, 2)["attempt"]["id"]
            umlaut = next(k for k, ch in answers.items() if ch == "Ü")
            out = play.check(db, u, att, {umlaut: "u"})
            self.assertEqual(out["correct"], [umlaut])
            self.assertEqual(out["solved"][umlaut], "Ü")  # shown with the correct German spelling

    def test_full_room_scores_and_unlocks_the_next_room_once(self):
        from app.services.games.crossword import play

        with self.Session() as db:
            u = self._user(db)
            answers = self._answers(db, 1)
            first = play.start(db, u, 1)
            att = first["attempt"]["id"]
            out = play.check(db, u, att, answers)
            self.assertTrue(out["completed"])
            self.assertEqual(out["score"], len(answers) * 1 + 6 * 5 + 20)  # letters + words + completion bonus
            self.assertEqual(len(out["review"]), 6)
            self.assertEqual(out["next_room"], {"number": 2, "city": "München"})
            self.assertTrue(out["reward"]["first_time"])
            with self.assertRaises(HTTPException) as cm:  # the attempt is finished: no second payout
                play.check(db, u, att, answers)
            self.assertEqual(cm.exception.detail, "ATTEMPT_NOT_ACTIVE")
            home = play.home(db, u)
            self.assertEqual([r["state"] for r in home["rooms"][:3]], ["completed", "current", "locked"])
            self.assertEqual(home["summary"]["rooms_completed"], 1)
            self.assertEqual(home["summary"]["total_score"], out["score"])
            self.assertEqual(play.review(db, u, 1)["words"][0]["german"], "Hallo")
            play.start(db, u, 2)  # unlocked now

    def test_replays_never_add_to_the_total(self):
        from app.services.games.crossword import play

        with self.Session() as db:
            u = self._user(db)
            answers = self._answers(db, 1)
            full = play.check(db, u, play.start(db, u, 1)["attempt"]["id"], answers)["score"]
            replay = play.start(db, u, 1)
            self.assertEqual(replay["attempt"]["solved"], {})  # a clean attempt
            again = play.check(db, u, replay["attempt"]["id"], answers)
            self.assertEqual(again["score"], full)
            self.assertFalse(again["reward"]["first_time"])
            self.assertEqual(play.home(db, u)["summary"]["total_score"], full)  # best score once, not the sum
            # a worse replay (hints) does not lower the best
            third = play.start(db, u, 1)["attempt"]["id"]
            key = next(iter(answers))
            play.hint(db, u, third, *map(int, key.split(",")))
            worse = play.check(db, u, third, answers)
            self.assertLess(worse["score"], full)
            self.assertEqual(play.home(db, u)["summary"]["total_score"], full)

    def test_hints_cost_points_give_no_letter_points_and_are_limited(self):
        from app.services.games.crossword import play

        with self.Session() as db:
            u = self._user(db)
            answers = self._answers(db, 1)
            att = play.start(db, u, 1)["attempt"]["id"]
            keys = list(answers)
            r, c = map(int, keys[0].split(","))
            out = play.hint(db, u, att, r, c)
            self.assertEqual((out["letter"], out["score"], out["hints_left"]), (answers[keys[0]], 0, 5))  # 0 letter points - 2 penalty, floored at 0
            with self.assertRaises(HTTPException) as cm:
                play.hint(db, u, att, r, c)
            self.assertEqual(cm.exception.detail, "CELL_ALREADY_SOLVED")
            with self.assertRaises(HTTPException) as cm:
                play.hint(db, u, att, 99, 99)
            self.assertEqual(cm.exception.detail, "BAD_CELL")
            out = play.check(db, u, att, {k: v for k, v in answers.items() if k != keys[0]})
            self.assertTrue(out["completed"])
            self.assertEqual(out["score"], (len(answers) - 1) + 30 + 20 - 2)
            with self.assertRaises(HTTPException) as cm:  # hints stop at the limit
                att2 = play.start(db, u, 1)["attempt"]["id"]
                for key in keys[:7]:
                    play.hint(db, u, att2, *map(int, key.split(",")))
            self.assertEqual(cm.exception.detail, "HINT_LIMIT")

    def test_other_students_attempts_look_missing_and_bad_cells_are_refused(self):
        from app.services.games.crossword import play

        with self.Session() as db:
            a, b = self._user(db), self._user(db)
            att = play.start(db, a, 1)["attempt"]["id"]
            for call in (lambda: play.check(db, b, att, {"0,0": "A"}), lambda: play.hint(db, b, att, 0, 0)):
                with self.assertRaises(HTTPException) as cm:
                    call()
                self.assertEqual((cm.exception.status_code, cm.exception.detail), (404, "ATTEMPT_NOT_FOUND"))
            for bad in ({"x": "A"}, {"99,99": "A"}, {"1;2": "A"}):
                with self.assertRaises(HTTPException) as cm:
                    play.check(db, a, att, bad)
                self.assertIn(cm.exception.detail, ("BAD_CELL",))

    def test_reset_abandons_the_attempt_and_changed_words_make_it_stale(self):
        from sqlalchemy import select

        from app.models.crossword import CrosswordAttempt
        from app.services.games.crossword import play

        with self.Session() as db:
            u = self._user(db)
            answers = self._answers(db, 1)
            first = play.start(db, u, 1)["attempt"]["id"]
            key = next(iter(answers))
            play.check(db, u, first, {key: answers[key]})
            fresh = play.start(db, u, 1, restart=True)["attempt"]
            self.assertNotEqual(fresh["id"], first)
            self.assertEqual(fresh["solved"], {})
            self.assertEqual(db.get(CrosswordAttempt, uuid.UUID(first)).status, "abandoned")
            attempt = db.get(CrosswordAttempt, uuid.UUID(fresh["id"]))
            attempt.layout_hash = "f" * 16  # as if the admin changed a word
            db.commit()
            with self.assertRaises(HTTPException) as cm:
                play.check(db, u, fresh["id"], {key: "A"})
            self.assertEqual(cm.exception.detail, "ATTEMPT_STALE")
            newest = play.start(db, u, 1)["attempt"]
            self.assertNotEqual(newest["id"], fresh["id"])
            self.assertEqual(len(db.execute(select(CrosswordAttempt).where(CrosswordAttempt.user_id == u.id, CrosswordAttempt.status == "active")).all()), 1)

    def test_a_disabled_game_closes_every_student_route(self):
        from app.services.games.crossword import play, settings_store

        with self.Session() as db:
            admin_user = self._user(db, "SUPER_ADMIN")
            u = self._user(db)
            settings_store.update(db, admin_user, {"enabled": False})
            try:
                self.assertFalse(play.home(db, u)["enabled"])
                with self.assertRaises(HTTPException) as cm:
                    play.start(db, u, 1)
                self.assertEqual(cm.exception.detail, "GAME_DISABLED")
            finally:
                settings_store.update(db, admin_user, {"enabled": True})
            self.assertTrue(play.home(db, u)["enabled"])

    def _custom_room(self, db, actor, number=90):
        from app.services.games.crossword import admin

        room = admin.create_room(db, actor, {"number": number, "city": f"Testcity {number}", "background_key": "builtin:berlin"})["room"]
        self.room_ids.append(uuid.UUID(room["id"]))
        words = [("Hund", "It"), ("Maus", "Sichqon"), ("Dach", "Tom"), ("Stadt", "Shahar"), ("Tisch", "Stol"), ("Buch", "Kitob")]
        for german, uz in words:
            admin.add_word(db, actor, room["id"], {"german": german, "uz": uz, "clue_type": "definition", "clue": f"Clue {german}", "gap_sentence": f"Das ist ein ___ ({german[0]}).",
                                                    "example_de": f"Das ist ein {german}.", "example_uz": uz})
        return room["id"]

    def test_admin_publish_rules_and_editing_a_published_room(self):
        from app.services.games.crossword import admin

        with self.Session() as db:
            actor = self._user(db, "ADMIN")
            room_id = self._custom_room(db, actor)
            detail = admin.room_detail(db, room_id)
            self.assertEqual((detail["room"]["status"], detail["room"]["words_active"], detail["room"]["publishable"]), ("draft", 6, True))
            self.assertIsNotNone(detail["grid"])
            one = detail["words"][0]["id"]
            # fewer than six words: not publishable
            admin.patch_word(db, actor, one, {"is_active": False})
            with self.assertRaises(HTTPException) as cm:
                admin.publish(db, actor, room_id)
            self.assertIn("WORD_COUNT:5", cm.exception.detail)
            admin.patch_word(db, actor, one, {"is_active": True})
            # a word without a clue blocks publishing
            two = detail["words"][1]["id"]
            admin.patch_word(db, actor, two, {"clue": "", "gap_sentence": ""})
            with self.assertRaises(HTTPException) as cm:
                admin.publish(db, actor, room_id)
            self.assertIn("CLUE_MISSING", cm.exception.detail)
            admin.patch_word(db, actor, two, {"clue": "Maus clue"})
            # a duplicated answer blocks publishing
            admin.patch_word(db, actor, detail["words"][2]["id"], {"german": "Maus"})
            with self.assertRaises(HTTPException) as cm:
                admin.publish(db, actor, room_id)
            self.assertIn("DUPLICATE_ANSWER", cm.exception.detail)
            admin.patch_word(db, actor, detail["words"][2]["id"], {"german": "Dach"})
            # a missing background blocks publishing
            admin.patch_room(db, actor, room_id, {"background_key": None})
            with self.assertRaises(HTTPException) as cm:
                admin.publish(db, actor, room_id)
            self.assertIn("BACKGROUND_MISSING", cm.exception.detail)
            admin.patch_room(db, actor, room_id, {"background_key": "builtin:hamburg"})
            published = admin.publish(db, actor, room_id)
            self.assertEqual(published["room"]["status"], "published")
            # a published room must stay valid: removing a word is refused, a clue edit is fine
            with self.assertRaises(HTTPException) as cm:
                admin.delete_word(db, actor, one)
            self.assertEqual(cm.exception.status_code, 409)
            self.assertIn("ROOM_WOULD_BE_INVALID", cm.exception.detail)
            admin.patch_word(db, actor, one, {"clue": "Neuer Hinweis"})
            self.assertEqual(admin.unpublish(db, actor, room_id)["room"]["status"], "draft")
            self.assertEqual(admin.delete_word(db, actor, one)["room"]["words_active"], 5)

    def test_part_two_rooms_need_seven_a2_words(self):
        from app.models.crossword import CrosswordWord
        from app.services.games.crossword import admin

        with self.Session() as db:
            actor = self._user(db, "ADMIN")
            with self.assertRaises(HTTPException) as cm:
                admin.create_room(db, actor, {"number": 96, "city": "Testville 96", "part": 7})
            self.assertEqual(cm.exception.detail, "PART_INVALID")
            room = admin.create_room(db, actor, {"number": 96, "city": "Testville 96", "background_key": "builtin:paris", "part": 2})["room"]
            self.room_ids.append(uuid.UUID(room["id"]))
            self.assertEqual((room["part"], room["words_needed"]), (2, 7))
            for german, uz in (("Hund", "It"), ("Maus", "Sichqon"), ("Dach", "Tom"), ("Stadt", "Shahar"), ("Tisch", "Stol"), ("Buch", "Kitob")):
                admin.add_word(db, actor, room["id"], {"german": german, "uz": uz, "clue_type": "definition", "clue": f"Clue {german}", "gap_sentence": f"Das ist ein ___ ({german[0]}).",
                                                        "example_de": f"Das ist ein {german}.", "example_uz": uz})
            self.assertEqual({w.level for w in db.query(CrosswordWord).filter(CrosswordWord.room_id == uuid.UUID(room["id"]))}, {"A2"})  # the word level follows the part
            with self.assertRaises(HTTPException) as cm:  # six words are enough for part 1 only
                admin.publish(db, actor, room["id"])
            self.assertIn("WORD_COUNT:6", cm.exception.detail)
            admin.add_word(db, actor, room["id"], {"german": "Haus", "uz": "Uy", "clue_type": "definition", "clue": "Clue Haus", "gap_sentence": "Das ist ein ___ (H).",
                                                    "example_de": "Das ist ein Haus.", "example_uz": "Uy"})
            self.assertEqual(admin.publish(db, actor, room["id"])["room"]["status"], "published")
            with self.assertRaises(HTTPException):  # the part cannot be moved afterwards: progress would change meaning
                admin.patch_room(db, actor, room["id"], {"part": 1})

    def test_answers_come_from_the_german_spelling(self):
        from app.services.games.crossword import admin

        with self.Session() as db:
            actor = self._user(db, "ADMIN")
            room_id = self._custom_room(db, actor, 91)
            row = admin.add_word(db, actor, room_id, {"german": "Fußball", "uz": "Futbol", "clue": "x", "example_de": "Ich spiele Fußball."})["words"][-1]
            self.assertEqual((row["answer"], row["german"]), ("FUSSBALL", "Fußball"))
            with self.assertRaises(HTTPException):
                admin.add_word(db, actor, room_id, {"german": "x1", "uz": "y"})  # too short once the digits are gone
            with self.assertRaises(HTTPException):
                admin.add_word(db, actor, room_id, {"german": "Katze", "uz": "Mushuk", "clue_type": "gap", "gap_sentence": "Kein Platzhalter hier."})

    def test_rooms_with_history_cannot_be_deleted_and_numbers_are_unique(self):
        from app.services.games.crossword import admin, play

        with self.Session() as db:
            actor = self._user(db, "ADMIN")
            student = self._user(db)
            room_id = self._custom_room(db, actor, 92)
            with self.assertRaises(HTTPException) as cm:
                admin.create_room(db, actor, {"number": 92, "city": "Other"})
            self.assertEqual(cm.exception.detail, "ROOM_NUMBER_TAKEN")
            admin.patch_room(db, actor, room_id, {"unlock_after": None})
            admin.publish(db, actor, room_id)
            play.start(db, student, 92)  # history now exists
            with self.assertRaises(HTTPException) as cm:
                admin.delete_room(db, actor, room_id)
            self.assertEqual(cm.exception.detail, "ROOM_HAS_HISTORY")
            admin.unpublish(db, actor, room_id)
            with self.assertRaises(HTTPException):  # unpublished: students cannot reach it any more
                play.start(db, student, 92)

    def test_music_upload_assignment_and_playlists(self):
        from app.services.games.crossword import admin, assets, play, settings_store

        mp3 = b"ID3\x03\x00\x00\x00\x00\x00\x00" + b"\x01" * 200
        with tempfile.TemporaryDirectory() as tmp, patch.object(assets, "MUSIC_ROOT", Path(tmp)):
            import asyncio

            with self.Session() as db:
                actor = self._user(db, "ADMIN")
                super_admin = self._user(db, "SUPER_ADMIN")
                tracks = asyncio.run(admin.upload_track(db, actor, mp3, "calm.mp3", "audio/mpeg", "Calm", "Soft piano"))["items"]
                self.assertTrue(tracks[-1]["is_default"] if len(tracks) == 1 else True)
                track = tracks[-1]
                self.assertEqual((track["ext"], track["size_bytes"], track["is_active"]), ("mp3", len(mp3), True))
                with self.assertRaises(HTTPException) as cm:
                    asyncio.run(admin.upload_track(db, actor, b"MZ" + b"\x00" * 50, "x.mp3", "audio/mpeg", "Bad", None))
                self.assertEqual(cm.exception.detail, "AUDIO_INVALID")
                settings_store.update(db, super_admin, {"max_audio_mb": 1})
                with self.assertRaises(HTTPException) as cm:
                    asyncio.run(admin.upload_track(db, actor, mp3 * 6000, "big.mp3", "audio/mpeg", "Big", None))
                self.assertEqual(cm.exception.detail, "AUDIO_TOO_LARGE")
                room_id = self._custom_room(db, actor, 93)
                admin.patch_room(db, actor, room_id, {"music_track_id": uuid.UUID(track["id"])})
                from app.models.crossword import CrosswordRoom

                settings = settings_store.get_all(db)
                room = db.get(CrosswordRoom, uuid.UUID(room_id))
                playlist = play.music_for(db, room, settings)
                self.assertEqual([t["id"] for t in playlist["tracks"]], [track["id"]])  # the room's own track wins
                self.assertTrue(playlist["tracks"][0]["url"].endswith(".mp3"))
                admin.patch_track(db, actor, track["id"], {"is_active": False})
                self.assertEqual(play.music_for(db, room, settings)["tracks"], [] if len(admin.list_tracks(db)["items"]) == 1 else play.music_for(db, room, settings)["tracks"])
                admin.assign_track_to_all(db, actor, None)
                self.assertIsNone(db.get(CrosswordRoom, uuid.UUID(room_id)).music_track_id)
                for t in admin.list_tracks(db)["items"]:
                    admin.delete_track(db, actor, t["id"])
                self.assertEqual(list(Path(tmp).iterdir()), [])  # the files went with the rows
                settings_store.update(db, super_admin, {"max_audio_mb": 8})

    def test_settings_update_is_validated(self):
        from app.services.games.crossword import settings_store

        with self.Session() as db:
            actor = self._user(db, "SUPER_ADMIN")
            for bad in ({"nope": 1}, {"points_letter": 999}, {"enabled": "yes"}, {"music_mode": "shuffle"}):
                with self.subTest(bad=bad), self.assertRaises(HTTPException):
                    settings_store.update(db, actor, bad)
            items = {i["key"]: i["value"] for i in settings_store.update(db, actor, {"points_word": 7, "title": "  Reise  "})}
            self.assertEqual((items["points_word"], items["title"]), (7, "Reise"))
            settings_store.update(db, actor, {"points_word": 5, "title": "Kreuzworträtsel"})


if __name__ == "__main__":
    unittest.main()
