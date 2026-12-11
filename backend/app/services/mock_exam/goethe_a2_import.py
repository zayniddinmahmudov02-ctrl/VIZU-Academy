"""Import of the ten Goethe A2 Modelltests (owner, 2026-12-11) "VIZU-Vorbereitung zum Goethe A2 Zertifikat" into the existing Modelltests 1–10 of
Vorbereitung → Goethe → A2 (the level and the empty Modelltests are created like scripts/seed_vorbereitung when they are missing).

Data: app/data/goethe_a2/vizu_a2_tests.json (+ images/, the Twemoji symbols of Hören Teil 2 / Teil 3) — private server files, never a static folder. The JSON
is the only source of the texts, answers and transcripts (compared with the owner's PDF: all 400 keys and all transcripts are identical); only the
standard task sentences of each Teil ("Sie lesen in einer Zeitung diesen Text. …") are the PDF's wording, built here from the JSON values and checked
against the PDF once. Answer keys go to the question options (`is_correct`), the transcripts to `MockQuestion.explanation` (Teil 1 / Teil 3 — one
text per question) or `ListeningContent.transcript` (Teil 2 / Teil 4) — both are sent to a student only in the result view of a finished attempt
(multilevel_exam_service._result_detail), never in the paper.

Mapping: every Lesen / Hören item is a single-choice question of 1 point (20 + 20 per Modelltest); Lesen Teil 4 has the options a–f and X (JSON "x"), Hören Teil 2
nine picture options a–i (`img:<public image path>`), Hören Teil 3 three picture options, Hören Teil 4 Ja / Nein. Schreiben = two writing tasks (word_limit = the
minimum), Sprechen = three speaking tasks (the cards of A and B, written for a solo exercise); both are graded by the AI (goethe_a2.py).

Rules: plan (read-only) → apply with the plan id. Only a DRAFT Modelltest without any attempt whose sections are all empty is filled; a test that already has
questions or tasks is never changed. Tests stay DRAFT (publishing needs the audio: scripts/goethe_a2_audio)."""

import hashlib
import json
import re
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.audit import write_audit
from app.models.certification_provider import CertificationProvider
from app.models.kompetenz import Kompetenz
from app.models.listening_content import ListeningContent
from app.models.mock_exam_level import MockExamLevel
from app.models.mock_question import TYPE_SINGLE_CHOICE, TYPE_TRUE_FALSE, MockQuestion
from app.models.mock_question_option import MockQuestionOption
from app.models.mock_test_attempt import MockTestAttempt
from app.models.model_test import STATUS_DRAFT, ModelTest
from app.models.reading_content import CONTENT_TEXT, ReadingContent
from app.models.teil import Teil
from app.services.mock_exam import goethe_a2 as goethe
from app.services.mock_exam import multilevel_service as ml

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "goethe_a2"
DATA_FILE = "vizu_a2_tests.json"
IMAGE_DIR = "images/mock-exams/goethe-a2"
NUMBERS = range(1, 11)
SECTIONS = ("LESEN", "HOEREN", "SCHREIBEN", "SPRECHEN")
TEIL_COUNTS = {"LESEN": 4, "HOEREN": 4, "SCHREIBEN": 2, "SPRECHEN": 3}
TITLES = {"LESEN": "Lesen", "HOEREN": "Hören", "SCHREIBEN": "Schreiben", "SPRECHEN": "Sprechen"}
# preparation / speaking / maximum recording seconds of the three Sprechen Teile (15 minutes in total)
SPEAKING_SECONDS = {1: (30, 240, 300), 2: (30, 180, 240), 3: (30, 240, 300)}
IMG = "img:"
SOLO = {
    1: "Einzelübung (KI-Bewertung): Sie sprechen allein. Stellen Sie zu jeder Karte eine Frage und beantworten Sie sie selbst – zuerst die Karten A, dann die Karten B.",
    2: "Einzelübung (KI-Bewertung): Sprechen Sie zuerst zur Karte A, dann zur Karte B – jeweils etwa eine Minute.",
    3: "Einzelübung (KI-Bewertung): Planen Sie allein – sprechen Sie beide Rollen (A und B) und einigen Sie sich auf einen Plan.",
}


