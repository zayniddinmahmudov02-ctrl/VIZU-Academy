"""Kreuzwortraetsel - Deutschland Reise (A1 crossword adventure through 10 German cities). Separate from Shashka / Battle (own tables).

* crossword_rooms: one city room (number 1..N, unique). `layout` = the generated grid (JSON, NO letters: see services/games/crossword/layout.py) and is rebuilt
  whenever the active words change; `status` draft | published (students only see published rooms); `unlock_after` = the room number that must be completed first
  (NULL = open); `background_key` = "builtin:<slug>" (shipped illustration) or "upload:<random>.webp"; `music_track_id` = the room's own music (NULL = the default).
* crossword_words: the vocabulary of a room (6 active words to publish). `answer` is the grid spelling (upper case, umlaut = one cell, ß written SS),
  `display` the correct German spelling; `clue_type` chooses between the definition `clue` and the fill-in-the-blank `gap_sentence`.
* crossword_audio_tracks: background music uploaded by admins (random file name under protected storage); `is_default` marks the one default.
* crossword_progress: one row per (user, room): best score, completions, first completion - the only thing that unlocks the next room and counts for the total.
* crossword_attempts: every play of a room. `state` holds what the SERVER verified (correct cells, credited words, wrong guesses); the score is computed here, never sent
  by the client. One active attempt per (user, room) (partial unique index).
* crossword_settings: admin-tunable values (title, points, music) as JSON per key."""

from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class CrosswordAudioTrack(BaseModel):
    __tablename__ = "crossword_audio_tracks"
    __table_args__ = (
        UniqueConstraint("storage_name", name="uq_crossword_audio_tracks_storage_name"),
        CheckConstraint("size_bytes >= 0", name="ck_crossword_audio_tracks_size"),
    )

    title: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(String(300), nullable=True)
    storage_name: Mapped[str] = mapped_column(String(80), nullable=False)
    ext: Mapped[str] = mapped_column(String(4), nullable=False)
    mime: Mapped[str] = mapped_column(String(40), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    is_default: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    created_by: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)


class CrosswordRoom(BaseModel):
    __tablename__ = "crossword_rooms"
    __table_args__ = (
        UniqueConstraint("number", name="uq_crossword_rooms_number"),
        UniqueConstraint("slug", name="uq_crossword_rooms_slug"),
        CheckConstraint("number >= 1", name="ck_crossword_rooms_number"),
        CheckConstraint("status IN ('draft','published')", name="ck_crossword_rooms_status"),
        CheckConstraint("part >= 1", name="ck_crossword_rooms_part"),
        Index("ix_crossword_rooms_status", "status", "number"),
    )

    number: Mapped[int] = mapped_column(Integer, nullable=False)
    # which part of the game the room belongs to: 1 = Deutschland Reise (A1, 6 words per room), 2 = Frankreich Reise (A2, 7 words per room); see services/games/crossword/config.py:PARTS
    part: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    slug: Mapped[str] = mapped_column(String(40), nullable=False)
    city: Mapped[str] = mapped_column(String(60), nullable=False)
    title: Mapped[str] = mapped_column(String(80), nullable=False)
    theme: Mapped[str | None] = mapped_column(String(80), nullable=True)
    intro_de: Mapped[str | None] = mapped_column(Text, nullable=True)
    intro_uz: Mapped[str | None] = mapped_column(Text, nullable=True)
    background_key: Mapped[str | None] = mapped_column(String(80), nullable=True)
    music_track_id: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("crossword_audio_tracks.id", ondelete="SET NULL"), nullable=True)
    unlock_after: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(10), nullable=False, default="draft", server_default="draft")
    is_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    layout: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class CrosswordWord(BaseModel):
    __tablename__ = "crossword_words"
    __table_args__ = (
        UniqueConstraint("room_id", "position", name="uq_crossword_words_room_position"),
        CheckConstraint("clue_type IN ('definition','gap')", name="ck_crossword_words_clue_type"),
        Index("ix_crossword_words_room", "room_id", "is_active"),
    )

    room_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("crossword_rooms.id", ondelete="CASCADE"), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    answer: Mapped[str] = mapped_column(String(40), nullable=False)
    display: Mapped[str] = mapped_column(String(60), nullable=False)
    uz: Mapped[str] = mapped_column(String(120), nullable=False)
    level: Mapped[str] = mapped_column(String(2), nullable=False, default="A1", server_default="A1")
    kind: Mapped[str] = mapped_column(String(12), nullable=False, default="noun", server_default="noun")
    clue_type: Mapped[str] = mapped_column(String(10), nullable=False, default="definition", server_default="definition")
    clue: Mapped[str | None] = mapped_column(String(300), nullable=True)
    gap_sentence: Mapped[str | None] = mapped_column(String(300), nullable=True)
    example_de: Mapped[str | None] = mapped_column(String(300), nullable=True)
    example_uz: Mapped[str | None] = mapped_column(String(300), nullable=True)
    hint: Mapped[str | None] = mapped_column(String(200), nullable=True)
    audio_name: Mapped[str | None] = mapped_column(String(80), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")


class CrosswordProgress(BaseModel):
    __tablename__ = "crossword_progress"
    __table_args__ = (
        UniqueConstraint("user_id", "room_id", name="uq_crossword_progress_user_room"),
        CheckConstraint("status IN ('in_progress','completed')", name="ck_crossword_progress_status"),
        CheckConstraint("best_score >= 0 AND completions >= 0 AND attempts >= 0", name="ck_crossword_progress_counts"),
        Index("ix_crossword_progress_user", "user_id", "status"),
    )

    user_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    room_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("crossword_rooms.id", ondelete="CASCADE"), nullable=False)
    status: Mapped[str] = mapped_column(String(12), nullable=False, default="in_progress", server_default="in_progress")
    best_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    completions: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    best_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    first_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class CrosswordAttempt(BaseModel):
    __tablename__ = "crossword_attempts"
    __table_args__ = (
        CheckConstraint("status IN ('active','completed','abandoned')", name="ck_crossword_attempts_status"),
        CheckConstraint("score >= 0 AND mistakes >= 0 AND hints_used >= 0 AND correct_words >= 0", name="ck_crossword_attempts_counts"),
        Index("ix_crossword_attempts_user_room", "user_id", "room_id", "status"),
        Index("uq_crossword_attempts_one_active", "user_id", "room_id", unique=True, postgresql_where=text("status = 'active'")),
    )

    user_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    room_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("crossword_rooms.id", ondelete="CASCADE"), nullable=False)
    status: Mapped[str] = mapped_column(String(10), nullable=False, default="active", server_default="active")
    layout_hash: Mapped[str] = mapped_column(String(16), nullable=False)
    state: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict, server_default="{}")
    score: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    correct_words: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    mistakes: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    hints_used: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)


class CrosswordSetting(BaseModel):
    __tablename__ = "crossword_settings"
    __table_args__ = (UniqueConstraint("key", name="uq_crossword_settings_key"),)

    key: Mapped[str] = mapped_column(String(40), nullable=False)
    value: Mapped[dict | list | str | int | bool | None] = mapped_column(JSONB, nullable=True)
    updated_by: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
