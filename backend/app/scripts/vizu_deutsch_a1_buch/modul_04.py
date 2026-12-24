"""Modul 4 — Mein Zimmer ist gemütlich — Grammatik: Possessivpronomen (book pages 79-96).

79 cover, 80 Frage des Themas, 81-83 Grammatik (Possessivpronomen, mein/meine/meinen, Dativ und Genitiv), 84-85 Test (20), 86-88 Lesen (3 Texte,
no questions), 89 Hören (A1-4, 10 questions), 90-92 Schreiben (Vorlage, Beispieltext, neue Wörter), 93 Sprechen (6 Fragen), 94-96 Wortschatz.

Keys (Kalitlar p. 3): Test 20, Hören 10. Lesen has no task ("o'qish va tarjima"); Schreiben / Sprechen are free answers (Namuna in the Kalitlar)."""

from . import RECORDER_CAP_SECONDS, base, exercise, html_table, mc, words

L = 4
LESSON_TITLE = "Mein Zimmer ist gemütlich"
LESSON_DESCRIPTION = "Thema: Mein Zimmer ist gemütlich · Grammatik: Possessivpronomen"
AUDIO = {"vizu-a1buch-l04-hoeren-01": "A1-4.mp3"}

IMAGES = [
    ("s80_wohnungen_berlin.webp", "EINFUEHRUNG", "Berliner Altbauhäuser mit Balkonen und dem Fernsehturm (Buch, S. 80)", "Frage des Themas „Wie sind die Wohnungen der Deutschen?“"),
    ("s86_nikos_zimmer.webp", "LESEN", "Das blaue Zimmer von Niko (Buch, S. 86)", "Zeichnung zum Text „Mein Zimmer“."),
    ("s87_marias_zimmer.webp", "LESEN", "Das rosa Zimmer von Maria (Buch, S. 87)", "Zeichnung zum Text „Das Zimmer von Maria“."),
    ("s88_alberts_zimmer.webp", "LESEN", "Das Zimmer von Albert mit Computer und Fußballposter (Buch, S. 88)", "Zeichnung zum Text „Das Zimmer von Albert“."),
    ("s91_azizs_zimmer.webp", "SCHREIBEN", "Das Zimmer von Aziz mit Bett, Schreibtisch und Regal (Buch, S. 91)", "Zeichnung zum Beispieltext „Mein Zimmer von Aziz“."),
    ("s93_zimmer.webp", "SPRECHEN", "Ein Zimmer mit Bett, Schreibtisch, Regal und Schrank (Buch, S. 93)", "Zeichnung zum Sprechen über das eigene Zimmer."),
    ("s94_zimmer_und_moebel.webp", "WORTSCHATZ", "Zehn Zeichnungen: Schlafzimmer, Wohnzimmer, Küche, Bad, Kinderzimmer, Arbeitszimmer, Flur, Esszimmer, Balkon, Garten (Buch, S. 94)",
     "Bilder zu den Wörtern „Zimmer und Möbel“."),
]

# ---------- Grammatik (pp. 81-83) ----------

