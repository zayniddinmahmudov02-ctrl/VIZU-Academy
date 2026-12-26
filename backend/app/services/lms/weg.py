"""Mein-Weg lesson result: the 100-point scoring of one lesson, computed ONLY on the server from the student's own saved work.

Points (owner's table, 2026-12-24): Video 5, Wortschatz 10, Grammatik 15, Lesen 15, Hören 15, Schreiben 20, Sprechen 20 = 100.
"Frage des Themas" has no points. Rules:
* Video = share of the lesson's videos the student finished (VideoProgress.completed or watch_percent >= 90).
* Wortschatz = share of the lesson's published words marked "learned" (vocabulary_user_words). Book-page lessons: the "learned" tick gives all
  points; without it the points are the best scores of the lesson's Wortschatz tests, a test not done yet counting 0.
* Grammatik / Lesen / Hören = best score (0-100) of the existing auto-graded skills (`results.lesson_skill_results`), checked on the server.
* Schreiben / Sprechen = mean score of the tasks a TEACHER graded (`reviewed_by_id` set); AI-only grades and drafts do not count, a task
  waiting for the teacher is `pending_teacher`, never 0.
A section without content in this lesson is left out (`available: False`); the total is rescaled to 100 over the available sections and is
FINAL only when nothing is pending. Answer keys never appear here: only counts and points."""

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.lesson import Lesson
from app.models.lesson_feedback import LessonFeedback
from app.models.speaking import Speaking
from app.models.student_speaking import StudentSpeaking
from app.models.student_writing import StudentWriting
from app.models.video import Video
from app.models.video_progress import VideoProgress
from app.models.vocabulary import Vocabulary, VocabularyUserWord
from app.models.writing import WRITING_COMPETENCY_SCHREIBEN, Writing, writing_competency_filter
from app.services import b1_book
from app.services.b1_book import answers as b1_answers
from app.services.lesson_skills.results import lesson_skill_results
from app.models.lesson_skill import TASK_KIND_SPRECHEN

WEIGHTS = {"video": 5, "wortschatz": 10, "grammatik": 15, "lesen": 15, "hoeren": 15, "schreiben": 20, "sprechen": 20}
ORDER = ("video", "wortschatz", "grammatik", "lesen", "hoeren", "schreiben", "sprechen")
# below this share of a section's points the student is advised to repeat the section
REPEAT_BELOW = 0.7
WATCHED_PERCENT = 90

DONE = "completed"
OPEN = "not_started"
PENDING = "pending_teacher"
NONE = "not_available"


def _section(key: str, available: bool, status: str, ratio: float | None, **extra) -> dict:
    weight = WEIGHTS[key]
    points = round(weight * max(0.0, min(1.0, ratio)), 1) if (available and ratio is not None) else 0.0
    return {"key": key, "available": available, "status": status, "max": weight, "points": points, **extra}


def _video(db: Session, user_id: UUID, lesson_id: UUID) -> dict:
    ids = list(db.scalars(select(Video.id).where(Video.lesson_id == lesson_id, Video.is_published.is_(True), Video.storage_key.is_not(None))))
    if not ids:
        return _section("video", False, NONE, None)
    done = db.scalar(
        select(func.count()).select_from(VideoProgress).where(
            VideoProgress.user_id == user_id, VideoProgress.video_id.in_(ids),
            (VideoProgress.completed.is_(True)) | (VideoProgress.watch_percent >= WATCHED_PERCENT),
        )
    ) or 0
    return _section("video", True, DONE if done >= len(ids) else OPEN, done / len(ids), done=int(done), total=len(ids))


def _wortschatz(db: Session, user_id: UUID, lesson_id: UUID) -> dict:
    ids = list(db.scalars(select(Vocabulary.id).where(Vocabulary.lesson_id == lesson_id, Vocabulary.is_published.is_(True))))
    if not ids:
        return _section("wortschatz", False, NONE, None)
    learned = db.scalar(
        select(func.count()).select_from(VocabularyUserWord).where(
            VocabularyUserWord.user_id == user_id, VocabularyUserWord.vocabulary_id.in_(ids), VocabularyUserWord.learned.is_(True)
        )
    ) or 0
    return _section("wortschatz", True, DONE if learned >= len(ids) else OPEN, learned / len(ids), done=int(learned), total=len(ids))


def _auto(skills: dict, key: str, skill_key: str) -> dict:
    s = skills.get(skill_key) or {"available": False}
    if not s.get("available"):
        return _section(key, False, NONE, None)
    score = s.get("score")
    if score is None:
        return _section(key, True, OPEN, None, score=None)
    return _section(key, True, DONE if s.get("status") == "completed" else OPEN, score / 100, score=int(score))


