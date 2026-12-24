"""Modul 3 — Das Leben in der Stadt — Grammatik: haben und sein · Bestimmter und unbestimmter Artikel (book pages 51-71).

51 cover, 52 Frage des Themas, 53-59 Grammatik (haben, sein, Artikel, 4 Fälle), 55-56 Aufgaben haben oder sein (30), 60-61 Test Artikel (20),
62 Lesen (Tom ist Koch / Anna ist Kellnerin), 63-64 Hören (A1-3, Dialoge im Restaurant), 65 Schreiben (haben oder sein, 20), 66-67 Sprechen
(Im Restaurant 1 + 2), 68-71 Wortschatz.

Keys (Kalitlar p. 2-3): Grammatik 30 + Test 20, Schreiben 20. Lesen (no questions, "o'qish va tarjima": the book prints no translation) and
Hören (dialogues printed on the pages, no written task) have no questions; Sprechen is a free pair exercise."""

from . import RECORDER_CAP_SECONDS, base, exercise, html_table, mc, text_gap, words
from . import wiederholung as wdh

L = 3
LESSON_TITLE = "Das Leben in der Stadt"
LESSON_DESCRIPTION = "Thema: Das Leben in der Stadt · Grammatik: haben und sein · Bestimmter und unbestimmter Artikel"
AUDIO = {"vizu-a1buch-l03-hoeren-01": "A1-3.mp3"}
RESOURCE_AUDIO = wdh.audio_resources(1)  # Wiederholung 1 (book pp. 72-78): audio A1-T1

IMAGES = [
    ("s52_berlin_skyline.webp", "EINFUEHRUNG", "Berliner Fernsehturm, das Rote Rathaus und der Kölner Dom (Buch, S. 52)", "Frage des Themas „Welche Städte kennen Sie in Deutschland?“"),
    ("s66_im_restaurant.webp", "HOEREN", "Ein Mann und eine Frau sprechen am Restauranttisch (Buch, S. 66)", "Zeichnung zu den Dialogen im Restaurant."),
    ("s66_im_restaurant.webp", "SPRECHEN", "Ein Mann und eine Frau sprechen am Restauranttisch (Buch, S. 66)", "Sprechen: Im Restaurant (Gast und Kellner)."),
]

# ---------- Grammatik (pp. 53-59) ----------