_POSS = (
    "<p><b>Possessivpronomen</b> – egalik olmoshlari: <b>kimniki?</b></p>"
    + html_table(
        ["Kim?", "Kimniki?", "Misol", "Tarjima"],
        [["ich", "<b>mein</b>", "Das ist mein Buch.", "mening"], ["du", "<b>dein</b>", "Ist das dein Zimmer?", "sening"],
         ["er", "<b>sein</b>", "Das ist sein Auto.", "uning (erkak)"], ["sie", "<b>ihr</b>", "Das ist ihr Fahrrad.", "uning (ayol)"],
         ["es", "<b>sein</b>", "Das ist sein Spielzeug.", "uning"], ["wir", "<b>unser</b>", "Das ist unser Haus.", "bizning"],
         ["ihr", "<b>euer</b>", "Das ist euer Hund.", "sizlarning"], ["sie (Pl.)", "<b>ihr</b>", "Das ist ihr Garten.", "ularning"],
         ["Sie", "<b>Ihr</b>", "Ist das Ihr Auto?", "Sizning"]],
    )
    + "<p><i>Bu so'z kimniki ekanini aytadi va doim otdan oldin turadi.</i></p>"
)
_MEIN = (
    "<p>Oxiri otning rodiga qarab o'zgaradi. Avval ikkita oson kelishikni o'rganing.</p>"
    + html_table(
        ["Kelishik", "der (Maskulin)", "die (Feminin)", "das (Neutrum)", "die (Plural)"],
        [["<b>Nominativ</b><br>Wer? Was?", "mein", "mein<b>e</b>", "mein", "mein<b>e</b>"],
         ["<b>Akkusativ</b><br>Wen? Was?", "mein<b>en</b>", "mein<b>e</b>", "mein", "mein<b>e</b>"]],
    )
    + "<p>Das ist <b>mein</b> Bruder. – Bu mening akam.<br>Ich sehe <b>meinen</b> Bruder. – Men akamni ko'ryapman.<br>Das ist <b>meine</b> Tasche. – Bu mening sumkam.</p>"
    + "<p><i>die va ko'plik oldida → -e. Akkusativda der oldida → -en.</i></p>"
)
_DATIV = (
    html_table(
        ["Kelishik", "der", "die", "das", "Plural"],
        [["<b>Dativ</b> – Wem?", "mein<b>em</b>", "mein<b>er</b>", "mein<b>em</b>", "mein<b>en</b>"],
         ["<b>Genitiv</b> – Wessen?", "mein<b>es</b>", "mein<b>er</b>", "mein<b>es</b>", "mein<b>er</b>"]],
    )
    + "<p>In <b>meinem</b> Zimmer ist ein Bett. – Xonamda karavot bor.<br>An <b>meiner</b> Wand hängt ein Bild. – Devorimda rasm osig'liq.<br>"
    "Das ist das Auto <b>meines</b> Vaters. – Bu otamning mashinasi.</p>"
    + html_table(
        ["Qo'shimcha", "Qachon?"],
        [["<b>-es</b>", "Genitiv: Maskulin / Neutrum"], ["<b>-er</b>", "Genitiv: Feminin / Plural; Dativ: Feminin"], ["<b>-em</b>", "Dativ: Maskulin / Neutrum"],
         ["<b>-en</b>", "Dativ: Plural; Akkusativ: Maskulin"], ["<b>Ø</b>", "Nominativ: Maskulin / Neutrum (qo'shimchasiz)"]],
    )
    + "<p><i>dein, sein, ihr, unser, euer, Ihr ham xuddi mein kabi o'zgaradi.</i></p>"
)

# ---------- Test (pp. 84-85): Wählen Sie die richtige Form ----------

_TEST = [
    ("Das ist ___ Buch.", ["mein", "meine", "meines", "meinen"], "A"), ("Ist das ___ Handy?", ["dein", "deine", "deines", "deinen"], "A"),
    ("Hier ist ___ Schlüssel.", ["sein", "seine", "seines", "seinen"], "A"), ("Das ist ___ Fahrrad.", ["ihr", "ihre", "ihres", "ihren"], "A"),
    ("Ich sehe ___ Bruder.", ["mein", "meine", "meines", "meinen"], "D"), ("Wir besuchen ___ Oma.", ["unser", "unsere", "unseres", "unseren"], "B"),
    ("Das ist ___ Haus.", ["euer", "eure", "eures", "euren"], "A"), ("Er zeigt ___ Auto.", ["sein", "seine", "seines", "seinen"], "A"),
    ("Ich putze ___ Zimmer.", ["mein", "meine", "meines", "meinen"], "A"), ("Sie liest ___ Buch.", ["ihr", "ihre", "ihres", "ihren"], "A"),
    ("Das ist ___ Hund.", ["unser", "unsere", "unseres", "unseren"], "A"), ("Ist das ___ Stift?", ["dein", "deine", "deines", "deinen"], "A"),
    ("Das sind ___ Eltern.", ["sein", "seine", "seines", "seinen"], "B"), ("Ich nehme ___ Tasche.", ["mein", "meine", "meines", "meinen"], "B"),
    ("Wir machen ___ Hausaufgaben.", ["unser", "unsere", "unseres", "unseren"], "B"), ("Das ist ___ Idee.", ["euer", "eure", "eures", "euren"], "B"),
    ("Er trägt ___ Jacke.", ["sein", "seine", "seines", "seinen"], "B"), ("Sie öffnet ___ Tür.", ["ihr", "ihre", "ihres", "ihren"], "B"),
    ("Ich habe ___ Ball.", ["mein", "meine", "meines", "meinen"], "D"), ("Das sind ___ Freunde.", ["unser", "unsere", "unseres", "unseren"], "B"),
]
_TEST_INSTR = "Wählen Sie die richtige Form. – To'g'ri shaklni tanlang."

# ---------- Lesen (pp. 86-88): the book prints no questions and no translation ----------

