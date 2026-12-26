"""Import of the ten Goethe B1 Modelltests of the owner's book "VIZU-Academy Vorbereitung zum Goethe B1" (2026-12-26) into the Modelltests 1–10 of
Vorbereitung → Goethe → B1 (the level and the empty Modelltests are created when they are missing).

Data: app/data/goethe_b1/vizu_b1_tests.json (+ images/, the two pictures of each Modelltest) — private server files, never a static folder. The JSON was
read from the book's PDF: texts, answer keys ("Lösungen") and transcripts, nothing added. Answer keys go to the question options (`is_correct`), the
transcripts to `ListeningContent.transcript` — sent to a student only in the result view of a finished attempt, never in the paper.

Mapping: every Lesen / Hören item is a single-choice (or Richtig / Falsch, Ja / Nein) question of 1 point, 30 + 30 per Modelltest. Lesen Teil 2 (two
press texts) is stored as two Teile so each text stands above its own questions. Schreiben = three writing tasks (word_limit = "circa … Wörter"),
Sprechen = three recorded tasks written for a student who speaks alone; both are graded by the AI (goethe_b1.py).

Rules: plan (read-only) → apply with the plan id. Only a DRAFT Modelltest without any attempt whose sections are all empty is filled; a test that already
has questions or tasks is never changed. Tests stay DRAFT (publishing needs the audio: scripts/goethe_b1_audio)."""

import hashlib
import json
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
from app.models.speaking_task import SpeakingTask
from app.models.teil import Teil
from app.models.writing_task import WritingTask
from app.services.mock_exam import goethe_b1 as goethe
from app.services.mock_exam import multilevel_service as ml

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "goethe_b1"
DATA_FILE = "vizu_b1_tests.json"
IMAGE_DIR = "images/mock-exams/goethe-b1"
NUMBERS = range(1, 11)
SECTIONS = ("LESEN", "HOEREN", "SCHREIBEN", "SPRECHEN")
TEIL_COUNTS = {"LESEN": 6, "HOEREN": 4, "SCHREIBEN": 3, "SPRECHEN": 3}
TITLES = {"LESEN": "Lesen", "HOEREN": "Hören", "SCHREIBEN": "Schreiben", "SPRECHEN": "Sprechen"}
# preparation / speaking / maximum recording seconds of the three Sprechen Teile
SPEAKING_SECONDS = {1: (60, 180, 300), 2: (600, 180, 360), 3: (30, 120, 180)}
AD_KEYS = "ABCDEFGHIJ"
NO_AD = "0"
SOLO = {
    1: "Einzelübung (KI-Bewertung): Sie sprechen allein. Machen Sie zu jedem Punkt einen Vorschlag, reagieren Sie selbst darauf wie Ihr Partner / Ihre "
       "Partnerin und einigen Sie sich am Ende auf einen Plan.",
    2: "Einzelübung (KI-Bewertung): Wählen Sie ein Thema, nennen Sie es am Anfang und sprechen Sie nacheinander zu allen fünf Folien (circa 3 Minuten).",
    3: "Einzelübung (KI-Bewertung): Geben Sie zum anderen Thema aus Teil 2 eine kurze Rückmeldung, als hätte Ihr Partner es präsentiert, stellen Sie eine "
       "Frage dazu und beantworten Sie dann selbst eine Frage zu Ihrer eigenen Präsentation.",
}


# ============================================================
# Data
# ============================================================


def load_doc(data_dir: Path = DATA_DIR) -> dict:
    doc = json.loads((data_dir / DATA_FILE).read_text(encoding="utf-8"))
    problems = validate(doc, data_dir)
    if problems:
        raise RuntimeError("vizu_b1_tests.json is invalid — nothing was changed: " + "; ".join(problems[:8]))
    return doc


def _check(problems: list[str], ok: bool, where: str) -> None:
    if not ok:
        problems.append(where)


def _lesen_items(lesen: dict) -> list[tuple[dict, tuple[str, ...]]]:
    """Every Lesen item in order with the answers its Teil allows."""
    out = [(i, ("Richtig", "Falsch")) for i in lesen["teil1"]["items"]]
    out += [(i, tuple("abc")) for text in lesen["teil2"]["texts"] for i in text["items"]]
    out += [(i, (*AD_KEYS, NO_AD)) for i in lesen["teil3"]["items"]]
    out += [(i, ("Ja", "Nein")) for i in lesen["teil4"]["items"]]
    out += [(i, tuple("abc")) for i in lesen["teil5"]["items"]]
    return out