_HABEN = (
    "<p><b>haben</b> = „… bor“. Kimda bor? Fe'l shu shaxsga qarab o'zgaradi.</p>"
    + html_table(
        ["Kim?", "haben", "Misol", "Tarjima"],
        [["ich", "<b>habe</b>", "Ich habe ein Buch.", "Mening kitobim bor."], ["du", "<b>hast</b>", "Du hast Zeit.", "Sening vaqting bor."],
         ["er / sie / es", "<b>hat</b>", "Er hat einen Bruder.", "Uning akasi bor."], ["wir", "<b>haben</b>", "Wir haben eine Schule.", "Bizning maktabimiz bor."],
         ["ihr", "<b>habt</b>", "Ihr habt viele Freunde.", "Sizlarning do'stlaringiz ko'p."], ["sie / Sie", "<b>haben</b>", "Sie haben eine Frage.", "Ularda / Sizda savol bor."]],
    )
    + "<p><i>du bilan hast, er/sie/es bilan hat – bu ikkisida b tushib qoladi!</i></p>"
)
_SEIN = (
    "<p><b>sein</b> = „…man, …san, …dir“. Kim? Qanday? Qayerda? – shuni aytadi.</p>"
    + html_table(
        ["Kim?", "sein", "Misol", "Tarjima"],
        [["ich", "<b>bin</b>", "Ich bin Lehrer.", "Men o'qituvchiman."], ["du", "<b>bist</b>", "Du bist müde.", "Sen charchagansan."],
         ["er / sie / es", "<b>ist</b>", "Sie ist Studentin.", "U talaba (qiz)."], ["wir", "<b>sind</b>", "Wir sind zu Hause.", "Biz uydamiz."],
         ["ihr", "<b>seid</b>", "Ihr seid pünktlich.", "Sizlar vaqtida yurasizlar."], ["sie / Sie", "<b>sind</b>", "Sie sind freundlich.", "Ular / Siz muloyimsiz."]],
    )
    + "<p><i>sein butunlay o'zgaradi: bin, bist, ist, sind, seid, sind. Yod oling!</i></p>"
)
_ARTIKEL = (
    "<p>Nemis tilida har bir otning <b>artikli</b> bor. <b>der, die, das</b> – aniq (qaysi ekani ma'lum). <b>ein, eine</b> – noaniq (bitta, qandaydir).</p>"
    + html_table(
        ["Rod", "Aniq", "Noaniq", "Misol", "Tarjima"],
        [["Maskulin", "<b>der</b>", "<b>ein</b>", "Ein Lehrer liest. Der Lehrer ist nett.", "Bir o'qituvchi o'qiyapti. O'qituvchi yaxshi."],
         ["Feminin", "<b>die</b>", "<b>eine</b>", "Eine Lehrerin liest. Die Lehrerin ist nett.", "Bir o'qituvchi ayol o'qiyapti. U yaxshi."],
         ["Neutrum", "<b>das</b>", "<b>ein</b>", "Ein Buch ist hier. Das Buch ist neu.", "Bu yerda bir kitob bor. Kitob yangi."],
         ["Plural", "<b>die</b>", "–", "Die Lehrer lesen Bücher.", "O'qituvchilar kitob o'qiyapti."]],
    )
    + "<p><i>Otni doim artikli bilan yodlang: der Tisch, die Lampe, das Buch. Ko'plikda ein yo'q!</i></p>"
)
_BESTIMMT = (
    html_table(
        ["Kelishik", "Maskulin (der)", "Feminin (die)", "Neutrum (das)", "Plural (die)"],
        [["<b>Nominativ</b><br>kim? nima?", "<b>Der</b> Lehrer liest ein Buch.", "<b>Die</b> Lehrerin liest ein Buch.", "<b>Das</b> Buch ist interessant.",
          "<b>Die</b> Lehrer lesen Bücher."],
         ["<b>Genitiv</b><br>kimning?", "Das Buch <b>des</b> Lehrers ist interessant.", "Das Buch <b>der</b> Lehrerin ist interessant.",
          "Der Inhalt <b>des</b> Buches ist wichtig.", "Die Bücher <b>der</b> Lehrer sind wichtig."],
         ["<b>Dativ</b><br>kimga?", "Ich gebe <b>dem</b> Lehrer ein Buch.", "Ich gebe <b>der</b> Lehrerin ein Buch.", "Ich schenke <b>dem</b> Buch Aufmerksamkeit.",
          "Ich gebe <b>den</b> Lehrern Bücher."],
         ["<b>Akkusativ</b><br>kimni? nimani?", "Ich sehe <b>den</b> Lehrer.", "Ich sehe <b>die</b> Lehrerin.", "Ich lese <b>das</b> Buch.", "Ich sehe <b>die</b> Lehrer."]],
    )
    + "<p><i>Eng muhimi: Akkusativda faqat der → den o'zgaradi. „Aufmerksamkeit schenken“ = e'tibor bermoq.</i></p>"
)
_UNBESTIMMT = (
    html_table(
        ["Kelishik", "Maskulin", "Feminin", "Neutrum"],
        [["<b>Nominativ</b>", "<b>Ein</b> Lehrer liest ein Buch.", "<b>Eine</b> Lehrerin liest ein Buch.", "<b>Ein</b> Buch ist interessant."],
         ["<b>Genitiv</b>", "das Buch <b>eines</b> Lehrers", "das Buch <b>einer</b> Lehrerin", "der Inhalt <b>eines</b> Buches"],
         ["<b>Dativ</b>", "Ich gebe <b>einem</b> Lehrer ein Buch.", "Ich gebe <b>einer</b> Lehrerin ein Buch.", "Ich schenke <b>einem</b> Buch Aufmerksamkeit."],
         ["<b>Akkusativ</b>", "Ich sehe <b>einen</b> Lehrer.", "Ich sehe <b>eine</b> Lehrerin.", "Ich lese <b>ein</b> Buch."]],
    )
    + "<p><i>Plural (ko'plik)da noaniq artikl yo'q: Ich sehe Lehrer.</i></p>"
)

# ---------- Grammatik: Aufgaben (pp. 55-56) und Test (pp. 60-61) ----------

