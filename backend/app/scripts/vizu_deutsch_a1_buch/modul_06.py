"""Modul 6 — Was essen die Deutschen? — Grammatik: Modalverben · nicht und kein (book pages 120-143).

120 cover, 121 Frage des Themas, 122 Nützliche Wörter, 123-126 Modalverben, 127-128 Übungen 1-30, 129-130 nicht / kein, 131 Übungen nicht / kein (2 x 10),
132-133 Lesen (Markus + 5 Fragen), 134-135 Hören (A1-6, 20 Sätze deutsch + usbekisch), 136-137 Schreiben (20 Sätze bilden), 138-140 Sprechen (16 Fragen / Antworten,
Lebensmittel und Getränke), 141-143 Wortschatz.

Keys (Kalitlar p. 4-5): Modalverben 30, nicht / kein 20, Lesen 5 (Kurzantworten: Schlüssel + gleichwertige Kurzformen), Hören 20 (+ usbekisch), Schreiben 20 (Satzbildung: Schlüssel +
Satzstellung mit Adverbial am Satzanfang), Sprechen (Namuna)."""

from . import RECORDER_CAP_SECONDS, base, exercise, gap_paragraphs, html_table, short, text_gap, words
from . import wiederholung as wdh

L = 6
LESSON_TITLE = "Was essen die Deutschen?"
LESSON_DESCRIPTION = "Thema: Was essen die Deutschen? · Grammatik: Modalverben · nicht und kein"
AUDIO = {"vizu-a1buch-l06-hoeren-01": "A1-6.mp3"}
RESOURCE_AUDIO = wdh.audio_resources(2)  # Wiederholung 2 (book pp. 144-150): audio A1-T2

IMAGES = [
    ("s121_essen_deutschland.webp", "EINFUEHRUNG", "Menschen essen und trinken zusammen: Brezeln, Salat, Bier und eine Bratwurst (Buch, S. 121)", "Frage des Themas „Was essen die Deutschen?“"),
    ("s132_essgewohnheiten.webp", "LESEN", "Zeichnung eines Jungen, der Gemüse, Obst und Salat isst (Buch, S. 132)", "Zeichnung zum Text „Meine Essgewohnheiten“."),
]

# ---------- Grammatik (pp. 123-126, 129-130) ----------

_MODAL = (
    "<p><b>Modal fe'l</b> nima qila olishimiz, xohlashimiz yoki kerakligini bildiradi. Modal fe'l <b>2-o'rinda</b>, ikkinchi fe'l <b>oxirida</b> (infinitiv). "
    "<b>ich</b> va <b>er/sie/es</b> shakli bir xil: ich kann, er kann.</p>"
    + html_table(["Fe'l", "Ma'nosi"], [["<b>können</b>", "qila olmoq"], ["<b>müssen</b>", "majbur bo'lmoq"], ["<b>wollen</b>", "xohlamoq"], ["<b>sollen</b>", "kerak (maslahat)"],
                                         ["<b>dürfen</b>", "ruxsat"], ["<b>mögen</b>", "yoqtirmoq"]])
    + "<p>Gap tartibi:</p>"
    + html_table(["1", "2: modal", "…", "oxiri: infinitiv"], [["Ich", "<b>kann</b>", "Fußball", "<b>spielen</b>."], ["Du", "<b>musst</b>", "heute", "<b>arbeiten</b>."],
                                                              ["—", "<b>Willst</b> du", "Deutsch", "<b>lernen</b>?"]])
)


def _modal_table(rows: list[list[str]]) -> str:
    return html_table(["Kim?", "Fe'l", "Misol"], [[r[0], f"<b>{r[1]}</b>", r[2]] for r in rows])


