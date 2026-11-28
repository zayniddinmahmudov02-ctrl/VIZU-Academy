"""Video lesson invitation links (services/video_rooms/invitations.py) against PostgreSQL (VIZU_WB_TEST_DB_URL at head): who may create /
revoke, token secrecy, preview / accept, access to exactly one room, expiry, seat limit, revoke removes the guest, no duplicates,
route authentication. LiveKit is the fake gateway of test_video_rooms."""

import os
import unittest
import uuid
from datetime import timedelta

from fastapi import HTTPException

from tests.test_video_rooms import FakeGateway, LK, _now

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")


class TestInvitationContract(unittest.TestCase):
    def test_token_is_derived_secret_and_only_its_hash_is_stored(self):
        from app.models.video_invitation import VideoRoomInvitation
        from app.services.video_rooms import invitations as inv

        a, b = inv._token("nonce-a"), inv._token("nonce-b")
        self.assertNotEqual(a, b)
        self.assertGreaterEqual(len(a), 40)
        self.assertEqual(a, inv._token("nonce-a"))
        self.assertEqual(len(inv._hash(a)), 64)
        self.assertNotIn("token", {c.name for c in VideoRoomInvitation.__table__.columns} - {"token_hash"})

    def test_anonymous_and_students_are_refused(self):
        try:
            from fastapi.testclient import TestClient
        except Exception:  # httpx missing (server)
            self.skipTest("httpx not installed")
        from types import SimpleNamespace

        from app.api.dependencies.auth import get_current_user
        from app.main import app

        client = TestClient(app)
        rid = uuid.uuid4()
        host = [("get", "/api/v1/video-invitations/rooms", None), ("get", "/api/v1/video-invitations", None),
                ("post", f"/api/v1/video-rooms/{rid}/invitations", {}), ("get", f"/api/v1/video-invitations/{rid}/participants", None),
                ("post", f"/api/v1/video-invitations/{rid}/revoke", None)]
        guest = [("post", "/api/v1/video-invitations/preview", {"token": "x" * 43}), ("post", "/api/v1/video-invitations/accept", {"token": "x" * 43})]
        for method, url, body in host + guest:
            kwargs = {"json": body} if body is not None else {}
            self.assertEqual(getattr(client, method)(url, **kwargs).status_code, 401, url)
        for role in ("STUDENT", "ADMIN", "SUPPORT"):
            app.dependency_overrides[get_current_user] = lambda role=role: SimpleNamespace(id=uuid.uuid4(), role=role, must_change_password=False)
            try:
                for method, url, body in host:
                    kwargs = {"json": body} if body is not None else {}
                    self.assertEqual(getattr(client, method)(url, **kwargs).status_code, 403, (role, url))
            finally:
                app.dependency_overrides.pop(get_current_user, None)