_HS = [
    ("Ich ___ ein Buch (kitob).", "habe"), ("Du ___ müde (charchagan).", "bist"), ("Er ___ Hunger (ochlik).", "hat"), ("Wir ___ zu Hause (uyda).", "sind"),
    ("Ihr ___ viele Freunde (ko'p do'stlar).", "habt"), ("Sie (ular) ___ Lehrer (o'qituvchi).", "sind"), ("Ich ___ eine Katze (mushuk).", "habe"),
    ("Du ___ pünktlich (vaqtida).", "bist"), ("Sie (ular) ___ ein Haus (uy).", "haben"), ("Wir ___ glücklich (baxtli).", "sind"),
    ("Er ___ krank (kasal).", "ist"), ("Ihr ___ ein Fahrrad (velosiped).", "habt"), ("Sie (ular) ___ viele Bücher (ko'p kitoblar).", "haben"),
    ("Ich ___ Zeit (vaqt).", "habe"), ("Du ___ laut (shovqinli).", "bist"),
    ("Es ___ klein (kichik).", "ist"), ("Wir ___ Schüler (o'quvchi).", "sind"), ("Ihr ___ Spaß (zavq, xursandchilik).", "habt"), ("Er ___ einen Bruder (aka).", "hat"),
    ("Sie (ular) ___ freundlich (muloyim).", "sind"), ("Ich ___ Hunger (ochlik).", "habe"), ("Du ___ eine Katze (mushuk).", "hast"), ("Er ___ zu Hause (uyda).", "ist"),
    ("Wir ___ viele Bücher (ko'p kitoblar).", "haben"), ("Ihr ___ müde (charchagan).", "seid"), ("Sie (ular) ___ ein Auto (mashina).", "haben"),
    ("Ich ___ glücklich (baxtli).", "bin"), ("Du ___ freundlich (muloyim).", "bist"), ("Es ___ klein (kichik).", "ist"), ("Wir ___ Lehrer (o'qituvchi).", "sind"),
]
_HS_INSTR = "Setzen Sie haben oder sein in der richtigen Form ein. – haben yoki sein fe'lini qo'ying."

_TEST_ART = [
    ("___ Mann liest ein Buch. (Erkak kitob o'qiyapti.)", ["Der", "Die", "Das"], "A"),
    ("Ich sehe ___ Frau im Garten. (Men ayolni bog'da ko'ryapman.)", ["der", "die", "das"], "B"),
    ("___ Kind spielt im Park. (Bola bog'da o'ynayapti.)", ["Der", "Die", "Das"], "C"),
    ("Ich gebe ___ Mann ein Geschenk. (Men erkakka sovg'a beryapman.)", ["der", "dem", "den"], "B"),
    ("Das Buch ___ Kindes ist interessant. (Bolaning kitobi qiziqarli.)", ["des", "der", "dem"], "A"),
    ("Ich sehe ___ Kinder auf der Straße. (Men ko'chada bolalarni ko'ryapman.)", ["die", "den", "das"], "A"),
    ("Ich gebe ___ Frau einen Apfel. (Men ayolga olma beryapman.)", ["die", "der", "dem"], "B"),
    ("___ Vater arbeitet in einer Firma. (Ota firmada ishlaydi.)", ["Der", "Die", "Das"], "A"),
    ("Ich sehe ___ Kind im Garten. (Men bolani bog'da ko'ryapman.)", ["den", "das", "die"], "B"),
    ("___ Spielsachen der Kinder sind neu. (Bolalarning o'yinchoqlari yangi.)", ["Die", "Der", "Des"], "A"),
    ("___ Mann liest ein Buch. (Bir erkak kitob o'qiyapti.)", ["Ein", "Eine", "Einer"], "A"),
    ("Ich sehe ___ Frau im Garten. (Men bir ayolni bog'da ko'ryapman.)", ["ein", "eine", "einer"], "B"),
    ("___ Kind spielt im Park. (Bir bola bog'da o'ynayapti.)", ["Ein", "Eine", "Einer"], "A"),
    ("Ich gebe ___ Mann ein Geschenk. (Men bir erkakka sovg'a beryapman.)", ["ein", "einen", "einem"], "C"),
    ("Ich gebe ___ Frau einen Apfel. (Men bir ayolga olma beryapman.)", ["ein", "eine", "einer"], "C"),
    ("___ Mann arbeitet in einer Firma. (Bir erkak firmada ishlaydi.)", ["Ein", "Eine", "Einer"], "A"),
    ("Ich sehe ___ Kind im Garten. (Men bir bolani bog'da ko'ryapman.)", ["ein", "eine", "einem"], "A"),
    ("Ich sehe ___ Frau im Park. (Men bir ayolni bog'da ko'ryapman.)", ["ein", "eine", "einer"], "B"),
    ("Ich gebe ___ Kind ein Spielzeug. (Men bir bolaga o'yinchoq beryapman.)", ["ein", "eine", "einem"], "C"),
    ("___ Frau liest im Park. (Bir ayol bog'da o'qiyapti.)", ["Ein", "Eine", "Einer"], "B"),
]
_TEST_INSTR = "Wählen Sie den richtigen Artikel. – To'g'ri artiklni tanlang."

