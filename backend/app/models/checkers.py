"""Shashka (Russian draughts 8x8; the first edition "VIZU Dame" was 10x10 and its old games keep working) — online games with an Elo rating, also
against a bot. Separate from VIZU-Battle (own tables, own rating).

* checkers_players: one row per user (created on first use): Elo rating (start 1000), peak, game counters. Changed only by `elo` after a verified result.
* checkers_matches: the canonical game. `board` (32 chars Shashka / 50 chars first edition, see services/games/checkers/rules.py) and `turn` are the server's truth; `positions` counts the
  positions seen (threefold repetition); clocks run on the server (`*_ms` left + `turn_started_at`); `rated` is the final decision whether the result moves
  the rating; `rating_applied` + the unique rows of checkers_rating_history make a second rating update impossible.
* checkers_moves: every valid move (unique per match + ply). `word_id` is the German motivation card of that move — one stored card per move, so both
  players (and a reconnecting player) always get exactly the same card and a replayed request cannot create another one.
* checkers_rating_history: before / after / delta per user and match (unique) = the audit trail of every rating change.
* checkers_queue: players waiting for a rated quick match (one row per user, refreshed by polling).
* checkers_words: curated German–Uzbek motivation vocabulary shown after every move (admin-managed; the shipped list is the fallback).
* checkers_reports: games reported by a player, for the admin review. checkers_settings: admin-tunable values (clock, reconnect time, Elo K)."""

from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class CheckersPlayer(BaseModel):
    __tablename__ = "checkers_players"
    __table_args__ = (
        UniqueConstraint("user_id", name="uq_checkers_players_user_id"),
        CheckConstraint("rating >= 100", name="ck_checkers_players_rating"),
        Index("ix_checkers_players_rating", "rating"),
    )

    user_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    rating: Mapped[int] = mapped_column(Integer, nullable=False, default=1000, server_default="1000")
    peak_rating: Mapped[int] = mapped_column(Integer, nullable=False, default=1000, server_default="1000")
    games: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    wins: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    losses: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    draws: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    # rated results only (the numbers the leaderboard and the K factor use)
    rated_games: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    last_game_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class CheckersWord(BaseModel):
    __tablename__ = "checkers_words"
    __table_args__ = (
        UniqueConstraint("german", name="uq_checkers_words_german"),
        Index("ix_checkers_words_active", "is_active", "level"),
    )

    german: Mapped[str] = mapped_column(String(80), nullable=False)
    uzbek: Mapped[str] = mapped_column(String(200), nullable=False)
    sentence_de: Mapped[str | None] = mapped_column(String(200), nullable=True)
    sentence_uz: Mapped[str | None] = mapped_column(String(200), nullable=True)
    # A1 | A2 | B1 | B2 | C1
    level: Mapped[str] = mapped_column(String(2), nullable=False, default="A1", server_default="A1")
    # noun | verb | adjective | phrase | adverb
    kind: Mapped[str] = mapped_column(String(12), nullable=False, default="noun", server_default="noun")
    # text for the browser's TTS (same idea as dictionary_entries.audio_text); optional
    audio_text: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    created_by: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)


