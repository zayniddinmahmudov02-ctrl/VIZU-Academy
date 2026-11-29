"""B1 20. Unterricht — Recht und Regeln im Alltag — Grammatik: laut, nach, zufolge (VIZU, no book pages: see vizu_lesson.py).
The last lesson of the course: it also serves as exam preparation."""

from . import exercise, gap, html_table, match, mc, multi, order, tf
from .vizu_lesson import build, email, planning, presentation

L = 20
LESSON_TITLE = "Recht und Regeln im Alltag"
LESSON_DESCRIPTION = "Thema: Recht und Regeln im Alltag · Grammatik: Präpositionen laut, nach, zufolge"
AUDIO: dict = {}

GRAMMAR_HTML = (
    "<h3>laut – nach – zufolge</h3><p>Mit diesen Präpositionen nennt man die <strong>Quelle</strong> einer Information. Sie stehen mit dem "
    "<strong>Dativ</strong>.</p>"
    + html_table(["Präposition", "Stellung", "Beispiel"], [
        ["laut", "vor dem Nomen", "Laut dem Gesetz muss man einen Helm tragen. / Laut Hausordnung ist Ruhe ab 22 Uhr."],
        ["nach", "vor oder nach dem Nomen", "Nach Angaben der Polizei … / Meiner Meinung nach ist die Regel sinnvoll."],
        ["zufolge", "nach dem Nomen", "Dem Bericht zufolge gab es weniger Unfälle."]])
    + "<ul><li>Ohne Artikel ist „laut“ sehr häufig: laut Vertrag, laut Polizei, laut Fahrplan.</li>"
    "<li>„zufolge“ steht in diesem Gebrauch <strong>hinter</strong> dem Nomen: einer Studie zufolge.</li>"
    "<li>„nach“ hinter dem Nomen: meiner Ansicht nach, dem Gesetz nach.</li></ul>"
)


def _dativ(n: int, sentence: str, answers: list[str], options: list[str]) -> dict:
    return gap(f"{n}. Welche Form ist richtig?", sentence.replace("___", "[[1]]", 1), {"1": {"accepted": answers, "options": options}},
               explanation=answers[0])


GRAMMAR_SETS = [
    exercise("Dativ nach laut, nach, zufolge", [
        _dativ(1, "Laut ___ Gesetz ist das verboten.", ["dem"], ["dem", "das", "den"]),
        _dativ(2, "Laut ___ Hausordnung darf man hier nicht grillen.", ["der"], ["der", "die", "das"]),
        _dativ(3, "___ Studie zufolge schlafen viele Menschen zu wenig.", ["Einer"], ["Einer", "Eine", "Einen"]),
        _dativ(4, "___ Meinung nach ist die Regel richtig.", ["Meiner"], ["Meiner", "Meine", "Meinen"]),
        _dativ(5, "Dem Bericht ___ steigen die Mieten.", ["zufolge"], ["zufolge", "laut", "wegen"]),
        _dativ(6, "___ Angaben der Polizei wurde niemand verletzt.", ["Nach"], ["Nach", "Zufolge", "Bei"]),
        _dativ(7, "Laut ___ Mietvertrag sind Haustiere erlaubt.", ["unserem"], ["unserem", "unseren", "unser"]),
        _dativ(8, "Den Zeugen ___ war die Ampel rot.", ["zufolge"], ["zufolge", "laut", "seit"]),
    ], "Quelle angeben: Dativ.", source="vizu"),
    exercise("Wo steht die Präposition?", [
        mc("Welcher Satz ist richtig?", ["Dem Wetterbericht zufolge regnet es.", "Zufolge dem Wetterbericht es regnet.",
                                         "Dem zufolge Wetterbericht regnet es."], "A"),
        mc("Welcher Satz ist richtig?", ["Meiner Meinung nach ist das fair.", "Nach meiner Meinung nach ist das fair.",
                                         "Meiner nach Meinung ist das fair."], "A"),
        mc("Welcher Satz ist richtig?", ["Laut Fahrplan kommt der Bus um acht.", "Fahrplan laut kommt der Bus um acht.",
                                         "Laut Fahrplan der Bus kommt um acht."], "A"),
        multi("Welche Wörter können eine Quelle angeben? (Mehrere Antworten.)", ["laut", "zufolge", "trotz", "nach"], "ABD"),
    ], "Achten Sie auf die Wortstellung.", source="vizu"),
    exercise("Sätze bauen", [
        order("Laut der Hausordnung ist Rauchen verboten", tokens=["Laut der Hausordnung", "ist", "Rauchen", "verboten"]),
        order("Einer neuen Studie zufolge fahren mehr Menschen Rad", tokens=["Einer neuen Studie zufolge", "fahren", "mehr Menschen", "Rad"]),
        order("Meiner Ansicht nach brauchen wir klare Regeln", also=["Wir brauchen meiner Ansicht nach klare Regeln"],
              tokens=["Meiner Ansicht nach", "brauchen", "wir", "klare Regeln"]),
    ], "Bringen Sie die Satzteile in die richtige Reihenfolge.", source="vizu"),
]