# ============================================================
# Data
# ============================================================


def load_doc(data_dir: Path = DATA_DIR) -> dict:
    doc = json.loads((data_dir / DATA_FILE).read_text(encoding="utf-8"))
    problems = validate(doc, data_dir)
    if problems:
        raise RuntimeError("vizu_a2_tests.json is invalid — nothing was changed: " + "; ".join(problems[:8]))
    return doc


def _check(problems: list[str], ok: bool, where: str) -> None:
    if not ok:
        problems.append(where)


def validate(doc: dict, data_dir: Path = DATA_DIR) -> list[str]:
    """Structure, answer keys and image files of the whole document (a list of problems, empty = fine)."""
    p: list[str] = []
    _check(p, doc.get("disclaimer") == goethe.DISCLAIMER and doc.get("credits") == goethe.CREDITS, "disclaimer / credits differ from goethe_a2.py")
    tests = doc.get("tests") or []
    _check(p, [str(t.get("number")) for t in tests] == [str(n) for n in NUMBERS], "tests are not numbered 1..10")
    for t in tests:
        n = t.get("number")
        w = f"Modelltest {n}"
        lesen, hoeren, schreiben, sprechen = t.get("lesen") or {}, t.get("hoeren") or {}, t.get("schreiben") or {}, t.get("sprechen") or {}
        _check(p, bool(t.get("theme")) and bool(t.get("audio")), f"{w}: theme / audio missing")
        number = 0
        for key, letters in (("teil1", "abc"), ("teil2", "abc"), ("teil3", "abc"), ("teil4", "abcdefx")):
            items = (lesen.get(key) or {}).get("items") or []
            _check(p, len(items) == 5, f"{w} Lesen {key}: {len(items)} items")
            for it in items:
                number += 1
                _check(p, it.get("nr") == number and it.get("answer") in tuple(letters), f"{w} Lesen item {it.get('nr')}")
                if key != "teil4":
                    _check(p, sorted((it.get("options") or {})) == list("abc") and all((it["options"] or {}).values()), f"{w} Lesen item {it.get('nr')} options")
        number = 0
        for key, letters in (("teil1", "abc"), ("teil2", "abcdefghi"), ("teil3", "abc"), ("teil4", ("Ja", "Nein"))):
            teil = hoeren.get(key) or {}
            items = teil.get("items") or []
            _check(p, len(items) == 5, f"{w} Hören {key}: {len(items)} items")
            for it in items:
                number += 1
                _check(p, it.get("nr") == number and it.get("answer") in tuple(letters), f"{w} Hören item {it.get('nr')}")
            if key in ("teil1", "teil3"):
                _check(p, all(it.get("transcript") for it in items), f"{w} Hören {key}: transcript missing")
            else:
                _check(p, bool(teil.get("transcript")), f"{w} Hören {key}: transcript missing")
            if key == "teil2":
                answers = [it.get("answer") for it in items] + [(teil.get("example") or {}).get("answer")]
                _check(p, len(set(answers)) == 6 and sorted(teil.get("pictures") or {}) == list("abcdefghi"), f"{w} Hören teil2: letters not unique / pictures")
        for key, (low, high) in (("teil1", goethe.SCHREIBEN_WORDS["1"]), ("teil2", goethe.SCHREIBEN_WORDS["2"])):
            task = schreiben.get(key) or {}
            _check(p, task.get("words") == f"{low}-{high}" and len(task.get("points") or []) == 3 and bool(task.get("situation")), f"{w} Schreiben {key}")
        t1, t2, t3 = sprechen.get("teil1") or {}, sprechen.get("teil2") or [], sprechen.get("teil3") or {}
        _check(p, len(t1.get("cards_a") or []) == 4 and len(t1.get("cards_b") or []) == 4, f"{w} Sprechen teil1 cards")
        _check(p, [x.get("participant") for x in t2] == ["A", "B"] and all(len(x.get("keywords") or []) == 4 and x.get("question") for x in t2), f"{w} Sprechen teil2")
        _check(p, bool(t3.get("situation")) and len(t3.get("cards_a") or []) == 3 and len(t3.get("cards_b") or []) == 3, f"{w} Sprechen teil3")
        for name in _image_names(t):
            _check(p, (data_dir / "images" / name).is_file(), f"{w}: image {name} missing")
    return p


