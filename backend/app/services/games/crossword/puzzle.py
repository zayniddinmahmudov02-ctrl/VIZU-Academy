"""Room content helpers shared by the student play code and the admin code: active words, the stored layout, the publish checks and the answer cells (server only)."""

from pathlib import Path

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.crossword import CrosswordRoom, CrosswordWord
from app.services.games.crossword import assets, config
from app.services.games.crossword import layout as L


def active_words(db: Session, room_id) -> list[CrosswordWord]:
    return list(db.execute(select(CrosswordWord).where(CrosswordWord.room_id == room_id, CrosswordWord.is_active.is_(True)).order_by(CrosswordWord.position)).scalars())


def all_words(db: Session, room_id) -> list[CrosswordWord]:
    return list(db.execute(select(CrosswordWord).where(CrosswordWord.room_id == room_id).order_by(CrosswordWord.position)).scalars())


def pairs(words: list[CrosswordWord]) -> list[tuple[str, str]]:
    return [(str(w.id), w.answer) for w in words]


def clue_text(word: CrosswordWord) -> str:
    """What the student reads: the definition or the fill-in-the-blank sentence, as the admin chose."""
    if word.clue_type == "gap" and (word.gap_sentence or "").strip():
        return word.gap_sentence.strip()
    return (word.clue or "").strip() or (word.gap_sentence or "").strip()


def rebuild_layout(db: Session, room: CrosswordRoom) -> dict | None:
    """Generate and store the grid of the active words (None + a stored NULL when it cannot be built). The caller commits."""
    words = active_words(db, room.id)
    try:
        room.layout = L.build(pairs(words)) if len(words) >= 2 else None
    except L.LayoutError:
        room.layout = None
    return room.layout


def ensure_layout(db: Session, room: CrosswordRoom) -> dict:
    """The room's layout, rebuilt (and stored) when it is missing or no longer matches the words. HTTPException 409 when no grid exists."""
    words = active_words(db, room.id)
    layout = room.layout
    if not layout or layout.get("hash") != L.answers_hash(pairs(words)) or L.validate(layout, pairs(words)):
        layout = rebuild_layout(db, room)
        db.flush()
    if not layout:
        raise HTTPException(409, "ROOM_LAYOUT_MISSING")
    return layout


def answer_cells(layout: dict, words: list[CrosswordWord]) -> dict[tuple[int, int], str]:
    """{(row, col): the correct letter}; NEVER sent to a student (the server compares against it)."""
    by_id = {str(w.id): w.answer for w in words}
    cells: dict[tuple[int, int], str] = {}
    for entry in layout["entries"]:
        for pos, ch in zip(L.entry_cells(entry), by_id[entry["word_id"]]):
            cells[pos] = ch
    return cells


def background_ok(room: CrosswordRoom) -> bool:
    key = room.background_key or ""
    if key.startswith("builtin:"):
        return key[8:] in config.BUILTIN_SCENES
    if key.startswith("upload:"):
        name = key[7:]
        return bool(name) and "/" not in name and "\\" not in name and (assets.BACKGROUND_ROOT / name).is_file()
    return False


def validate_room(db: Session, room: CrosswordRoom) -> dict:
    """Everything that must hold before a room is published. {"errors": [codes], "warnings": [codes]}: errors block publishing."""
    errors: list[str] = []
    warnings: list[str] = []
    words = active_words(db, room.id)
    if len(words) != config.words_for(room):
        errors.append(f"WORD_COUNT:{len(words)}")
    level = config.part_info(room.part)["level"]
    seen: set[str] = set()
    for w in words:
        tag = f"{w.position}:{w.display}"
        if w.answer != L.normalize_answer(w.answer) or len(w.answer) < 2:
            errors.append(f"ANSWER_FORMAT:{tag}")
        if w.answer in seen:
            errors.append(f"DUPLICATE_ANSWER:{w.answer}")
        seen.add(w.answer)
        text = clue_text(w)
        if not text or (w.clue_type == "gap" and "___" not in (w.gap_sentence or "")):
            errors.append(f"CLUE_MISSING:{tag}")
        if not (w.uz or "").strip():
            errors.append(f"TRANSLATION_MISSING:{tag}")
        if not (w.example_de or "").strip():
            errors.append(f"EXAMPLE_MISSING:{tag}")
        if w.level != level:
            warnings.append(f"LEVEL_NOT_{level}:{tag}")
    if not (room.city or "").strip() or not (room.title or "").strip():
        errors.append("TITLE_MISSING")
    if not background_ok(room):
        errors.append("BACKGROUND_MISSING")
    if len(words) >= 2:
        pr = pairs(words)
        layout = room.layout
        if not layout or layout.get("hash") != L.answers_hash(pr):
            try:
                layout = L.build(pr)
            except L.LayoutError as exc:
                errors.append(str(exc).split(":")[0])
                layout = None
        if layout:
            errors += L.validate(layout, pr)
            warnings += L.warnings(layout)
    else:
        errors.append("LAYOUT_TOO_FEW_WORDS")
    return {"errors": sorted(set(errors)), "warnings": sorted(set(warnings))}


def background_file(room: CrosswordRoom) -> Path | None:
    key = room.background_key or ""
    return assets.BACKGROUND_ROOT / key[7:] if key.startswith("upload:") else None