def _hoeren_items(hoeren: dict) -> list[tuple[dict, tuple[str, ...]]]:
    out = []
    for text in hoeren["teil1"]["texts"]:
        out += [(text["rf"], ("Richtig", "Falsch")), (text["mc"], tuple("abc"))]
    out += [(i, tuple("abc")) for i in hoeren["teil2"]["items"]]
    out += [(i, ("Richtig", "Falsch")) for i in hoeren["teil3"]["items"]]
    out += [(i, tuple("abc")) for i in hoeren["teil4"]["items"]]
    return out


def validate(doc: dict, data_dir: Path = DATA_DIR) -> list[str]:
    """Structure, answer keys and picture files of the whole document (a list of problems, empty = fine)."""
    p: list[str] = []
    _check(p, doc.get("disclaimer") == goethe.DISCLAIMER and doc.get("credits") == goethe.CREDITS, "disclaimer / credits differ from goethe_b1.py")
    tests = doc.get("tests") or []
    _check(p, [t.get("number") for t in tests] == list(NUMBERS), "tests are not numbered 1..10")
    for t in tests:
        w = f"Modelltest {t.get('number')}"
        try:
            _check(p, bool(t["theme"]) and bool(t["audio"]), f"{w}: theme / audio missing")
            for section, items in (("Lesen", _lesen_items(t["lesen"])), ("Hören", _hoeren_items(t["hoeren"]))):
                _check(p, [i["nr"] for i, _ in items] == list(range(1, goethe.ITEMS + 1)), f"{w} {section}: item numbers")
                for item, allowed in items:
                    _check(p, item["answer"] in allowed, f"{w} {section} item {item['nr']}: answer")
                    if "options" in item:
                        _check(p, sorted(item["options"]) == list("abc") and all(item["options"].values()), f"{w} {section} item {item['nr']}: options")
            used = [i["answer"] for i in t["lesen"]["teil3"]["items"]]
            _check(p, len(set(used)) == len(used) and used.count(NO_AD) == 1 and t["lesen"]["teil3"]["example"]["answer"] not in used,
                   f"{w} Lesen Teil 3: every advert once, one 0, never the example")
            _check(p, [a["key"] for a in t["lesen"]["teil3"]["ads"]] == list(AD_KEYS), f"{w} Lesen Teil 3: adverts")
            _check(p, all(t["transcripts"][k]["text"] for k in ("teil2", "teil3", "teil4")) and len(t["transcripts"]["teil1"]) == 5, f"{w}: transcripts")
            _check(p, [len(t["schreiben"][f"teil{i}"].get("points") or []) for i in (1,)] == [3], f"{w} Schreiben Teil 1: three points")
            _check(p, [t["schreiben"][f"teil{i}"]["words"] for i in (1, 2, 3)] == [goethe.SCHREIBEN_WORDS[k] for k in "123"], f"{w} Schreiben: words")
            _check(p, len(t["sprechen"]["teil1"]["points"]) == 4 and [len(x["slides"]) for x in t["sprechen"]["teil2"]["topics"]] == [5, 5], f"{w} Sprechen")
            for name in (t["schreiben"]["picture"], t["sprechen"]["picture"]):
                _check(p, (data_dir / "images" / Path(name).name).is_file(), f"{w}: image {name} missing")
        except (KeyError, TypeError) as exc:
            p.append(f"{w}: {type(exc).__name__} {exc}")
    return p


# ============================================================
# Build (JSON → documents of one Modelltest)
# ============================================================


def _question(no: int, text: str, options: list[tuple[str, bool]], answer: str, kind: str = TYPE_SINGLE_CHOICE) -> dict:
    return {"no": no, "text": f"{no}. {text}", "kind": kind, "options": options, "key": answer}


def _abc(it: dict, prefix: str = "") -> dict:
    return _question(it["nr"], prefix + it["question"], [(it["options"][k], k == it["answer"]) for k in "abc"], it["answer"])


def _pair(it: dict, values: tuple[str, str], text: str) -> dict:
    return _question(it["nr"], text, [(v, v == it["answer"]) for v in values], it["answer"], TYPE_TRUE_FALSE)


def _join(*blocks: str) -> str:
    return "\n\n".join(b for b in blocks if b)


def _teil(title: str, instructions: str, questions: list[dict], **extra) -> dict:
    return {"title": title, "instructions": instructions, "questions": questions} | extra