def _image_names(test: dict) -> list[str]:
    hoeren = test["hoeren"]
    names = [Path(v).name for v in hoeren["teil2"]["pictures"].values()]
    for it in hoeren["teil3"]["items"]:
        names += [Path(v).name for v in it["options"].values()]
    return names


# ============================================================
# Build (JSON → documents of one Modelltest)
# ============================================================


def _dash(words: str) -> str:
    return words.replace("-", "–")


def _lines(speaker_lines: list[dict]) -> str:
    return "\n".join(f"{x['speaker']}: {x['text']}" for x in speaker_lines)


def _question(no: int, text: str, options: list[tuple[str, bool]], *, kind: str = TYPE_SINGLE_CHOICE, key: str | None = None, explanation: str | None = None) -> dict:
    return {"no": no, "text": f"{no}. {text}", "kind": kind, "options": options, "key": key, "explanation": explanation}


def _abc(it: dict) -> list[tuple[str, bool]]:
    return [(it["options"][k], k == it["answer"]) for k in "abc"]


def _example(question: str, options: dict[str, str] | None, answer: str, shown: str | None = None) -> str:
    lines = ["Beispiel", f"0. {question}"]
    lines += [f"{k}) {v}" for k, v in (options or {}).items()]
    lines.append(f"Lösung: {shown or answer}")
    return "\n".join(lines)


def _lesen(doc: dict) -> list[dict]:
    t1, t2, t3, t4 = (doc["lesen"][f"teil{i}"] for i in range(1, 5))
    text1 = "\n\n".join([f"{t1['title']}\n{t1['subtitle']}", *t1["paragraphs"],
                         _example(t1["example"]["question"], t1["example"]["options"], t1["example"]["answer"])])
    text2 = "\n\n".join([t2["header"], *(f"{pl['name']}\n{pl['text']}" for pl in t2["places"]),
                         _example(t2["example"]["question"], t2["example"]["options"], t2["example"]["answer"])])
    text3 = "\n\n".join([t3["greeting"], *t3["paragraphs"], t3["signature"]])
    ads = "\n\n".join(f"{ad['key']}) {ad['title']}\n{ad['text']}\n{ad['source']}" for ad in t4["ads"])
    text4 = "\n\n".join([ads, f"Beispiel\n0. {t4['example']['situation']}\nLösung: {t4['example']['answer']}"])
    letters = [(k, False) for k in "abcdef"] + [("X", False)]
    return [
        {"title": "Teil 1", "text": text1, "instructions": "Sie lesen in einer Zeitung diesen Text. Wählen Sie für die Aufgaben 1 bis 5 die richtige Lösung a, b oder c.",
         "questions": [_question(it["nr"], it["question"], _abc(it), key=it["answer"]) for it in t1["items"]]},
        {"title": "Teil 2", "text": text2,
         "instructions": f"{t2['situation']} Lesen Sie die Aufgaben 6 bis 10 und den Text. Wohin gehen Sie? Wählen Sie die richtige Lösung a, b oder c.",
         "questions": [_question(it["nr"], it["question"], _abc(it), key=it["answer"]) for it in t2["items"]]},
        {"title": "Teil 3", "text": text3, "instructions": "Sie lesen eine E-Mail. Wählen Sie für die Aufgaben 11 bis 15 die richtige Lösung a, b oder c.",
         "questions": [_question(it["nr"], it["question"], _abc(it), key=it["answer"]) for it in t3["items"]]},
        {"title": "Teil 4", "text": text4,
         "instructions": f"{t4['intro']} Lesen Sie die Aufgaben 16 bis 20 und die Anzeigen a bis f. Welche Anzeige passt zu welcher Person? Für eine Aufgabe gibt es "
                         "keine Lösung. Markieren Sie so: X. Die Anzeige aus dem Beispiel können Sie nicht mehr wählen.",
         "questions": [_question(it["nr"], it["situation"], [(k, k.lower() == it["answer"]) for k, _ in letters], key=it["answer"]) for it in t4["items"]]},
    ]