TEXT_NIKO = ("Hallo! Ich heiße Niko.\nDas ist mein Zimmer. Mein Zimmer ist klein, aber gemütlich. In meinem Zimmer gibt es ein Bett, einen Tisch und einen Stuhl.\n"
             "Auf meinem Tisch liegen meine Bücher und mein Heft. Neben meinem Bett steht meine Lampe. Mein Fenster ist groß.\n"
             "Ich lerne und lese gern in meinem Zimmer. Mein Zimmer gefällt mir sehr.")
TEXT_MARIA = ("Maria ist meine Schwester.\nDas ist ihr Zimmer. Ihr Zimmer ist schön und sauber. In ihrem Zimmer gibt es ein Bett, einen Tisch und einen Schrank.\n"
              "Auf ihrem Tisch liegen ihre Bücher und ihr Handy. An ihrer Wand hängen Fotos.\n"
              "Maria liest gern in ihrem Zimmer. Ihr Zimmer gefällt ihr sehr.")
TEXT_ALBERT = ("Albert ist mein Bruder.\nDas ist sein Zimmer. Sein Zimmer ist groß und modern. In seinem Zimmer gibt es ein Bett, einen Tisch und einen Computer.\n"
               "Auf seinem Tisch stehen sein Computer und seine Bücher. Sein Fenster ist groß.\n"
               "Albert macht seine Hausaufgaben in seinem Zimmer. Sein Zimmer gefällt ihm sehr.")

# ---------- Hören (p. 89; audio A1-4) ----------

HOEREN_TRANSCRIPT = (
    "Mann: Hallo! Ich heiße Alex. Ich bin zwanzig Jahre alt.\n"
    "Mann: Das ist mein Zimmer. Mein Zimmer ist schön, sauber und hell.\n"
    "Mann: Ich habe ein Bett, einen Tisch und einen Stuhl. Auf dem Tisch steht mein Computer.\n"
    "Mann: Für meine Kleidung habe ich einen Schrank.\n"
    "Mann: In meinem Zimmer gibt es ein großes Fenster.\n"
    "Mann: An der Wand hängen Bilder.\n"
    "Mann: In meinem Zimmer lerne ich oft.\n"
    "Mann: Manchmal lese ich Bücher oder höre Musik.\n"
    "Mann: Ich mag mein Zimmer sehr. Es ist mein Lieblingsplatz zu Hause."
)
_HOEREN = [
    ("Wie heißt die Person?", ["Max", "Alex", "Tom"], "B"),
    ("Wie alt ist er?", ["19 Jahre alt", "20 Jahre alt", "21 Jahre alt"], "B"),
    ("Wie ist sein Zimmer?", ["schön, sauber und hell", "klein und dunkel", "alt und schmutzig"], "A"),
    ("Was steht auf dem Tisch?", ["ein Fernseher", "ein Computer", "eine Lampe"], "B"),
    ("Was hat er für seine Kleidung?", ["einen Schrank", "ein Regal", "einen Koffer"], "A"),
    ("Was gibt es in seinem Zimmer?", ["ein großes Fenster", "zwei Türen", "einen Balkon"], "A"),
    ("Was hängt an der Wand?", ["Uhren", "Bilder", "Spiegel"], "B"),
    ("Was macht er oft in seinem Zimmer?", ["Er schläft.", "Er lernt.", "Er kocht."], "B"),
    ("Was macht er manchmal?", ["Bücher lesen oder Musik hören", "Fußball spielen", "einkaufen gehen"], "A"),
    ("Warum mag er sein Zimmer?", ["Es ist sehr groß.", "Es ist sein Lieblingsplatz zu Hause.", "Es hat einen Fernseher."], "B"),
]

# ---------- Schreiben (pp. 90-92) ----------

