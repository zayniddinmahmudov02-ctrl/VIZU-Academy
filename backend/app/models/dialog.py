"""VIZU Dialog - AI voice conversations with VIZU-Bot (A1 first, A2..C1 ready). Own tables, additive; no second progress system for courses.

* dialog_topics: one conversation (slug, level A1..C1, scene_key = the built-in animated scene). `status` draft | published (students only see published). `pron_config`
  overrides the global thresholds for this topic only.
* dialog_turns: the script, ordered by `position` (1..N, unique per topic). `speaker` bot | student; `kind`: say (bot speaks), repeat (the student repeats the target sentence
  `text_de`), answer (a personalised answer: `accepted` holds templates such as "Ich heisse {name}", `slot` names the value kept for later bot lines). `next_position` is the
  explicit next state (NULL = the end). Student turns never leave the server with their answer templates.
* dialog_sessions: one run of a topic by one user. The server alone moves `position` (the next student turn that still has to be answered) and decides `status`; at most one
  active session per (user, topic). `state` keeps the captured slots and the retries per turn.
* dialog_attempts: every answer the server evaluated (voice or typed). Raw audio is NEVER stored (it is evaluated in memory / a temp file and deleted); `request_id` makes a
  repeated submit return the stored `result`.
* dialog_pronunciation_assessments: what the pronunciation layer found for one attempt (`basis` says where the numbers come from; `phoneme_level` is true only when a provider
  returned phoneme scores).
* dialog_progress: one row per (user, topic): best score, completions, last position.
* dialog_settings: admin-tunable values (providers, thresholds, retries) as JSON per key."""

from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Index, Integer, Numeric, String, Text, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class DialogTopic(BaseModel):
    __tablename__ = "dialog_topics"
    __table_args__ = (
        UniqueConstraint("slug", name="uq_dialog_topics_slug"),
        CheckConstraint("level IN ('A1','A2','B1','B2','C1')", name="ck_dialog_topics_level"),
        CheckConstraint("status IN ('draft','published')", name="ck_dialog_topics_status"),
        Index("ix_dialog_topics_status", "status", "level", "sort_order"),
    )

    slug: Mapped[str] = mapped_column(String(40), nullable=False)
    level: Mapped[str] = mapped_column(String(2), nullable=False, default="A1", server_default="A1")
    title_de: Mapped[str] = mapped_column(String(120), nullable=False)
    title_uz: Mapped[str] = mapped_column(String(120), nullable=False)
    description_de: Mapped[str | None] = mapped_column(String(400), nullable=True)
    description_uz: Mapped[str | None] = mapped_column(String(400), nullable=True)
    scene_key: Mapped[str] = mapped_column(String(30), nullable=False, default="intro", server_default="intro")
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    estimated_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=5, server_default="5")
    status: Mapped[str] = mapped_column(String(10), nullable=False, default="draft", server_default="draft")
    pron_config: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class DialogTurn(BaseModel):
    __tablename__ = "dialog_turns"
    __table_args__ = (
        UniqueConstraint("topic_id", "position", name="uq_dialog_turns_topic_position"),
        CheckConstraint("speaker IN ('bot','student')", name="ck_dialog_turns_speaker"),
        CheckConstraint("kind IN ('say','repeat','answer')", name="ck_dialog_turns_kind"),
        CheckConstraint("position >= 1", name="ck_dialog_turns_position"),
        Index("ix_dialog_turns_topic", "topic_id", "position"),
    )

    topic_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("dialog_topics.id", ondelete="CASCADE"), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    speaker: Mapped[str] = mapped_column(String(8), nullable=False)
    kind: Mapped[str] = mapped_column(String(8), nullable=False)
    text_de: Mapped[str] = mapped_column(Text, nullable=False)
    text_uz: Mapped[str] = mapped_column(Text, nullable=False)
    intent: Mapped[str | None] = mapped_column(String(30), nullable=True)
    slot: Mapped[str | None] = mapped_column(String(30), nullable=True)
    accepted: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    pron: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    hint_de: Mapped[str | None] = mapped_column(String(300), nullable=True)
    hint_uz: Mapped[str | None] = mapped_column(String(300), nullable=True)
    vocab: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    next_position: Mapped[int | None] = mapped_column(Integer, nullable=True)