def _hoeren(doc: dict, image_url) -> list[dict]:
    t1, t2, t3, t4 = (doc["hoeren"][f"teil{i}"] for i in range(1, 5))
    pictures = {k: IMG + image_url(Path(v).name) for k, v in t2["pictures"].items()}
    ex2, ex4 = t2["example"], t4["example"]
    return [
        {"title": "Teil 1", "instructions": "Sie hören fünf kurze Texte. Sie hören jeden Text zweimal. Wählen Sie für die Aufgaben 1 bis 5 die richtige Lösung a, b oder c.",
         "questions": [_question(it["nr"], it["question"], _abc(it), key=it["answer"], explanation=it["transcript"]) for it in t1["items"]]},
        {"title": "Teil 2", "description": f"Beispiel\n0. {ex2['day']}\nLösung: {ex2['answer']}", "transcript": _lines(t2["transcript"]),
         "instructions": f"Sie hören ein Gespräch. Sie hören den Text einmal. {t2['question']} Wählen Sie für die Aufgaben 6 bis 10 ein passendes Bild aus a bis i. "
                         "Wählen Sie jeden Buchstaben nur einmal.",
         "questions": [_question(it["nr"], it["day"], [(pictures[k], k == it["answer"]) for k in "abcdefghi"], key=it["answer"]) for it in t2["items"]]},
        {"title": "Teil 3", "instructions": "Sie hören fünf kurze Gespräche. Sie hören jeden Text einmal. Wählen Sie für die Aufgaben 11 bis 15 die richtige Lösung a, b oder c.",
         "questions": [_question(it["nr"], it["question"], [(IMG + image_url(Path(it["options"][k]).name), k == it["answer"]) for k in "abc"], key=it["answer"],
                                 explanation=_lines(it["transcript"])) for it in t3["items"]]},
        {"title": "Teil 4", "description": f"Beispiel\n0. {ex4['statement']}\nLösung: {ex4['answer']}", "transcript": _lines(t4["transcript"]),
         "instructions": f"{t4['intro']} Sie hören den Text zweimal. Wählen Sie für die Aufgaben 16 bis 20 Ja oder Nein. Lesen Sie jetzt die Aufgaben.",
         "questions": [_question(it["nr"], it["statement"], [("Ja", it["answer"] == "Ja"), ("Nein", it["answer"] == "Nein")], kind=TYPE_TRUE_FALSE, key=it["answer"])
                       for it in t4["items"]]},
    ]


def _schreiben(doc: dict) -> list[dict]:
    out = []
    for i, key in enumerate(("teil1", "teil2"), start=1):
        t = doc["schreiben"][key]
        words = _dash(t["words"])
        text = "\n".join([t["situation"], *(f"– {point}" for point in t["points"])]) + f"\n\nSchreiben Sie {words} Wörter. Schreiben Sie zu allen drei Punkten."
        out.append({"title": f"Teil {i}", "instructions": None, "text": text, "words": goethe.SCHREIBEN_WORDS[str(i)][0], "questions": []})
    return out


def _cards(label: str, cards: list[str], header: str | None = None) -> str:
    return "\n".join([f"Prüfungsteilnehmer/in {label}", *((f"{header}: {c}") if header else c for c in cards)])