def _lesen(doc: dict) -> list[dict]:
    t1, t2, t3, t4, t5 = (doc["lesen"][f"teil{i}"] for i in range(1, 6))
    teile = [_teil("Teil 1", t1["instructions"], [_pair(i, ("Richtig", "Falsch"), i["statement"]) for i in t1["items"]],
                   text=_join(t1["title"], *t1["paragraphs"], f"Beispiel\n0. {t1['example']['statement']}\nLösung: {t1['example']['answer']}"))]
    for n, text in enumerate(t2["texts"], start=1):
        teile.append(_teil(f"Teil 2 – Text {n}", text["instructions"], [_abc(i) for i in text["items"]],
                           text=_join(text["title"], *text["paragraphs"], text["source"])))
    ads = [f"{a['key']}) {a['text']}" for a in t3["ads"]]
    teile.append(_teil("Teil 3", t3["instructions"],
                       [_question(i["nr"], i["situation"], [(k, k == i["answer"]) for k in (*AD_KEYS, NO_AD)], i["answer"]) for i in t3["items"]],
                       text=_join(t3["intro"], f"Beispiel\n0. {t3['example']['situation']}\nLösung: {t3['example']['answer']}", *ads)))
    example = t4["example"]
    teile.append(_teil("Teil 4", t4["instructions"], [_pair(i, ("Ja", "Nein"), f"{i['person']}\n„{i['text']}“") for i in t4["items"]],
                       text=f"Beispiel 0 – {example['person']}\n„{example['text']}“\nLösung: {example['answer']}"))
    teile.append(_teil("Teil 5", t5["instructions"], [_abc(i) for i in t5["items"]], text=_join(t5["title"], *t5["paragraphs"])))
    return teile


def _hoeren(doc: dict) -> list[dict]:
    t1, t2, t3, t4 = (doc["hoeren"][f"teil{i}"] for i in range(1, 5))
    tr = doc["transcripts"]
    one = []
    for text in t1["texts"]:
        label = f"Text {text['nr']}: "
        one += [_pair(text["rf"], ("Richtig", "Falsch"), label + text["rf"]["statement"]), _abc(text["mc"], label)]
    speakers = t4["speakers"]
    return [
        _teil("Teil 1", f"Sie hören jeden Text zweimal. {t1['instructions']}", one,
              transcript=_join(*(f"Text {x['nr']}. {x['intro']}\n{x['text']}" for x in tr["teil1"]))),
        _teil("Teil 2", f"Sie hören den Text einmal. {t2['instructions']}", [_abc(i) for i in t2["items"]],
              transcript=f"{tr['teil2']['intro']}\n{tr['teil2']['text']}"),
        _teil("Teil 3", f"Sie hören das Gespräch einmal. {t3['instructions']}", [_pair(i, ("Richtig", "Falsch"), i["statement"]) for i in t3["items"]],
              transcript=f"{tr['teil3']['intro']}\n{tr['teil3']['text']}"),
        _teil("Teil 4", f"Sie hören die Diskussion zweimal. {t4['instructions']}",
              [_question(i["nr"], i["statement"], [(speakers[k], k == i["answer"]) for k in "abc"], i["answer"]) for i in t4["items"]],
              transcript=f"{tr['teil4']['intro']}\n{tr['teil4']['text']}"),
    ]


def _schreiben(doc: dict, image_url) -> list[dict]:
    t1, t2, t3 = (doc["schreiben"][f"teil{i}"] for i in (1, 2, 3))
    texts = [
        _join(t1["situation"], t1["task"], "\n".join(f"– {p}" for p in t1["points"])),
        _join(t2["intro"], f"{t2['author']} schreibt:\n„{t2['opinion']}“", t2["task"]),
        _join(t3["situation"], t3["task"]),
    ]
    out = []
    for (key, title), task, text in zip(goethe.SCHREIBEN_TASKS, (t1, t2, t3), texts):
        out.append(_teil(title, f"Arbeitszeit: {task['minutes']} Minuten", [], text=text, words=goethe.SCHREIBEN_WORDS[key],
                         image=image_url(doc["schreiben"]["picture"]) if key == "1" else None))
    return out