_KOENNEN_MUESSEN = (
    "<p><b>können</b> = qila olmoq</p>"
    + _modal_table([["ich", "kann", "Fußball spielen"], ["du", "kannst", "Deutsch sprechen"], ["er/sie/es", "kann", "Auto fahren"], ["wir", "können", "heute lernen"],
                    ["ihr", "könnt", "schnell kommen"], ["sie/Sie", "können", "mir helfen"]])
    + "<p>– Kannst du Deutsch sprechen?<br>– Ja, ich kann Deutsch sprechen.</p><p><b>müssen</b> = kerak, majbur</p>"
    + _modal_table([["ich", "muss", "arbeiten"], ["du", "musst", "lernen"], ["er/sie/es", "muss", "gehen"], ["wir", "müssen", "warten"], ["ihr", "müsst", "kommen"],
                    ["sie/Sie", "müssen", "helfen"]])
    + "<p>– Musst du heute arbeiten?<br>– Ja, ich muss heute arbeiten.</p>"
)
_WOLLEN_SOLLEN = (
    "<p><b>wollen</b> = xohlamoq</p>"
    + _modal_table([["ich", "will", "Deutsch lernen"], ["du", "willst", "schlafen"], ["er/sie/es", "will", "essen"], ["wir", "wollen", "bleiben"], ["ihr", "wollt", "gehen"],
                    ["sie/Sie", "wollen", "fragen"]])
    + "<p>– Willst du Deutsch lernen?<br>– Ja, ich will Deutsch lernen.</p><p><b>sollen</b> = kerak (maslahat, buyruq)</p>"
    + _modal_table([["ich", "soll", "lernen"], ["du", "sollst", "kommen"], ["er/sie/es", "soll", "helfen"], ["wir", "sollen", "warten"], ["ihr", "sollt", "zuhören"],
                    ["sie/Sie", "sollen", "antworten"]])
    + "<p>– Soll ich anfangen?<br>– Ja, du sollst anfangen.</p>"
)
_DUERFEN_MOEGEN = (
    "<p><b>dürfen</b> = ruxsat bor, mumkin</p>"
    + _modal_table([["ich", "darf", "gehen"], ["du", "darfst", "fragen"], ["er/sie/es", "darf", "bleiben"], ["wir", "dürfen", "sprechen"], ["ihr", "dürft", "essen"],
                    ["sie/Sie", "dürfen", "sitzen"]])
    + "<p>– Darf ich hier sitzen?<br>– Ja, du darfst hier sitzen.</p><p><b>mögen</b> = yoqtirmoq</p>"
    + _modal_table([["ich", "mag", "Kaffee"], ["du", "magst", "Musik"], ["er/sie/es", "mag", "Bücher"], ["wir", "mögen", "Filme"], ["ihr", "mögt", "Sport"], ["sie/Sie", "mögen", "Ruhe"]])
    + "<p>– Magst du Kaffee?<br>– Ja, ich mag Kaffee.</p>"
)
_NICHT = (
    "<p><b>nicht</b> fe'lni, sifatni yoki butun gapni inkor qiladi. Sifatdan oldin: Das ist <b>nicht</b> gut. Fe'lni inkor qilganda ko'pincha oxirida: Ich spiele <b>nicht</b>.</p>"
    + html_table(["Nemischa", "O'zbekcha"], [["Ich spiele <b>nicht</b>.", "Men o'ynamayman."], ["Ich esse <b>nicht</b>.", "Men yemayman."], ["Das ist <b>nicht</b> gut.", "Bu yaxshi emas."],
                                             ["Er ist <b>nicht</b> müde.", "U charchamagan."], ["Wir haben <b>nicht</b> genug Zeit.", "Vaqtimiz yetarli emas."],
                                             ["Ich mag den Film <b>nicht</b>.", "Men filmni yoqtirmayman."]])
    + "<p><i>der, den, mein bilan kelgan ot + nicht: Ich mag den Film nicht.</i></p>"
)
_KEIN = (
    "<p><b>kein / keine</b> faqat ot bilan ishlatiladi: Ega + fe'l + <b>kein/keine</b> + ot.</p>"
    + html_table(["Rod", "Nom.", "Akk."], [["der", "kein", "<b>keinen</b>"], ["die", "keine", "keine"], ["das", "kein", "kein"], ["ko'plik", "keine", "keine"]])
    + html_table(["Nemischa", "O'zbekcha"], [["Ich habe <b>kein</b> Geld.", "Menda pul yo'q."], ["Sie hat <b>keine</b> Zeit.", "Uning vaqti yo'q."],
                                             ["Wir sehen <b>keinen</b> Hund.", "Biz hech qanday itni ko'rmayapmiz."]])
    + "<p>Ich trinke <b>nicht</b>. – Men ichmayman.<br>Ich trinke <b>keinen</b> Kaffee. – Men qahva ichmayman.</p>"
)

# ---------- Übungen Modalverben 1-30 (pp. 127-128) ----------

