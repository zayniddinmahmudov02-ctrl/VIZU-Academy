"""Wiederholung 1-6 of the B1 book (the test pages after lessons 3, 6, 9, 12, 15, 18) — a small section of its own.

On the site the section is the "Wiederholung" competency of lessons 3 / 6 / 9 / 12 / 15 / 18 (stored in the UEBUNGEN slot): the graded parts — Grammatik 1 / 2 (A-D), Wortschatz A / B,
Lesen, Hören — as exercise sets of one "uebungen" item, the Hören audio (B1-T<n>.mp3) as an audio resource of that competency. The two free-answer parts (Schreiben, Sprechen) have
no key: they are ordinary writing / speaking tasks of the lesson, titled "Wiederholung <n> · …". The book's Abschluss-Wiederholung (pp. 546-559) is not imported.

Keys: kalit "Takrorlash testlari" (Wiederholung <n>, answers by number); free answers are not graded."""

from . import RECORDER_CAP_SECONDS, base, exercise, mc, text_gap, tf

LESSON_OF = {1: 3, 2: 6, 3: 9, 4: 12, 5: 15, 6: 18}


def audio_file(n: int) -> str:
    return f"B1-T{n}.mp3"


def audio_resources(n: int) -> list[tuple]:
    """(file, competency, title, description) of the audio resource of Wiederholung n."""
    return [(audio_file(n), "UEBUNGEN", f"Wiederholung {n} · Hören (B1-T{n})", f"Audio zum Hörtest der Wiederholung {n} (Buch).")]


def uz(*answers: str) -> list[str]:
    """Uzbek answers: every apostrophe spelling (' ‘ ʻ ’ `) is accepted."""
    out: list[str] = []
    for a in answers:
        for v in (a, a.replace("'", "\u2018"), a.replace("'", "\u02bb"), a.replace("'", "\u2019"), a.replace("'", "`")):
            if v not in out:
                out.append(v)
    return out


def de(*answers: str) -> list[str]:
    """German noun answers: with or without the article."""
    out: list[str] = []
    for a in answers:
        for v in (a, a.split(" ", 1)[1] if a.split(" ", 1)[0] in ("der", "die", "das") else a):
            if v not in out:
                out.append(v)
    return out


def sentence(*answers: str) -> list[str]:
    """Whole-sentence answers: also accepted without the commas."""
    out: list[str] = []
    for a in answers:
        for v in (a, a.replace(",", "")):
            if v not in out:
                out.append(v)
    return out


def mc_set(title: str, rows, instruction: str | None = None) -> dict:
    return exercise(title, [mc(q, o, a) for q, o, a in rows], instruction=instruction)


def tf_set(title: str, statements, instruction: str) -> dict:
    return exercise(title, [tf(s, v) for s, v in statements], instruction=instruction)


def gap_set(title: str, rows, question: str, instruction: str | None = None) -> dict:
    return exercise(title, [text_gap(s, a, question=question) for s, a in rows], instruction=instruction)


def assemble(n: int, sets: list[dict], pages: str, schreiben: dict, sprechen: dict) -> list[dict]:
    """The three items of Wiederholung n: the graded test (uebungen) + the free Schreiben / Sprechen parts (numbered after the lesson's own tasks)."""
    lesson = LESSON_OF[n]
    key = f"Kalit „Takrorlash testlari“ (Wiederholung {n})"
    uebungen = base(lesson, "uebungen", 1, f"Wiederholung {n} · Test (Lektion {lesson - 2}–{lesson})", page=pages, exercises=sets, metadata={"wiederholung": n, "key_source": key})
    write = base(lesson, "schreiben", 3, f"Wiederholung {n} · Schreiben: {schreiben['title']}", page=schreiben["page"], task_type=schreiben.get("task_type", "email"),
                 prompt=schreiben["prompt"], audience=schreiben["audience"], metadata={"key_source": key + ": erkin javob", "wiederholung": n})
    speak = base(lesson, "sprechen", 3, f"Wiederholung {n} · Sprechen: Karten A, B, C", page=sprechen["page"], topic=f"Wiederholung {n} · Sprechen",
                 prompt="Wählen Sie eine Karte und sprechen Sie. / Kartani tanlab gapiring.", questions=sprechen["cards"], response_type="dialog", min_duration=0,
                 max_duration=RECORDER_CAP_SECONDS, metadata={"key_source": key + ": erkin javob", "wiederholung": n})
    return [uebungen, write, speak]


# ---------- Wiederholung 1 (pp. 64-71; Lektion 1-3) ----------

_W1_TEXT = (
    "Kochen statt bestellen\n\nFrüher hat Jana fast jeden Abend Essen bestellt, weil sie nach der Arbeit müde war.\n\n"
    "Seit drei Monaten kocht sie selbst. Am Sonntag plant sie die Gerichte für die Woche, um Zeit zu sparen.\n\n"
    "Sie kauft auf dem Markt ein, denn dort ist das Gemüse frisch.\n\nJetzt gibt sie weniger Geld aus und fühlt sich fitter. Nur freitags bestellt sie noch Pizza."
)


