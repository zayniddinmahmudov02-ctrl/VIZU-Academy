"""Admin editing for the AI Teacher's curated offline knowledge catalog."""

import json
import re
from dataclasses import asdict

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.audit import write_audit
from app.models.app_setting import AppSetting
from app.models.user import User
from app.services.ai_teacher import voice_knowledge

SETTING_KEY = "ai_teacher_voice_knowledge"
_ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9-]{1,79}$")


class KnowledgeEntryPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=2, max_length=80)
    category: str = Field(min_length=1, max_length=60, pattern=r"^[a-z0-9_-]+$")
    title_de: str = Field(min_length=1, max_length=200)
    title_uz: str = Field(min_length=1, max_length=200)
    keywords: list[str] = Field(min_length=1, max_length=40)
    answer_de: str = Field(min_length=1, max_length=8000)
    answer_uz: str = Field(min_length=1, max_length=8000)

    @field_validator("id")
    @classmethod
    def validate_id(cls, value: str) -> str:
        value = value.strip()
        if not _ID_PATTERN.fullmatch(value):
            raise ValueError("ID must contain lowercase letters, digits and hyphens")
        return value

    @field_validator("title_de", "title_uz", "answer_de", "answer_uz")
    @classmethod
    def trim_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Text must not be empty")
        return value

    @field_validator("keywords")
    @classmethod
    def validate_keywords(cls, values: list[str]) -> list[str]:
        cleaned = [value.strip() for value in values]
        if any(not value or len(value) > 100 for value in cleaned):
            raise ValueError("Keywords must be between 1 and 100 characters")
        if len(set(cleaned)) != len(cleaned):
            raise ValueError("Keywords must be unique")
        return cleaned


def _lock_catalog(db: Session) -> AppSetting | None:
    db.execute(text("SELECT pg_advisory_xact_lock(hashtext(:setting_key))"), {"setting_key": SETTING_KEY})
    return db.scalar(select(AppSetting).where(AppSetting.key == SETTING_KEY).with_for_update())


def list_entries(db: Session) -> list[dict]:
    return [asdict(entry) for entry in voice_knowledge.entries(db)]


def _persist(
    db: Session,
    row: AppSetting | None,
    entries: list[dict],
    user: User,
    action: str,
    entry_id: str,
    ip_address: str | None,
) -> None:
    value = {"entries": entries}
    if row is None:
        db.add(AppSetting(key=SETTING_KEY, value=value, updated_by=user.id))
    else:
        row.value = value
        row.updated_by = user.id
    write_audit(
        db,
        str(user.id),
        f"ai_teacher_voice_knowledge_{action}",
        details=json.dumps({"entry_id": entry_id}, ensure_ascii=True),
        ip_address=ip_address,
    )


def create_entry(db: Session, payload: KnowledgeEntryPayload, user: User, ip_address: str | None) -> dict:
    row = _lock_catalog(db)
    entries = [asdict(entry) for entry in voice_knowledge.entries(db)] if row is None else list(row.value["entries"])
    if any(entry["id"] == payload.id for entry in entries):
        raise HTTPException(status_code=409, detail="VOICE_KNOWLEDGE_ID_EXISTS")
    if len(entries) >= 2000:
        raise HTTPException(status_code=409, detail="VOICE_KNOWLEDGE_LIMIT")
    saved = payload.model_dump()
    entries.append(saved)
    _persist(db, row, entries, user, "create", payload.id, ip_address)
    return saved


def update_entry(
    db: Session,
    entry_id: str,
    payload: KnowledgeEntryPayload,
    user: User,
    ip_address: str | None,
) -> dict:
    if payload.id != entry_id:
        raise HTTPException(status_code=422, detail="VOICE_KNOWLEDGE_ID_MISMATCH")
    row = _lock_catalog(db)
    entries = [asdict(entry) for entry in voice_knowledge.entries(db)] if row is None else list(row.value["entries"])
    index = next((i for i, entry in enumerate(entries) if entry["id"] == entry_id), None)
    if index is None:
        raise HTTPException(status_code=404, detail="VOICE_KNOWLEDGE_NOT_FOUND")
    saved = payload.model_dump()
    entries[index] = saved
    _persist(db, row, entries, user, "update", entry_id, ip_address)
    return saved


def delete_entry(db: Session, entry_id: str, user: User, ip_address: str | None) -> dict:
    row = _lock_catalog(db)
    entries = [asdict(entry) for entry in voice_knowledge.entries(db)] if row is None else list(row.value["entries"])
    remaining = [entry for entry in entries if entry["id"] != entry_id]
    if len(remaining) == len(entries):
        raise HTTPException(status_code=404, detail="VOICE_KNOWLEDGE_NOT_FOUND")
    if not remaining:
        raise HTTPException(status_code=409, detail="VOICE_KNOWLEDGE_CATALOG_CANNOT_BE_EMPTY")
    _persist(db, row, remaining, user, "delete", entry_id, ip_address)
    return {"deleted": entry_id, "count": len(remaining)}