TEXT_1 = (
    "Regeln im Mietshaus\nWer in Deutschland eine Wohnung mietet, unterschreibt einen Mietvertrag. Zu ihm gehört meistens eine Hausordnung. Laut dieser "
    "Ordnung gelten Ruhezeiten, oft von 22 bis 6 Uhr und an Sonn- und Feiertagen. In dieser Zeit darf man weder bohren noch laute Musik hören.\n"
    "Auch die Mülltrennung ist geregelt: Papier, Verpackungen, Bioabfälle und Restmüll kommen in verschiedene Tonnen. Fahrräder dürfen nicht im "
    "Treppenhaus stehen, denn im Notfall muss der Weg frei sein.\n"
    "Wer mit dem Vermieter Probleme hat, kann sich an einen Mieterverein wenden. Dessen Beratung ist für Mitglieder im Jahresbeitrag enthalten.")
TEXT_2 = "\n".join([
    "A — Mieterverein: Beratung rund um Mietvertrag, Nebenkosten und Kündigung.",
    "B — Bürgeramt: Anmeldung der Wohnung, Personalausweis, Führungszeugnis.",
    "C — Verbraucherzentrale: Hilfe bei Problemen mit Verträgen, Käufen und Reklamationen.",
    "D — Fundbüro: Annahme und Ausgabe verlorener Gegenstände.",
    "E — Führerscheinstelle: Antrag und Umtausch von Führerscheinen.",
])
LESEN = [
    ("Lesen Teil 1: Regeln im Mietshaus", "Lesen Sie den Text. Richtig oder falsch?", [{"title": "Regeln im Mietshaus", "text": TEXT_1}], [
        tf("1. Zum Mietvertrag gehört meistens eine Hausordnung.", True), tf("2. Während der Ruhezeiten darf man bohren.", False),
        tf("3. Sonntags gelten oft auch Ruhezeiten.", True), tf("4. Aller Müll kommt in dieselbe Tonne.", False),
        tf("5. Fahrräder dürfen das Treppenhaus nicht versperren.", True), tf("6. Die Beratung im Mieterverein ist für Mitglieder im Beitrag enthalten.", True),
    ]),
    ("Lesen Teil 2: Wohin gehe ich?", "Welche Stelle hilft?", [{"title": "Stellen A–E", "text": TEXT_2}], [
        match("Ordnen Sie jeder Situation die passende Stelle zu.", [
            "Sie sind umgezogen und müssen sich anmelden.", "Ihr neues Handy ist defekt und das Geschäft hilft nicht.",
            "Sie haben Ihre Tasche im Bus vergessen.", "Die Nebenkostenabrechnung scheint falsch zu sein.",
        ], ["Mieterverein", "Bürgeramt", "Verbraucherzentrale", "Fundbüro", "Führerscheinstelle"], {"1": "B", "2": "C", "3": "D", "4": "A"}, points=4),
        mc("Wo beantragt man den Umtausch eines Führerscheins?", ["bei der Führerscheinstelle", "im Fundbüro", "beim Mieterverein"], "A"),
    ]),
]
SCRIPT = (
    "Beraterin: Guten Tag, wie kann ich Ihnen helfen?\n"
    "Herr Karimov: Ich habe vor zehn Tagen im Internet Kopfhörer bestellt. Sie gefallen mir nicht. Kann ich sie zurückgeben?\n"
    "Beraterin: Laut Gesetz haben Sie bei einem Online-Kauf in der Regel vierzehn Tage Zeit für den Widerruf.\n"
    "Herr Karimov: Muss ich einen Grund nennen?\n"
    "Beraterin: Nein, das müssen Sie nicht. Sie sollten den Widerruf aber schriftlich erklären, zum Beispiel per E-Mail.\n"
    "Herr Karimov: Und wer bezahlt die Rücksendung?\n"
    "Beraterin: Das hängt vom Händler ab. Seinen Bedingungen zufolge tragen oft die Kunden die Kosten. Lesen Sie bitte die Bestellbestätigung.\n"
    "Herr Karimov: Gut, dann schreibe ich noch heute. Vielen Dank!")