class DialogSession(BaseModel):
    __tablename__ = "dialog_sessions"
    __table_args__ = (
        CheckConstraint("status IN ('active','completed','abandoned')", name="ck_dialog_sessions_status"),
        Index("ix_dialog_sessions_user", "user_id", "topic_id", "status"),
        Index("uq_dialog_sessions_one_active", "user_id", "topic_id", unique=True, postgresql_where=text("status = 'active'")),
    )

    user_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    topic_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("dialog_topics.id", ondelete="CASCADE"), nullable=False)
    status: Mapped[str] = mapped_column(String(10), nullable=False, default="active", server_default="active")
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    state: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb"))
    student_turns: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    turns_done: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    first_try: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    retries: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    assisted: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    typed: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    pronunciation_avg: Mapped[int | None] = mapped_column(Integer, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"), nullable=False)
    last_activity_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    report: Mapped[dict | None] = mapped_column(JSONB, nullable=True)


class DialogAttempt(BaseModel):
    __tablename__ = "dialog_attempts"
    __table_args__ = (
        UniqueConstraint("session_id", "request_id", name="uq_dialog_attempts_request"),
        CheckConstraint("input_mode IN ('voice','text')", name="ck_dialog_attempts_mode"),
        Index("ix_dialog_attempts_session", "session_id", "position", "attempt_no"),
        Index("ix_dialog_attempts_day", "created_at"),
    )

    session_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("dialog_sessions.id", ondelete="CASCADE"), nullable=False)
    turn_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("dialog_turns.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    attempt_no: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    request_id: Mapped[str] = mapped_column(String(64), nullable=False)
    input_mode: Mapped[str] = mapped_column(String(5), nullable=False, default="voice", server_default="voice")
    transcript: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    stt_provider: Mapped[str | None] = mapped_column(String(60), nullable=True)
    stt_confidence: Mapped[float | None] = mapped_column(Numeric(4, 3), nullable=True)
    outcome: Mapped[str] = mapped_column(String(24), nullable=False)
    accepted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    accuracy: Mapped[int | None] = mapped_column(Integer, nullable=True)
    pron_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    result: Mapped[dict | None] = mapped_column(JSONB, nullable=True)


class DialogPronunciationAssessment(BaseModel):
    __tablename__ = "dialog_pronunciation_assessments"
    __table_args__ = (UniqueConstraint("attempt_id", name="uq_dialog_pron_attempt"),)

    attempt_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("dialog_attempts.id", ondelete="CASCADE"), nullable=False)
    provider: Mapped[str] = mapped_column(String(30), nullable=False)
    basis: Mapped[str] = mapped_column(String(20), nullable=False)
    phoneme_level: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    word_accuracy: Mapped[int | None] = mapped_column(Integer, nullable=True)
    accuracy: Mapped[int | None] = mapped_column(Integer, nullable=True)
    fluency: Mapped[int | None] = mapped_column(Integer, nullable=True)
    completeness: Mapped[int | None] = mapped_column(Integer, nullable=True)
    prosody: Mapped[int | None] = mapped_column(Integer, nullable=True)
    words: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    issues: Mapped[list | None] = mapped_column(JSONB, nullable=True)


class DialogProgress(BaseModel):
    __tablename__ = "dialog_progress"
    __table_args__ = (UniqueConstraint("user_id", "topic_id", name="uq_dialog_progress_user_topic"),)

    user_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    topic_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("dialog_topics.id", ondelete="CASCADE"), nullable=False)
    completions: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    best_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    last_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    best_pronunciation: Mapped[int | None] = mapped_column(Integer, nullable=True)
    last_position: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    correct_total: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    retries_total: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    first_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_session_id: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)


class DialogSetting(BaseModel):
    __tablename__ = "dialog_settings"
    __table_args__ = (UniqueConstraint("key", name="uq_dialog_settings_key"),)

    key: Mapped[str] = mapped_column(String(60), nullable=False)
    value: Mapped[dict | list | str | int | bool | None] = mapped_column(JSONB, nullable=True)
    updated_by: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
