"""Import of the ten Goethe A1 Modelltests (owner, 2026-11-30) from the book "Arena A1 – Training zur Prüfung Goethe-Zertifikat A1: Fit in
Deutsch 1" into the existing Modelltests 1–10 of Vorbereitung → Goethe → A1.

Data: app/data/goethe_a1/mtNN.json + images/ (copied from the owner's scanned PDF; Hören Teil 1 and the Sprechen Teil 3 picture cards are
pictures). The scanned book has no answer keys: the Lesen keys in the data agree with the publisher's Lösungsschlüssel (data/goethe_a1/
loesungen.json, entered afterwards with scripts/goethe_a1_keys, Hören included). The Hören audio is uploaded in the admin; publishing needs
it. Sprechen Teil 1 keywords are the official ones (the page is not in the PDF).

Rules: plan (read-only) → apply with the plan id. Only a DRAFT Modelltest without any attempt whose sections are all empty is filled; a test
that already has questions or tasks is never changed. Existing empty Kompetenzen / Teile are reused, nothing is deleted. Tests stay DRAFT."""

import hashlib
import json
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.audit import write_audit
from app.models.kompetenz import Kompetenz
from app.models.mock_test_attempt import MockTestAttempt
from app.models.model_test import STATUS_DRAFT, ModelTest
from app.models.teil import Teil
from app.services.mock_exam import goethe_a1 as goethe
from app.services.mock_exam import multilevel_service as ml

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "goethe_a1"
IMAGE_DIR = "images/mock-exams/goethe-a1"
NUMBERS = range(1, 11)
SECTIONS = ("LESEN", "HOEREN", "SCHREIBEN", "SPRECHEN")
TEIL_COUNTS = {"LESEN": 2, "HOEREN": 2, "SCHREIBEN": 1, "SPRECHEN": 3}
TITLES = {"LESEN": "Lesen", "HOEREN": "Hören", "SCHREIBEN": "Schreiben", "SPRECHEN": "Sprechen"}
H1 = ("Du hörst drei Nachrichten am Telefon. Zu jeder Nachricht gibt es Aufgaben. Kreuze an: a, b oder c. "
      "Du hörst jede Nachricht zweimal.")
H2 = "Du hörst zwei Gespräche. Zu jedem Gespräch gibt es Aufgaben. Kreuze an: richtig oder falsch. Du hörst jedes Gespräch zweimal."
L1 = "Lies bitte die zwei Anzeigen aus der Zeitung. Aufgaben 1 bis 6. Kreuze an: a, b oder c."
L2 = ("In einer Zeitschrift findest du zwei Texte über Jugendliche in Deutschland. Lies bitte die Beschreibungen. Aufgaben 7 bis 12. "
      "Was ist richtig und was ist falsch?")
S_WRITE = "Du hast diese E-Mail bekommen. Antworte darauf mit mindestens 30 Wörtern."
S1_TEXT = "Stell dich vor. Sprich über diese Punkte:\n\nName?\nAlter?\nLand?\nWohnort?\nSchule?\nSprachen?\nHobby?"
S2 = "Fragen stellen und Fragen beantworten."
S3 = "Bitten, Aufforderungen oder Fragen formulieren und darauf antworten oder reagieren."


def load_docs(data_dir: Path = DATA_DIR) -> list[dict]:
    docs = [json.loads((data_dir / f"mt{n:02d}.json").read_text(encoding="utf-8")) for n in NUMBERS]
    for n, d in zip(NUMBERS, docs):
        lengths = (len(d["h1"]), len(d["h2"]), len(d["a"]), len(d["l1"]), len(d["b"]), len(d["l2"]))
        if d["number"] != n or lengths != (6, 6, 2, 6, 2, 6):
            raise RuntimeError(f"mt{n:02d}.json is incomplete: {lengths} — nothing was changed")
        if any(q[4] not in ("a", "b", "c") for q in d["l1"]) or any(s[1] not in ("r", "f") for s in d["l2"]):
            raise RuntimeError(f"mt{n:02d}.json has an invalid Lesen key — nothing was changed")
    return docs


def _choice(no: int, stem: str, options: list[str], key: str | None = None) -> dict:
    return {"no": str(no), "type": "SINGLE", "text": stem,
            "options": [{"text": text, "correct": key == "abc"[i]} for i, text in enumerate(options)]}


