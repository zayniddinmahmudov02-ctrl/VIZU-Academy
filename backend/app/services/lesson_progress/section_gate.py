"""Computes each of a lesson's content sections' real state for a given
student — the single source of truth for completion, applicability, and
(no longer) sequential unlocking. Used by: the student/admin section-gate
API (app/api/lessons/router.py), lesson completion (LessonFlowService /
LessonProgressService, both now delegate to is_lesson_completed here
instead of each re-deriving it), and the server-side submission gates in
app/api/dependencies/section_gate.py + grading_service.py.

Three signals per section:
  - applicable: does this LESSON actually have this kind of content at
    all (a published Video, published Vocabulary, a published Quiz of
    the matching type, an Assessment section with tasks for that
    skill)? A lesson missing a section type never blocks on it and it's
    never counted toward "lesson completed" — this is what makes the
    same code work unmodified across A1-C1: nothing here branches on
    level, it only ever looks at what content actually exists.
  - completed: real evaluated-completion, not "merely opened/submitted"
    — Lesen/Hören require every question in that skill answered;
    Schreiben/Sprechen require the submission to have reached its final
    reviewed status (STATUS_GRADED / STATUS_FINAL), not just SUBMITTED/
    PENDING_REVIEW/REVIEWED; quizzes (Grammatik/Lesson/Wortschatz) are
    graded synchronously on submit, so a StudentQuiz row existing always
    means fully graded.
  - unlocked: ALWAYS True for every section, unconditionally (see
    _compute_unlocked). There is no sequential gate anymore — a section
    being incomplete never blocks any other section, applicable or not.
    This field is kept (rather than removed from the API/frontend
    contract) purely for backward compatibility with every consumer
    already reading it; it simply never evaluates to False.

Lesen/Hören/Schreiben/Sprechen are LEGACY-backed: "applicable" for these
four is real existence of a Reading/Listening/Writing/Speaking row for
this lesson — *any* row, regardless of its own is_published (mirrors
exactly how the Assessment Engine's task-existence check behaved before
this switch: a task's/row's own status never gated the nav tab, only
the actual content-fetch endpoint's published_only filter did). The
Assessment Engine is no longer the student-facing source for these four
skills at all (see frontend/src/constants/lesson-sections.ts and
reading/listening/writing/speaking-section.tsx) — a lesson's real
content now lives in the `readings`/`listenings`/`writings`/`speakings`
tables, the same ones the admin's "(Legacy)" CMS tabs already manage.

completed for lesen/hoeren still reads the Assessment Engine's Answer
rows (permanently False for new students, since the student frontend no
longer starts Assessment Engine attempts; kept only so historical
completion data isn't lost from the API response). Lesen/Hören are
therefore not in GATED_ORDER: they have no completion signal to gate on.

completed for schreiben/sprechen reads the student's real submissions
(StudentWriting / StudentSpeaking — the tables the student UI actually
writes to) and counts ONLY once a teacher has GRADED every published task
of the lesson; SUBMITTED / DRAFT / NEEDS_REVISION never count. Those two
are in GATED_ORDER, so a lesson is complete only after teacher grading.

The student-facing flow is Video -> Lesen -> Hören -> Schreiben ->
Sprechen -> Wortschatz Test (wortschatz_quiz) -> Yakuniy Test
(lesson_quiz) -> Ergebnisse. The keys "wortschatz" (browsing),
"grammatik" and "grammatik_quiz" are no longer student steps: they stay
in the returned state for API compatibility but are never gated.

Deliberately does not touch the Assessment Engine's own attempt/scoring
logic (shared with Vorbereitung/MockTest) — this only *reads* Answer/
WritingSubmission/SpeakingSubmission rows that already exist from the
student answering/submitting normally through that engine.
"""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.answer import Answer
from app.models.assessment import TYPE_COURSE, Assessment
from app.models.assessment_attempt import AssessmentAttempt
from app.models.assessment_section import (
    SKILL_HOEREN,
    SKILL_LESEN,
    AssessmentSection,
)
from app.models.assessment_task import AssessmentTask
from app.models.grammar import Grammar
from app.models.listening import Listening
from app.models.quiz import QUIZ_TYPE_GRAMMAR, QUIZ_TYPE_LESSON, QUIZ_TYPE_VOCABULARY, Quiz
from app.models.reading import Reading
from app.models.speaking import Speaking
from app.models.student_progress import StudentProgress
from app.models.student_quiz import StudentQuiz
from app.models.student_speaking import STATUS_GRADED as SPEAKING_STATUS_GRADED, StudentSpeaking
from app.models.student_writing import STATUS_GRADED as WRITING_STATUS_GRADED, StudentWriting
from app.models.task_attempt import TaskAttempt
from app.models.task_question import TaskQuestion
from app.models.video import Video
from app.models.vocabulary import Vocabulary
from app.models.writing import WRITING_COMPETENCY_SCHREIBEN, Writing, writing_competency_filter
from app.services.lms import lesson_batch

