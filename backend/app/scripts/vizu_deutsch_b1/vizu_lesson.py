"""Builds a B1 lesson that has no book pages (17-20): the same competencies as the book lessons, every item with source "vizu".
The topic and the grammar point come from the book's table of contents; texts, questions and keys are VIZU's own, so Lesen / Hören
are held until an admin has verified the keys, and the import leaves these lessons as drafts. A Hören task carries the script as its
transcript: the audio is recorded from it and uploaded in the admin panel."""

from . import base, intro_html, key_meta, summary_html, vocab_match_sets

NOTE = "Von VIZU nach dem Inhaltsverzeichnis erstellt (keine Buchseiten) — vor dem Veröffentlichen prüfen."


def build(lesson: int, spec: dict) -> list[dict]:
    topic, grammar = spec["topic"], spec["grammar"]
    words = [{"word": w, **({"article": a} if a else {}), "translation": u, "example": e, "group": topic} for a, w, u, e in spec["words"]]
    intro = intro_html(lesson, topic, grammar, spec["goals"], spec["can_do"]) + "<p>Dars materiallari VIZU Academy tomonidan kurs mundarijasi asosida tayyorlangan.</p>"

    def item(skill, n, title, **extra):
        return base(lesson, skill, n, title, source="vizu", **extra)

    items = [
        item("kompetenz", 1, f"Einführung: B1 {lesson}. Unterricht", competency="EINFUEHRUNG", html=intro),
        item("frage", 1, f"Frage des Themas: {spec['question']}", prompt=spec["question"], questions=spec["starters"], min_duration=45,
             max_duration=180),
        item("grammatik", 1, f"Grammatik: {grammar}", rules=[{"title": grammar, "html": spec["grammar_html"]}], exercises=spec["grammar_sets"],
             metadata={"note": NOTE}),
    ]
    for n, (title, instruction, passages, questions) in enumerate(spec["lesen"], start=1):
        items.append(item("lesen", n, title, instruction=instruction, passages=passages, questions=questions,
                          max_score=sum(q["points"] for q in questions), metadata=key_meta("vizu", NOTE)))
    for n, (title, instruction, script, questions) in enumerate(spec["hoeren"], start=1):
        items.append(item("hoeren", n, title, instruction=instruction, transcript=script, questions=questions,
                          max_score=sum(q["points"] for q in questions),
                          metadata=key_meta("vizu", "Audio nach dem Skript (Transkript) aufnehmen, im Admin-Bereich hochladen und Lösung prüfen.")))
    for n, task in enumerate(spec["schreiben"], start=1):
        items.append(item("schreiben", n, f"Schreiben Teil {n}: {task.pop('name')}", **task))
    for n, task in enumerate(spec["sprechen"], start=1):
        items.append(item("sprechen", n, f"Sprechen Teil {n}: {task.pop('name')}", **task))
    items += [
        item("wortschatz", 1, f"Wortschatz: {topic}", words=words, exercises=vocab_match_sets(words), auto_practice=False,
             metadata={"note": NOTE}),
        item("schreiben", 6, "Wortschatz-Aufgabe: 5 Wörter — eigene Sätze", task_type="other",
             prompt=f"Wählen Sie 5 Wörter oder Ausdrücke aus der Liste und schreiben Sie je einen eigenen Satz zum Thema „{topic}“.\n\n"
                    + "\n".join(f"{i}. {(a + ' ') if a else ''}{w}" for i, (a, w, _, _) in enumerate(spec["words"], start=1)),
             min_words=30, max_words=200, time_limit=15),
        item("uebungen", 1, f"Übungen: B1 {lesson}. Unterricht", exercises=spec["practice"]),
        item("yakuniy", 1, f"Abschlusstest: B1 {lesson}. Unterricht", instruction=f"Abschlusstest: {grammar}, Lesen und Wortschatz.",
             questions=spec["final"]),
        item("kompetenz", 2, f"Zusammenfassung: B1 {lesson}. Unterricht", competency="ZUSAMMENFASSUNG",
             html=summary_html(lesson, spec["summary"])),
    ]
    return items


def email(name: str, prompt: str, audience: str, words: tuple[int, int] = (60, 130), minutes: int = 20, kind: str = "email") -> dict:
    return {"name": name, "task_type": kind, "prompt": prompt, "audience": audience, "min_words": words[0], "max_words": words[1],
            "time_limit": minutes}


def planning(name: str, topic: str, prompt: str, points: list[str]) -> dict:
    return {"name": name, "topic": topic, "prompt": prompt, "questions": points, "response_type": "dialog", "min_duration": 90,
            "max_duration": 180, "speech_goal": "Vorschläge machen, reagieren, gemeinsam entscheiden."}


def presentation(name: str, topic: str, title: str, home: str) -> dict:
    prompt = (f"Sie sollen Ihren Zuhörern ein aktuelles Thema präsentieren: {title}\nFolie 1: Stellen Sie das Thema vor und erklären Sie Inhalt "
              "und Struktur.\nFolie 2: Berichten Sie von Ihrer Situation oder einem Erlebnis.\n"
              f"Folie 3: Berichten Sie von der Situation in Ihrem Heimatland ({home}) und geben Sie Beispiele.\nFolie 4: Nennen Sie Vor- und "
              "Nachteile und Ihre Meinung, mit Beispielen.\nFolie 5: Beenden Sie die Präsentation und bedanken Sie sich bei den Zuhörern.")
    return {"name": name, "topic": topic, "prompt": prompt, "questions": ["Thema", "Erfahrungen", "Heimatland", "Vor- und Nachteile", "Abschluss"],
            "response_type": "monolog", "preparation_time": 300, "min_duration": 120, "max_duration": 180,
            "speech_goal": "Präsentation mit fünf Folien."}