# ---------- Lesen (p. 62): the book prints no translation and no questions ----------

TEXT_KOCH = ("Tom arbeitet in einem Restaurant. Er hat viele Rezepte. Er liebt es zu kochen. Heute ist das Restaurant sehr voll. Viele Gäste sind da. "
             "Tom hat viel Gemüse, Fleisch und andere Zutaten vorbereitet. Er ist sehr beschäftigt, aber er ist glücklich. Manchmal hat Tom Stress, aber er hat Spaß an seiner Arbeit. "
             "Am Ende des Tages ist Tom müde, aber er hat alles geschafft. Er ist zufrieden, weil die Gäste das Essen mögen.")
TEXT_KELLNERIN = ("Anna arbeitet in demselben Restaurant. Sie hat immer gute Laune. Sie bringt den Gästen das Essen. Heute ist das Restaurant sehr voll. Viele Gäste sind da. "
                  "Anna hat viele Bestellungen aufgenommen. Sie ist schnell und freundlich. Manchmal ist Anna gestresst, aber sie hat Spaß an ihrer Arbeit. "
                  "Am Ende des Tages ist Anna müde, aber sie hat alles gut gemacht. Sie ist zufrieden, weil die Gäste glücklich sind.")

# ---------- Hören (pp. 63-64; audio A1-3): the dialogues are printed in the book ----------

HOEREN_TRANSCRIPT = (
    "1\nKellner: Guten Tag! Haben Sie einen Tisch reserviert?\nGast 1: Ja, wir haben einen Tisch für zwei Personen.\nKellner: Sehr gut. Folgen Sie mir bitte.\n"
    "Gast 2: Danke. Der Tisch ist sehr schön.\n\n"
    "2\nKellner: Möchten Sie etwas trinken?\nGast 1: Ja, wir haben Durst. Ich hätte gern ein Glas Wasser.\nGast 2: Ich habe Lust auf einen Apfelsaft.\n"
    "Kellner: Sehr gut. Ich bringe Ihnen gleich die Getränke.\n\n"
    "3\nKellner: Sind Sie bereit zu bestellen?\nGast 1: Ja, ich habe Hunger. Ich nehme das Schnitzel mit Pommes.\n"
    "Gast 2: Ich habe schon lange Lust auf Pizza. Ich nehme die Margherita.\n\n"
    "4\nKellner: Haben Sie Allergien?\nGast 1: Nein, ich habe keine Allergien.\nGast 2: Ich auch nicht.\n\n"
    "5\nKellner: Hat es Ihnen geschmeckt?\nGast 1: Ja, das Essen war sehr lecker. Wir haben alles genossen.\nGast 2: Ja, alles war frisch. Wir sind sehr zufrieden.\n\n"
    "6\nKellner: Möchten Sie noch einen Kaffee oder ein Dessert?\nGast 1: Nein, danke. Wir haben genug.\nGast 2: Ja, wir sind satt.\n\n"
    "7\nKellner: Alles klar. Ich bringe Ihnen die Rechnung.\nGast 1: Vielen Dank! Wir haben heute einen schönen Abend gehabt.\nGast 2: Ja, es war sehr schön."
)

# ---------- Schreiben (p. 65) ----------

_SCHREIBEN = [
    ("Ich ___ heute viel Zeit.", "habe"), ("Du ___ sehr müde.", "bist"), ("Er ___ einen Bruder.", "hat"), ("Wir ___ heute in der Stadt.", "sind"),
    ("Ihr ___ ein schönes Haus.", "habt"), ("Sie (u, ayol) ___ Lehrerin.", "ist"), ("Ich ___ einen Kaffee.", "habe"), ("Anna ___ sehr freundlich.", "ist"),
    ("Wir ___ viele Aufgaben.", "haben"), ("Die Kinder ___ im Park.", "sind"), ("Jetzt ___ wir im Café.", "sind"), ("Mein Vater ___ Arzt.", "ist"),
    ("Ich ___ ein neues Buch.", "habe"), ("Du ___ heute sehr aktiv.", "bist"), ("Das Wetter ___ schön.", "ist"), ("Wir ___ am Wochenende viel Zeit.", "haben"),
    ("Ihr ___ viele gute Freunde.", "habt"), ("Ich ___ zwanzig Jahre alt.", "bin"), ("Er ___ Fußballspieler.", "ist"), ("Sie (ular) ___ aus Deutschland.", "sind"),
]