_MODAL_EX = [
    ("Ich ___ (können) Deutsch sprechen. (nemischa gapira olaman)", "kann"), ("Du ___ (müssen) Hausaufgaben machen. (uy vazifasini bajarishing kerak)", "musst"),
    ("Er ___ (wollen) ein Buch lesen. (kitob o'qimoqchi)", "will"), ("Wir ___ (mögen) Filme sehen. (film ko'rishni yoqtiramiz)", "mögen"),
    ("Ihr ___ (dürfen) jetzt kommen. (hozir kelishingiz mumkin)", "dürft"), ("Sie (u, ayol) ___ (sollen) mir helfen. (menga yordam berishi kerak)", "soll"),
    ("Ich ___ (mögen) Kaffee trinken. (qahva ichishni yoqtiraman)", "mag"), ("Du ___ (dürfen) eine Frage stellen. (savol berishing mumkin)", "darfst"),
    ("Er ___ (können) Auto fahren. (mashina hayday oladi)", "kann"), ("Wir ___ (wollen) zu Hause bleiben. (uyda qolmoqchimiz)", "wollen"),
    ("Ihr ___ (können) schnell laufen. (tez yugura olasizlar)", "könnt"), ("Sie (ular) ___ (mögen) Ruhe haben. (tinchlikni yoqtiradilar)", "mögen"),
    ("Ich ___ (müssen) arbeiten. (ishlashim kerak)", "muss"), ("Du ___ (wollen) schlafen. (uxlamoqchisan)", "willst"), ("Er ___ (dürfen) essen. (yeyishi mumkin)", "darf"),
    ("Wir ___ (sollen) lernen. (o'rganishimiz kerak)", "sollen"), ("Ihr ___ (müssen) Fragen beantworten. (savollarga javob berishingiz kerak)", "müsst"),
    ("Sie (ular) ___ (können) Deutsch sprechen. (nemischa gapira oladilar)", "können"), ("Ich ___ (können) Fußball spielen. (futbol o'yna olaman)", "kann"),
    ("Du ___ (müssen) zum Arzt gehen. (shifokorga borishing kerak)", "musst"), ("Er ___ (sollen) mir helfen. (menga yordam berishi kerak)", "soll"),
    ("Wir ___ (dürfen) warten. (kutishimiz mumkin)", "dürfen"), ("Ihr ___ (mögen) Musik hören. (musiqa tinglashni yoqtirasiz)", "mögt"),
    ("Sie (ular) ___ (wollen) zu Hause bleiben. (uyda qolmoqchilar)", "wollen"), ("Ich ___ (mögen) ein Buch lesen. (kitob o'qishni yoqtiraman)", "mag"),
    ("Du ___ (dürfen) gehen. (ketishing mumkin)", "darfst"), ("Er ___ (können) eine Frage stellen. (savol bera oladi)", "kann"),
    ("Wir ___ (sollen) antworten. (javob berishimiz kerak)", "sollen"), ("Ihr ___ (dürfen) essen. (yeyishingiz mumkin)", "dürft"),
    ("Sie (ular) ___ (müssen) lernen. (o'rganishlari kerak)", "müssen"),
]
_MODAL_INSTR = "Setzen Sie das Modalverb in der richtigen Form ein. – Fe'lni to'g'ri shaklda yozing. Namuna: Ich kann Deutsch sprechen."

_NICHT_EX = [
    ("Ich komme heute ___.", "nicht"), ("Er kann ___ Deutsch sprechen.", "nicht"), ("Wir gehen heute ___ ins Kino.", "nicht"), ("Sie hat ___ viel Geld.", "nicht"),
    ("Das Essen ist ___ gut.", "nicht"), ("Ich verstehe die Aufgabe ___.", "nicht"), ("Du darfst ___ zu spät kommen.", "nicht"), ("Wir haben ___ genug Platz.", "nicht"),
    ("Er spielt ___ Fußball.", "nicht"), ("Ich trinke den Kaffee ___.", "nicht"),
]
_KEIN_EX = [
    ("Ich habe ___ Geld.", "kein"), ("Sie hat ___ Bruder.", "keinen"), ("Wir sehen ___ Film.", "keinen"), ("Er trinkt ___ Alkohol.", "keinen"), ("Du hast ___ Zeit.", "keine"),
    ("Ich kaufe ___ Brot.", "kein"), ("Wir haben ___ Auto.", "kein"), ("Sie isst ___ Fleisch.", "kein"), ("Ihr bringt ___ Bücher.", "keine"), ("Er stellt ___ Fragen.", "keine"),
]

# ---------- Lesen (pp. 132-133) ----------

