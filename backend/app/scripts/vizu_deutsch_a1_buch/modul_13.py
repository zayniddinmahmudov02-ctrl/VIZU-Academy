"""Modul 13 — Termine und Alltag in Deutschland — Grammatik: Modalverben im Präteritum (book pages 290-308).

290 cover, 291 Frage des Themas (Wie ist die Situation im Büro?), 292-296 Grammatik (Regel, können · müssen, wollen, dürfen · sollen, mögen; „Davom ettiring“ = freie Sätze),
297-299 Grammatik Aufgaben Text 1-6 (Präteritum ergänzen), 300-301 Lesen (E-Mails Text A-D und Überschriften zuordnen), 302 Hören (Nachrichten am Telefon, A1-13, 6 Fragen),
303-304 Schreiben (Freund Max · Rasmiy xat), 305-306 Sprechen (zwei Dialoge), 307-308 Wortschatz 1-40.

Keys (Kalitlar p. 14-16): Grammatik Text 1-6 (je 6 Verben), Lesen Text A = 2, B = 4, C = 3, D = 1, Hören 6, Schreiben / Sprechen (erkin javob / Dialog)."""

from . import RECORDER_CAP_SECONDS, base, exercise, gap, html_table, match, mc, words

L = 13
LESSON_TITLE = "Termine und Alltag in Deutschland"
LESSON_DESCRIPTION = "Thema: Termine und Alltag in Deutschland · Grammatik: Modalverben im Präteritum"
AUDIO = {"vizu-a1buch-l13-hoeren-01": "A1-13.mp3"}
RESOURCE_AUDIO: list = []

IMAGES = [
    ("s291_buero.webp", "EINFUEHRUNG", "Zwei Fotos: Kolleginnen und Kollegen arbeiten in einem hellen Büro; zwei Personen telefonieren und schauen auf die Uhr (Buch, S. 291)", "Frage des Themas „Wie ist die Situation im Büro?“"),
    ("s302_telefon.webp", "HOEREN", "Zwei Fotos: ein Mann und eine Frau telefonieren (Buch, S. 302)", "Bilder zu „Nachrichten am Telefon“."),
    ("s305_chef.webp", "SPRECHEN", "Foto: kranker Mann liegt mit Fieberthermometer im Bett (Buch, S. 305)", "Bild zum Dialog „Gespräch zwischen Chef und Mitarbeiter“."),
    ("s306_praxis.webp", "SPRECHEN", "Foto: besorgte Frau telefoniert mit dem Handy (Buch, S. 306)", "Bild zum Dialog „Telefonat mit der Arztpraxis“."),
]

# ---------- Grammatik (pp. 292-299) ----------