# ---------- Sprechen (pp. 66-67) ----------

_DIALOG_1 = [
    ("Guten Tag! Ich hätte gern einen Tisch.", "Guten Tag! Natürlich, bitte folgen Sie mir. Hier ist Ihr Tisch."),
    ("Danke schön. Kann ich bitte die Speisekarte haben?", "Ja, hier bitte. Möchten Sie etwas trinken?"),
    ("Ja, ein Wasser bitte.", "Kommt sofort."),
    ("Ich nehme die Pizza, bitte.", "Alles klar. Ich bringe das gleich."),
]
_DIALOG_2 = [
    ("Entschuldigung, kann ich noch Brot haben?", "Ja, natürlich. Bitte schön."),
    ("Vielen Dank! Das Essen schmeckt sehr gut.", "Das freut mich. Haben Sie alles, was Sie brauchen?"),
    ("Ja, alles ist gut. Kann ich die Rechnung haben?", "Natürlich, hier bitte."),
    ("Danke schön! Auf Wiedersehen!", "Auf Wiedersehen und einen schönen Tag noch!"),
]

# ---------- Wortschatz (pp. 68-71) ----------

WORDS = (
    words([("der", "Mann", "erkak, odam"), ("die", "Frau", "ayol"), ("das", "Kind", "bola"), ("der", "Vater", "ota"), ("die", "Mutter", "ona"),
           ("der", "Freund", "do'st (erkak)"), ("die", "Freundin", "do'st (ayol)"), ("die", "Kinder", "bolalar"), ("der", "Kellner", "ofitsiant"),
           ("die", "Kellnerin", "ofitsiant ayol")], "Shaxslar va kasblar")
    + words([("das", "Buch", "kitob"), ("das", "Handy", "telefon"), ("der", "Stift", "ruchka"), ("die", "Lampe", "chiroq"), ("das", "Auto", "mashina"),
             ("der", "Schlüssel", "kalit"), ("das", "Spielzeug", "o'yinchoq"), ("das", "Kleid", "ko'ylak")], "Buyumlar va narsalar")
    + words([("haben", "ega bo'lmoq"), ("sein", "bo'lmoq"), ("lesen", "o'qimoq"), ("sehen", "ko'rmoq"), ("geben", "bermoq"), ("nehmen", "olmoq"),
             ("arbeiten", "ishlamoq"), ("kochen", "pishirmoq"), ("trinken", "ichmoq"), ("essen", "yemoq"), ("bezahlen", "to'lamoq"), ("finden", "topmoq"),
             ("schlafen", "uxlamoq"), ("lernen", "o'rganmoq"), ("mögen", "yoqtirmoq"), ("brauchen", "kerak bo'lmoq"), ("es gibt", "bor (mavjud)")], "Fe'llar (A1)")
    + words([("gut", "yaxshi"), ("lecker", "mazali"), ("frisch", "yangi (uzilgan)"), ("groß", "katta"), ("klein", "kichik"), ("schön", "chiroyli"),
             ("sauber", "toza"), ("freundlich", "muloyim, samimiy"), ("beschäftigt", "band"), ("müde", "charchagan"), ("zufrieden", "mamnun"),
             ("hungrig", "qorni och"), ("durstig", "chanqagan"), ("glücklich", "baxtli"), ("voll", "to'la, gavjum"), ("schnell", "tez"),
             ("manchmal", "ba'zan")], "Sifatlar va boshqa so'zlar")
    + words([("das", "Restaurant", "restoran"), ("der", "Tisch", "stol"), ("der", "Stuhl", "stul"), ("die", "Speisekarte", "menyu"), ("das", "Essen", "taom"),
             ("das", "Getränk", "ichimlik"), ("die", "Rechnung", "hisob"), ("der", "Kaffee", "qahva"), ("der", "Saft", "sharbat"), ("das", "Wasser", "suv"),
             ("das", "Brot", "non"), ("die", "Pizza", "pitsa"), ("das", "Schnitzel", "shnitsel"), ("die", "Pommes (Pl.)", "kartoshka fri")], "Restoran so'zlari")
)


def _dialog(pairs) -> list[str]:
    return [f"Gast: {g}  →  Kellner: {k}" for g, k in pairs]


