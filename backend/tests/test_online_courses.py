"""Online Kurslar (sale catalog, SUPER_ADMIN management, materials, announcements) on top of the My Teacher courses.

No DB: every route states its dependency, anonymous 401, the four sale states, material file checks.
PostgreSQL (VIZU_WB_TEST_DB_URL at head): draft invisible → publish → catalog; price change keeps old snapshots; closed / archived
hidden and not buyable while enrolled students keep access; paid purchase through VIZU Pay (nothing opens before approval,
rejection opens nothing, no duplicate order / enrollment, webhook without a provider refused); manual enroll / cancel with audit
and payment history kept; delete refused with purchases; teacher sees only own course and manages own materials only when allowed;
material access (IDOR); announcement link keeps the banner and sends it to the course only while on sale."""

import asyncio
import importlib.util
import io
import os
import unittest
import uuid
from datetime import date, datetime, timedelta, timezone
from unittest.mock import patch

from fastapi import HTTPException

DB_URL = os.environ.get("VIZU_WB_TEST_DB_URL")
HAS_HTTPX = importlib.util.find_spec("httpx") is not None


class _Upload:
    def __init__(self, data: bytes, filename: str, content_type: str):
        self.filename, self.content_type, self._buf = filename, content_type, io.BytesIO(data)

    async def read(self, n: int = -1):
        return self._buf.read(n)

    async def seek(self, pos: int):
        self._buf.seek(pos)


class TestContract(unittest.TestCase):
    def test_every_route_states_its_dependency(self):
        from app.api.dependencies.auth import get_current_user, require_super_admin, require_teacher_panel_access
        from app.api.online_courses.router import admin_router, router
        from app.api.teacher_market.router import teacher_router

        for r in router.routes:
            self.assertIn(get_current_user, [d.call for d in r.dependant.dependencies], r.path)
        for r in admin_router.routes:  # reads too: payments of every student
            self.assertIn(require_super_admin, [d.call for d in r.dependant.dependencies], f"{r.methods} {r.path}")
        materials = [r for r in teacher_router.routes if "materials" in r.path]
        self.assertEqual(len(materials), 4)
        for r in materials:
            self.assertIn(require_teacher_panel_access, [d.call for d in r.dependant.dependencies], r.path)

    @unittest.skipUnless(HAS_HTTPX, "needs httpx (TestClient)")
    def test_anonymous_401(self):
        from fastapi.testclient import TestClient

        from app.main import app

        client, cid = TestClient(app), uuid.uuid4()
        for method, path in (("get", "/api/v1/online-courses"), ("get", f"/api/v1/online-courses/{cid}"),
                             ("get", f"/api/v1/online-courses/materials/{cid}/file"), ("get", "/api/v1/admin/online-courses"),
                             ("post", "/api/v1/admin/online-courses"), ("get", f"/api/v1/admin/online-courses/{cid}/students"),
                             ("post", f"/api/v1/admin/online-courses/{cid}/publish"), ("delete", f"/api/v1/admin/online-courses/{cid}"),
                             ("post", f"/api/v1/admin/online-courses/enrollments/{cid}/cancel"),
                             ("get", f"/api/v1/teacher/market/courses/{cid}/materials")):
            self.assertEqual(getattr(client, method)(path).status_code, 401, path)

    def test_four_sale_states(self):
        from datetime import datetime, timezone

        from app.models.teacher_market import TeacherCourse
        from app.services.teacher_market.courses import effective_status, sale_status

        course = TeacherCourse(status="VORBEREITUNG", approval_status="DRAFT", course_type="PAID", max_students=1)
        self.assertEqual(sale_status(course), "DRAFT")
        course.approval_status, course.status = "APPROVED", "ANMELDUNG"
        self.assertEqual(sale_status(course), "PUBLISHED")
        self.assertEqual(effective_status(course, 1), "AUSGEBUCHT")
        self.assertEqual(sale_status(course), "PUBLISHED")  # full is still published
        course.sales_closed_at = datetime.now(timezone.utc)
        self.assertEqual(sale_status(course), "CLOSED")
        self.assertNotEqual(effective_status(course, 0), "ANMELDUNG")
        course.archived_at = datetime.now(timezone.utc)
        self.assertEqual(sale_status(course), "ARCHIVED")
        course.sales_closed_at = course.archived_at = None
        course.enrollment_deadline = date.today() - timedelta(days=2)
        self.assertEqual(sale_status(course), "CLOSED")

    def test_material_files_are_checked_by_content(self):
        from app.services.teacher_market.materials import _prepare_file

        self.assertEqual(_prepare_file(b"%PDF-1.4 x", "a.pdf", "application/pdf")[:2], (".pdf", "pdf"))
        self.assertEqual(_prepare_file(b"ID3\x03\x00 audio", "a.mp3", "audio/mpeg")[:2], (".mp3", "audio"))
        for data, name, declared, code in ((b"<html>", "a.pdf", "application/pdf", "PDF_INVALID"),
                                           (b"<html>", "a.mp3", "audio/mpeg", "AUDIO_INVALID"),
                                           (b"MZ binary", "a.exe", "application/octet-stream", "FILE_TYPE_NOT_ALLOWED"),
                                           (b"<svg/>", "a.png", "image/png", "IMAGE_INVALID"),
                                           (b"", "a.pdf", "application/pdf", "FILE_EMPTY")):
            with self.assertRaises(HTTPException) as e:
                _prepare_file(data, name, declared)
            self.assertEqual(e.exception.detail, code, name)