_M1 = (
    "<p><b>Präteritum</b> = o'tgan zamon. Modal fe'lga <b>-te</b> qo'shiladi, <b>ö, ü</b> nuqtalari tushadi. Asosiy fe'l (Infinitiv) gap <b>oxirida</b> turadi.</p>"
    + html_table(["ega", "modal fe'l", "…", "Infinitiv"], [["Ich", "<b>konnte</b>", "gestern nicht", "kommen."], ["Wir", "<b>mussten</b>", "lange", "arbeiten."]])
    + html_table(["Infinitiv", "Präteritum", "Ma'nosi"], [["können", "<b>konnte</b>", "…a olardi"], ["müssen", "<b>musste</b>", "kerak edi"], ["wollen", "<b>wollte</b>", "xohlardi"], ["dürfen", "<b>durfte</b>", "mumkin edi"],
                                                         ["sollen", "<b>sollte</b>", "…ishi kerak edi"], ["mögen", "<b>mochte</b>", "yoqtirardi"]])
    + html_table(["Shaxs", "Qo'shimcha", "Misol"], [["ich / er, sie, es", "-te", "konnte"], ["du", "-test", "konntest"], ["wir / sie, Sie", "-ten", "konnten"], ["ihr", "-tet", "konntet"]])
    + "<p><i>ich va er / sie / es shakli bir xil: ich konnte, er konnte.</i></p>"
)
_M2 = (
    "<p><b>KÖNNEN → konnte</b> (qila olish: ö → o)</p>"
    + html_table(["Nemischa", "O'zbekcha"], [["Ich konnte kommen.", "Men kela oldim."], ["Du konntest Deutsch sprechen.", "Sen nemischa gaplasha olding."], ["Er konnte Auto fahren.", "U mashina hayday oldi."],
                                              ["Wir konnten heute lernen.", "Biz bugun o'qiy oldik."], ["Ihr konntet schnell helfen.", "Sizlar tez yordam bera oldingizlar."], ["Sie konnten bleiben.", "Siz (ular) qola oldingiz (oldilar)."]])
    + "<p><i>Davom ettiring (erkin javob): Ich konnte früher gut … , nicht … · Warum konnten Sie nicht …?</i></p>"
    "<p><b>MÜSSEN → musste</b> (majburiyat: ü → u)</p>"
    + html_table(["Nemischa", "O'zbekcha"], [["Ich musste kommen.", "Men kelishim kerak edi."], ["Du musstest Deutsch lernen.", "Sen nemischa o'rganishing kerak edi."], ["Er musste Auto fahren.", "U mashina haydashi kerak edi."],
                                              ["Wir mussten heute arbeiten.", "Biz bugun ishlashimiz kerak edi."], ["Ihr musstet schnell gehen.", "Sizlar tez ketishingiz kerak edi."], ["Sie mussten bleiben.", "Siz (ular) qolishingiz (qolishlari) kerak edi."]])
    + "<p><i>Davom ettiring (erkin javob): Ich musste gestern … · Wir mussten … · Sie mussten um 9 Uhr Tabletten einnehmen.</i></p>"
)
_M3 = (
    "<p><b>WOLLEN → wollte</b> (xohish: o'zak o'zgarmaydi)</p>"
    + html_table(["Nemischa", "O'zbekcha"], [["Ich wollte kommen.", "Men kelmoqchi edim."], ["Du wolltest Deutsch sprechen.", "Sen nemischa gaplashmoqchi eding."], ["Er wollte Auto fahren.", "U mashina haydamoqchi edi."],
                                              ["Wir wollten heute lernen.", "Biz bugun o'qimoqchi edik."], ["Ihr wolltet helfen.", "Sizlar yordam bermoqchi edingizlar."], ["Sie wollten bleiben.", "Siz (ular) qolmoqchi edingiz (edilar)."]])
    + "<p><i>„Ich wollte …, aber …“ = …moqchi edim, lekin …</i></p>"
    "<p><i>Davom ettiring: Ich wollte kommen, aber … (erkin javob) · Wir wollten uns heute treffen. Hast du das vergessen? · Du wolltest mich anrufen, aber du hast nicht angerufen.</i></p>"
)
_M4 = (
    "<p><b>DÜRFEN → durfte</b> (ruxsat: ü → u)</p>"
    + html_table(["Nemischa", "O'zbekcha"], [["Ich durfte kommen.", "Menga kelish mumkin edi."], ["Du durftest Deutsch sprechen.", "Senga nemischa gaplashish mumkin edi."], ["Er durfte Auto fahren.", "Unga mashina haydash mumkin edi."],
                                              ["Wir durften heute gehen.", "Bizga bugun ketish mumkin edi."], ["Ihr durftet helfen.", "Sizlarga yordam berish mumkin edi."], ["Sie durften bleiben.", "Sizga (ularga) qolish mumkin edi."]])
    + "<p><i>durfte nicht = mumkin emas edi · Sie durften gestern in den Urlaub fahren. Warum sind Sie heute bei der Arbeit?</i></p>"
    "<p><b>SOLLEN → sollte</b> (topshiriq, maslahat: o'zak o'zgarmaydi)</p>"
    + html_table(["Nemischa", "O'zbekcha"], [["Ich sollte kommen.", "Men kelishim kerak edi (birov aytgan)."], ["Du solltest Deutsch lernen.", "Sen nemischa o'rganishing kerak edi."], ["Er sollte Auto fahren.", "U mashina haydashi kerak edi."],
                                              ["Wir sollten heute arbeiten.", "Biz bugun ishlashimiz kerak edi."], ["Ihr solltet helfen.", "Sizlar yordam berishingiz kerak edi."], ["Sie sollten bleiben.", "Siz (ular) qolishingiz (qolishlari) kerak edi."]])
    + "<p><i>sollte = kimdir aytgan yoki maslahat bergan · Sie sollten drei Tage zu Hause bleiben. Mein Arzt sagte, ich sollte … · Mein Chef sagte, ich sollte … (erkin javob)</i></p>"
)
_M5 = (
    "<p><b>MÖGEN → mochte</b> (yoqtirish: ö → o, g → ch)</p>"
    + html_table(["Nemischa", "O'zbekcha"], [["Ich mochte Pizza.", "Men pitsani yoqtirardim."], ["Du mochtest Deutsch.", "Sen nemis tilini yoqtirarding."], ["Er mochte Musik.", "U musiqani yoqtirardi."],
                                              ["Wir mochten die Schule.", "Biz maktabni yoqtirardik."], ["Ihr mochtet Sport.", "Sizlar sportni yoqtirardingizlar."], ["Sie mochten Kaffee.", "Siz (ular) qahvani yoqtirardingiz (yoqtirardilar)."]])
    + "<p><i>Ko'pincha ot bilan: Ich mochte Pizza. · Davom ettiring (erkin javob): Als Kind mochte ich … · Ich mochte … nicht.</i></p>"
)