def _sprechen(doc: dict) -> list[dict]:
    t1, t2, t3 = doc["sprechen"]["teil1"], doc["sprechen"]["teil2"], doc["sprechen"]["teil3"]
    text1 = "\n\n".join([_cards("A", t1["cards_a"], "Fragen zur Person"), _cards("B", t1["cards_b"], "Fragen zur Person"), SOLO[1]])
    text2 = "\n\n".join([*(f"Prüfungsteilnehmer/in {x['participant']}\n{x['question']}\n" + "\n".join(x["keywords"]) for x in t2), SOLO[2]])
    text3 = "\n\n".join([_cards("A", t3["cards_a"]), _cards("B", t3["cards_b"]), SOLO[3]])
    return [
        {"title": goethe.SPRECHEN_TASKS[0][1], "text": text1, "questions": [],
         "instructions": "Sie bekommen vier Karten und stellen mit diesen Karten vier Fragen. Ihr Partner / Ihre Partnerin antwortet. Dann tauschen Sie."},
        {"title": goethe.SPRECHEN_TASKS[1][1], "text": text2, "questions": [], "instructions": "Sie bekommen eine Karte und erzählen etwas über Ihr Leben."},
        {"title": goethe.SPRECHEN_TASKS[2][1], "text": text3, "questions": [], "instructions": t3["situation"]},
    ]


def build(doc: dict, image_url=lambda name: name) -> dict[str, dict]:
    """One test of the JSON → {section: Kompetenz document}; `image_url(name)` gives the public path of a picture."""
    teile = {"LESEN": _lesen(doc), "HOEREN": _hoeren(doc, image_url), "SCHREIBEN": _schreiben(doc), "SPRECHEN": _sprechen(doc)}
    return {t: {"type": t, "title": TITLES[t], "total_points": goethe.POINTS_MAX[t], "duration_minutes": goethe.DEFAULT_MINUTES[t], "teile": teile[t]} for t in SECTIONS}


# ============================================================
# Plan / apply
# ============================================================


def _level(db: Session) -> MockExamLevel | None:
    ids = goethe.level_ids(db)
    if len(ids) > 1:
        raise RuntimeError(f"expected at most one Goethe A2 level, found {len(ids)} — nothing was changed")
    return db.get(MockExamLevel, ids[0]) if ids else None


def _tests(db: Session, level: MockExamLevel | None) -> dict[int, ModelTest]:
    if level is None:
        return {}
    rows = list(db.scalars(select(ModelTest).where(ModelTest.level_id == level.id, ModelTest.status != "ARCHIVED")))
    out = {t.sort_order: t for t in rows}
    if len(out) != len(rows):
        raise RuntimeError("two Goethe A2 Modelltests have the same number — nothing was changed")
    return out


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


def plan(db: Session, data_dir: Path = DATA_DIR) -> dict:
    doc = load_doc(data_dir)
    level = _level(db)
    tests = _tests(db, level)
    items = []
    for t in doc["tests"]:
        n = int(t["number"])
        test = tests.get(n)
        item = {"number": n, "theme": t["theme"], "audio": t["audio"], "doc_sha256": hashlib.sha256(json.dumps(t, sort_keys=True, ensure_ascii=False).encode()).hexdigest(),
                "questions": {"LESEN": 20, "HOEREN": 20}}
        if test is None:
            item |= {"action": "create", "reason": None}
        else:
            komps = list(db.scalars(select(Kompetenz).where(Kompetenz.model_test_id == test.id)))
            reason = _blocker(db, test, komps)
            item |= {"model_test_id": str(test.id), "title": test.title, "action": "skip" if reason else "fill", "reason": reason}
        items.append(item)
    state = {"level": str(level.id) if level else None, "items": [{k: i.get(k) for k in ("number", "action", "doc_sha256", "model_test_id")} for i in items]}
    return {"plan_id": hashlib.sha256(json.dumps(state, sort_keys=True).encode()).hexdigest()[:12], "create_level": level is None, "items": items}


def _public_image(data_dir: Path):
    def image_url(name: str) -> str:
        return ml._copy_image(name, data_dir, IMAGE_DIR)
    return image_url