TEXT_MARKUS = (
    "Hallo! Ich heiße Markus. Ich möchte über meine Essgewohnheiten erzählen. Ich frühstücke jeden Tag um 7 Uhr. Zum Frühstück esse ich Brot, Butter, Marmelade und manchmal Käse oder Wurst. "
    "Ich trinke dazu Kaffee oder Tee.\n"
    "Mittags esse ich meistens Reis, Nudeln oder Kartoffeln mit Gemüse, Fleisch oder Fisch. Ich mag Salat, Tomaten, Gurken, Karotten und Paprika. Manchmal esse ich auch Suppe.\n"
    "Am Nachmittag esse ich oft Obst wie Äpfel, Bananen, Orangen oder Trauben. Ich trinke Wasser, Saft oder Milch.\n"
    "Abends esse ich Brot mit Käse oder Schinken. Manchmal koche ich auch ein warmes Gericht. Ich esse Fleisch wie Huhn, Rind oder Schwein. Ich mag auch Fisch wie Lachs oder Thunfisch.\n"
    "Ich liebe Süßigkeiten, Schokolade, Kuchen und Kekse. Ich esse sie aber nur selten. Ich achte auf gesunde Ernährung. Ich esse viel Obst und Gemüse, und ich trinke viel Wasser."
)
_LESEN_Q = [
    ("Wann frühstückt Markus?", ["Markus frühstückt um 7 Uhr", "Er frühstückt um 7 Uhr", "Um 7 Uhr", "Jeden Tag um 7 Uhr", "Markus frühstückt jeden Tag um 7 Uhr",
                                 "Er frühstückt jeden Tag um 7 Uhr", "7 Uhr"]),
    ("Was isst Markus zum Frühstück?", ["Er isst Brot, Butter, Marmelade und manchmal Käse oder Wurst", "Markus isst Brot, Butter, Marmelade und manchmal Käse oder Wurst",
                                        "Brot, Butter, Marmelade und manchmal Käse oder Wurst", "Er isst Brot, Butter, Marmelade und manchmal Käse oder Wurst. Er trinkt Kaffee oder Tee",
                                        "Er isst Brot, Butter, Marmelade und manchmal Käse oder Wurst und trinkt Kaffee oder Tee"]),
    ("Was isst er mittags?", ["Mittags isst er Reis, Nudeln oder Kartoffeln mit Gemüse, Fleisch oder Fisch; manchmal Suppe", "Mittags isst er Reis, Nudeln oder Kartoffeln mit Gemüse, Fleisch oder Fisch",
                              "Er isst mittags Reis, Nudeln oder Kartoffeln mit Gemüse, Fleisch oder Fisch", "Er isst Reis, Nudeln oder Kartoffeln mit Gemüse, Fleisch oder Fisch",
                              "Reis, Nudeln oder Kartoffeln mit Gemüse, Fleisch oder Fisch", "Mittags isst er Reis, Nudeln oder Kartoffeln mit Gemüse, Fleisch oder Fisch. Manchmal isst er Suppe",
                              "Mittags isst er meistens Reis, Nudeln oder Kartoffeln mit Gemüse, Fleisch oder Fisch"]),
    ("Was isst er am Nachmittag?", ["Am Nachmittag isst er oft Obst: Äpfel, Bananen, Orangen oder Trauben", "Am Nachmittag isst er oft Obst", "Er isst am Nachmittag oft Obst", "Er isst oft Obst",
                                    "Obst", "Äpfel, Bananen, Orangen oder Trauben", "Er isst Obst wie Äpfel, Bananen, Orangen oder Trauben",
                                    "Am Nachmittag isst er oft Obst wie Äpfel, Bananen, Orangen oder Trauben", "Er isst am Nachmittag oft Obst wie Äpfel, Bananen, Orangen oder Trauben",
                                    "Er isst oft Obst wie Äpfel, Bananen, Orangen oder Trauben"]),
    ("Was isst er abends?", ["Abends isst er Brot mit Käse oder Schinken; manchmal ein warmes Gericht", "Abends isst er Brot mit Käse oder Schinken", "Er isst abends Brot mit Käse oder Schinken",
                             "Er isst Brot mit Käse oder Schinken", "Brot mit Käse oder Schinken", "Abends isst er Brot mit Käse oder Schinken. Manchmal kocht er ein warmes Gericht",
                             "Abends isst er Brot mit Käse oder Schinken. Manchmal isst er ein warmes Gericht"]),
]

# ---------- Hören (pp. 134-135; audio A1-6) ----------

_HOEREN_DE = [
    "Ich esse jeden Morgen [[1]].", "Zum Frühstück esse ich [[2]].", "Ich streiche [[3]] auf mein Brot.", "Ich esse gern [[4]].", "Manchmal esse ich [[5]].",
    "Zum Mittagessen esse ich [[6]].", "Ich esse oft [[7]].", "Ich koche [[8]] mit Gemüse.", "Ich esse gern [[9]].", "Zum Abendessen esse ich [[10]].",
    "Ich esse viel [[11]].", "Ich esse oft [[12]].", "Ich kaufe frische [[13]].", "Ich schneide [[14]] für den Salat.", "Ich esse jeden Tag [[15]].",
    "Ich mag [[16]].", "Ich esse gern [[17]].", "Ich esse oft [[18]].", "Ich trinke [[19]].", "Ich trinke [[20]] zum Frühstück.",
]
_HOEREN_UZ = [
    "Men har kuni ertalab [[1]] yeyman.", "Nonushtada men [[2]] yeyman.", "Men non ustiga [[3]] surtaman.", "Men [[4]] yoqtiraman.", "Ba'zan men [[5]] yeyman.",
    "Tushlikda men [[6]] yeyman.", "Men tez-tez [[7]] yeyman.", "Men sabzavot bilan [[8]] pishiraman.", "Men [[9]] yoqtiraman.", "Kechki ovqatda men [[10]] yeyman.",
    "Men ko'p [[11]] yeyman.", "Men tez-tez [[12]] yeyman.", "Men yangi [[13]] sotib olaman.", "Men salat uchun [[14]] kesaman.", "Men har kuni [[15]] yeyman.",
    "Men [[16]] yoqtiraman.", "Men [[17]] yoqtiraman.", "Men tez-tez [[18]] yeyman.", "Men [[19]] ichaman.", "Men nonushtada [[20]] ichaman.",
]
_KEY_DE = ["Brot", "Butter", "Marmelade", "Käse", "Wurst", "Reis", "Nudeln", "Kartoffeln", "Huhn", "Rind", "Gemüse", "Salat", "Tomaten", "Gurken", "Karotten", "Paprika", "Äpfel", "Bananen", "Milch", "Saft"]
_KEY_UZ = [["non"], ["sariyog'"], ["murabbo"], ["pishloqni", "pishloq"], ["kolbasa"], ["guruch"], ["makaron"], ["kartoshka"], ["tovuqni", "tovuq"], ["mol go'shti"], ["sabzavot"], ["salat"],
           ["pomidor"], ["bodring"], ["sabzi"], ["bulg'or qalampirini", "bulg'or qalampiri", "bulg'or qalampir"], ["olmani", "olma"], ["banan"], ["sut"], ["sharbat"]]