# (Satz mit [[n]] statt der Lücke, Lösung) — Kalitlar S. 15-16
_TEXTE = [
    ("Text 1 – Reise nach Berlin",
     "Letzten Monat [[1]] (wollen) ich nach Berlin fahren. Ich [[2]] (müssen) sehr früh aufstehen. Am Bahnhof [[3]] (können) ich mein Ticket nicht finden. Ein Mann [[4]] (können) mir helfen. "
     "Im Hotel [[5]] (wollen) ich länger bleiben, aber es war teuer. Am Abend [[6]] (können) ich die Stadt besichtigen.",
     ["wollte", "musste", "konnte", "konnte", "wollte", "konnte"]),
    ("Text 2 – Schulzeit",
     "In der Schule [[1]] (müssen) wir jeden Tag viele Aufgaben machen. Ich [[2]] (können) Mathe nicht verstehen. Mein Freund [[3]] (können) mir alles erklären. "
     "Wir [[4]] (dürfen) in der Pause nicht laut sein. Unsere Lehrerin sagte, wir [[5]] (sollen) mehr lernen. Nach der Schule [[6]] (dürfen) ich nach Hause gehen.",
     ["mussten", "konnte", "konnte", "durften", "sollten", "durfte"]),
    ("Text 3 – Familienabend",
     "Gestern [[1]] (wollen) wir zusammen kochen. Meine Mutter [[2]] (wollen) eine Suppe machen. Ich [[3]] (sollen) den Tisch decken. Mein Bruder [[4]] (können) nicht helfen, weil er krank war. "
     "Wir [[5]] (dürfen) lange fernsehen. Am Ende [[6]] (wollen) ich noch Musik hören.",
     ["wollten", "wollte", "sollte", "konnte", "durften", "wollte"]),
    ("Text 4 – Sporttag",
     "Am Samstag [[1]] (wollen) wir am Sportfest teilnehmen. Ich [[2]] (können) sehr schnell laufen. Mein Freund [[3]] (können) leider nicht kommen. Wir [[4]] (müssen) lange trainieren. "
     "Der Trainer sagte, wir [[5]] (sollen) mehr üben. Am Ende [[6]] (dürfen) wir früher nach Hause gehen.",
     ["wollten", "konnte", "konnte", "mussten", "sollten", "durften"]),
    ("Text 5 – Krankenhaus",
     "Letzte Woche [[1]] (müssen) ich ins Krankenhaus gehen. Ich [[2]] (können) nicht arbeiten. Der Arzt sagte, ich [[3]] (sollen) viel Wasser trinken. Ich [[4]] (müssen) im Bett bleiben. "
     "Meine Schwester [[5]] (wollen) mich besuchen. Zum Glück [[6]] (dürfen) ich bald nach Hause gehen.",
     ["musste", "konnte", "sollte", "musste", "wollte", "durfte"]),
    ("Text 6 – Kindheit",
     "Als Kind [[1]] (können) ich nicht schwimmen. Meine Eltern [[2]] (wollen) mir helfen. Ich [[3]] (müssen) jeden Tag üben. Wir [[4]] (dürfen) abends nicht lange draußen bleiben. "
     "In der Schule [[5]] (sollen) ich viele Bücher lesen. Am Wochenende [[6]] (dürfen) ich mit Freunden spielen.",
     ["konnte", "wollten", "musste", "durften", "sollte", "durfte"]),
]


