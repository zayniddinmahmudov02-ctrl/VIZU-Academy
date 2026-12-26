"""Brings lesson titles / descriptions up to the contents pages of the owner's new books (VIZU-Deutsch A1 / A2 / B2 / C1, 2026-12).

    python -m app.scripts.book_lesson_titles plan [--level A1|A2|B2|C1] [--reverse]
    python -m app.scripts.book_lesson_titles apply --confirm <plan id> [--level A1|A2|B2|C1] [--reverse]

Only `lessons.title` / `lessons.description`: no ids, numbers, content or progress. A row is changed only while it still holds the old value
listed here (a text edited in the admin since then is left alone and reported). `--reverse` puts the old values back (`--level` limits it to one level). `plan` is read-only;
`apply` writes one audit log entry."""

import argparse
import hashlib
import json

from app.core.audit import write_audit
from app.db.session import SessionLocal
from app.services.lms import structure

AUDIT_ACTION = "book_lesson_titles"

# (level, lesson number, column, old, new)
CHANGES = [
    ("A1", 5, "title", "Warum stellt man in Deutschland die Uhr um?", "Mein Tagesablauf"),
    ("A1", 5, "description", "Thema: Warum stellt man in Deutschland die Uhr um? · Grammatik: Ja/Nein-Fragen · W-Fragen · Die Uhrzeiten",
     "Thema: Mein Tagesablauf · Grammatik: Fragesätze und Uhrzeiten"),
    ("A1", 6, "title", "Was essen die Deutschen?", "Essen und Trinken"),
    ("A1", 6, "description", "Thema: Was essen die Deutschen? · Grammatik: Modalverben · nicht und kein", "Thema: Essen und Trinken · Grammatik: Modalverben · nicht und kein"),
    ("A1", 13, "title", "Termine und Alltag in Deutschland", "Termine und Alltag"),
    ("A1", 13, "description", "Thema: Termine und Alltag in Deutschland · Grammatik: Modalverben im Präteritum", "Thema: Termine und Alltag · Grammatik: Modalverben im Präteritum"),
    ("A2", 14, "description", "Wiederholung — im Buch (Inhaltsverzeichnis) ohne eigene Seiten.", "Thema: Wiederholung · Grammatik: Alle grammatischen Themen"),
]