def _teacher_graded(rows: list, subs: dict, key: str, ai_counts: bool = False) -> dict:
    """`ai_counts` (book-page lessons): an AI result of an AI-checked task gives the points without a teacher."""
    if not rows:
        return _section(key, False, NONE, None)
    scores, pending = [], 0
    for task in rows:
        sub = subs.get(str(task.id))
        if sub is not None and sub.status == "GRADED" and (sub.reviewed_by_id is not None or (ai_counts and task.ai_evaluation_enabled)) and sub.score is not None:
            scores.append(max(0, min(100, sub.score)))
        elif sub is not None and sub.submitted_at is not None:
            pending += 1
    submitted = len(scores) + pending
    if not scores and not pending:
        return _section(key, True, OPEN, None, score=None, tasks=len(rows), submitted=0)
    ratio = (sum(scores) / len(scores) / 100) if scores else None
    status = PENDING if (pending or len(scores) < len(rows)) else DONE
    return _section(key, True, status, ratio, score=round(sum(scores) / len(scores)) if scores else None, tasks=len(rows), submitted=submitted,
                    graded=len(scores))


def _book_of(db: Session, lesson_id: UUID) -> tuple[int, dict] | None:
    """(lesson number, layout) when the lesson has a book-page edition (`app/data/<level>_pages`), else None."""
    lesson = db.get(Lesson, lesson_id)
    found = b1_book.lesson_book(db, lesson) if lesson else None
    data = b1_book.layout(found[1], found[0]) if found else None
    return (found[1], data) if found and data else None


def _book_only(model, book):
    """A book-page lesson counts only its own hand-in tasks (content_id <level>b-LNN-…), never an earlier edition's rows."""
    return (model.content_id.like(f"{b1_book.level_of(book[1]).lower()}b-L{book[0]:02d}-%"),) if book else ()


def _schreiben(db: Session, user_id: UUID, lesson_id: UUID, book=None) -> dict:
    rows = list(db.scalars(select(Writing).where(Writing.lesson_id == lesson_id, Writing.is_published.is_(True),
                                                 writing_competency_filter(WRITING_COMPETENCY_SCHREIBEN), *_book_only(Writing, book)
                                                 ).order_by(Writing.order_index)))
    subs = {str(s.writing_id): s for s in db.scalars(select(StudentWriting).where(StudentWriting.user_id == user_id,
                                                                                     StudentWriting.writing_id.in_([w.id for w in rows])))} if rows else {}
    return _teacher_graded(rows, subs, "schreiben", ai_counts=bool(book))


def _sprechen(db: Session, user_id: UUID, lesson_id: UUID, book=None) -> dict:
    rows = list(db.scalars(select(Speaking).where(Speaking.lesson_id == lesson_id, Speaking.is_published.is_(True),
                                                  Speaking.task_kind == TASK_KIND_SPRECHEN, *_book_only(Speaking, book)).order_by(Speaking.order_index)))
    subs = {str(s.speaking_id): s for s in db.scalars(select(StudentSpeaking).where(StudentSpeaking.user_id == user_id,
                                                                                       StudentSpeaking.speaking_id.in_([s.id for s in rows])))} if rows else {}
    return _teacher_graded(rows, subs, "sprechen", ai_counts=bool(book))


def _book_grammatik(db: Session, user_id: UUID, lesson_id: UUID, book) -> dict:
    """Book lesson: the free grammar sentences are one written hand-in (competency GRAMMATIK), AI-checked (teacher may correct)."""
    rows = list(db.scalars(select(Writing).where(Writing.lesson_id == lesson_id, Writing.is_published.is_(True), Writing.competency == "GRAMMATIK",
                                                 *_book_only(Writing, book)).order_by(Writing.order_index)))
    subs = {str(s.writing_id): s for s in db.scalars(select(StudentWriting).where(StudentWriting.user_id == user_id,
                                                                                     StudentWriting.writing_id.in_([w.id for w in rows])))} if rows else {}
    return _teacher_graded(rows, subs, "grammatik", ai_counts=True)


def _book_grammar(db: Session, user_id: UUID, lesson_id: UUID, book, row) -> dict:
    """Book lesson Grammatik: closed cells, free sentences (a written task) or both — then the section is the mean of the two halves."""
    if not b1_answers.is_closed(book[1], "grammatik"):
        return _book_grammatik(db, user_id, lesson_id, book)
    closed = _book_closed("grammatik", book, row)
    if not b1_answers.has_grammar_task(book[1]):
        return closed
    written = _book_grammatik(db, user_id, lesson_id, book)
    if not written["available"]:
        return closed
    ratio = (closed["points"] + written["points"]) / (2 * WEIGHTS["grammatik"])
    states = {closed["status"], written["status"]}
    return _section("grammatik", True, PENDING if PENDING in states else (DONE if states == {DONE} else OPEN), ratio)