def _sprechen(doc: dict, image_url) -> list[dict]:
    t1, t2, t3 = (doc["sprechen"][f"teil{i}"] for i in (1, 2, 3))
    topics = [_join(f"Thema {x['nr']}: {x['title']}", "\n".join(f"Folie {s['nr']}: {s['title']} – {s['text']}" for s in x["slides"])) for x in t2["topics"]]
    texts = [
        _join(t1["instructions"], "\n".join(f"– {p}" for p in t1["points"]), SOLO[1]),
        _join(t2["instructions"], *topics, SOLO[2]),
        _join(t3["instructions"], "\n".join(f"Thema {x['nr']}: {x['title']}" for x in t2["topics"]), SOLO[3]),
    ]
    minutes = ("circa 3 Minuten", "circa 3 Minuten", "circa 2 Minuten")
    return [_teil(title, instructions, [], text=text, image=image_url(doc["sprechen"]["picture"]) if key == "1" else None)
            for (key, title), instructions, text in zip(goethe.SPRECHEN_TASKS, minutes, texts)]


def build(doc: dict, image_url=lambda name: name) -> dict[str, dict]:
    """One test of the JSON → {section: Kompetenz document}; `image_url(name)` gives the public path of a picture."""
    teile = {"LESEN": _lesen(doc), "HOEREN": _hoeren(doc), "SCHREIBEN": _schreiben(doc, image_url), "SPRECHEN": _sprechen(doc, image_url)}
    return {t: {"type": t, "title": TITLES[t], "total_points": goethe.POINTS_MAX[t], "duration_minutes": goethe.DEFAULT_MINUTES[t], "teile": teile[t]} for t in SECTIONS}


# ============================================================
# Plan / apply
# ============================================================


def _level(db: Session) -> MockExamLevel | None:
    ids = goethe.level_ids(db)
    if len(ids) > 1:
        raise RuntimeError(f"expected at most one Goethe B1 level, found {len(ids)} — nothing was changed")
    return db.get(MockExamLevel, ids[0]) if ids else None


def _tests(db: Session, level: MockExamLevel | None) -> dict[int, ModelTest]:
    if level is None:
        return {}
    rows = list(db.scalars(select(ModelTest).where(ModelTest.level_id == level.id, ModelTest.status != "ARCHIVED")))
    out = {t.sort_order: t for t in rows}
    if len(out) != len(rows):
        raise RuntimeError("two Goethe B1 Modelltests have the same number — nothing was changed")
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
        n = t["number"]
        test = tests.get(n)
        item = {"number": n, "theme": t["theme"], "audio": t["audio"], "doc_sha256": hashlib.sha256(json.dumps(t, sort_keys=True, ensure_ascii=False).encode()).hexdigest(),
                "questions": {"LESEN": goethe.ITEMS, "HOEREN": goethe.ITEMS}}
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
        question = MockQuestion(reading_content_id=reading_id, listening_content_id=listening_id, question_type=q["kind"], question_text=q["text"], points=1,
                                sort_order=i, answer_key=q["key"])
        db.add(question)
        db.flush()
        for j, (text, correct) in enumerate(q["options"], start=1):
            db.add(MockQuestionOption(question_id=question.id, option_text=text, is_correct=correct, sort_order=j))
        if sum(correct for _, correct in q["options"]) != 1:
            raise RuntimeError(f"question {q['no']} has not exactly one key — nothing was changed")


def _add_content(db: Session, teil: Teil, section: str, t: dict) -> None:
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
        lc.transcript = t["transcript"]
        db.flush()
        _add_questions(db, t, listening_id=lc.id)
    elif section == "SCHREIBEN":
        db.add(WritingTask(teil_id=teil.id, task_text=t["text"], word_limit=t["words"], points=0, image_url=t["image"]))
    else:
        preparation, speaking, maximum = SPEAKING_SECONDS[teil.sort_order]
        db.add(SpeakingTask(teil_id=teil.id, task_text=t["text"], image_url=t["image"], preparation_time_seconds=preparation,
                            speaking_time_seconds=speaking, max_recording_duration_seconds=maximum))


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
            teil.title, teil.instructions, teil.description = t["title"], t["instructions"], None
            teil.points, teil.sort_order = len(t["questions"]), number
            db.flush()
            _add_content(db, teil, section, t)
            db.flush()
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
    docs = {t["number"]: t for t in load_doc(data_dir)["tests"]}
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
    write_audit(db, actor_id=None, action="mock_exam_goethe_b1_import", details=f"plan={current['plan_id']}; filled=" + (",".join(f"MT{n}" for n in done) or "nothing"))
    return {"plan_id": current["plan_id"], "filled": done}