def _tset(title: str, a: int, b: int) -> dict:
    qs = [gap(f"{name}: Ergänzen Sie im Präteritum. – Qavsdagi fe'lni o'tgan zamonda yozing.", text, {str(i): [k] for i, k in enumerate(keys, start=1)}, points=6)
          for name, text, keys in _TEXTE[a:b]]
    return exercise(title, qs, instruction="Ergänzen Sie im Präteritum. – Qavsdagi fe'lni o'tgan zamonda yozing. Namuna: Ich … (müssen) arbeiten. → Ich musste arbeiten. "
                                           "ich / er: -te · du: -test · wir / sie: -ten · ihr: -tet")


# ---------- Lesen (pp. 300-301) ----------

TEXT_A = ("Sehr geehrter Herr Becker,\nich hatte gestern einen Termin in Ihrer Praxis.\nLeider konnte ich nicht kommen, weil ich krank war.\nIch musste zu Hause bleiben und mich ausruhen.\n"
          "Könnten Sie mir bitte einen neuen Termin geben?\nMit freundlichen Grüßen\nAnna Weber")
TEXT_B = ("Sehr geehrter Herr Wagner,\nleider konnte ich gestern nicht zu unserem Termin kommen.\nIch musste kurzfristig an einer wichtigen Besprechung teilnehmen.\n"
          "Könnten wir bitte einen neuen Termin vereinbaren?\nVielen Dank für Ihr Verständnis.\nMit freundlichen Grüßen\nJulia Fischer")
TEXT_C = ("Sehr geehrte Frau Hoffmann,\nvielen Dank für unser Treffen letzte Woche.\nWir wollten über das neue Projekt sprechen und konnten gute Ideen sammeln.\n"
          "Am Ende mussten wir einen klaren Plan machen.\nIch freue mich auf die weitere Zusammenarbeit.\nMit freundlichen Grüßen\nThomas Schneider")
TEXT_D = ("Sehr geehrte Frau Schneider,\nvielen Dank für das Gespräch am Montag.\nIch konnte viele Informationen über die Stelle bekommen.\n"
          "Ich musste noch einige Dokumente vorbereiten und habe sie heute geschickt.\nIch freue mich sehr auf Ihre Antwort.\nMit freundlichen Grüßen\nLukas Müller")
_HEADINGS = ["Bewerbungsgespräch – Dank für das Gespräch", "Verpasster Arzttermin – Bitte um neuen Termin", "Geschäftstreffen – Erfolgreiche Zusammenarbeit", "Termin verschoben – Neuer Termin gewünscht"]

# ---------- Hören (p. 302; audio A1-13) ----------

HOEREN_INSTRUCTION = "Hören Sie und kreuzen Sie an. – Tinglang va belgilang."
_HOEREN = [
    ("Markus Klein: Was sagt Markus?", ["Er war krank.", "Er konnte nicht zum Termin kommen.", "Er hatte keinen Parkplatz."], "B"),
    ("Leon Schmidt: Wie spät kommt Leon?", ["30 Minuten später.", "20 Minuten später.", "Er kommt nicht."], "A"),
    ("Laura Neumann: Warum musste Laura zu Hause bleiben?", ["Sie hatte viel Arbeit.", "Sie war krank.", "Sie hatte einen anderen Termin."], "B"),
    ("Tim Wagner: Was war sein Problem?", ["Der Zug hatte Verspätung.", "Er konnte keinen Parkplatz finden.", "Er war krank."], "B"),
    ("Jana Hoffmann: Warum konnte sie nicht pünktlich sein?", ["Sie musste arbeiten.", "Sie wollte nicht kommen.", "Der Zug hatte Verspätung."], "C"),
    ("Daniel Fischer: Was möchte Daniel?", ["Das Treffen verschieben.", "Den Termin absagen.", "30 Minuten später kommen."], "A"),
]
HOEREN_TRANSCRIPT = (
    "Nachricht eins.\nGuten Tag, hier ist Markus Klein. Ich konnte heute leider nicht zu unserem Termin kommen. Bitte rufen Sie mich zurück.\n"
    "Nachricht zwei.\nHallo Frau Berger, hier ist Leon Schmidt. Ich musste länger arbeiten und komme 30 Minuten später. Vielen Dank für Ihr Verständnis.\n"
    "Nachricht drei.\nGuten Morgen, Herr Koch, hier spricht Laura Neumann. Ich bin krank geworden und musste zu Hause bleiben. Wir können einen neuen Termin machen.\n"
    "Nachricht vier.\nHallo, hier ist Tim Wagner. Ich wollte heute zum Meeting kommen, aber ich konnte keinen Parkplatz finden. Können wir bitte einen neuen Termin vereinbaren?\n"
    "Nachricht fünf.\nGuten Tag, Frau Sommer, hier ist Jana Hoffmann. Der Zug hatte Verspätung und ich konnte nicht pünktlich sein. Ich bin in 20 Minuten da.\n"
    "Nachricht sechs.\nHallo Herr Braun, hier spricht Daniel Fischer. Ich musste kurzfristig zu einem anderen Termin gehen. Könnten wir das Treffen auf morgen verschieben?"
)