def _w1() -> list[dict]:
    sets = [
        mc_set("Grammatik 1 · A. Kreuzen Sie an. (Kausalsätze)", [
            ("Ich gehe joggen, ___ ich fit bleiben will.", ["weil", "deshalb", "denn"], "A"), ("Er ist müde, ___ er hat schlecht geschlafen.", ["weil", "denn", "da"], "B"),
            ("Es regnet, ___ bleiben wir zu Hause.", ["denn", "weil", "deshalb"], "C"), ("___ des Wetters fällt das Spiel aus.", ["Weil", "Aufgrund", "Da"], "B"),
            ("___ ich kein Auto habe, fahre ich Bus.", ["Denn", "Deswegen", "Da"], "C")]),
        gap_set("Grammatik 1 · B. Ergänzen Sie: weil, denn, deshalb.", [
            ("Ich lerne Deutsch, ___ ich in Berlin studieren möchte.", ["weil"]), ("Sie kocht selbst, ___ das ist gesünder.", ["denn"]),
            ("Mein Handy ist kaputt, ___ rufe ich nicht an.", ["deshalb"]), ("Wir feiern, ___ Anna Geburtstag hat.", ["weil"]), ("Er hat Hunger, ___ macht er sich ein Brot.", ["deshalb"])],
                "Ergänzen Sie: weil, denn oder deshalb."),
        mc_set("Grammatik 2 · C. damit oder um … zu? (Finalsätze und Infinitiv mit zu)", [
            ("Ich spare Geld, ___ ein Auto zu kaufen.", ["um", "damit", "ohne"], "A"), ("Er spricht laut, ___ alle ihn hören.", ["um", "damit", "statt"], "B"),
            ("Sie geht, ___ sich zu verabschieden.", ["damit", "ohne", "dass"], "B"), ("___ zu lernen, spielt er am Handy.", ["Ohne", "Um", "Statt"], "C"),
            ("Ich versuche, gesund ___ essen.", ["um", "zu", "damit"], "B")]),
        gap_set("Grammatik 2 · D. Verbinden Sie.", [
            ("Ich mache Sport. Ich will gesund bleiben. (um … zu) → ___", sentence("Ich mache Sport, um gesund zu bleiben")),
            ("Die Eltern arbeiten. Die Kinder sollen studieren können. (damit) → ___", sentence("Die Eltern arbeiten, damit die Kinder studieren können")),
            ("Ich habe vor: Ich lerne Spanisch. → Ich habe vor, ___", ["Spanisch zu lernen"]),
            ("Er isst. Er sitzt nicht. (ohne … zu) → ___", sentence("Er isst, ohne zu sitzen"))],
                "Verbinden Sie die Sätze.", None),
        gap_set("Wortschatz · A. Auf Usbekisch", [
            ("die Freizeit – ___", uz("bo'sh vaqt")), ("sich erholen – ___", ["dam olmoq"]), ("das Ziel – ___", ["maqsad"]), ("erreichen – ___", ["erishmoq"]),
            ("die Ernährung – ___", ["ovqatlanish"]), ("abnehmen – ___", ["ozmoq"])], "Übersetzen Sie. / O'zbek tiliga tarjima qiling."),
        gap_set("Wortschatz · B. Auf Deutsch", [
            ("orzu – ___", de("der Traum")), ("qiziqish, mashg'ulot – ___", de("das Hobby")), ("kelajak – ___", de("die Zukunft")), ("sabzavot – ___", de("das Gemüse")),
            ("odat – ___", de("die Gewohnheit")), ("sog'liq – ___", de("die Gesundheit"))], "Übersetzen Sie. / Nemis tiliga tarjima qiling (otlarni artikli bilan)."),
        tf_set("Lesen · Kochen statt bestellen", [("Jana hat früher oft Essen bestellt.", True), ("Sie plant das Essen am Montag.", False), ("Sie kauft auf dem Markt ein.", True),
                                                   ("Sie braucht jetzt mehr Geld als früher.", False), ("Sie bestellt nie mehr Pizza.", False)],
               "Lesen Sie den Text. Richtig oder falsch? / Matnni o'qing.\n\n" + _W1_TEXT),
        mc_set("Hören · Lena klettert (B1-T1.mp3)", [
            ("Wie oft klettert Lena?", ["einmal pro Woche", "zweimal pro Woche", "jeden Tag"], "B"), ("Warum klettert sie?", ["Sie braucht Bewegung.", "Ihr Freund klettert.", "Es ist billig."], "A"),
            ("Was bezahlt sie im Monat?", ["13 Euro", "20 Euro", "30 Euro"], "C"), ("Wo will sie im Sommer klettern?", ["in der Halle", "in den Bergen", "im Büro"], "B"),
            ("Wann macht sie einen Kurs?", ["im Juni", "im März", "im August"], "A")],
               "Hören Sie zu und kreuzen Sie an. / Tinglang va belgilang (audio yuqorida: B1-T1)."),
    ]
    schreiben = {"title": "E-Mail an einen Freund", "page": 70, "audience": "E-Mail an einen Freund, der gesünder leben möchte.", "task_type": "email",
                 "prompt": "Schreiben Sie ca. 80 Wörter. / Taxminan 80 ta so'z yozing.\n\nE-Mail an einen Freund\nIhr Freund möchte gesünder leben und bittet Sie um Rat.\n\nPunkte:\n"
                           "• Was machen Sie selbst für Ihre Gesundheit?\n• Was raten Sie ihm beim Essen? Begründen Sie.\n• Schlagen Sie eine gemeinsame Aktivität vor."}
    sprechen = {"page": 71, "cards": ["Karte A · Freizeit: Was machen Sie am Wochenende? Was war früher Ihr Hobby? Warum ist Freizeit wichtig?",
                                      "Karte B · Ziele: Was möchten Sie in fünf Jahren erreichen? Wozu lernen Sie Deutsch?",
                                      "Karte C · Essen: Was kochen Sie gern? Fast Food: Ja oder nein? Warum?"]}
    return assemble(1, sets, "65-69", schreiben, sprechen)


_BUILDERS = {1: _w1}


def items(n: int) -> list[dict]:
    return _BUILDERS[n]()