def _true_false(no: int, stem: str, key: str | None = None) -> dict:
    return {"no": str(no), "type": "TRUE_FALSE", "text": stem,
            "options": [{"text": "Richtig", "correct": key == "r"}, {"text": "Falsch", "correct": key == "f"}]}


def _texts(label: str, texts: list[str], first: int) -> str:
    return "\n\n\n".join(f"{label} {i + 1} — Aufgaben {first + 3 * i} bis {first + 3 * i + 2}\n\n{text}" for i, text in enumerate(texts))


def build(doc: dict) -> dict[str, dict]:
    """One data file → {section: Kompetenz document in the shape of multilevel_service (title, points, minutes, Teile)}."""
    n, mail, s2 = doc["number"], doc["mail"], doc["s2"]
    teile = {
        "LESEN": [
            {"title": "Teil 1", "instructions": L1, "text": _texts("Anzeige", doc["a"], 1),
             "questions": [_choice(i + 1, q[0], q[1:4], q[4]) for i, q in enumerate(doc["l1"])]},
            {"title": "Teil 2", "instructions": L2, "text": _texts("Text", doc["b"], 7),
             "questions": [_true_false(i + 7, s[0], s[1]) for i, s in enumerate(doc["l2"])]},
        ],
        "HOEREN": [
            {"title": "Teil 1", "instructions": H1, "picture": f"ga{n:02d}-h1.jpg",
             "questions": [_choice(i + 1, q[0], q[1:4]) for i, q in enumerate(doc["h1"])]},
            {"title": "Teil 2", "instructions": H2, "questions": [_true_false(i + 7, s) for i, s in enumerate(doc["h2"])]},
        ],
        "SCHREIBEN": [
            {"title": "Schreiben", "instructions": S_WRITE, "words": 30, "questions": [],
             "text": f"Von: {mail['from']}\nAn: Mich\nBetreff: Hallo!\n\n{mail['text']}"},
        ],
        "SPRECHEN": [
            {"title": goethe.SPRECHEN_TASKS[0][1], "instructions": "Sich vorstellen.", "text": S1_TEXT, "questions": []},
            {"title": goethe.SPRECHEN_TASKS[1][1], "instructions": S2, "questions": [],
             "text": f"Thema: {s2['theme']}\n\nWortkarten: {' · '.join(s2['cards'])}\n\n"
                     "Wähle zwei Karten. Stelle zu jeder Karte eine Frage und beantworte sie selbst."},
            {"title": goethe.SPRECHEN_TASKS[2][1], "instructions": S3, "picture": f"ga{n:02d}-s3.jpg", "questions": [],
             "text": "Wähle zwei Bilder. Formuliere zu jedem Bild eine Bitte, Aufforderung oder Frage und reagiere darauf."},
        ],
    }
    return {t: {"type": t, "title": TITLES[t], "total_points": goethe.POINTS_MAX[t], "duration_minutes": goethe.DEFAULT_MINUTES[t],
                "teile": teile[t]} for t in SECTIONS}


def _teile(db: Session, kompetenz: Kompetenz) -> list[Teil]:
    return list(db.scalars(select(Teil).where(Teil.kompetenz_id == kompetenz.id).order_by(Teil.sort_order)))


def _is_empty(teil: Teil) -> bool:
    content = [c for c in (teil.reading_content, teil.listening_content) if c is not None]
    return teil.writing_task is None and teil.speaking_task is None and not any(c.questions or (getattr(c, "audio_url", "") or "") for c in content)


def _blocker(db: Session, test: ModelTest, kompetenzen: list[Kompetenz]) -> str | None:
    """Why a Modelltest must not be filled (None: it may)."""
    if test.status != STATUS_DRAFT:
        return f"status {test.status}"
    if db.scalar(select(func.count()).select_from(MockTestAttempt).where(MockTestAttempt.model_test_id == test.id)):
        return "has attempts"
    types = [k.type for k in kompetenzen]
    if len(types) != len(set(types)) or not set(types) <= set(SECTIONS):
        return f"unexpected Kompetenzen {types}"
    for k in kompetenzen:
        teile = _teile(db, k)
        if any(not _is_empty(t) for t in teile):
            return f"{k.type} already has content"
        if len(teile) > TEIL_COUNTS[k.type]:
            return f"{k.type} has {len(teile)} empty Teile"
    return None