# ---------- Schreiben (pp. 303-304) / Sprechen (pp. 305-306) ----------

SCHREIBEN_1 = (
    "Norasmiy xat (do'stga – Max). Lesen Sie den Brief und schreiben Sie so. – Namunadek xat yozing.\n\n"
    "Namuna:\nHallo Max,\nes tut mir sehr leid. Ich konnte nicht zu deinem Geburtstag kommen, weil ich viel Arbeit hatte. Ich war lange im Büro und war sehr müde.\n"
    "Alles Gute zum Geburtstag! Ich wünsche dir viel Glück, Gesundheit und Erfolg im neuen Lebensjahr.\n"
    "Am Wochenende komme ich zu dir. Ich bringe dein Geschenk mit. Dann können wir zusammen Kuchen essen und Zeit verbringen.\nBis bald!\nDein Freund Alex\n\n"
    "5 bosqich:\n1. Salomlashish: Hallo Max,\n2. Sabab yozish: Es tut mir leid. Ich konnte nicht kommen. Ich hatte viel Arbeit.\n"
    "3. Tabrik yoki asosiy fikr: Alles Gute zum Geburtstag! Ich wünsche dir viel Glück und Gesundheit.\n4. Kelajak rejasi: Am Wochenende komme ich zu dir. Ich bringe dein Geschenk mit. Wir verbringen zusammen Zeit.\n"
    "5. Yakun: Bis bald! Dein Freund (Name)"
)
SCHREIBEN_2 = (
    "Rasmiy xat (termin haqida). Lesen Sie den Brief und schreiben Sie so. – Namunadek xat yozing.\n\n"
    "Namuna:\nSehr geehrte Frau Schneider,\nleider konnte ich gestern nicht zu unserem Termin kommen.\nIch war krank und musste zu Hause bleiben.\n"
    "Ich bitte um Entschuldigung. Können wir bitte einen neuen Termin machen?\nVielen Dank für Ihr Verständnis.\nMit freundlichen Grüßen\nAli Karimov\n\n"
    "5 bosqich:\n1. Rasmiy salom: Sehr geehrte Frau Schneider,\n2. Muammo: Leider konnte ich nicht kommen. Ich war krank.\n3. Uzr: Ich bitte um Entschuldigung.\n"
    "4. Iltimos: Können wir einen neuen Termin machen?\n5. Yakun: Mit freundlichen Grüßen, Vor- und Nachname"
)
_DIALOG1 = [
    ("Herr Schneider", "Guten Morgen, Herr Meier. Warum konnten Sie gestern nicht zum Termin kommen?"), ("Herr Meier", "Guten Morgen, Herr Schneider. Es tut mir leid. Ich musste kurzfristig zum Arzt gehen."),
    ("Herr Schneider", "Waren Sie krank?"), ("Herr Meier", "Ja, ich hatte starke Bauchschmerzen und konnte nicht im Büro bleiben."), ("Herr Schneider", "Geht es Ihnen heute besser?"),
    ("Herr Meier", "Ja, etwas besser. Ich kann heute wieder arbeiten."), ("Herr Schneider", "Gut. Können Sie den Termin morgen um 11 Uhr nachholen?"),
    ("Herr Meier", "Ja, das ist kein Problem. Vielen Dank für Ihr Verständnis."),
]
_DIALOG2 = [
    ("Praxis", "Guten Tag, Praxis Dr. Weber. Wie kann ich Ihnen helfen?"), ("Frau Becker", "Guten Tag. Mein Name ist Julia Becker. Ich möchte bitte einen Termin machen."), ("Praxis", "Was ist Ihr Problem?"),
    ("Frau Becker", "Ich habe seit zwei Tagen Fieber und Kopfschmerzen. Ich konnte gestern nicht arbeiten."), ("Praxis", "Haben Sie morgen Zeit?"), ("Frau Becker", "Ja, ich kann am Vormittag kommen."),
    ("Praxis", "Gut, dann haben Sie morgen um 10 Uhr einen Termin. Bitte bringen Sie Ihre Versicherungskarte mit."), ("Frau Becker", "Danke schön. Auf Wiederhören."),
]