def _ap(variants: list[str]) -> list[str]:
    """Add the other apostrophe characters Uzbek keyboards produce (' ʻ ’ ‘)."""
    out = []
    for v in variants:
        out += [v] + [v.replace("'", a) for a in ("ʻ", "’", "‘") if "'" in v]
    return out


def _chunks(sentences: list[str], size: int) -> str:
    """Numbered sentences, `size` per paragraph (one Lückentext question per paragraph)."""
    lines = []
    for i in range(0, len(sentences), size):
        lines.append("  ".join(f"{i + j + 1}. {s}" for j, s in enumerate(sentences[i:i + size])))
    return "\n".join(lines)


_BANK_1 = "Käse · Nudeln · Brot · Rind · Gemüse · Marmelade · Huhn · Salat · Reis · Butter · Suppe · Kartoffeln · Fisch · Wurst"
_BANK_2 = "Gurken · Saft · Gemüse · Äpfel · Wasser · Paprika · Schokolade · Tomaten · Kaffee · Bananen · Salat · Kuchen · Milch · Obst · Karotten · Joghurt"
HOEREN_INSTRUCTION = (
    "Höre die Sätze und ergänze die fehlenden Wörter. – Yetishmayotgan so'zni yozing. Hörtipp: gapni diqqat bilan tinglang.\n\n"
    f"Wörter zum Thema (Sätze 1–10): {_BANK_1}\nWörter zum Thema (Sätze 11–20): {_BANK_2}"
)
HOEREN_TRANSCRIPT = (
    "Eins.\nFrau: Ich esse jeden Morgen Brot.\nZwei.\nFrau: Zum Frühstück esse ich Butter.\nDrei.\nFrau: Ich streiche Marmelade auf mein Brot.\nVier.\nFrau: Ich esse gern Käse.\n"
    "Fünf.\nFrau: Manchmal esse ich Wurst.\nSechs.\nFrau: Zum Mittagessen esse ich Reis.\nSieben.\nFrau: Ich esse oft Nudeln.\nAcht.\nFrau: Ich koche Kartoffeln mit Gemüse.\n"
    "Neun.\nFrau: Ich esse gern Huhn.\nZehn.\nFrau: Zum Abendessen esse ich Rind.\nElf.\nFrau: Ich esse viel Gemüse.\nZwölf.\nFrau: Ich esse oft Salat.\n"
    "Dreizehn.\nFrau: Ich kaufe frische Tomaten.\nVierzehn.\nFrau: Ich schneide Gurken für den Salat.\nFünfzehn.\nFrau: Ich esse jeden Tag Karotten.\nSechzehn.\nFrau: Ich mag Paprika.\n"
    "Siebzehn.\nFrau: Ich esse gern Äpfel.\nAchtzehn.\nFrau: Ich esse oft Bananen.\nNeunzehn.\nFrau: Ich trinke Milch.\nZwanzig.\nFrau: Ich trinke Saft zum Frühstück."
)


def _hoeren_questions() -> list[dict]:
    de = gap_paragraphs("Sätze (nemischa): Höre die Sätze und ergänze die fehlenden Wörter.", _chunks(_HOEREN_DE, 5), {str(i + 1): [w] for i, w in enumerate(_KEY_DE)})
    uz = gap_paragraphs("O'zbekcha: yetishmayotgan so'zni yozing.", _chunks(_HOEREN_UZ, 5), {str(i + 1): _ap(v) for i, v in enumerate(_KEY_UZ)})
    return de + uz


# ---------- Schreiben (pp. 136-137): Bilde Sätze ----------

_SATZ = [
    ("ich / jeden Morgen / Brot / esse", ["Ich esse jeden Morgen Brot.", "Jeden Morgen esse ich Brot."]), ("Wasser / trinke / ich / oft", ["Ich trinke oft Wasser.", "Oft trinke ich Wasser."]),
    ("zum Mittagessen / Nudeln / ich / esse", ["Zum Mittagessen esse ich Nudeln.", "Ich esse zum Mittagessen Nudeln."]), ("ich / gern / Käse / esse", ["Ich esse gern Käse."]),
    ("Saft / trinke / ich / zum Frühstück", ["Ich trinke Saft zum Frühstück.", "Zum Frühstück trinke ich Saft.", "Ich trinke zum Frühstück Saft."]),
    ("ich / darf / hier / sitzen", ["Ich darf hier sitzen.", "Hier darf ich sitzen."]), ("oft / ich / Obst / esse", ["Ich esse oft Obst.", "Oft esse ich Obst."]),
    ("ich / trinke / Milch / abends", ["Ich trinke abends Milch.", "Abends trinke ich Milch.", "Ich trinke Milch abends."]), ("ich / mag / Paprika", ["Ich mag Paprika."]),
    ("ich / muss / Hausaufgaben / machen", ["Ich muss Hausaufgaben machen.", "Hausaufgaben muss ich machen."]), ("ich / Gemüse / oft / esse", ["Ich esse oft Gemüse.", "Oft esse ich Gemüse."]),
    ("zum Frühstück / ich / esse / Butter", ["Zum Frühstück esse ich Butter.", "Ich esse zum Frühstück Butter."]), ("ich / kann / gut / kochen", ["Ich kann gut kochen."]),
    ("ich / trinke / keinen / Kaffee", ["Ich trinke keinen Kaffee."]), ("ich / möchte / Tee / trinken", ["Ich möchte Tee trinken.", "Tee möchte ich trinken."]),
    ("ich / esse / nicht / viel / Schokolade", ["Ich esse nicht viel Schokolade."]), ("ich / manchmal / Wurst / esse", ["Ich esse manchmal Wurst.", "Manchmal esse ich Wurst."]),
    ("ich / koche / Kartoffeln / mit / Gemüse", ["Ich koche Kartoffeln mit Gemüse."]), ("ich / esse / Salat / gern", ["Ich esse gern Salat."]),
    ("ich / kaufe / keine / Süßigkeiten", ["Ich kaufe keine Süßigkeiten."]),
]