# Student-facing order first (Video, Lesen, Hören, Schreiben, Sprechen,
# Wortschatz Test, Yakuniy Test); the last three keys are no longer part
# of the student flow (browsing, Grammatik, Grammatik Quiz) and are kept
# only so the section-gate API contract keeps returning every key.
SECTION_ORDER = [
    "video",
    "lesen",
    "hoeren",
    "schreiben",
    "sprechen",
    "wortschatz_quiz",
    "lesson_quiz",
    "wortschatz",
    "grammatik",
    "grammatik_quiz",
    # lesson flow v3 (VIZU-DEUTSCH book): server-graded attempts
    "frage",
    "grammatik_test",
    "lesen_test",
    "hoeren_test",
    "wortschatz_test",
    "yakuniy_test",
]

# The "required for lesson completion" set — used only by
# is_lesson_completed (no sequential gating exists, see
# _compute_unlocked). Lesen/Hören are passage/audio only (no completion
# signal); the removed Wortschatz browsing / Grammatik / Grammatik Quiz
# steps can no longer be completed by a student. Schreiben/Sprechen count
# only once a teacher has GRADED the student's submission.
GATED_ORDER = [
    "video",
    "frage",
    "grammatik_test",
    "lesen_test",
    "hoeren_test",
    "schreiben",
    "sprechen",
    "wortschatz_test",
    "yakuniy_test",
]


