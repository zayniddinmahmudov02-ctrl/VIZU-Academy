"""What AI Ustoz knows besides the question: the platform (static text) and the asking student's own learning profile.

The profile only holds what the student sees on their own dashboard: first name, courses with active access, completed lessons per level, the learning
streak / time and today's AI usage. Never an email, phone, payment, other students' data or a last name; the text goes to the model providers like the question.
Every part is optional: a failing query leaves that line out and never breaks the chat.
"""

import re

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.logging.logger import logger
from app.models.course import Course
from app.models.lesson import Lesson
from app.models.module import Module
from app.models.student_progress import StudentProgress
from app.models.user import User

PROJECT_INFO = """ABOUT VIZU ACADEMY (the platform you work in; site https://vizu-deutsch.com). Use these facts when the student asks about the platform; never invent prices, dates, \
discounts or features that are not listed here: say you do not know and point to the right place.
- Purpose: online German courses for Uzbek-speaking learners. Menu names (Uzbek): A1-C1 Kurslar, Medien, Tayyorlov, Medallar, Sotuv bo'limi, Mein Lehrer/in, Online Kurslar, Lug'at, \
AI Ustoz, Ustozga Savol, O'yinlar (Spiele), VIZU-Multilevel.
- Courses: levels A1, A2, B1, B2, C1 (lessons per level: A1 14, A2 14, B1 20, B2 30, C1 22). Each lesson has 10 parts in a fixed order: Einführung, Wortschatz, Grammatik, Lesen, \
Hören, Sprechen, Schreiben, Übungen, Abschlusstest, Zusammenfassung. A lesson counts as completed when its parts are done; later lessons unlock step by step.
- Access: the first lesson of a course is free to try; the whole course is bought in "Sotuv bo'limi" (VIZU Pay). Payment is confirmed manually by the administration; access then \
starts and lasts for a limited time (the end date is shown on the course card). Do not state prices: tell the student to look in Sotuv bo'limi.
- Medien: library, music and films for learners. Lug'at: German dictionary. Medallar: medals / achievements.
- Tayyorlov (Vorbereitung): exam preparation: Goethe A1 Modelltests and the VIZU-Multilevel level test (finds the student's level; writing and speaking parts are graded by AI and by teachers). \
Mock Modelltests train the real exam format.
- Teachers: "Ustozga Savol" = the student asks a real teacher (5 questions a day, answered by a teacher); "Mein Lehrer/in" = the student's own teacher; "Online Kurslar" = courses \
with a teacher online; study groups ("Groups") let a teacher run a class with a join code; Global Chat = chat of all students.
- AI Ustoz (you): up to 50 questions a day per student, the history is saved, you can answer any topic; you are best at German.
- O'yinlar (Spiele): Shashka (online Russian draughts, 3 / 5 / 7 minute games, against another student or a bot, daily play limit) and Battle quizzes. The dashboard shows the Top 15 \
students by learning time and the learning streak (Lernserie).
- Apps: an Android app (installed from the site) and the site as an app on iPhone (open the site in Safari, "Add to Home Screen").
- Problems with payment, access, grades or technical errors: the student should write to a teacher via "Ustozga Savol" or to the support in the site; you cannot change anything on the account."""

_NAME_CLEAN = re.compile(r"[^\w' \-]", re.UNICODE)


def _clean_name(value: str | None) -> str:
    name = _NAME_CLEAN.sub("", (value or "").strip())
    return " ".join(name.split())[:40]


def _hm(seconds: int) -> str:
    minutes = int(seconds) // 60
    return f"{minutes // 60} h {minutes % 60} min" if minutes >= 60 else f"{minutes} min"


def student_profile(db: Session, user: User, level: str, used_today: int | None = None, daily_limit: int | None = None) -> str:
    """The profile block for the system prompt (always at least the chosen level)."""
    lines = [f"- Level chosen in the chat: {level}"]
    try:
        user_id, first_name = user.id, _clean_name(user.first_name)
        lines.insert(0, f"- First name: {first_name}" if first_name else "- First name: unknown")
    except Exception as exc:  # the session may have lost the row: no name, the rest of the profile still works
        logger.warning("ai_teacher profile name failed: %s", type(exc).__name__)
        return PROFILE_HEADER + "\n" + "\n".join(lines)

    try:
        from app.services.lms.structure import LEVEL_LESSON_COUNTS
        from app.services.vizu_pay.access import level_access_window, owned_levels

        owned = sorted(owned_levels(user), key=lambda x: list(LEVEL_LESSON_COUNTS).index(x) if x in LEVEL_LESSON_COUNTS else 99)
        parts = []
        for code in owned:
            until = level_access_window(user, code).get("access_until")
            parts.append(f"{code} (until {until.date().isoformat()})" if until else code)
        lines.append("- Courses with active access: " + (", ".join(parts) if parts else "none (only the free first lesson of each course)"))
    except Exception as exc:
        logger.warning("ai_teacher profile access failed: %s", type(exc).__name__)

    try:
        from app.services.lms.structure import LEVEL_LESSON_COUNTS

        rows = db.execute(
            select(Course.level, func.count(func.distinct(StudentProgress.lesson_id)))
            .select_from(StudentProgress)
            .join(Lesson, Lesson.id == StudentProgress.lesson_id)
            .join(Module, Module.id == Lesson.module_id)
            .join(Course, Course.id == Module.course_id)
            .where(StudentProgress.user_id == user_id, StudentProgress.lesson_completed.is_(True))
            .group_by(Course.level)
        ).all()
        done = {level_code: int(n) for level_code, n in rows if level_code in LEVEL_LESSON_COUNTS}
        text = ", ".join(f"{code} {min(done[code], total)}/{total}" for code, total in LEVEL_LESSON_COUNTS.items() if done.get(code))
        lines.append("- Completed lessons: " + (text or "none yet"))
    except Exception as exc:
        db.rollback()
        logger.warning("ai_teacher profile progress failed: %s", type(exc).__name__)

    try:
        from app.services import learning_activity

        s = learning_activity.summary(db, user_id)
        lines.append(f"- Learning streak: {s['streak_days']} day(s) in a row; this week {s['active_days_week']} active day(s), {_hm(s['week_seconds'])}; all time {_hm(s['total_seconds'])}")
    except Exception as exc:
        db.rollback()
        logger.warning("ai_teacher profile activity failed: %s", type(exc).__name__)

    if used_today is not None and daily_limit:
        lines.append(f"- AI Ustoz questions today: {used_today} of {daily_limit}")
    return PROFILE_HEADER + "\n" + "\n".join(lines)


PROFILE_HEADER = """ABOUT THE STUDENT WHO IS ASKING (private to this student; the data is correct and complete, you know nothing else about them). Use it naturally: greet by first name now and then, \
fit explanations to the level, suggest the next step, answer "what do you know about me" from it. Do not recite it unasked, do not guess missing facts, never claim to see other students' \
data, payments, grades or contact details (you cannot):"""