# B2 had placeholder titles and no descriptions: (production title, title, grammar) per lesson, from the contents pages of the B2 book
B2 = [
    ("Wiederholung B1", "Zeit und Lebensplanung",
     "Zeitformen der Verben – Aktiv (Präsens, Präteritum, Perfekt, Plusquamperfekt, Futur I, Futur II)"),
    ("Wissenschaft", "Persönlichkeit und soziale Beziehungen",
     "Modalverben – Präsens, Präteritum und Perfekt"),
    ("Forschung", "Wünsche, Ziele und Perspektiven",
     "Konjunktiv II – Wünsche, Vorstellungen und Höflichkeit"),
    ("Digitalisierung", "Bedingungen und Möglichkeiten",
     "Irreale Bedingungen – Konditionalsätze (wenn, falls, sofern)"),
    ("Globalisierung", "Vorgänge und Prozesse beschreiben",
     "Passiv I – Vorgangspassiv und Zustandspassiv"),
    ("Arbeitswelt", "Maßnahmen, Regeln und Anweisungen",
     "Passiv II – Passiv mit Modalverben"),
    ("Migration", "Allgemeine Aussagen und Alternativen",
     "Passiv-Alternativen – man, sich lassen, sein + zu + Infinitiv"),
    ("Integration", "Informationen wiedergeben",
     "Indirekte Rede – Konjunktiv I"),
    ("Recht", "Meinungen und Aussagen aus zweiter Hand",
     "Indirekte Rede – Konjunktiv I und II"),
    ("Medizin", "Fragen und Berichte",
     "Indirekte Fragesätze (ob, wann, wo, warum …)"),
    ("Psychologie", "Personen und Dinge genauer beschreiben",
     "Relativsätze – Erweiterte Relativsätze"),
    ("Klimawandel", "Orts- und Sachbezüge",
     "Relativsätze mit Präpositionen"),
    ("Nachhaltigkeit", "Eigenschaften und Zustände differenziert darstellen",
     "Partizip I und II als Adjektive"),
    ("Innovation", "Komplexe Beschreibungen und Zusammenhänge",
     "Erweiterte Partizipialattribute"),
    ("Literatur", "Personen, Dinge und Situationen charakterisieren",
     "Adjektivdeklination – Nominativ, Akkusativ und Dativ"),
    ("Philosophie", "Umweltschutz und Nachhaltigkeit",
     "Adjektivsteigerung und Vergleichssätze"),
    ("Kunst", "Digitalisierung und neue Technologien",
     "Präpositionen mit Genitiv"),
    ("Debatte", "Elektroautos und nachhaltige Mobilität",
     "Präpositionen mit festem Kasus"),
    ("Analyse", "Reisen, Tourismus und interkulturelle Erfahrungen",
     "Verben mit Präpositionen"),
    ("Bericht", "Sport, Freizeit und Hobbys",
     "Pronominaladverbien – wo(r)- und da(r)-Komposita"),
    ("Zusammenfassung", "Geld, Finanzen und Vorsorge",
     "Nominalisierung und Verbalisierung"),
    ("Erörterung", "Innovation, Wissenschaft und Forschung",
     "Nomen-Verb-Verbindungen und Funktionsverbgefüge"),
    ("Statistik", "Zukunft, Technik und Künstliche Intelligenz",
     "Infinitivkonstruktionen mit zu"),
    ("Grafikbeschreibung", "Ziele, Projekte und Vorhaben",
     "Infinitivkonstruktionen – um … zu, ohne … zu, statt … zu"),
    ("Interview", "Ehrenamt, Engagement und Verantwortung",
     "Finalsätze – damit und um … zu"),
    ("Projektarbeit", "Recht, Werte und Gerechtigkeit",
     "Konsekutivsätze – sodass und so … dass"),
    ("Präsentation", "Migration, Integration und Vielfalt",
     "Konzessivsätze – obwohl, trotzdem, dennoch"),
    ("Diskussion", "Natur, Klima und Ressourcen",
     "Temporalsätze – während, bevor, nachdem, solange"),
    ("Argumentation", "Aktuelle Themen und Diskussionen",
     "Konditionalsätze und Kausalsätze – wenn, falls, sofern, weil, da"),
    ("Prüfungsvorbereitung", "Bilanz, Wiederholung und Prüfungsvorbereitung",
     "Komplexe Satzverbindungen und Konnektoren – B2-Grammatik-Review"),
]
for _number, (_old, _title, _grammar) in enumerate(B2, 1):
    CHANGES += [("B2", _number, "title", _old, _title),
                ("B2", _number, "description", None, f"Thema: {_title} · Grammatik: {_grammar}")]