def items() -> list[dict]:
    return [
        base(L, "frage", 1, "Frage des Themas: Welche Städte kennen Sie in Deutschland?", page=52,
             prompt="Welche Städte kennen Sie in Deutschland? – Germaniyaning qaysi shaharlarini bilasiz?",
             questions=["Berlin: Berlin ist die Hauptstadt. / Berlin – poytaxt.", "München: München ist im Süden. / Myunxen janubda.",
                        "Hamburg: Hamburg hat einen Hafen. / Gamburgda port bor.", "Köln: In Köln ist der Dom. / Kyolnda katta sobor bor.",
                        "Frankfurt: Frankfurt hat viele Banken. / Frankfurtda bank ko'p."],
             min_duration=0, max_duration=RECORDER_CAP_SECONDS),
        base(L, "grammatik", 1, "Grammatik: haben und sein · Artikel", page="53-61",
             rules=[
                 {"title": "haben – ega bo'lmoq", "html": _HABEN},
                 {"title": "sein – bo'lmoq", "html": _SEIN},
                 {"title": "Artikel: aniq va noaniq", "html": _ARTIKEL},
                 {"title": "Bestimmter Artikel: 4 ta kelishik", "html": _BESTIMMT},
                 {"title": "Unbestimmter Artikel: ein / eine", "html": _UNBESTIMMT},
             ],
             exercises=[
                 exercise("Aufgaben: haben oder sein (1–15)", [text_gap(s, [a], question=_HS_INSTR) for s, a in _HS[:15]],
                          instruction="Namuna: Ich ... Durst. → Ich habe Durst. Avval kim? ga qarang, keyin fe'l shaklini tanlang."),
                 exercise("Aufgaben: haben oder sein (16–30)", [text_gap(s, [a], question=_HS_INSTR) for s, a in _HS[15:]]),
                 exercise("Test: Artikel der, die, das (1–10)", [mc(q, o, a) for q, o, a in _TEST_ART[:10]], instruction=_TEST_INSTR),
                 exercise("Test: Artikel ein, eine (11–20)", [mc(q, o, a) for q, o, a in _TEST_ART[10:]], instruction=_TEST_INSTR),
             ]),
        base(L, "lesen", 1, "Lesen: Tom und Anna im Restaurant", page=62,
             instruction="Lesen Sie die Texte. – Matnlarni o'qing.",
             metadata={"note": "Kitobda bu matnlar uchun savol va tarjima yo'q (Kalitlar, S. 62): matn savolsiz ko'rsatiladi."},
             passages=[{"title": "Tom ist Koch", "text": TEXT_KOCH}, {"title": "Anna ist Kellnerin", "text": TEXT_KELLNERIN}], questions=[]),
        base(L, "hoeren", 1, "Hören: Dialoge im Restaurant", page="63-64",
             instruction="Hören Sie die Dialoge im Restaurant. – Restorandagi dialoglarni tinglang.",
             metadata={"audio_label": "A1-3", "note": "Kitobda dialoglar sahifada beriladi, yozma topshiriq yo'q (Kalitlar, S. 63-64): audio va matn savolsiz."},
             audio_file="A1-3.mp3", transcript=HOEREN_TRANSCRIPT, questions=[]),
        base(L, "schreiben_uebungen", 1, "Schreiben: haben oder sein", page=65,
             exercises=[exercise("haben oder sein (Präsens)", [text_gap(s, [a], question="Ergänzen Sie haben oder sein im Präsens. – haben yoki sein (hozirgi zamon).")
                                                          for s, a in _SCHREIBEN], instruction="Tipp: Achten Sie auf das Personalpronomen. – Olmoshga e'tibor bering.")]),
        base(L, "sprechen", 1, "Im Restaurant (1)", page=66, topic="Im Restaurant (1)",
             prompt="Üben Sie die Dialoge im Restaurant! – Juft bo'lib mashq qiling.", questions=_dialog(_DIALOG_1), response_type="dialog",
             min_duration=0, max_duration=RECORDER_CAP_SECONDS),
        base(L, "sprechen", 2, "Im Restaurant (2)", page=67, topic="Im Restaurant (2)",
             prompt="Üben Sie die Dialoge im Restaurant! – Juft bo'lib mashq qiling.", questions=_dialog(_DIALOG_2), response_type="dialog",
             min_duration=0, max_duration=RECORDER_CAP_SECONDS),
        base(L, "wortschatz", 1, "Wortschatz Modul 3", page="68-71", words=WORDS, exercises=[], auto_practice=False),
    ] + wdh.items(1)