@unittest.skipUnless(DB_URL, "integration test: set VIZU_WB_TEST_DB_URL to a migrated test database")
class TestInvitations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        from app.models.user import User

        cls.Session = sessionmaker(bind=create_engine(DB_URL))
        db = cls.Session()
        tag = uuid.uuid4().hex[:6]
        users = {}
        for name, role in (("teacher", "TEACHER"), ("teacher2", "TEACHER"), ("admin", "SUPER_ADMIN"), ("member", "STUDENT"),
                           ("guest", "STUDENT"), ("guest2", "STUDENT")):
            users[name] = User(email=f"vi-{name}-{tag}@test.local", username=f"vi_{name}_{tag}", password_hash="x", is_active=True,
                               is_verified=True, is_superuser=False, role=role, is_banned=False, preferred_language="uz", first_name=name)
            db.add(users[name])
        db.commit()
        cls.ids = {k: v.id for k, v in users.items()}
        db.close()

    def setUp(self):
        from sqlalchemy import text
        from unittest.mock import patch

        from app.core.config import settings
        from app.models.user import User
        from app.services.study_groups import groups
        from app.services.video_rooms import livekit_service as lk
        from app.services.video_rooms import service

        self.db = self.Session()
        self.db.execute(text("DELETE FROM auth_rate_limit_events WHERE action LIKE 'video_%'"))
        self.db.commit()
        self.user = {k: self.db.get(User, v) for k, v in self.ids.items()}
        self.fake = FakeGateway()
        self._patches = [patch.object(lk, "gateway", self.fake), patch.multiple(settings, **LK)]
        for p in self._patches:
            p.start()
        g, code = groups.create(self.db, self.user["teacher"], {"name": f"Inv {uuid.uuid4().hex[:4]}", "level": "A1"})
        self.group = g["id"]
        groups.join(self.db, self.user["member"], code, "10.0.0.1")
        self.room = service.create(self.db, self.user["teacher"], self.group, {"title": "Taklif darsi", "start_now": True,
                                                                             "description": "Mavzu: Perfekt"})
        self.other = service.create(self.db, self.user["teacher"], self.group,
                                    {"title": "Boshqa dars", "scheduled_at": _now() + timedelta(days=1)})

    def tearDown(self):
        for p in self._patches:
            p.stop()
        self.db.rollback()
        self.db.close()

    def _fail(self, fn, *args):
        with self.assertRaises(HTTPException) as ctx:
            fn(*args)
        return ctx.exception.status_code, ctx.exception.detail

    def _create(self, hours=24, seats=None, who="teacher", room=None):
        from app.services.video_rooms import invitations as inv

        out = inv.create(self.db, self.user[who], (room or self.room)["id"], hours, seats, "10.0.0.9")
        return out, out["path"].rsplit("/", 1)[1]

    def test_only_the_rooms_host_creates_lists_and_revokes(self):
        from app.services.video_rooms import invitations as inv

        self.assertEqual(self._fail(inv.create, self.db, self.user["teacher2"], self.room["id"], 24, None, None)[0], 404)
        self.assertEqual(self._fail(inv.create, self.db, self.user["member"], self.room["id"], 24, None, None), (403, "VIDEO_MODERATOR_REQUIRED"))
        out, _ = self._create()
        self.assertEqual(self._fail(inv.revoke, self.db, self.user["teacher2"], out["id"])[0], 404)
        self.assertEqual(self._fail(inv.invitees, self.db, self.user["teacher2"], out["id"])[0], 404)
        self.assertNotIn(out["id"], [i["id"] for i in inv.list_mine(self.db, self.user["teacher2"])])
        self.assertIn(out["id"], [i["id"] for i in inv.list_mine(self.db, self.user["teacher"])])
        self.assertIn(out["id"], [i["id"] for i in inv.list_mine(self.db, self.user["admin"])])
        self.assertIn(self.room["id"], [r["id"] for r in inv.invitable_rooms(self.db, self.user["teacher"])])
        self.assertNotIn(self.room["id"], [r["id"] for r in inv.invitable_rooms(self.db, self.user["teacher2"])])
        self.assertEqual(self._create(who="admin")[0]["status"], "ACTIVE")
        again = inv.list_mine(self.db, self.user["teacher"], self.room["id"])
        self.assertEqual(sorted(i["path"] for i in again).count(out["path"]), 1)  # the host can copy the same link again

    def test_guest_flow_opens_only_that_room(self):
        from app.services.video_rooms import invitations as inv
        from app.services.video_rooms import service

        out, token = self._create()
        guest = self.user["guest"]
        self.assertEqual(self._fail(service.get_room, self.db, guest, self.room["id"])[0], 404)
        view = inv.preview(self.db, guest, token, "10.0.0.2")
        self.assertEqual((view["status"], view["title"], view["teacher"], view["description"], view["room_id"]),
                         ("ACTIVE", "Taklif darsi", "teacher", "Mavzu: Perfekt", None))
        self.assertEqual(self._fail(inv.preview, self.db, guest, "y" * 43, "10.0.0.2"), (404, "INVITATION_NOT_FOUND"))
        first = inv.accept(self.db, guest, token, "10.0.0.2")
        second = inv.accept(self.db, guest, token, "10.0.0.2")
        self.assertEqual(first["room_id"], second["room_id"])
        self.assertEqual(len(inv.invitees(self.db, self.user["teacher"], out["id"])), 1)  # no duplicate registration
        self.assertEqual(inv.preview(self.db, guest, token, "10.0.0.2")["room_id"], self.room["id"])
        joined = service.join(self.db, guest, self.room["id"], "10.0.0.2")
        self.assertIsNone(joined["group"])  # the guest learns nothing about the group
        self.assertFalse(joined["permissions"]["moderate"])
        self.assertEqual(self._fail(service.get_room, self.db, guest, self.other["id"])[0], 404)  # not other lessons
        self.assertEqual(self._fail(service.list_rooms, self.db, guest, self.group)[0], 404)  # not the group
        self.assertEqual(self._fail(inv.revoke, self.db, guest, out["id"]), (403, "VIDEO_MODERATOR_REQUIRED"))  # sees the room, never manages it

    def test_revoked_expired_full_and_finished_links_refuse(self):
        from app.models.video_invitation import VideoRoomInvitation
        from app.services.video_rooms import invitations as inv
        from app.services.video_rooms import service

        out, token = self._create(seats=1)
        inv.accept(self.db, self.user["guest"], token, None)
        self.assertEqual(self._fail(inv.accept, self.db, self.user["guest2"], token, None), (409, "INVITATION_FULL"))
        self.assertEqual(inv.preview(self.db, self.user["guest2"], token, None)["status"], "FULL")

        service.join(self.db, self.user["guest"], self.room["id"], None)
        revoked = inv.revoke(self.db, self.user["teacher"], out["id"])
        self.assertEqual(revoked["status"], "REVOKED")
        self.assertEqual(self.fake.of("remove")[-1][2], str(self.ids["guest"]))  # the guest is taken out of the live room
        self.assertEqual(self._fail(inv.accept, self.db, self.user["guest"], token, None), (409, "INVITATION_REVOKED"))
        self.assertEqual(self._fail(service.get_room, self.db, self.user["guest"], self.room["id"])[0], 404)
        self.assertIsNone(inv.preview(self.db, self.user["guest"], token, None)["room_id"])
        inv.revoke(self.db, self.user["teacher"], out["id"])  # idempotent

        out2, token2 = self._create()
        inv.accept(self.db, self.user["guest"], token2, None)
        row = self.db.get(VideoRoomInvitation, out2["id"])
        row.expires_at = _now() - timedelta(seconds=1)
        self.db.commit()
        self.assertEqual(self._fail(inv.accept, self.db, self.user["guest2"], token2, None), (409, "INVITATION_EXPIRED"))
        self.assertEqual(self._fail(service.get_room, self.db, self.user["guest"], self.room["id"])[0], 404)

        _, token3 = self._create()
        service.end(self.db, self.user["teacher"], self.room["id"])
        self.assertEqual(self._fail(inv.accept, self.db, self.user["guest2"], token3, None), (409, "INVITATION_LESSON_ENDED"))
        self.assertEqual(self._fail(inv.create, self.db, self.user["teacher"], self.room["id"], 24, None, None), (409, "INVITE_ROOM_CLOSED"))

    def test_member_keeps_access_after_revoke_and_blocked_guest_stays_out(self):
        from app.services.video_rooms import invitations as inv
        from app.services.video_rooms import moderation, service

        out, token = self._create()
        inv.accept(self.db, self.user["member"], token, None)
        inv.accept(self.db, self.user["guest"], token, None)
        service.join(self.db, self.user["guest"], self.room["id"], None)
        moderation.remove_participant(self.db, self.user["teacher"], self.room["id"], self.ids["guest"], True)
        self.assertEqual(self._fail(service.join, self.db, self.user["guest"], self.room["id"], None), (403, "VIDEO_ROOM_REMOVED"))
        self.assertEqual(self._fail(inv.accept, self.db, self.user["guest"], token, None), (403, "VIDEO_ROOM_REMOVED"))
        inv.revoke(self.db, self.user["teacher"], out["id"])
        self.assertEqual(service.get_room(self.db, self.user["member"], self.room["id"])["room"]["id"], self.room["id"])

    def test_rate_limit_on_guessing(self):
        from app.services.video_rooms import invitations as inv
        from app.services.video_rooms import service

        count = service.LIMITS["invite_accept"][0]
        for _ in range(count):
            self.assertEqual(self._fail(inv.accept, self.db, self.user["guest2"], "z" * 43, None)[0], 404)
        self.assertEqual(self._fail(inv.accept, self.db, self.user["guest2"], "z" * 43, None)[0], 429)


if __name__ == "__main__":
    unittest.main()