def _book_closed(key: str, book, row) -> dict:
    """Book lesson Lesen / Hören (and a Grammatik of closed gaps): graded on the server from the saved cells; pending while the owner has not confirmed the key."""
    if not b1_answers.is_closed(book[1], key):
        return _section(key, False, NONE, None)
    status, ratio = b1_answers.closed_ratio(book[0], book[1], key, row)
    return _section(key, True, {"completed": DONE, "pending_teacher": PENDING}.get(status, OPEN), ratio)


def _book_wortschatz(book, row, tests: dict) -> dict:
    """The "learned" tick keeps giving all points (as before the tests existed); the tests can only add to them."""
    ticked = bool(row and (row.answers or {}).get("learn") == "1")
    tasks = tests.get("tasks") or []
    share = sum(t["best_score"] or 0 for t in tasks) / (100 * len(tasks)) if tasks else 0.0
    done = ticked or (bool(tasks) and tests.get("status") == "completed")
    return _section("wortschatz", True, DONE if done else OPEN, 1.0 if ticked else share, done=int(done), total=1)


def feedback_of(db: Session, user_id: UUID, lesson_id: UUID) -> dict:
    row = db.scalar(select(LessonFeedback).where(LessonFeedback.user_id == user_id, LessonFeedback.lesson_id == lesson_id))
    return {"stars": row.stars if row else None, "comment": row.comment if row else None, "sent_at": row.sent_at if row else None}


def lesson_result(db: Session, user_id: UUID, lesson_id: UUID) -> dict:
    skills = lesson_skill_results(db, user_id, lesson_id)["skills"]
    book = _book_of(db, lesson_id)
    brow = b1_answers.row_of(db, user_id, lesson_id) if book else None
    has = (lambda key: bool(book and b1_answers.cells_of(book[1], key)))  # noqa: E731 - the book layout decides what a section is made of
    sections = [
        _video(db, user_id, lesson_id),
        _book_wortschatz(book, brow, skills.get("wortschatz") or {}) if has("wortschatz") else _wortschatz(db, user_id, lesson_id),
        _book_grammar(db, user_id, lesson_id, book, brow) if has("grammatik") else _auto(skills, "grammatik", "grammatik"),
        _book_closed("lesen", book, brow) if has("lesen") else _auto(skills, "lesen", "lesen"),
        _book_closed("hoeren", book, brow) if has("hoeren") else _auto(skills, "hoeren", "hoeren"),
        _schreiben(db, user_id, lesson_id, book if has("schreiben") else None),
        _sprechen(db, user_id, lesson_id, book if has("sprechen") else None),
    ]
    avail = [s for s in sections if s["available"]]
    max_available = sum(s["max"] for s in avail)
    earned = round(sum(s["points"] for s in avail), 1)
    total = round(earned / max_available * 100) if max_available else None
    pending = [s["key"] for s in avail if s["status"] == PENDING]
    # a section is "repeat" when it was started/graded and is below the threshold, or not started at all (graded sections only by the teacher)
    repeat = [s["key"] for s in avail if s["status"] != PENDING and s["points"] < s["max"] * REPEAT_BELOW]
    final = bool(avail) and all(s["status"] == DONE for s in avail)
    return {
        "lesson_id": lesson_id,
        "sections": sections,
        "max_available": max_available,
        "points": earned,
        "total": total,
        "status": "final" if final else ("interim" if avail else NONE),
        "pending_teacher": pending,
        "repeat": repeat,
        "feedback": feedback_of(db, user_id, lesson_id),
    }


def save_feedback(db: Session, user_id: UUID, lesson_id: UUID, stars: int | None, comment: str | None, send: bool) -> LessonFeedback:
    row = db.scalar(select(LessonFeedback).where(LessonFeedback.user_id == user_id, LessonFeedback.lesson_id == lesson_id))
    if row is None:
        row = LessonFeedback(user_id=user_id, lesson_id=lesson_id)
        db.add(row)
    row.stars = stars
    row.comment = (comment or "").strip()[:2000] or None
    if send:
        row.sent_at = datetime.now(timezone.utc)
    db.flush()
    return row


def has_submission(db: Session, user_id: UUID, lesson_id: UUID, kind: str) -> bool:
    if kind == "schreiben":
        q = select(StudentWriting.id).join(Writing, Writing.id == StudentWriting.writing_id).where(
            StudentWriting.user_id == user_id, Writing.lesson_id == lesson_id, Writing.is_published.is_(True),
            writing_competency_filter(WRITING_COMPETENCY_SCHREIBEN), StudentWriting.submitted_at.is_not(None))
    else:
        q = select(StudentSpeaking.id).join(Speaking, Speaking.id == StudentSpeaking.speaking_id).where(
            StudentSpeaking.user_id == user_id, Speaking.lesson_id == lesson_id, Speaking.is_published.is_(True),
            Speaking.task_kind == TASK_KIND_SPRECHEN, StudentSpeaking.submitted_at.is_not(None))
    return db.scalar(q.limit(1)) is not None