SCHREIBEN_PROMPT = (
    "Schreiben Sie über Ihr Zimmer. – Xonangiz haqida yozing (shablon).\n\n"
    "1. Kirish – o'zingizni tanishtiring: Ich heiße … Das ist mein Zimmer.\n"
    "2. Xona haqida – umumiy gap: Mein Zimmer ist … (groß / klein / schön / gemütlich / modern).\n"
    "3. Nima bor? – asosiy narsalar: In meinem Zimmer gibt es … (ein Bett, einen Tisch, einen Schrank …).\n"
    "4. Batafsil – qayerda joylashgani: Mein Bett steht … Auf meinem Tisch liegen … Neben … steht … Über … hängt / steht …\n"
    "5. Ranglar va bezaklar: Die Wände sind … An der Wand hängen … Mein Zimmer ist hell / bunt / modern / schön.\n"
    "6. Siz nima qilasiz? – Ich lerne / lese / höre Musik / spiele … in meinem Zimmer.\n"
    "7. Yoqadimi? – Ich mag mein Zimmer sehr, weil …\n"
    "8. Yakuniy gap: Das ist mein Zimmer. Ich bin gern in meinem Zimmer.\n\n"
    "Maslahat: Oddiy gaplar yozing. Rangli so'zlardan foydalaning. O'z xonangizni tasvirlang!\n\n"
    "To'liq namuna – Mein Zimmer von Aziz (S. 91):\n"
    "Ich heiße Aziz. Das ist mein Zimmer. Mein Zimmer ist groß, modern und sehr gemütlich. In meinem Zimmer gibt es ein Bett, einen Schreibtisch, einen Stuhl, "
    "einen Kleiderschrank und ein Regal. Mein Bett steht neben meinem Fenster. Auf meinem Schreibtisch stehen mein Laptop, meine Bücher, mein Heft und meine Lampe. "
    "Neben meinem Bett steht mein Rucksack. Über dem Bett hängt ein Poster. An der Wand hängen meine Fotos und ein Kalender. "
    "Auf meinem Regal stehen meine Trophäen, meine Spiele und mein Fußball. Die Wände sind hellblau, das macht mein Zimmer hell. "
    "Ich lerne, höre Musik und spiele Fußball in meinem Zimmer. Ich mag mein Zimmer sehr, weil es schön, sauber und ruhig ist. "
    "Das ist mein Zimmer. Ich bin gern in meinem Zimmer!\n\n"
    "Yangi so'zlar (S. 92): gemütlich – shinam, qulay · modern – zamonaviy · der Schreibtisch – yozuv stoli · der Kleiderschrank – kiyim shkafi · das Regal – javon · "
    "die Trophäe – sovrin, kubok · der Rucksack – ryukzak · der Kalender – taqvim · hell – yorug' · sauber – toza · ruhig – tinch"
)
SCHREIBEN_KEY = "Kalitlar S. 90-92: erkin yozma ish (namuna – Aziz matni, S. 91)."

# ---------- Sprechen (p. 93) ----------

_SPRECHEN = [
    "Wie ist dein Zimmer? – Xonangiz qanday?", "Was gibt es in deinem Zimmer? – Xonangizda nima bor?",
    "Wo stehen die Möbel in deinem Zimmer? – Mebellar xonangizda qayerda turibdi?", "Was hast du in deinem Zimmer? – Xonangizda nimalaringiz bor?",
    "Welche Farben hat dein Zimmer? – Xonangiz qaysi ranglarda?", "Warum magst du dein Zimmer? – Nega xonangizni yoqtirasiz?",
]

# ---------- Wortschatz (pp. 94-96) ----------

WORDS = (
    words([("das", "Schlafzimmer", "yotoqxona"), ("das", "Wohnzimmer", "mehmonxona"), ("die", "Küche", "oshxona"), ("das", "Badezimmer", "hammom"),
           ("das", "Kinderzimmer", "bolalar xonasi"), ("das", "Arbeitszimmer", "ish xonasi"), ("der", "Flur", "yo'lak"), ("das", "Esszimmer", "ovqatlanish xonasi"),
           ("der", "Balkon", "balkon"), ("der", "Garten", "bog'")], "A. Xonalar (10 ta)")
    + words([("das", "Bett", "karavot"), ("der", "Tisch", "stol"), ("der", "Stuhl", "stul"), ("der", "Schrank", "shkaf"), ("der", "Kleiderschrank", "kiyim shkafi"),
             ("der", "Schreibtisch", "yozuv stoli"), ("das", "Regal", "javon"), ("das", "Sofa", "divan"), ("der", "Sessel", "kreslo"), ("die", "Lampe", "chiroq"),
             ("der", "Teppich", "gilam"), ("der", "Spiegel", "ko'zgu"), ("die", "Kommode", "komod"), ("das", "Fenster", "deraza"), ("die", "Tür", "eshik"),
             ("der", "Vorhang", "parda"), ("die", "Wand", "devor"), ("das", "Bild", "rasm"), ("die", "Uhr", "soat"), ("der", "Fernseher", "televizor"),
             ("der", "Kühlschrank", "muzlatkich"), ("der", "Herd", "plita"), ("die", "Waschmaschine", "kir yuvish mashinasi"), ("das", "Waschbecken", "qo'l yuvgich")],
            "B. Möbel und Sachen – mebel va buyumlar (24 ta)")
    + words([("schön", "chiroyli"), ("sauber", "toza"), ("groß", "katta"), ("klein", "kichik"), ("hell", "yorug'"), ("gemütlich", "shinam, qulay")],
            "C. Nützliche Wörter – foydali so'zlar (6 ta)")
)