def _dialog(rows: list[tuple[str, str]]) -> str:
    return "\n".join(f"{who}: {text}" for who, text in rows)


SPRECHEN_PROMPT = ("Lesen Sie die Dialoge zu zweit. – Dialoglarni juftlikda o'qing (har bir rolni o'qing).\n\nGespräch zwischen Chef und Mitarbeiter\n" + _dialog(_DIALOG1)
                   + "\n\nTelefonat mit der Arztpraxis – Termin vereinbaren\n" + _dialog(_DIALOG2))
SPRECHEN_SAMPLE = _dialog(_DIALOG2)
SPRECHEN_QUESTIONS = ["Warum konnten Sie gestern nicht zum Termin kommen?", "Waren Sie krank?", "Geht es Ihnen heute besser?", "Können Sie den Termin morgen um 11 Uhr nachholen?",
                      "Wie kann ich Ihnen helfen? (Arztpraxis)", "Was ist Ihr Problem?", "Haben Sie morgen Zeit?"]

# ---------- Wortschatz (pp. 307-308) ----------

WORDS = (
    words([("der", "Termin", "uchrashuv, belgilangan vaqt"), ("das", "Büro", "ofis"), ("der", "Chef", "boshliq"), ("der", "Mitarbeiter", "xodim"), ("die", "Firma", "firma"), ("die", "Besprechung", "yig'ilish"),
           ("das", "Projekt", "loyiha"), ("die", "Zusammenarbeit", "hamkorlik"), ("der", "Arzt", "shifokor"), ("die", "Praxis", "shifokor qabulxonasi"), ("das", "Krankenhaus", "kasalxona"),
           ("krank", "kasal"), ("das", "Fieber", "isitma"), ("die", "Kopfschmerzen", "bosh og'rig'i"), ("der", "Anruf", "qo'ng'iroq"), ("vereinbaren", "kelishib olmoq"),
           ("verschieben", "boshqa vaqtga ko'chirmoq"), ("absagen", "bekor qilmoq"), ("pünktlich", "o'z vaqtida"), ("spät", "kech")], "Wörter 1–20 (S. 307)")
    + words([("die", "Arbeit", "ish"), ("arbeiten", "ishlamoq"), ("helfen", "yordam bermoq"), ("bleiben", "qolmoq"), ("kommen", "kelmoq"), ("gehen", "bormoq"), ("sprechen", "gaplashmoq"),
             ("warten", "kutmoq"), ("planen", "rejalashtirmoq"), ("teilnehmen", "qatnashmoq"), ("informieren", "xabardor qilmoq"), ("entschuldigen", "uzr so'ramoq"), ("der", "Kalender", "taqvim"),
             ("der", "Kunde", "mijoz"), ("die", "Einladung", "taklifnoma"), ("bestätigen", "tasdiqlamoq"), ("ändern", "o'zgartirmoq"), ("wichtig", "muhim"), ("dringend", "shoshilinch"),
             ("frei", "bo'sh")], "Wörter 21–40 (S. 308)")
)