@unittest.skipUnless(DB_URL, "integration test: set VIZU_WB_TEST_DB_URL to a migrated test database")
class TestIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        cls.Session = sessionmaker(bind=create_engine(DB_URL))

    def setUp(self):
        self.db = self.Session()
        self.tag = uuid.uuid4().hex[:6]

    def tearDown(self):
        self.db.rollback()
        self.db.close()

    # ---------- helpers ----------

    def _user(self, role="STUDENT", first="Ali", last="Valiyev"):
        from app.models.user import User

        u = User(email=f"oc-{uuid.uuid4().hex[:10]}@test.local", username=f"oc_{uuid.uuid4().hex[:10]}", password_hash="x", is_active=True,
                 is_verified=True, is_superuser=False, role=role, is_banned=False, preferred_language="uz", first_name=first, last_name=last)
        self.db.add(u)
        self.db.commit()
        return u

    def _course(self, admin, teacher, publish=True, **data):
        from app.services.teacher_market import online

        body = {"teacher_id": teacher.id, "title": f"Online {self.tag}", "level": "B1", "price": 400_000, "duration_weeks": 8,
                "lesson_count": 24, "max_students": 5, "description": "Kurs"}
        body.update(data)
        out = online.admin_create(self.db, admin, body, None)
        if publish:
            out = online.admin_publish(self.db, admin, out["id"], None)
        return out

    def _ids(self, viewer):
        from app.services.teacher_market import online

        return {i["id"] for i in online.catalog(self.db, viewer)["items"]}

    def _err(self, fn, *args, **kwargs) -> HTTPException:
        with self.assertRaises(HTTPException) as e:
            fn(*args, **kwargs)
        self.db.rollback()
        return e.exception

    def _order(self, student, course_id):
        from app.services.teacher_market import enrollments

        return asyncio.run(enrollments.create_order(self.db, student, course_id, no_receipt=True, paid_date=date.today().isoformat(),
                                                    paid_time="00:01", note=None, proof=None, ip=None))

    def _audit(self, action) -> int:
        from sqlalchemy import func, select

        from app.models.audit_log import AuditLog

        return self.db.scalar(select(func.count()).select_from(AuditLog).where(AuditLog.action == action,
                                                                               AuditLog.details.contains(self._cid)))

    # ---------- life cycle ----------

    def test_draft_publish_price_close_archive_delete(self):
        from app.services.teacher_market import enrollments, online

        admin, teacher, student, buyer = self._user("SUPER_ADMIN"), self._user("TEACHER", "Dilnoza"), self._user(), self._user()
        self.assertEqual(self._err(online.admin_create, self.db, admin, {"title": "X kurs", "level": "A1"}, None).detail, "TEACHER_ID_REQUIRED")
        self.assertEqual(self._err(online.admin_create, self.db, admin, {"teacher_id": student.id, "title": "X kurs", "level": "A1"},
                                   None).detail, "TEACHER_INVALID")
        draft = self._course(admin, teacher, publish=False)
        cid = self._cid = str(draft["id"])
        self.assertEqual((draft["sale_status"], draft["course_type"], draft["lesson_count"]), ("DRAFT", "PAID", 24))
        self.assertNotIn(draft["id"], self._ids(student))
        self.assertEqual(self._err(online.detail, self.db, student, cid).status_code, 404)
        self.assertEqual(self._err(self._order, student, cid).status_code, 404)

        live = online.admin_publish(self.db, admin, cid, None)
        self.assertEqual(live["sale_status"], "PUBLISHED")
        self.assertIsNotNone(live["group_id"])
        card = next(i for i in online.catalog(self.db, student)["items"] if i["id"] == draft["id"])
        self.assertEqual((card["teacher"]["name"], card["level"], card["duration_weeks"], card["lesson_count"], card["price"], card["can_enroll"]),
                         ("Dilnoza Valiyev", "B1", 8, 24, 400_000, True))

        self._order(buyer, cid)
        changed = online.admin_update(self.db, admin, cid, {"price": 500_000}, None)
        self.assertEqual(changed["price"], 500_000)
        self.assertEqual(online.admin_students(self.db, cid)["items"][0]["payment"]["amount"], 400_000)  # the old order keeps its price
        self.assertEqual(self._err(online.admin_update, self.db, admin, cid, {"price": 0}, None).detail, "TYPE_LOCKED_WITH_ENROLLMENTS")
        self.assertEqual(self._err(online.admin_update, self.db, admin, cid, {"price": 500}, None).detail, "PRICE_INVALID")

        self.assertEqual(online.admin_close(self.db, admin, cid, None)["sale_status"], "CLOSED")
        self.assertNotIn(draft["id"], self._ids(student))
        self.assertIn(draft["id"], self._ids(buyer))  # own pending enrollment stays visible
        self.assertEqual(self._err(self._order, student, cid).detail, "ENROLLMENT_CLOSED")
        self.assertEqual(online.admin_publish(self.db, admin, cid, None)["sale_status"], "PUBLISHED")
        self.assertEqual(online.admin_archive(self.db, admin, cid, None)["sale_status"], "ARCHIVED")
        self.assertNotIn(draft["id"], self._ids(student))
        self.assertEqual(self._err(self._order, student, cid).detail, "ENROLLMENT_CLOSED")
        self.assertEqual(len(enrollments.my_courses(self.db, buyer)), 1)

        self.assertEqual(self._err(online.admin_delete, self.db, admin, cid, None).detail, "COURSE_HAS_PURCHASES")
        empty = self._course(admin, teacher, title=f"Leer {self.tag}")
        self.assertEqual(online.admin_delete(self.db, admin, empty["id"], None), {"deleted": True})
        self.assertEqual(self._err(online.admin_get, self.db, empty["id"]).status_code, 404)
        for action in ("online_course_created", "online_course_published", "online_course_updated", "online_course_closed",
                       "online_course_archived"):
            self.assertGreaterEqual(self._audit(action), 1, action)

    def test_publish_needs_a_visible_teacher_and_open_deadline(self):
        from app.services.teacher_market import online, profiles

        admin, teacher = self._user("SUPER_ADMIN"), self._user("TEACHER")
        draft = self._course(admin, teacher, publish=False, enrollment_deadline=(date.today() - timedelta(days=3)).isoformat())
        self.assertEqual(self._err(online.admin_publish, self.db, admin, draft["id"], None).detail, "DEADLINE_PASSED")
        online.admin_update(self.db, admin, draft["id"], {"enrollment_deadline": None}, None)
        profiles.admin_update_teacher(self.db, admin, teacher.id, {"catalog_hidden": True}, None)
        self.assertEqual(self._err(online.admin_publish, self.db, admin, draft["id"], None).detail, "TEACHER_NOT_VISIBLE")

    # ---------- payment ----------

    def test_purchase_opens_the_course_only_after_verification(self):
        from app.services.teacher_market import materials, online
        from app.services.vizu_pay import webhooks
        from app.services.vizu_pay.admin_service import AdminVizuPayService

        admin, teacher, student, other = self._user("SUPER_ADMIN"), self._user("TEACHER"), self._user(), self._user()
        course = self._course(admin, teacher)
        cid = str(course["id"])
        pdf = asyncio.run(materials.create(self.db, materials.any_course(self.db, cid), admin, kind="file", title="Arbeitsblatt",
                                           url=None, body=None, file=_Upload(b"%PDF-1.4 test", "a.pdf", "application/pdf")))
        from app.models.teacher_market import TeacherCourseMaterial

        self.addCleanup(materials.remove_file, self.db.get(TeacherCourseMaterial, pdf["id"]).file_name)

        from app.services.teacher_market import enrollments

        preview = enrollments.checkout(self.db, admin, cid)  # staff see the payment window, but cannot send a receipt
        self.assertEqual((preview["student_only"], preview["can_pay"]), (True, False))
        self.assertEqual(self._err(self._order, admin, cid).detail, "STUDENT_ONLY")
        card = next(i for i in online.catalog(self.db, admin)["items"] if i["id"] == course["id"])
        self.assertEqual((card["enroll_open"], card["can_enroll"]), (True, False))
        mine = enrollments.checkout(self.db, student, cid)
        self.assertEqual((mine["student_only"], mine["can_pay"], mine["cards"][0]["number"][-4:]), (False, True, "3742"))
        first = self._order(student, cid)
        order_id = first["order"]["id"]
        self.assertEqual((first["order"]["status"], first["order"]["final_amount"]), ("PENDING", 400_000))
        self.assertEqual(self._err(self._order, student, cid).detail, "ALREADY_ENROLLED")  # no second payment
        view = online.detail(self.db, student, cid)
        self.assertEqual((view["access"], view["materials"], view["materials_count"], view["my_enrollment"]["status"]),
                         (False, None, 1, "PENDING_PAYMENT"))
        self.assertEqual(self._err(materials.file_for, self.db, student, pdf["id"]).status_code, 404)
        # a client cannot confirm a payment: no provider is configured
        self.assertEqual(self._err(webhooks.process, self.db, "manual", {}, b"{}", None).detail, "PAYMENT_PROVIDER_NOT_CONFIGURED")

        AdminVizuPayService(self.db).reject_order(str(order_id), "chek topilmadi", admin, None)
        view_ids = self._ids(student)
        self.assertIn(course["id"], view_ids)  # still on sale
        self.assertEqual(self._err(materials.file_for, self.db, student, pdf["id"]).status_code, 404)

        second = self._order(student, cid)
        row = materials.any_course(self.db, cid)
        row.group_id = None  # a course without a classroom group gets one on the approval
        self.db.commit()
        AdminVizuPayService(self.db).approve_order(str(second["order"]["id"]), admin, None)
        from sqlalchemy import select

        from app.models.study_group import StudyGroupMember

        view = online.detail(self.db, student, cid)
        self.assertEqual(self.db.scalar(select(StudyGroupMember.status).where(
            StudyGroupMember.group_id == view["my_enrollment"]["group_id"], StudyGroupMember.user_id == student.id)), "active")
        self.assertEqual((view["access"], view["my_enrollment"]["status"], len(view["materials"])), (True, "ACTIVE", 1))
        self.assertIsNotNone(view["my_enrollment"]["group_id"])
        path, media_type, _ = materials.file_for(self.db, student, pdf["id"])
        self.assertTrue(path.is_file() and media_type == "application/pdf")
        self.assertEqual(self._err(materials.file_for, self.db, other, pdf["id"]).status_code, 404)
        self.assertNotIn("file_name", view["materials"][0])
        self.assertEqual(self._err(self._order, student, cid).detail, "ALREADY_ENROLLED")
        roster = online.admin_students(self.db, cid)
        paid = next(i for i in roster["items"] if i["status"] == "ACTIVE")
        self.assertEqual((paid["payment"]["status"], paid["payment"]["amount"], paid["access"], paid["student"]["last_name"]),
                         ("APPROVED", 400_000, True, "Valiyev"))
        self.assertIsNotNone(paid["payment"]["date"])
        self.assertEqual(roster["summary"]["paid_amount"], 400_000)

        # cancelling a paid enrollment needs a confirmation; the order stays in the history
        self._cid = cid
        self.assertEqual(self._err(online.admin_cancel, self.db, admin, paid["id"], "qoida buzildi", False, None).detail, "PAID_ENROLLMENT")
        after = online.admin_cancel(self.db, admin, paid["id"], "qoida buzildi", True, None)
        row = next(i for i in after["items"] if i["id"] == paid["id"])
        self.assertEqual((row["status"], row["access"], row["payment"]["status"]), ("CANCELLED", False, "APPROVED"))
        self.assertEqual(self._err(materials.file_for, self.db, student, pdf["id"]).status_code, 404)
        self.assertEqual(self._audit("online_course_enrollment_cancelled"), 1)

    def test_manual_enrollment_and_cancel(self):
        from sqlalchemy import select

        from app.models.study_group import StudyGroupMember
        from app.services.teacher_market import online

        admin, teacher, student, pending = self._user("SUPER_ADMIN"), self._user("TEACHER"), self._user(), self._user()
        draft = self._course(admin, teacher, publish=False)
        cid = self._cid = str(draft["id"])
        self.assertEqual(self._err(online.admin_assign, self.db, admin, cid, student.email, "sovg'a", None).detail, "COURSE_NOT_PUBLISHED")
        online.admin_publish(self.db, admin, cid, None)
        self.assertEqual(self._err(online.admin_assign, self.db, admin, cid, "nobody@test.local", "sovg'a", None).detail, "STUDENT_NOT_FOUND")
        self.assertEqual(self._err(online.admin_assign, self.db, admin, cid, teacher.email, "sovg'a", None).detail, "NOT_A_STUDENT")
        self.assertEqual(self._err(online.admin_assign, self.db, admin, cid, student.email, " ", None).detail, "REASON_REQUIRED")
        online.admin_close(self.db, admin, cid, None)  # sales closed: the admin can still enroll by hand
        out = online.admin_assign(self.db, admin, cid, student.username, "naqd to'lov", None)
        item = out["items"][0]
        self.assertEqual((item["status"], item["source"], item["payment"]["status"], item["payment"]["amount"], out["summary"]["paid_amount"]),
                         ("ACTIVE", "admin", "ADMIN", 0, 0))
        group_id = out["course"]["group_id"]
        member = lambda: self.db.scalar(select(StudyGroupMember.status).where(StudyGroupMember.group_id == group_id,  # noqa: E731
                                                                              StudyGroupMember.user_id == student.id))
        self.assertEqual(member(), "active")
        self.assertEqual(self._err(online.admin_assign, self.db, admin, cid, student.email, "yana", None).detail, "ALREADY_ENROLLED")
        online.admin_publish(self.db, admin, cid, None)
        self._order(pending, cid)
        self.assertEqual(self._err(online.admin_assign, self.db, admin, cid, pending.email, "sovg'a", None).detail, "PAYMENT_PENDING")
        waiting = next(i for i in online.admin_students(self.db, cid)["items"] if i["status"] == "PENDING_PAYMENT")
        self.assertEqual(self._err(online.admin_cancel, self.db, admin, waiting["id"], "bekor", True, None).detail, "PAYMENT_PENDING")
        online.admin_cancel(self.db, admin, item["id"], "student so'radi", False, None)
        self.db.expire_all()
        self.assertNotEqual(member(), "active")
        self.assertEqual(self._err(online.admin_cancel, self.db, admin, item["id"], "yana", False, None).detail, "ENROLLMENT_NOT_LIVE")
        self.assertEqual((self._audit("online_course_enrollment_added"), self._audit("online_course_enrollment_cancelled")), (1, 1))

    def test_free_places_come_from_the_classroom_group(self):
        """Once the group exists the free places = admission number − the group's active students (+ payments waiting for approval):
        a student added or removed in the Teacher panel changes the number the student pages show."""
        from sqlalchemy import select

        from app.models.study_group import MEMBER_REMOVED, MEMBER_STUDENT, StudyGroupMember
        from app.services.teacher_market import online

        admin, teacher = self._user("SUPER_ADMIN"), self._user("TEACHER")
        a, b, waiting, viewer = self._user(), self._user(), self._user(), self._user()
        course = self._course(admin, teacher, max_students=3)
        cid = self._cid = str(course["id"])
        seen = lambda: (lambda d: (d["enrolled"], d["seats_left"], d["max_students"]))(online.detail(self.db, viewer, cid))  # noqa: E731
        self.assertEqual(seen(), (0, 3, 3))  # no group yet: the enrollments count

        out = online.admin_assign(self.db, admin, cid, a.email, "sovg'a", None)  # creates the group and puts the student in
        group_id = out["course"]["group_id"]
        self.assertEqual(seen(), (1, 2, 3))

        self.db.add(StudyGroupMember(group_id=group_id, user_id=b.id, role=MEMBER_STUDENT, status="active", joined_at=datetime.now(timezone.utc)))  # the teacher adds a student in the panel
        self.db.commit()
        self.assertEqual(seen(), (2, 1, 3))

        self._order(waiting, cid)  # a payment waiting for approval holds the last place
        self.assertEqual(seen(), (3, 0, 3))
        self.assertEqual(self._err(self._order, viewer, cid).detail, "COURSE_FULL")

        row = self.db.scalar(select(StudyGroupMember).where(StudyGroupMember.group_id == group_id, StudyGroupMember.user_id == b.id))
        row.status = MEMBER_REMOVED  # the teacher removes him again
        self.db.commit()
        self.assertEqual(seen(), (2, 1, 3))
        self.assertIn(course["id"], self._ids(viewer))  # a place is free again: the course is listed

        # the classroom of a course with students is not deleted from the Teacher panel
        from app.services.study_groups import groups

        self.assertEqual(self._err(groups.delete, self.db, teacher, group_id).detail, "group_has_course_students")

    # ---------- teacher ----------

    def test_teacher_manages_only_own_course(self):
        from app.services.teacher_market import courses, materials, online

        admin, mine, foreign = self._user("SUPER_ADMIN"), self._user("TEACHER"), self._user("TEACHER")
        student = self._user()
        course = self._course(admin, mine)
        cid = str(course["id"])
        self.assertIn(course["id"], [x["id"] for x in courses.teacher_list(self.db, mine)])
        self.assertNotIn(course["id"], [x["id"] for x in courses.teacher_list(self.db, foreign)])
        online.admin_assign(self.db, admin, cid, student.email, "sinov guruhi", None)
        self.assertEqual(courses.students(self.db, mine, cid)["items"][0]["status"], "ACTIVE")
        for fn in (courses.students, materials.teacher_course):
            self.assertEqual(self._err(fn, self.db, foreign, cid).status_code, 404)
        self.assertEqual(self._err(materials.teacher_course, self.db, foreign, cid, True).status_code, 404)

        own = materials.teacher_course(self.db, mine, cid, write=True)
        link = asyncio.run(materials.create(self.db, own, mine, kind="link", title="Video dars", url="https://example.com/v", body=None, file=None))
        self.assertEqual(online.detail(self.db, student, cid)["materials"][0]["url"], "https://example.com/v")
        materials.update(self.db, own, link["id"], {"is_published": False})
        self.assertEqual(online.detail(self.db, student, cid)["materials"], [])
        self.assertEqual(len(online.detail(self.db, mine, cid)["materials"]), 1)
        with self.assertRaises(HTTPException) as e:
            asyncio.run(materials.create(self.db, own, mine, kind="link", title="Yomon", url="javascript:alert(1)", body=None, file=None))
        self.assertEqual(e.exception.detail, "URL_INVALID")
        other_course = self._course(admin, foreign, title=f"Boshqa {self.tag}")
        self.assertEqual(self._err(materials.delete, self.db, materials.any_course(self.db, other_course["id"]), link["id"]).status_code, 404)

        online.admin_update(self.db, admin, cid, {"teacher_materials_allowed": False}, None)
        self.assertEqual(self._err(materials.teacher_course, self.db, mine, cid, True).detail, "MATERIALS_NOT_ALLOWED")
        self.assertEqual(str(materials.teacher_course(self.db, mine, cid).id), cid)  # reading stays

        # a closed course cannot be reopened by the teacher's own status
        online.admin_close(self.db, admin, cid, None)
        courses.update(self.db, mine, cid, {"status": "LAUFEND"})
        reopened = courses.update(self.db, mine, cid, {"status": "ANMELDUNG"})
        self.assertEqual(reopened["sale_status"], "CLOSED")
        online.admin_archive(self.db, admin, cid, None)
        self.assertEqual(self._err(courses.submit, self.db, mine, cid).detail, "COURSE_ARCHIVED")

        # reassigning moves the course, its students and the classroom to the new teacher
        moved = online.admin_update(self.db, admin, cid, {"teacher_id": foreign.id}, None)
        self.assertEqual(moved["teacher"]["id"], foreign.id)
        self.assertEqual(self._err(courses.students, self.db, mine, cid).status_code, 404)
        self.assertEqual(len(courses.students(self.db, foreign, cid)["items"]), 1)
        from app.models.study_group import StudyGroup

        self.assertEqual(self.db.get(StudyGroup, moved["group_id"]).teacher_id, foreign.id)

    # ---------- announcements ----------

    def test_existing_announcement_is_linked_not_replaced(self):
        from app.models.advertisement import Advertisement
        from app.services import advertisement_service
        from app.services.teacher_market import online

        admin, teacher, student = self._user("SUPER_ADMIN"), self._user("TEACHER"), self._user()
        ad = Advertisement(title=f"E'lon {self.tag}", description="Yangi guruh", link_type="EXTERNAL", target_url="https://example.com/old",
                           cta_text="Batafsil", is_active=True, priority=1, image_url="/uploads/images/elon.png")
        self.db.add(ad)
        self.db.commit()
        ad_id = ad.id

        def remove_banner():  # an active banner would show up in other tests' dashboards
            with self.Session() as s:
                s.delete(s.get(Advertisement, ad_id))
                s.commit()

        self.addCleanup(remove_banner)
        draft = self._course(admin, teacher, publish=False, advertisement_id=ad.id)
        cid = draft["id"]
        self.assertEqual((draft["announcement_count"], draft["image_url"]), (1, "/uploads/images/elon.png"))
        public = advertisement_service.to_public(self.db.get(Advertisement, ad.id), self.db)
        self.assertEqual((public["link_type"], public["internal_path"]), ("EXTERNAL", None))  # not on sale yet: unchanged

        online.admin_publish(self.db, admin, cid, None)
        public = advertisement_service.to_public(self.db.get(Advertisement, ad.id), self.db)
        self.assertEqual((public["link_type"], public["internal_path"]), ("INTERNAL", f"/online-kurse/{cid}"))
        cards = [i for i in online.catalog(self.db, student)["items"] if i["id"] == cid]
        self.assertEqual((len(cards), cards[0]["announcement"]["title"]), (1, f"E'lon {self.tag}"))
        stored = self.db.get(Advertisement, ad.id)
        self.assertEqual((stored.title, stored.target_url, stored.link_type, stored.is_active),
                         (f"E'lon {self.tag}", "https://example.com/old", "EXTERNAL", True))
        other = self._course(admin, teacher, title=f"Ikkinchi {self.tag}")
        self.assertEqual(self._err(online.admin_link, self.db, admin, other["id"], ad.id, None).detail, "ANNOUNCEMENT_ALREADY_LINKED")
        self.assertEqual(self._err(online.admin_unlink, self.db, admin, other["id"], ad.id, None).status_code, 404)
        online.admin_close(self.db, admin, cid, None)
        self.assertIsNone(advertisement_service.course_path(self.db, self.db.get(Advertisement, ad.id)))
        online.admin_unlink(self.db, admin, cid, ad.id, None)
        self.assertIsNone(online.admin_get(self.db, cid)["image_url"])
        self.assertIsNotNone(self.db.get(Advertisement, ad.id))


if __name__ == "__main__":
    unittest.main()