def _add_questions(db: Session, teil_doc: dict, *, reading_id=None, listening_id=None) -> None:
    for i, q in enumerate(teil_doc["questions"], start=1):
        question = MockQuestion(reading_content_id=reading_id, listening_content_id=listening_id, question_type=q["kind"], question_text=q["text"], points=1, sort_order=i,
                                explanation=q["explanation"], answer_key=q["key"])
        db.add(question)
        db.flush()
        for j, (text, correct) in enumerate(q["options"], start=1):
            db.add(MockQuestionOption(question_id=question.id, option_text=text, is_correct=correct, sort_order=j))
        if not any(correct for _, correct in q["options"]):
            raise RuntimeError(f"question {q['no']} has no key — nothing was changed")


def _add_content(db: Session, teil: Teil, section: str, t: dict, data_dir: Path) -> None:
    if section == "LESEN":
        rc = teil.reading_content
        if rc is None:
            rc = ReadingContent(teil_id=teil.id, content_type=CONTENT_TEXT)
            db.add(rc)
        rc.text = t["text"]
        db.flush()
        _add_questions(db, t, reading_id=rc.id)
    elif section == "HOEREN":
        lc = teil.listening_content
        if lc is None:
            lc = ListeningContent(teil_id=teil.id, audio_url="", transcript=None)
            db.add(lc)
        lc.transcript = t.get("transcript")
        db.flush()
        _add_questions(db, t, listening_id=lc.id)
    else:
        ml._add_content(db, teil, section, t, data_dir, IMAGE_DIR)


def _fill(db: Session, test: ModelTest, doc: dict, data_dir: Path) -> None:
    existing = {k.type: k for k in db.scalars(select(Kompetenz).where(Kompetenz.model_test_id == test.id))}
    for order, (section, k_doc) in enumerate(build(doc, _public_image(data_dir)).items(), start=1):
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
            teil.title, teil.instructions, teil.description = t["title"], t["instructions"], t.get("description")
            teil.points, teil.sort_order = len(t["questions"]), number
            db.flush()
            _add_content(db, teil, section, t, data_dir)
            db.flush()
            if section == "SPRECHEN":
                db.refresh(teil)
                teil.speaking_task.preparation_time_seconds, teil.speaking_task.speaking_time_seconds, teil.speaking_task.max_recording_duration_seconds = SPEAKING_SECONDS[number]
    if not test.description:
        test.description = f"Thema: {doc['theme']}"


def _ensure_level_and_tests(db: Session) -> dict[int, ModelTest]:
    provider = db.scalar(select(CertificationProvider).where(CertificationProvider.code == goethe.PROVIDER_CODE))
    if provider is None:
        raise RuntimeError(f"provider {goethe.PROVIDER_CODE} not found — nothing was changed")
    level = _level(db)
    if level is None:
        top = db.scalar(select(func.max(MockExamLevel.sort_order)).where(MockExamLevel.provider_id == provider.id)) or 0
        level = MockExamLevel(provider_id=provider.id, level=goethe.LEVEL_CODE, sort_order=top + 1, is_active=True)
        db.add(level)
        db.flush()
    tests = _tests(db, level)
    for n in NUMBERS:
        if n not in tests:
            test = ModelTest(level_id=level.id, title=f"Modelltest {n}", status=STATUS_DRAFT, sort_order=n)
            db.add(test)
            db.flush()
            tests[n] = test
    return tests


def apply(db: Session, confirm: str, data_dir: Path = DATA_DIR) -> dict:
    current = plan(db, data_dir)
    if confirm != current["plan_id"]:
        raise RuntimeError(f"plan changed or wrong id: current plan id is {current['plan_id']} — nothing was changed")
    docs = {int(t["number"]): t for t in load_doc(data_dir)["tests"]}
    done = []
    try:
        tests = _ensure_level_and_tests(db)
        for item in current["items"]:
            if item["action"] in ("fill", "create"):
                _fill(db, tests[item["number"]], docs[item["number"]], data_dir)
                done.append(item["number"])
        db.commit()
    except Exception:
        db.rollback()
        raise
    write_audit(db, actor_id=None, action="mock_exam_goethe_a2_import", details=f"plan={current['plan_id']}; filled=" + (",".join(f"MT{n}" for n in done) or "nothing"))
    return {"plan_id": current["plan_id"], "filled": done}