def items() -> list[dict]:
    return [
        base(L, "frage", 1, "Frage des Themas: Wie ist die Situation im Büro?", page=291, prompt="Wie ist die Situation im Büro? – Ofisdagi vaziyat qanday?",
             questions=["Teamarbeit: Zusammen arbeiten und Aufgaben teilen.", "Zeitmanagement: Arbeitszeiten planen und Termine einhalten.", "Aufgaben: Projekte planen, Aufgaben erledigen und Ziele erreichen.",
                        "Herausforderungen: Stress, viele Aufgaben und knappe Deadlines meistern.", "Erfolg: Gute Organisation und Motivation führen zum Erfolg."],
             min_duration=0, max_duration=RECORDER_CAP_SECONDS, metadata={"key_source": "Buch S. 291 (Fragen ohne Kalitlar-Schlüssel: freie Antwort)"}),
        base(L, "grammatik", 1, "Grammatik: Modalverben im Präteritum", page="292-299",
             rules=[
                 {"title": "Modalverben im Präteritum: Qoida", "html": _M1},
                 {"title": "können · müssen", "html": _M2},
                 {"title": "wollen", "html": _M3},
                 {"title": "dürfen · sollen", "html": _M4},
                 {"title": "mögen", "html": _M5},
             ],
             exercises=[_tset("Grammatik Aufgaben: Text 1–3", 0, 3), _tset("Grammatik Aufgaben: Text 4–6", 3, 6)]),
        base(L, "lesen", 1, "Lesen: E-Mails und Überschriften", page="300-301", instruction="Ordnen Sie die passenden Überschriften zu. – Mos sarlavhani tanlang.",
             metadata={"key_source": "Kalitlar S. 16 (Text A = 2, B = 4, C = 3, D = 1)"},
             passages=[{"title": "Text A", "text": TEXT_A}, {"title": "Text B", "text": TEXT_B}, {"title": "Text C", "text": TEXT_C}, {"title": "Text D", "text": TEXT_D}],
             questions=[match("Welche Überschrift passt zu welchem Text? – Qaysi sarlavha qaysi matnga mos?", ["Text A", "Text B", "Text C", "Text D"], _HEADINGS,
                              {"1": "B", "2": "D", "3": "C", "4": "A"}, points=4)]),
        base(L, "hoeren", 1, "Hören: Nachrichten am Telefon", page=302, instruction=HOEREN_INSTRUCTION, metadata={"audio_label": "A1-13"}, audio_file="A1-13.mp3", transcript=HOEREN_TRANSCRIPT,
             questions=[mc(f"{i}. {q}", o, k) for i, (q, o, k) in enumerate(_HOEREN, start=1)]),
        base(L, "schreiben", 1, "Schreiben: Norasmiy xat (Freund Max)", page=303, prompt=SCHREIBEN_1, task_type="description", audience="Informeller Brief an einen Freund. – Do'stga xat.",
             ai_instructions="Kalitlar S. 17: erkin javob, namuna sahifada. Bewerte die 5 Teile des Briefs (Gruß, Grund, Glückwunsch, Plan, Schluss) und Modalverben im Präteritum.",
             metadata={"key_source": "Kalitlar S. 17 (erkin yozma ish)"}),
        base(L, "schreiben", 2, "Schreiben: Rasmiy xat (Termin)", page=304, prompt=SCHREIBEN_2, task_type="description", audience="Formeller Brief wegen eines Termins. – Termin haqida rasmiy xat.",
             ai_instructions="Kalitlar S. 17: erkin javob, namuna sahifada. Bewerte die 5 Teile des formellen Briefs (Gruß, Problem, Entschuldigung, Bitte, Schluss) und Modalverben im Präteritum.",
             metadata={"key_source": "Kalitlar S. 17 (erkin yozma ish)"}),
        base(L, "sprechen", 1, "Dialoge: Chef und Mitarbeiter · Arztpraxis", page="305-306", topic="Termine", prompt=SPRECHEN_PROMPT, questions=SPRECHEN_QUESTIONS, sample_answer=SPRECHEN_SAMPLE,
             response_type="dialog", min_duration=0, max_duration=RECORDER_CAP_SECONDS, metadata={"key_source": "Kalitlar S. 17 (Dialoge werden zu zweit gelesen; keine Einzelantwort)"}),
        base(L, "wortschatz", 1, "Wortschatz Modul 13", page="307-308", words=WORDS, exercises=[], auto_practice=False),
    ]