class CheckersMatch(BaseModel):
    __tablename__ = "checkers_matches"
    __table_args__ = (
        UniqueConstraint("room_code", name="uq_checkers_matches_room_code"),
        CheckConstraint("mode IN ('rated','friendly','bot')", name="ck_checkers_matches_mode"),
        CheckConstraint("bot_level IS NULL OR bot_level IN (1,2,3)", name="ck_checkers_matches_bot_level"),
        CheckConstraint("status IN ('waiting','active','finished','cancelled')", name="ck_checkers_matches_status"),
        CheckConstraint("turn IN ('w','b')", name="ck_checkers_matches_turn"),
        CheckConstraint("ply >= 0", name="ck_checkers_matches_ply"),
        Index("ix_checkers_matches_status", "status", "mode"),
        Index("ix_checkers_matches_white", "white_id", "status"),
        Index("ix_checkers_matches_black", "black_id", "status"),
        Index("ix_checkers_matches_finished", "finished_at"),
    )

    # rated (quick match) | friendly (private room, never changes the rating) | bot (against the computer: black_id NULL, never rated)
    mode: Mapped[str] = mapped_column(String(10), nullable=False)
    # minutes on each clock (3 / 5 / 7 for Shashka; NULL = a game of the first edition) and the bot's level 1..3 (bot matches only)
    time_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    bot_level: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # waiting (private room without guest) | active | finished | cancelled
    status: Mapped[str] = mapped_column(String(12), nullable=False)
    room_code: Mapped[str | None] = mapped_column(String(8), nullable=True)
    white_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    black_id: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    board: Mapped[str] = mapped_column(String(50), nullable=False)
    turn: Mapped[str] = mapped_column(String(1), nullable=False, default="w", server_default="w")
    ply: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    # consecutive plies of king moves without a capture (25-move rule) and how often each position occurred (threefold repetition)
    quiet_plies: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    positions: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict, server_default="{}")
    base_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=600, server_default="600")
    increment_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=5, server_default="5")
    white_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=600000, server_default="600000")
    black_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=600000, server_default="600000")
    turn_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    white_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    black_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # 0 = none, 1 = white offers a draw, 2 = black offers a draw
    draw_offer_by: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    # w | b | draw ; NULL while running or when cancelled
    result: Mapped[str | None] = mapped_column(String(5), nullable=True)
    # no_moves | resign | timeout | abandon | repetition | kings_rule | agreement | cancelled
    finish_reason: Mapped[str | None] = mapped_column(String(16), nullable=True)
    rated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    rating_applied: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    white_rating_before: Mapped[int | None] = mapped_column(Integer, nullable=True)
    black_rating_before: Mapped[int | None] = mapped_column(Integer, nullable=True)
    white_rating_after: Mapped[int | None] = mapped_column(Integer, nullable=True)
    black_rating_after: Mapped[int | None] = mapped_column(Integer, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class CheckersMove(BaseModel):
    __tablename__ = "checkers_moves"
    __table_args__ = (
        UniqueConstraint("match_id", "ply", name="uq_checkers_moves_match_ply"),
        CheckConstraint("ply >= 1", name="ck_checkers_moves_ply"),
        CheckConstraint("color IN ('w','b')", name="ck_checkers_moves_color"),
    )

    match_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("checkers_matches.id", ondelete="CASCADE"), nullable=False, index=True)
    ply: Mapped[int] = mapped_column(Integer, nullable=False)
    color: Mapped[str] = mapped_column(String(1), nullable=False)
    path: Mapped[list] = mapped_column(JSONB, nullable=False)
    captured: Mapped[list] = mapped_column(JSONB, nullable=False, default=list, server_default="[]")
    notation: Mapped[str] = mapped_column(String(80), nullable=False)
    # the motivation card shown after this move (exactly one per valid move; NULL only if the word was deleted later)
    word_id: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("checkers_words.id", ondelete="SET NULL"), nullable=True)
    spent_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")


class CheckersRatingHistory(BaseModel):
    __tablename__ = "checkers_rating_history"
    __table_args__ = (
        UniqueConstraint("user_id", "match_id", name="uq_checkers_rating_history_user_match"),
        Index("ix_checkers_rating_history_user", "user_id", "created_at"),
    )

    user_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    match_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("checkers_matches.id", ondelete="CASCADE"), nullable=False)
    before: Mapped[int] = mapped_column(Integer, nullable=False)
    after: Mapped[int] = mapped_column(Integer, nullable=False)
    delta: Mapped[int] = mapped_column(Integer, nullable=False)
    opponent_rating: Mapped[int] = mapped_column(Integer, nullable=False)
    # win | loss | draw
    outcome: Mapped[str] = mapped_column(String(5), nullable=False)


class CheckersQueue(BaseModel):
    __tablename__ = "checkers_queue"
    __table_args__ = (UniqueConstraint("user_id", name="uq_checkers_queue_user_id"), Index("ix_checkers_queue_rating", "rating"))

    user_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    # the game length this player waits for (only players with the same minutes are paired)
    minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=5, server_default="5")
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class CheckersReport(BaseModel):
    __tablename__ = "checkers_reports"
    __table_args__ = (
        UniqueConstraint("match_id", "reporter_id", name="uq_checkers_reports_match_reporter"),
        CheckConstraint("status IN ('open','resolved','dismissed')", name="ck_checkers_reports_status"),
    )

    match_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("checkers_matches.id", ondelete="CASCADE"), nullable=False, index=True)
    reporter_id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    # cheating | abuse | other
    reason: Mapped[str] = mapped_column(String(20), nullable=False)
    note: Mapped[str | None] = mapped_column(String(500), nullable=True)
    status: Mapped[str] = mapped_column(String(10), nullable=False, default="open", server_default="open")
    resolved_by: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolution_note: Mapped[str | None] = mapped_column(String(500), nullable=True)


class CheckersSetting(BaseModel):
    __tablename__ = "checkers_settings"
    __table_args__ = (UniqueConstraint("key", name="uq_checkers_settings_key"),)

    key: Mapped[str] = mapped_column(String(40), nullable=False)
    value: Mapped[int] = mapped_column(Integer, nullable=False)
    updated_by: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