def items() -> list[dict]:
    return [
        base(L, "frage", 1, "Frage des Themas: Wie sind die Wohnungen der Deutschen?", page=80,
             prompt="Wie sind die Wohnungen der Deutschen? – Nemislarning xonadonlari qanday?",
             questions=["Moderne Wohnungen: Viele Wohnungen sind modern. / Ko'p uylar zamonaviy.",
                        "Typische Ausstattung: Es gibt Küche und Bad. / Oshxona va hammom bor.",
                        "Größe und Stil: Groß oder klein? / Kattami yoki kichikmi?",
                        "Komfort und Gemütlichkeit: Die Wohnung ist gemütlich. / Uy shinam."],
             min_duration=0, max_duration=RECORDER_CAP_SECONDS),
        base(L, "grammatik", 1, "Grammatik: Possessivpronomen", page="81-85",
             rules=[
                 {"title": "Possessivpronomen: kimniki?", "html": _POSS},
                 {"title": "mein / meine / meinen", "html": _MEIN},
                 {"title": "Dativ und Genitiv", "html": _DATIV},
             ],
             exercises=[
                 exercise("Test: Possessivpronomen (1–10)", [mc(q, o, a) for q, o, a in _TEST[:10]], instruction=_TEST_INSTR + " Tipp: Kim egasi? Otning rodi va kelishigi qanday?"),
                 exercise("Test: Possessivpronomen (11–20)", [mc(q, o, a) for q, o, a in _TEST[10:]], instruction=_TEST_INSTR),
             ]),
        base(L, "lesen", 1, "Lesen: Mein Zimmer", page="86-88",
             instruction="Lesen Sie den Text. – Matnni o'qing.",
             metadata={"note": "Kitobda bu matnlar uchun savol va tarjima yo'q (Kalitlar, S. 86-88): matnlar savolsiz ko'rsatiladi."},
             passages=[{"title": "Mein Zimmer (Niko)", "text": TEXT_NIKO}, {"title": "Das Zimmer von Maria", "text": TEXT_MARIA},
                       {"title": "Das Zimmer von Albert", "text": TEXT_ALBERT}], questions=[]),
        base(L, "hoeren", 1, "Hören: Alex und sein Zimmer", page=89,
             instruction="Hören Sie den Text und kreuzen Sie die richtige Antwort an. – Tinglang va belgilang.",
             metadata={"audio_label": "A1-4"}, audio_file="A1-4.mp3", transcript=HOEREN_TRANSCRIPT,
             questions=[mc(q, o, a) for q, o, a in _HOEREN]),
        base(L, "schreiben", 1, "Schreiben: Mein Zimmer", page="90-92", prompt=SCHREIBEN_PROMPT, task_type="description",
             audience="Mein Zimmer. – Mening xonam.", ai_instructions=SCHREIBEN_KEY, metadata={"key_source": "Kalitlar S. 90-92 (erkin yozma ish)"}),
        base(L, "sprechen", 1, "Thema: Mein Zimmer", page=93, topic="Mein Zimmer",
             prompt="Savollarga javob bering. To'liq gaplar bilan gapiring. – Eslatma: To'liq gaplar tuzing. O'z fikringizni erkin ifodalang!\n\n"
                    "Foydali so'zlar: mein / meine / meinem · in meinem Zimmer · es gibt · neben / auf / an · ich habe · ich mag …, weil …",
             questions=_SPRECHEN,
             sample_answer=("Mein Zimmer ist klein und gemütlich. Es gibt ein Bett, einen Tisch und einen Schrank. Das Bett steht neben dem Fenster. "
                            "Ich habe Bücher und einen Computer. Mein Zimmer ist blau und weiß. Ich mag mein Zimmer, weil es ruhig ist."),
             response_type="monolog", min_duration=0, max_duration=RECORDER_CAP_SECONDS, metadata={"key_source": "Kalitlar S. 93 (Namuna)"}),
        base(L, "wortschatz", 1, "Wortschatz Modul 4", page="94-96", words=WORDS, exercises=[], auto_practice=False),
    ]