class SectionGateService:
    def __init__(self, db: Session):
        self.db = db

    # ==========================
    # Completion signals
    # ==========================

    def _quiz_submitted(self, user_id: UUID, lesson_id: UUID, quiz_type: str) -> bool:
        quiz = (
            self.db.query(Quiz)
            .filter(Quiz.lesson_id == str(lesson_id), Quiz.quiz_type == quiz_type, Quiz.is_published.is_(True))
            .first()
        )
        if quiz is None:
            return False
        return (
            self.db.query(StudentQuiz)
            .filter(StudentQuiz.user_id == str(user_id), StudentQuiz.quiz_id == str(quiz.id))
            .first()
            is not None
        )

    def _latest_attempt(self, user_id: UUID, lesson_id: UUID) -> tuple[Assessment | None, AssessmentAttempt | None]:
        # Nothing enforces at most one COURSE assessment per lesson at the
        # DB level (no unique constraint on lesson_id+assessment_type) —
        # the admin builder's own "get-or-create on first task" flow
        # (LesenAssessmentManager.ensureAssessmentAndSection) can end up
        # creating a second one if two skill tabs are used before the
        # first tab's assessment list has loaded (each tab holds its own
        # query, keyed by skill, that doesn't know about the others).
        # Ordering by created_at desc — matching crud_service.
        # list_assessments' own ordering, which is what the admin UI's
        # `assessments?.[0]` already relies on — keeps this in sync with
        # whichever assessment the admin is actually looking at, instead
        # of an arbitrary DB-order pick that could land on an older,
        # incomplete duplicate.
        assessment = (
            self.db.query(Assessment)
            .filter(Assessment.assessment_type == TYPE_COURSE, Assessment.lesson_id == lesson_id)
            .order_by(Assessment.created_at.desc())
            .first()
        )
        if assessment is None:
            return None, None
        attempt = (
            self.db.query(AssessmentAttempt)
            .filter(AssessmentAttempt.assessment_id == assessment.id, AssessmentAttempt.user_id == user_id)
            .order_by(AssessmentAttempt.started_at.desc())
            .first()
        )
        return assessment, attempt

    def _skill_all_answered(self, assessment: Assessment, attempt: AssessmentAttempt | None, skill: str) -> bool:
        """LESEN/HOEREN: every TaskQuestion under this skill's section(s)
        has a recorded Answer within the student's latest attempt. Real,
        already-graded-per-question signal (see attempt_service.
        submit_answer)."""
        question_ids = {
            row[0]
            for row in self.db.query(TaskQuestion.id)
            .join(AssessmentTask, TaskQuestion.task_id == AssessmentTask.id)
            .join(AssessmentSection, AssessmentTask.section_id == AssessmentSection.id)
            .filter(AssessmentSection.assessment_id == assessment.id, AssessmentSection.skill == skill)
            .all()
        }
        if not question_ids:
            return False  # no content published for this skill yet
        if attempt is None:
            return False

        answered_ids = {
            row[0]
            for row in self.db.query(Answer.question_id)
            .join(TaskAttempt, Answer.task_attempt_id == TaskAttempt.id)
            .filter(TaskAttempt.assessment_attempt_id == attempt.id, Answer.question_id.in_(question_ids))
            .all()
        }
        return question_ids.issubset(answered_ids)

    def _writing_graded(self, user_id: UUID, lesson_id: UUID) -> bool:
        """Every published Writing task of this lesson has a student
        submission that a teacher has GRADED — a merely SUBMITTED (or
        DRAFT / NEEDS_REVISION) answer never counts as completed."""
        task_ids = [
            str(row[0])
            for row in self.db.query(Writing.id)
            .filter(Writing.lesson_id == str(lesson_id), Writing.is_published.is_(True), writing_competency_filter(WRITING_COMPETENCY_SCHREIBEN))
            .all()
        ]
        if not task_ids:
            return False
        graded = {
            str(row[0])
            for row in self.db.query(StudentWriting.writing_id)
            .filter(
                StudentWriting.user_id == str(user_id),
                StudentWriting.writing_id.in_(task_ids),
                StudentWriting.status == WRITING_STATUS_GRADED,
            )
            .all()
        }
        return set(task_ids).issubset(graded)

    def _speaking_graded(self, user_id: UUID, lesson_id: UUID) -> bool:
        """Same rule as _writing_graded, for StudentSpeaking."""
        task_ids = [
            str(row[0])
            for row in self.db.query(Speaking.id)
            .filter(Speaking.lesson_id == str(lesson_id), Speaking.is_published.is_(True), Speaking.task_kind == "SPRECHEN")
            .all()
        ]
        if not task_ids:
            return False
        graded = {
            str(row[0])
            for row in self.db.query(StudentSpeaking.speaking_id)
            .filter(
                StudentSpeaking.user_id == user_id,
                StudentSpeaking.speaking_id.in_(task_ids),
                StudentSpeaking.status == SPEAKING_STATUS_GRADED,
            )
            .all()
        }
        return set(task_ids).issubset(graded)

    # ==========================
    # Applicability signals
    # ==========================

    def _video_applicable(self, lesson_id: UUID) -> bool:
        return (
            self.db.query(Video).filter(Video.lesson_id == lesson_id, Video.is_published.is_(True)).first()
            is not None
        )

    def _wortschatz_applicable(self, lesson_id: UUID) -> bool:
        return (
            self.db.query(Vocabulary)
            .filter(Vocabulary.lesson_id == str(lesson_id), Vocabulary.is_published.is_(True))
            .first()
            is not None
        )

    def _grammar_applicable(self, lesson_id: UUID) -> bool:
        return (
            self.db.query(Grammar)
            .filter(Grammar.lesson_id == str(lesson_id), Grammar.is_published.is_(True))
            .first()
            is not None
        )

    def _quiz_applicable(self, lesson_id: UUID, quiz_type: str) -> bool:
        published = select(Quiz).where(Quiz.quiz_type == quiz_type, Quiz.is_published.is_(True))
        return bool(lesson_batch.rows(self.db, ("quizzes", quiz_type), published, Quiz.lesson_id, lesson_id, value=str))

    def _reading_applicable(self, lesson_id: UUID) -> bool:
        # Existence only, no is_published filter — matches how the
        # Assessment Engine's task-existence check behaved before this
        # switch (a row's own status never gated the nav tab; only the
        # student content-fetch endpoint's published_only filter did —
        # see GET /readings/lesson/{id}).
        return self.db.query(Reading).filter(Reading.lesson_id == lesson_id).first() is not None

    def _listening_applicable(self, lesson_id: UUID) -> bool:
        # Same existence-only rule — a Listening row with no real
        # audio_url yet (see seed_lesson_1.py) still makes the tab
        # applicable; the empty/no-audio state is handled inside the
        # section component, not by hiding the tab.
        return (
            self.db.query(Listening).filter(Listening.lesson_id == str(lesson_id)).first() is not None
        )

    def _writing_applicable(self, lesson_id: UUID) -> bool:
        # Published only: an unpublished task is invisible to students, so
        # it must neither show a nav tab nor block lesson completion.
        return (
            self.db.query(Writing)
            .filter(Writing.lesson_id == str(lesson_id), Writing.is_published.is_(True), writing_competency_filter(WRITING_COMPETENCY_SCHREIBEN))
            .first()
            is not None
        )

    def _speaking_applicable(self, lesson_id: UUID) -> bool:
        return (
            self.db.query(Speaking)
            .filter(Speaking.lesson_id == str(lesson_id), Speaking.is_published.is_(True), Speaking.task_kind == "SPRECHEN")
            .first()
            is not None
        )

    # ==========================
    # Public API
    # ==========================

    def get_state(self, user_id: UUID, lesson_id: UUID) -> dict:
        progress = (
            self.db.query(StudentProgress)
            .filter(StudentProgress.user_id == str(user_id), StudentProgress.lesson_id == str(lesson_id))
            .first()
        )

        assessment, attempt = self._latest_attempt(user_id, lesson_id)

        completed = {
            "video": bool(progress and progress.video_completed),
            "wortschatz": bool(progress and progress.vocabulary_completed),
            # Derived, not a new column: the Wortschatz Quiz is the only
            # writer of vocabulary_score, so a non-null score means the
            # quiz was taken.
            "wortschatz_quiz": bool(progress and progress.vocabulary_score is not None),
            "grammatik": bool(progress and progress.grammar_completed),
            "grammatik_quiz": self._quiz_submitted(user_id, lesson_id, QUIZ_TYPE_GRAMMAR),
            "lesen": bool(assessment) and self._skill_all_answered(assessment, attempt, SKILL_LESEN),
            "hoeren": bool(assessment) and self._skill_all_answered(assessment, attempt, SKILL_HOEREN),
            "schreiben": self._writing_graded(user_id, lesson_id),
            "sprechen": self._speaking_graded(user_id, lesson_id),
            "lesson_quiz": self._quiz_submitted(user_id, lesson_id, QUIZ_TYPE_LESSON),
        }

        applicable = {
            "video": self._video_applicable(lesson_id),
            "wortschatz": self._wortschatz_applicable(lesson_id),
            "wortschatz_quiz": self._quiz_applicable(lesson_id, QUIZ_TYPE_VOCABULARY),
            # Visible whenever the lesson has published Grammar content —
            # not hardcoded False anymore (see GrammarSection/GET
            # /grammars/lesson/{id}, both of which already existed and
            # expected this). Still excluded from GATED_ORDER below: it
            # has no separate points/required-for-completion role.
            "grammatik": self._grammar_applicable(lesson_id),
            "grammatik_quiz": self._quiz_applicable(lesson_id, QUIZ_TYPE_GRAMMAR),
            # Legacy-backed now — see module docstring. Existence only,
            # any publish status; content is-published gating happens at
            # the GET .../lesson/{id} endpoints instead.
            "lesen": self._reading_applicable(lesson_id),
            "hoeren": self._listening_applicable(lesson_id),
            "schreiben": self._writing_applicable(lesson_id),
            "sprechen": self._speaking_applicable(lesson_id),
            "lesson_quiz": self._quiz_applicable(lesson_id, QUIZ_TYPE_LESSON),
        }

        # lesson flow v3: the same per-skill state the results page shows
        from app.services.lesson_skills import results as skill_results

        flow = skill_results.lesson_skill_results(self.db, user_id, lesson_id)["skills"]

        def done(skill: str) -> bool:
            return flow[skill]["status"] == skill_results.COMPLETED

        for key, skill in (("lesen_test", "lesen"), ("hoeren_test", "hoeren")):
            applicable[key] = flow[skill]["available"]
            completed[key] = done(skill)
        applicable["frage"] = flow["frage"]["available"]
        completed["frage"] = bool(flow["frage"].get("submitted"))
        # Grammatik: rules and / or exercises; with exercises they must be
        # done, rules alone count once viewed (grammar_completed).
        applicable["grammatik_test"] = flow["grammatik"]["available"] or applicable["grammatik"]
        completed["grammatik_test"] = done("grammatik") if flow["grammatik"]["available"] else completed["grammatik"]
        # Wortschatz: the new practice sets replace the legacy VOCABULARY quiz
        if flow["wortschatz"]["available"]:
            applicable["wortschatz_test"], completed["wortschatz_test"] = True, done("wortschatz")
        elif applicable["wortschatz_quiz"]:
            applicable["wortschatz_test"], completed["wortschatz_test"] = True, completed["wortschatz_quiz"]
        else:
            applicable["wortschatz_test"], completed["wortschatz_test"] = applicable["wortschatz"], completed["wortschatz"]
        # Yakuniy Test: the new final test replaces the legacy LESSON quiz
        if flow["yakuniy"]["available"]:
            applicable["yakuniy_test"], completed["yakuniy_test"] = True, done("yakuniy")
        else:
            applicable["yakuniy_test"], completed["yakuniy_test"] = applicable["lesson_quiz"], completed["lesson_quiz"]

        unlocked = self._compute_unlocked()

        return {
            key: {"unlocked": unlocked[key], "completed": completed[key], "applicable": applicable[key]}
            for key in SECTION_ORDER
        }

    def _compute_unlocked(self) -> dict[str, bool]:
        """No sequential gate: every section is always open, regardless
        of what else has or hasn't been completed. Takes no input on
        purpose — unlocking no longer depends on applicable/completed at
        all, which is itself the proof there's no hidden ordering logic
        left. completed/applicable (progress bars, checkmarks,
        is_lesson_completed) are computed independently in get_state and
        are entirely unaffected by this."""
        return {key: True for key in SECTION_ORDER}

    def is_unlocked(self, user_id: UUID, lesson_id: UUID, section: str) -> bool:
        state = self.get_state(user_id, lesson_id)
        entry = state.get(section)
        return True if entry is None else entry["unlocked"]

    def is_lesson_completed(self, user_id: UUID, lesson_id: UUID) -> bool:
        """LESSON COMPLETED = every applicable, gated section is
        completed. A lesson with zero applicable sections is vacuously
        complete — not expected in practice (every lesson has at least
        a video), but not a special case to guard against either."""
        state = self.get_state(user_id, lesson_id)
        return all(state[key]["completed"] for key in GATED_ORDER if state[key]["applicable"])