def _satz(words_: str, accepted: list[str]) -> dict:
    return {"type": "word_order", "question": f"Bilde einen Satz: {words_}", "tokens": [w.strip() for w in words_.split("/")], "accepted": accepted}


# ---------- Sprechen (pp. 138-140) ----------

_SPR_Q = [
    ("Was essen Sie morgens zum Frühstück?", "Ich esse … zum Frühstück.", "Ich esse Brot und Käse zum Frühstück."),
    ("Was trinken Sie zum Frühstück?", "Ich trinke … zum Frühstück.", "Ich trinke Tee zum Frühstück."),
    ("Was essen Sie zum Mittagessen?", "Zum Mittagessen esse ich … .", "Zum Mittagessen esse ich Reis."),
    ("Was trinken Sie zum Mittagessen?", "Ich trinke … zum Mittagessen.", "Ich trinke Saft zum Mittagessen."),
    ("Was essen Sie zum Abendessen?", "Zum Abendessen esse ich … .", "Zum Abendessen esse ich Suppe."),
    ("Was trinken Sie am Abend?", "Ich trinke … am Abend.", "Ich trinke Wasser am Abend."),
    ("Wann können Sie morgens frühstücken?", "Ich kann um … Uhr frühstücken.", "Ich kann um 7 Uhr frühstücken."),
    ("Was möchten Sie zum Mittagessen essen?", "Ich möchte … zum Mittagessen essen.", "Ich möchte Nudeln zum Mittagessen essen."),
    ("Was dürfen Sie am Abend trinken?", "Ich darf … am Abend trinken.", "Ich darf Tee am Abend trinken."),
    ("Müssen Sie Gemüse essen?", "Ich muss … essen.", "Ich muss Gemüse essen."),
    ("Sollen Sie Obst essen?", "Ich soll … essen.", "Ich soll Obst essen."),
    ("Wollen Sie Kuchen essen?", "Ich will … essen.", "Ich will Kuchen essen."),
    ("Haben Sie kein Fleisch zu Mittag?", "Ich habe kein … zu Mittag.", "Ich habe kein Fleisch zu Mittag."),
    ("Haben Sie keine Süßigkeiten?", "Ich habe keine … .", "Ich habe keine Süßigkeiten."),
    ("Essen Sie nicht gern Fisch?", "Ich esse nicht gern … .", "Ich esse nicht gern Fisch."),
    ("Trinken Sie nicht oft Kaffee?", "Ich trinke nicht oft … .", "Ich trinke nicht oft Kaffee."),
]
_SPR_PROMPT = "Beantwortet die Fragen mit den richtigen Wörtern und sprecht. – Javob bering va gapiring. (Boshqa mahsulot ham mumkin.)"
_LEBENSMITTEL = (
    "\n\nLebensmittel und Getränke (S. 140) – oziq-ovqat mahsulotlari va ichimliklar, javobda ishlating:\n"
    "Frühstück: Brot (non), Butter (sariyog'), Marmelade (murabbo), Käse (pishloq), Wurst (kolbasa), Ei (tuxum) · Tee (choy), Kaffee (qahva), Saft (sharbat), Milch (sut), Kakao (kakao), Wasser (suv)\n"
    "Mittag- und Abendessen: Nudeln (makaron), Reis (guruch), Kartoffeln (kartoshka), Gemüse (sabzavot), Huhn (tovuq), Fisch (baliq) · Brot, Käse, Wurst, Salat (salat), Fleisch (go'sht), Suppe (sho'rva)\n"
    "Getränke: Wasser, Saft, Tee, Milch, Limonade (limonad), Kaffee, Bier (pivo)\n"
    "Gemüse und Obst: Gemüse, Salat, Karotten (sabzi), Paprika (bulg'or qalampiri), Brokkoli (brokkoli), Tomaten (pomidor) · Äpfel (olma), Bananen (banan), Orangen (apelsin), Trauben (uzum), Birnen (nok), Kirschen (gilos)\n"
    "Süßigkeiten: Kuchen (pirog), Kekse (pechenye), Schokolade (shokolad), Eis (muzqaymoq), Pralinen (pralin), Torte (tort)\n"
    "Fleisch und Fisch: Huhn (tovuq), Rind (mol go'shti), Schwein (cho'chqa go'shti), Wurst (kolbasa) · Fisch (baliq), Lachs (losos), Thunfisch (tunets), Forelle (forel), Sardinen (sardina), Garnelen (krevetka)\n"
    "Tipps: to'liq gap bilan javob bering; to'g'ri so'zni ishlating; talaffuz va ohangga e'tibor bering."
)