# C1 had placeholder titles and no descriptions: (old title, book title, book grammar topic) of lessons 1..22
C1_BOOK = [
    ("Akademisches Schreiben", "Sprache und Identität", "Nominalisierung und Verbalisierung"),
    ("Wissenschaftliche Sprache", "Arbeitswelt im Wandel", "Passiv und Passiversatzformen"),
    ("Fachtexte", "Lebenslanges Lernen", "Alternative Modalverben"),
    ("Diskussion", "Digitalisierung und künstliche Intelligenz", "Konjunktiv II"),
    ("Debatte", "Medien und Meinungsbildung", "Indirekte Rede, Konjunktiv I"),
    ("Analyse", "Gesundheit und Stress", "Modalverben in subjektiver Bedeutung"),
    ("Interpretation", "Klima und Energie", "Hochstufige Konnektoren"),
    ("Literatur", "Stadt und Wohnen", "Komplexe Satzverbindungen"),
    ("Politik", "Migration und Integration", "Erweiterte Relativsätze"),
    ("Wirtschaft", "Wissenschaft und Forschung", "Nomen-Verb-Verbindungen"),
    ("Recht", "Wirtschaft und Globalisierung", "Eine überzeugende Antwort aufbauen"),
    ("Philosophie", "Konsum und Werbung", "Partizipialattribute"),
    ("Ethik", "Psychologie und Glück", "Modalpartikeln"),
    ("Kultur", "Kunst und Kultur", "Adjektive mit Präpositionen"),
    ("Medien", "Mobilität der Zukunft", "Futur I und II, Vermutungen"),
    ("Rhetorik", "Gesellschaft und Ehrenamt", "Präpositionen mit Genitiv"),
    ("Vortrag", "Generationen und Familie", "als ob, je … desto"),
    ("Forschung", "Politik und Demokratie", "Verweiswörter und Textkohärenz"),
    ("Projekt", "Ethik und Verantwortung", "Konditionale Angaben: sofern, falls"),
    ("Zusammenfassung", "Ernährung und Nachhaltigkeit", "Wortbildung: Präfixe und Suffixe"),
    ("Argumentation", "Interkulturelle Kommunikation", "Register und Stilebenen"),
    ("Prüfungsvorbereitung", "Prüfungstraining C1", "Wiederholung wichtiger Strukturen"),
]
CHANGES += [("C1", number, "title", old, new) for number, (old, new, _) in enumerate(C1_BOOK, 1)]
CHANGES += [("C1", number, "description", None, f"Thema: {title} · Grammatik: {grammar}") for number, (_, title, grammar) in enumerate(C1_BOOK, 1)]


def _lessons(db, level: str) -> dict:
    course = structure.level_course(db, level)
    module = structure.main_module(db, course) if course else None
    return {lesson.number: lesson for lesson in structure.level_lessons(db, module)} if module else {}


def build_plan(db, reverse: bool = False, only: str | None = None) -> dict:
    todo, done, other = [], [], []
    lessons: dict[str, dict] = {}
    for level, number, column, old, new in CHANGES:
        if only and level != only:
            continue
        if reverse:
            old, new = new, old
        if level not in lessons:
            lessons[level] = _lessons(db, level)
        lesson = lessons[level].get(number)
        row = {"level": level, "number": number, "column": column, "old": old, "new": new}
        if lesson is None:
            other.append({**row, "found": None})
            continue
        found = getattr(lesson, column)
        if found == old:
            todo.append({**row, "lesson_id": str(lesson.id), "lesson": lesson})
        elif found == new:
            done.append(row)
        else:
            other.append({**row, "found": found})
    key = json.dumps([[t["lesson_id"], t["column"], t["old"], t["new"]] for t in todo], ensure_ascii=False)
    return {"id": hashlib.sha256(key.encode()).hexdigest()[:12], "todo": todo, "done": done, "other": other}


def print_plan(plan: dict) -> None:
    print(f"plan {plan['id']}: {len(plan['todo'])} change(s), {len(plan['done'])} already in place, {len(plan['other'])} left alone")
    for t in plan["todo"]:
        print(f"  {t['level']} {t['number']:>2} {t['column']}: {t['old']!r} -> {t['new']!r}")
    for o in plan["other"]:
        print(f"  left alone {o['level']} {o['number']} {o['column']}: now {o['found']!r}")


def apply(db, plan: dict) -> None:
    for t in plan["todo"]:
        setattr(t["lesson"], t["column"], t["new"])
    db.commit()
    write_audit(db, None, AUDIT_ACTION, details=f"plan {plan['id']}: {len(plan['todo'])} lesson title / description change(s)")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=("plan", "apply"))
    ap.add_argument("--confirm")
    ap.add_argument("--reverse", action="store_true")
    ap.add_argument("--level", choices=("A1", "A2", "B2", "C1"))
    args = ap.parse_args()
    db = SessionLocal()
    try:
        plan = build_plan(db, args.reverse, args.level)
        print_plan(plan)
        if args.stage == "apply":
            if args.confirm != plan["id"]:
                raise SystemExit("--confirm must be the plan id printed by `plan` (the data changed if it differs) - nothing written")
            apply(db, plan)
            print("applied")
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