HOEREN = [("Hören: Beratung zum Widerruf", "Sie hören ein Beratungsgespräch. Richtig oder falsch?", SCRIPT, [
    tf("1. Herr Karimov hat die Kopfhörer vor zehn Tagen bestellt.", True), tf("2. Beim Online-Kauf hat man in der Regel vierzehn Tage Zeit.", True),
    tf("3. Man muss einen Grund für den Widerruf nennen.", False), tf("4. Die Rücksendung ist immer kostenlos.", False),
    mc("Wie soll Herr Karimov den Widerruf erklären?", ["schriftlich", "nur telefonisch", "gar nicht"], "A"),
    mc("Was soll er lesen?", ["die Bestellbestätigung", "die Zeitung", "die Hausordnung"], "A"),
])]

SPEC = {
    "topic": LESSON_TITLE, "grammar": "laut, nach, zufolge",
    "goals": ["ma'lumot manbasini aytish: laut, nach, zufolge + Dativ;", "predlogning o'rni (otdan oldin yoki keyin);", "huquq va qoidalar so'zlari; B1 takrorlash."],
    "can_do": ["qoidalar haqida fikr bildirasiz;", "uy tartibi va idoralar haqidagi matnlarni tushunasiz;", "maslahat suhbatini tinglaysiz;",
               "shikoyat va fikr yozasiz."],
    "question": "Welche Regeln finden Sie im Alltag besonders wichtig?",
    "starters": ["Meiner Meinung nach …", "Laut Gesetz …", "In meinem Heimatland ist es verboten, …", "Man darf / muss …"],
    "grammar_html": GRAMMAR_HTML, "grammar_sets": GRAMMAR_SETS, "lesen": LESEN, "hoeren": HOEREN,
    "schreiben": [
        email("E-Mail — Neue Regeln im Haus",
              "In Ihrem Haus gibt es neue Regeln. Schreiben Sie einer Nachbarin / einem Nachbarn (circa 80 Wörter):\n- Beschreiben Sie eine neue "
              "Regel.\n- Sagen Sie Ihre Meinung dazu und begründen Sie sie.\n- Schlagen Sie ein Gespräch vor.", "Nachbarin / Nachbar (informell)"),
        email("Forum — Mehr oder weniger Regeln?",
              "Im Forum schreibt Alex: „Es gibt viel zu viele Regeln.“ Schreiben Sie Ihre Meinung (circa 80 Wörter) mit einem Beispiel.", "Forum",
              (60, 150), 25, "opinion"),
        email("Formelle E-Mail — Widerruf",
              "Sie möchten einen Online-Kauf widerrufen. Schreiben Sie an den Kundenservice: Nennen Sie das Produkt und das Bestelldatum und bitten "
              "Sie um eine Bestätigung (circa 40 Wörter).", "Kundenservice (formell)", (30, 80), 15),
    ],
    "sprechen": [
        planning("Gemeinsam planen — Regeln für den Kursraum", "Regeln für den Kursraum",
                 "Ihr Kurs braucht Regeln. Planen Sie gemeinsam: Pünktlichkeit? Handys? Sprache im Unterricht? Was passiert, wenn jemand die Regeln "
                 "nicht beachtet?", ["Pünktlichkeit", "Handys", "Sprache", "Folgen"]),
        presentation("Präsentation — Handyverbot", "Handyverbot in der Schule", "Soll man Handys in der Schule verbieten?", "Regeln an Schulen"),
    ],
    "words": [
        ("das", "Recht", "huquq", "Jeder hat das Recht auf Bildung."), ("die", "Pflicht", "majburiyat", "Wir haben Rechte und Pflichten."),
        ("das", "Gesetz", "qonun", "Das Gesetz gilt für alle."), ("die", "Regel", "qoida", "Diese Regel ist wichtig."),
        ("der", "Vertrag", "shartnoma", "Ich unterschreibe den Vertrag."), ("die", "Kündigung", "shartnomani bekor qilish", "Die Kündigung muss schriftlich sein."),
        ("die", "Strafe", "jarima, jazo", "Wer zu schnell fährt, zahlt eine Strafe."), ("die", "Erlaubnis", "ruxsat", "Dafür braucht man eine Erlaubnis."),
        ("das", "Verbot", "taqiq", "Hier gilt ein Rauchverbot."), ("die", "Beratung", "maslahat xizmati", "Die Beratung ist kostenlos."),
        ("der", "Antrag", "ariza", "Ich stelle einen Antrag."),
        (None, "verbieten", "taqiqlamoq", "Das Gesetz verbietet das."), (None, "erlauben", "ruxsat bermoq", "Der Vertrag erlaubt Haustiere."),
        (None, "beachten", "rioya qilmoq", "Bitte beachten Sie die Regeln."), (None, "kündigen", "bekor qilmoq", "Ich möchte den Vertrag kündigen."),
    ],
    "practice": [exercise("Prüfungstraining: Wortschatz und Grammatik des Kurses", [
        mc("___ des Regens gehen wir spazieren.", ["Trotz", "Wegen", "Laut"], "A", "Lektion 9."),
        mc("Ich lerne Deutsch, ___ in Deutschland zu studieren.", ["um", "damit", "weil"], "A", "Lektion 2."),
        mc("Wissen Sie, ___ das Amt heute geöffnet ist?", ["ob", "dass", "wenn"], "A", "Lektion 15."),
        mc("Je früher du den Antrag stellst, ___ besser.", ["desto", "als", "dass"], "A", "Lektion 13."),
        mc("Die ___ Tür bleibt zu.", ["geschlossene", "schließende", "schloss"], "A", "Lektion 16."),
        mc("Er sagt, das Büro ___ heute geschlossen.", ["sei", "ist gewesen", "wird sein"], "A", "Lektion 19."),
        mc("Nachdem ich den Vertrag gelesen ___, unterschrieb ich ihn.", ["hatte", "habe", "war"], "A", "Lektion 17."),
        mc("Der Preis hängt ___ der Größe ab.", ["von", "an", "für"], "A", "Lektion 18."),
    ], source="vizu")],
    "final": [
        mc("Welchen Kasus verlangen laut, nach und zufolge hier?", ["Dativ", "Akkusativ", "Nominativ"], "A"),
        mc("Wo steht „zufolge“?", ["hinter dem Nomen", "immer vor dem Nomen", "am Satzende"], "A"),
        mc("___ dem Gesetz ist das verboten.", ["Laut", "Zufolge", "Trotz"], "A"),
        mc("Meiner Meinung ___ ist das richtig.", ["nach", "laut", "zufolge dem"], "A"),
        order("Dem Bericht zufolge gab es weniger Unfälle", tokens=["Dem Bericht zufolge", "gab", "es", "weniger Unfälle"]),
        mc("Was darf man in den Ruhezeiten nicht?", ["bohren", "schlafen", "lesen"], "A", "Lesen Teil 1."),
        mc("Wo meldet man seine Wohnung an?", ["im Bürgeramt", "im Fundbüro", "in der Verbraucherzentrale"], "A", "Lesen Teil 2."),
        mc("„die Pflicht“ bedeutet auf Usbekisch …", ["majburiyat", "huquq", "ariza"], "A"),
        mc("„verbieten“ bedeutet …", ["nicht erlauben", "erlauben", "empfehlen"], "A"),
        mc("„der Antrag“ bedeutet …", ["ariza", "taqiq", "jarima"], "A"),
    ],
    "summary": ["<strong>laut / nach / zufolge + Dativ</strong> nennen die Quelle einer Information.",
                "laut steht vorn, zufolge hinten, nach vorn oder hinten (meiner Meinung nach).",
                "<strong>Recht und Regeln:</strong> das Gesetz, die Pflicht, der Vertrag, verbieten, erlauben."],
}


def items() -> list[dict]:
    return build(L, {**SPEC, "schreiben": [dict(t) for t in SPEC["schreiben"]], "sprechen": [dict(t) for t in SPEC["sprechen"]]})