# ---------- Wortschatz (pp. 122, 133, 141-143) ----------

WORDS = (
    words([("deftig", "to'yimli, quyuq"), ("frisch", "yangi, toza"), ("das", "Gericht", "taom"), ("das", "Frühstück", "nonushta"), ("das", "Mittagessen", "tushlik"),
           ("das", "Abendessen", "kechki ovqat"), ("der", "Salat", "salat"), ("das", "Brot", "non")], "Nützliche Wörter (S. 122)")
    + words([("das", "Brot", "non"), ("die", "Butter", "sariyog'"), ("die", "Marmelade", "murabbo"), ("der", "Käse", "pishloq"), ("die", "Wurst", "kolbasa"), ("der", "Reis", "guruch"),
             ("die", "Nudeln", "makaron"), ("die", "Kartoffeln", "kartoshka"), ("das", "Gemüse", "sabzavot"), ("das", "Fleisch", "go'sht"), ("der", "Fisch", "baliq"),
             ("das", "Wasser", "suv")], "Wortschatz zum Text (S. 133)")
    + words([("das", "Brot", "non"), ("das", "Brötchen", "bulochka"), ("das", "Croissant", "kruassan")], "Brotwaren – non mahsulotlari")
    + words([("die", "Butter", "sariyog'"), ("die", "Margarine", "margarin")], "Fette – yog'lar")
    + words([("der", "Käse", "pishloq"), ("der", "Joghurt", "yogurt"), ("die", "Milch", "sut")], "Milchprodukte – sut mahsulotlari")
    + words([("die", "Marmelade", "murabbo"), ("die", "Schokolade", "shokolad"), ("der", "Kuchen", "pirog"), ("der", "Keks", "Kekse", "pechenye"), ("das", "Eis", "muzqaymoq"),
             ("die", "Praline", "pralin (konfet)"), ("die", "Torte", "tort")], "Aufstriche und Süßigkeiten – shirinliklar")
    + words([("die", "Wurst", "kolbasa"), ("das", "Huhn", "tovuq"), ("das", "Rindfleisch", "mol go'shti"), ("das", "Schweinefleisch", "cho'chqa go'shti")], "Fleisch und Wurst")
    + words([("der", "Fisch", "baliq"), ("der", "Lachs", "losos"), ("der", "Thunfisch", "tunets"), ("die", "Forelle", "forel"), ("die", "Sardine", "sardina"),
             ("die", "Garnele", "krevetka")], "Fisch – baliq")
    + words([("der", "Salat", "salat"), ("die", "Karotte", "sabzi"), ("die", "Paprika", "bulg'or qalampiri"), ("die", "Tomate", "pomidor"), ("die", "Gurke", "bodring"),
             ("der", "Brokkoli", "brokkoli")], "Gemüse – sabzavot")
    + words([("der", "Apfel", "olma"), ("die", "Banane", "banan"), ("die", "Orange", "apelsin"), ("die", "Traube", "uzum"), ("die", "Birne", "nok"), ("die", "Kirsche", "gilos")],
            "Obst – mevalar")
    + words([("das", "Wasser", "suv"), ("der", "Tee", "choy"), ("der", "Kaffee", "qahva"), ("der", "Saft", "sharbat"), ("die", "Milch", "sut"), ("die", "Limonade", "limonad"),
             ("das", "Bier", "pivo")], "Getränke – ichimliklar")
    + words([("die", "Suppe", "sho'rva"), ("die", "Nudeln", "makaron"), ("der", "Reis", "guruch"), ("die", "Kartoffel", "kartoshka")], "Suppen und warme Speisen")
    + words([("die", "Praline", "pralin"), ("die", "Torte", "tort"), ("der", "Kuchen", "pirog"), ("der", "Keks", "pechenye"), ("das", "Eis", "muzqaymoq")],
            "Spezialitäten – maxsus shirinliklar")
)