def _tests(db: Session) -> dict[int, ModelTest]:
    ids = goethe.level_ids(db)
    if len(ids) != 1:
        raise RuntimeError(f"expected exactly one Goethe A1 level, found {len(ids)} — nothing was changed")
    rows = list(db.scalars(select(ModelTest).where(ModelTest.level_id == ids[0], ModelTest.status != "ARCHIVED")))
    out = {t.sort_order: t for t in rows}
    if len(out) != len(rows):
        raise RuntimeError("two Goethe A1 Modelltests have the same number — nothing was changed")
    return out


def plan(db: Session, data_dir: Path = DATA_DIR) -> dict:
    docs, tests = load_docs(data_dir), _tests(db)
    items = []
    for doc in docs:
        n = doc["number"]
        test = tests.get(n)
        item = {"number": n, "doc_sha256": hashlib.sha256(json.dumps(doc, sort_keys=True, ensure_ascii=False).encode()).hexdigest(),
                "notes": doc.get("notes", [])}
        pictures = [data_dir / "images" / f"ga{n:02d}-{part}.jpg" for part in ("h1", "s3")]
        if not all(p.is_file() for p in pictures):
            raise RuntimeError(f"pictures of Modelltest {n} are missing — nothing was changed")
        if test is None:
            item |= {"action": "missing", "reason": "no Modelltest with this number"}
        else:
            komps = list(db.scalars(select(Kompetenz).where(Kompetenz.model_test_id == test.id)))
            reason = _blocker(db, test, komps)
            item |= {"model_test_id": str(test.id), "title": test.title, "action": "skip" if reason else "fill", "reason": reason,
                     "reused": sorted(k.type for k in komps) if not reason else []}
        items.append(item)
    state = [{k: i.get(k) for k in ("number", "action", "doc_sha256", "model_test_id", "reused")} for i in items]
    return {"plan_id": hashlib.sha256(json.dumps(state, sort_keys=True).encode()).hexdigest()[:12], "items": items}


def _fill(db: Session, test: ModelTest, doc: dict, data_dir: Path) -> None:
    existing = {k.type: k for k in db.scalars(select(Kompetenz).where(Kompetenz.model_test_id == test.id))}
    for order, (section, k_doc) in enumerate(build(doc).items(), start=1):
        komp = existing.get(section)
        if komp is None:
            komp = Kompetenz(model_test_id=test.id, type=section)
            db.add(komp)
        komp.title, komp.description, komp.sort_order = k_doc["title"], None, order
        komp.total_points, komp.duration_minutes = k_doc["total_points"], k_doc["duration_minutes"]
        db.flush()
        old = _teile(db, komp)
        for number, t in enumerate(k_doc["teile"], start=1):
            teil = old[number - 1] if number <= len(old) else None
            if teil is None:
                teil = Teil(kompetenz_id=komp.id)
                db.add(teil)
            teil.title, teil.instructions, teil.description = t["title"], t["instructions"], None
            teil.points, teil.sort_order = len(t["questions"]), number
            db.flush()
            picture = t.get("picture")
            ml._add_content(db, teil, section, t | {"image": picture if section == "SPRECHEN" else None}, data_dir, IMAGE_DIR)
            db.flush()
            if picture and section == "HOEREN":
                db.refresh(teil)
                teil.listening_content.image_url = ml._copy_image(picture, data_dir, IMAGE_DIR)


def apply(db: Session, confirm: str, data_dir: Path = DATA_DIR) -> dict:
    current = plan(db, data_dir)
    if confirm != current["plan_id"]:
        raise RuntimeError(f"plan changed or wrong id: current plan id is {current['plan_id']} — nothing was changed")
    docs, tests = {d["number"]: d for d in load_docs(data_dir)}, _tests(db)
    done = []
    try:
        for item in current["items"]:
            if item["action"] == "fill":
                _fill(db, tests[item["number"]], docs[item["number"]], data_dir)
                done.append(item["number"])
        db.commit()
    except Exception:
        db.rollback()
        raise
    write_audit(db, actor_id=None, action="mock_exam_goethe_a1_import",
                details=f"plan={current['plan_id']}; filled=" + (",".join(f"MT{n}" for n in done) or "nothing"))
    return {"plan_id": current["plan_id"], "filled": done}