def items() -> list[dict]:
    return [
        base(L, "frage", 1, "Frage des Themas: Was essen die Deutschen?", page=121,
             prompt="Was essen die Deutschen? – Nemislar nima yeydilar?",
             questions=["Deftig und frisch: Die Deutschen essen gern deftig und frisch.", "Beliebte Gerichte: Bratwurst, Schnitzel, Sauerkraut, Kartoffeln und Brezeln",
                        "Das Frühstück: Meist Brot mit Wurst, Käse oder Marmelade", "Das Mittagessen: Oft gibt es eine warme Mahlzeit.",
                        "Das Abendessen: Gern etwas Leichtes, zum Beispiel Salat oder Brot"],
             min_duration=0, max_duration=RECORDER_CAP_SECONDS,
             metadata={"key_source": "Kalitlar S. 121-122 (Namuna): Die Deutschen essen gern deftig und frisch: Bratwurst, Schnitzel, Sauerkraut, Kartoffeln, Brezeln, Brot."}),
        base(L, "grammatik", 1, "Grammatik: Modalverben · nicht und kein", page="123-131",
             rules=[
                 {"title": "Modalverben: qoida", "html": _MODAL},
                 {"title": "können und müssen", "html": _KOENNEN_MUESSEN},
                 {"title": "wollen und sollen", "html": _WOLLEN_SOLLEN},
                 {"title": "dürfen und mögen", "html": _DUERFEN_MOEGEN},
                 {"title": "nicht = emas", "html": _NICHT},
                 {"title": "kein = yo'q, hech qanday", "html": _KEIN},
             ],
             exercises=[
                 exercise("Übungen Modalverben (1–15)", [text_gap(s, [a], question=_MODAL_INSTR) for s, a in _MODAL_EX[:15]],
                          instruction="Modal fe'l 2-o'rinda, asosiy fe'l (infinitiv) gap oxirida."),
                 exercise("Übungen Modalverben (16–30)", [text_gap(s, [a], question=_MODAL_INSTR) for s, a in _MODAL_EX[15:]]),
                 exercise("nicht – emas (1–10)", [text_gap(s, [a], question="Ergänzen Sie mit nicht. – nicht yozing.") for s, a in _NICHT_EX],
                          instruction="Ergänzen Sie mit nicht oder kein in der richtigen Form. – nicht yoki kein yozing. nicht – fe'l, sifat yoki butun gap uchun."),
                 exercise("kein – yo'q, hech qanday (1–10)", [text_gap(s, [a], question="Ergänzen Sie mit kein in der richtigen Form. – kein / keine / keinen.") for s, a in _KEIN_EX],
                          instruction="kein / keine – ot bilan. Ich habe kein Geld."),
             ]),
        base(L, "lesen", 1, "Lesen: Meine Essgewohnheiten", page="132-133",
             instruction="Lies den Text aufmerksam. Beantworte die Fragen. – Matnni diqqat bilan o'qing va savollarga javob bering.",
             metadata={"key_source": "Kalitlar S. 132-133 (Schlüssel + gleichwertige Kurzformen)"},
             passages=[{"title": "Meine Essgewohnheiten (Markus)", "text": TEXT_MARKUS}],
             questions=[short(q, a, max_length=300) for q, a in _LESEN_Q]),
        base(L, "hoeren", 1, "Hören: Sätze 1–20 (Essen und Trinken)", page="134-135",
             instruction=HOEREN_INSTRUCTION, metadata={"audio_label": "A1-6"}, audio_file="A1-6.mp3", transcript=HOEREN_TRANSCRIPT, questions=_hoeren_questions()),
        base(L, "schreiben_uebungen", 1, "Schreiben: Sätze bilden (1–10)", page=136,
             exercises=[exercise("Sätze 1–10", [_satz(w, a) for w, a in _SATZ[:10]], instruction="Bilde Sätze aus den Wörtern und schreibe sie richtig. – Gap tuzib yozing.")]),
        base(L, "schreiben_uebungen", 2, "Schreiben: Sätze bilden (11–20)", page=137,
             exercises=[exercise("Sätze 11–20", [_satz(w, a) for w, a in _SATZ[10:]], instruction="Bilde Sätze aus den Wörtern und schreibe sie richtig. – Gap tuzib yozing.")]),
        base(L, "sprechen", 1, "Fragen und Antworten 1–8", page=138, topic="Fragen und Antworten 1–8", prompt=_SPR_PROMPT,
             questions=[f"{q}  →  {a}" for q, a, _ in _SPR_Q[:8]], sample_answer=" ".join(s for _, _, s in _SPR_Q[:8]), response_type="dialog",
             min_duration=0, max_duration=RECORDER_CAP_SECONDS, metadata={"key_source": "Kalitlar S. 138-140 (namuna javoblar; boshqa mahsulot ham mumkin)"}),
        base(L, "sprechen", 2, "Fragen und Antworten 9–16 · Lebensmittel und Getränke", page="139-140", topic="Fragen und Antworten 9–16", prompt=_SPR_PROMPT + _LEBENSMITTEL,
             questions=[f"{q}  →  {a}" for q, a, _ in _SPR_Q[8:]], sample_answer=" ".join(s for _, _, s in _SPR_Q[8:]), response_type="dialog",
             min_duration=0, max_duration=RECORDER_CAP_SECONDS, metadata={"key_source": "Kalitlar S. 138-140 (namuna javoblar; boshqa mahsulot ham mumkin)"}),
        base(L, "wortschatz", 1, "Wortschatz Modul 6", page="122, 133, 141-143", words=WORDS, exercises=[], auto_practice=False),
    ] + wdh.items(2)
