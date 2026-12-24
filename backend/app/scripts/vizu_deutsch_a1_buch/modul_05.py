"""Modul 5 — Warum stellt man in Deutschland die Uhr um? — Grammatik: Ja/Nein-Fragen · W-Fragen · Uhrzeiten (book pages 97-119).

97 cover, 98 Frage des Themas, 99-100 Ja/Nein-Fragen, 101-102 W-Fragen, 103-104 Aufgaben (20 Sätze → Ja/Nein-Frage + W-Frage), 105-107 Uhrzeiten (formal / informal),
108 Uhrzeiten eintragen (12 Uhren), 109-111 Lesen (Tom, Anna + 6 Fragen), 112-113 Hören (A1-5, Lückentext deutsch + usbekisch), 114 Schreiben (Mein Tagesablauf),
115-116 Sprechen (Ja/Nein-Fragen, W-Fragen), 117-119 Wortschatz.

Keys (Kalitlar p. 3-4): Aufgaben 1-20 (Ja/Nein-Frage | W-Frage; W-Frage nur als Namuna, "boshqa to'g'ri so'roq so'zi ham mumkin" → Alternativen mit Wann / Warum / Wo / Wie
werden zusätzlich akzeptiert), Uhrzeiten 1-12, Lesen 1-6, Hören 1-9 (+ usbekische Übersetzung). Schreiben / Sprechen: freie Antworten (Namuna in the Kalitlar)."""

from . import RECORDER_CAP_SECONDS, base, exercise, gap, gap_paragraphs, html_table, mc, words

L = 5
LESSON_TITLE = "Warum stellt man in Deutschland die Uhr um?"
LESSON_DESCRIPTION = "Thema: Warum stellt man in Deutschland die Uhr um? · Grammatik: Ja/Nein-Fragen · W-Fragen · Die Uhrzeiten"
AUDIO = {"vizu-a1buch-l05-hoeren-01": "A1-5.mp3"}

IMAGES = [
    ("s98_uhren_umstellen.webp", "EINFUEHRUNG", "Zwei Uhren zeigen die Zeitumstellung: 02:00 auf 03:00 und 03:00 auf 02:00 (Buch, S. 98)", "Frage des Themas „Warum stellt man in Deutschland die Uhr um?“"),
    ("s108_uhren.webp", "GRAMMATIK", "Zwölf Uhren mit verschiedenen Uhrzeiten, nummeriert von 1 bis 12 (Buch, S. 108)", "Zeichnungen zur Aufgabe „Wie viel Uhr ist es? Trage beide Uhrzeiten ein.“"),
    ("s109_tom.webp", "LESEN", "Tom schreibt am Tisch in sein Heft (Buch, S. 109)", "Zeichnung zum Text „Tom“."),
    ("s110_anna.webp", "LESEN", "Anna arbeitet im Café (Buch, S. 110)", "Zeichnung zum Text „Anna“."),
    ("s112_fussball.webp", "HOEREN", "Zwei Jungen spielen Fußball im Park (Buch, S. 112)", "Zeichnung zum Hörtext „Mein Wochenende“."),
    ("s113_lesen.webp", "HOEREN", "Ein Junge sitzt im Sessel und liest ein Buch (Buch, S. 113)", "Zeichnung zur usbekischen Übersetzung des Hörtextes."),
]

# ---------- Grammatik (pp. 99-102, 105-107) ----------

_JA_NEIN = (
    "<p><b>Ja/Nein savoli:</b> fe'l <b>1-o'ringa</b> chiqadi. Javob <b>Ja</b> (ha) yoki <b>Nein</b> (yo'q) bilan boshlanadi.</p>"
    + html_table(["1. Fe'l", "2. Kim?", "3. Nima?"], [["<b>Lernst</b>", "du", "Deutsch?"], ["<b>Lernt</b>", "ihr", "Deutsch?"], ["<b>Lernen</b>", "Sie", "Deutsch?"]])
    + "<p>Fe'l tuslanishi (Präsens):</p>"
    + html_table(["Infinitiv", "du", "ihr", "Sie"], [["lernen", "lern<b>st</b>", "lern<b>t</b>", "lern<b>en</b>"], ["wohnen", "wohn<b>st</b>", "wohn<b>t</b>", "wohn<b>en</b>"]])
    + "<p><i>du → -st, ihr → -t, Sie → -en</i></p>"
)
_JA_NEIN_EX = (
    html_table(
        ["", "Gap", "Savol", "Tarjima"],
        [["<b>du</b> (sen)", "Du lernst Deutsch.", "<b>Lernst du Deutsch?</b>", "Sen nemis tilini o'rganyapsanmi?"],
         ["<b>ihr</b> (sizlar)", "Ihr lernt Deutsch.", "<b>Lernt ihr Deutsch?</b>", "Sizlar nemis tilini o'rganyapsizlarmi?"],
         ["<b>Sie</b> (Siz, rasmiy)", "Sie lernen Deutsch.", "<b>Lernen Sie Deutsch?</b>", "Siz nemis tilini o'rganyapsizmi?"]],
    )
    + "<p>– Lernst du Deutsch?<br>– <b>Ja</b>, ich lerne Deutsch.</p>"
)
_W_FRAGEN = (
    "<p><b>W-savol</b> so'roq so'zi bilan boshlanadi. Fe'l doim <b>2-o'rinda</b> turadi. Oxirida so'roq belgisi <b>?</b> qo'yiladi.</p>"
    + html_table(
        ["Nemischa", "O'zbekcha", "Nemischa", "O'zbekcha"],
        [["was", "nima", "wohin", "qayerga"], ["wo", "qayerda", "woher", "qayerdan"], ["wann", "qachon", "welche", "qaysi"], ["warum", "nega", "wie viel", "qancha"],
         ["wie", "qanday", "wer", "kim"]],
    )
    + "<p><i>W-so'z + fe'l + kim? + … ?</i></p>"
)
_W_FRAGEN_EX = (
    html_table(
        ["du", "ihr", "Sie (rasmiy)"],
        [["Du lernst Deutsch.<br><b>Was</b> lernst du?<br><b>Wann</b> lernst du?", "Ihr wohnt in Berlin.<br><b>Wo</b> wohnt ihr?<br><b>Warum</b> wohnt ihr in Berlin?",
          "Sie arbeiten heute.<br><b>Warum</b> arbeiten Sie heute?<br><b>Wann</b> arbeiten Sie?"],
         ["Sen nemis tilini o'rganasan.<br>Sen nimani o'rganasan?<br>Sen qachon o'rganasan?", "Sizlar Berlinda yashaysizlar.<br>Sizlar qayerda yashaysizlar?<br>Nega sizlar Berlinda yashaysizlar?",
          "Siz bugun ishlaysiz.<br>Nega bugun ishlaysiz?<br>Siz qachon ishlaysiz?"]],
    )
    + "<p><i>Javobda oddiy tartib: Ich wohne in Berlin.</i></p>"
)
_UHR_FORMAL = (
    "<p><b>Wie spät ist es?</b> – Soat necha bo'ldi? Rasmiy: <b>soat + Uhr + daqiqa</b>. 24 soatlik tizim ishlatiladi (0–23). Soat nechada? → <b>um</b>.</p>"
    + html_table(
        ["Raqam", "Aytilishi"],
        [["08:00", "Es ist acht Uhr."], ["09:15", "Es ist neun Uhr fünfzehn."], ["12:30", "Es ist zwölf Uhr dreißig."], ["14:45", "Es ist vierzehn Uhr fünfundvierzig."],
         ["18:05", "Es ist achtzehn Uhr fünf."], ["23:50", "Es ist dreiundzwanzig Uhr fünfzig."], ["00:00", "Es ist null Uhr."]],
    )
    + "<p>Der Zug kommt <b>um</b> 18:45 Uhr. – Poyezd soat 18:45 da keladi.</p><p><i>Radio, vokzal va ishda shunday aytiladi.</i></p>"
)
_UHR_INFORMAL = (
    "<p>O'g'zaki (informal): 12 soatlik tizim (1–12). <b>Uhr</b> ko'pincha aytilmaydi. <b>nach</b> = … daqiqa o'tdi · <b>vor</b> = … daqiqa qoldi · "
    "<b>halb</b> = keyingi soatga yarim soat.</p>"
    + html_table(
        ["Raqam", "Aytilishi", "Ma'nosi"],
        [["07:15", "Viertel nach sieben", "7 dan 15 daqiqa o'tdi"], ["08:45", "Viertel vor neun", "9 ga 15 daqiqa qoldi"], ["08:30", "halb neun", "sakkiz yarim"],
         ["08:25", "fünf vor halb neun", "8:30 ga 5 daqiqa qoldi"], ["08:35", "fünf nach halb neun", "8:30 dan 5 daqiqa o'tdi"]],
    )
    + "<p><i>halb neun = 8:30 (9:30 emas!)</i></p>"
)
_UHR_INFORMAL_EX = (
    html_table(
        ["Raqam", "Aytilishi", "Raqam", "Aytilishi"],
        [["08:00", "Es ist acht.", "08:35", "Es ist fünf nach halb neun."], ["09:15", "Es ist Viertel nach neun.", "18:05", "Es ist fünf nach sechs."],
         ["12:30", "Es ist halb eins.", "23:50", "Es ist zehn vor zwölf."], ["14:45", "Es ist Viertel vor drei.", "00:00", "Es ist zwölf."],
         ["08:25", "Es ist fünf vor halb neun.", "", ""]],
    )
    + "<p><i>Ertalabmi yoki kechqurunmi – gapdan bilinadi.</i></p>"
)

# ---------- Aufgaben 1-20 (pp. 103-104) ----------

_AUFG = [
    ("Du lernst Deutsch.", "Sen nemis tilini o'rganasan.", "Lernst du Deutsch?", "Was lernst du?", ()),
    ("Ihr wohnt in Berlin.", "Sizlar Berlinda yashaysizlar.", "Wohnt ihr in Berlin?", "Wo wohnt ihr?", ()),
    ("Sie arbeiten heute.", "Siz bugun ishlaysiz.", "Arbeiten Sie heute?", "Wann arbeiten Sie?", ("Warum",)),
    ("Er spielt Tennis.", "U tennis o'ynaydi.", "Spielt er Tennis?", "Was spielt er?", ()),
    ("Sie tanzt gern.", "U raqsga tushishni yoqtiradi.", "Tanzt sie gern?", "Was macht sie gern?", ()),
    ("Es arbeitet heute.", "U bugun ishlaydi.", "Arbeitet es heute?", "Wann arbeitet es?", ("Warum",)),
    ("Du liest ein Buch.", "Sen kitob o'qiyapsan.", "Liest du ein Buch?", "Was liest du?", ()),
    ("Ihr macht Hausaufgaben.", "Sizlar uy vazifasini qilasizlar.", "Macht ihr Hausaufgaben?", "Was macht ihr?", ()),
    ("Sie besuchen Freunde.", "Siz do'stlaringizning oldiga borasiz.", "Besuchen Sie Freunde?", "Wen besuchen Sie?", ()),
    ("Er kocht heute.", "U bugun ovqat pishiradi.", "Kocht er heute?", "Wann kocht er?", ("Warum",)),
    ("Du gehst ins Kino.", "Sen kinoga borasan.", "Gehst du ins Kino?", "Wohin gehst du?", ()),
    ("Ihr spielt Fußball.", "Sizlar futbol o'ynaysizlar.", "Spielt ihr Fußball?", "Was spielt ihr?", ()),
    ("Sie lesen Zeitung.", "Siz gazeta o'qiysiz.", "Lesen Sie Zeitung?", "Was lesen Sie?", ()),
    ("Es schwimmt im See.", "U ko'lda suzadi.", "Schwimmt es im See?", "Wo schwimmt es?", ()),
    ("Du schreibst einen Brief.", "Sen xat yozasan.", "Schreibst du einen Brief?", "Was schreibst du?", ()),
    ("Ihr hört Musik.", "Sizlar musiqa tinglaysizlar.", "Hört ihr Musik?", "Was hört ihr?", ()),
    ("Er fährt nach Berlin.", "U Berlinga ketyapti.", "Fährt er nach Berlin?", "Wohin fährt er?", ()),
    ("Sie fährt nach München.", "U Myunxenga ketyapti.", "Fährt sie nach München?", "Wohin fährt sie?", ()),
    ("Es schläft viel.", "U ko'p uxlaydi.", "Schläft es viel?", "Wie viel schläft es?", ()),
    ("Du kaufst ein neues Buch.", "Sen yangi kitob sotib olasan.", "Kaufst du ein neues Buch?", "Was kaufst du?", ()),
]
_AUFG_INSTR = ("Bilden Sie Ja/Nein-Fragen und W-Fragen. – Ikki xil savol tuzing. Namuna: Du lernst Deutsch. → Lernst du Deutsch? / Was lernst du? "
               "(W-savolda boshqa to'g'ri so'roq so'zi ham mumkin.)")


def _variants(sentence: str) -> list[str]:
    return [sentence, sentence.rstrip("?")]


def _aufgabe(n: int, row) -> dict:
    sentence, uz, ja_nein, w_frage, extra = row
    accepted_w = list(_variants(w_frage))
    # same word order with another adverbial question word (the Kalitlar: "boshqa to'g'ri so'roq so'zi ham mumkin")
    stem = ja_nein[0].lower() + ja_nein[1:]
    words_ = ["Wann", "Warum"] + (["Wo", "Wie"] if not any(k in ja_nein for k in ("ins ", "nach ")) else [])
    for w in words_:
        accepted_w += _variants(f"{w} {stem}")
    return gap(f"{n}. {sentence} ({uz})", "Ja/Nein-Frage: [[1]]  ·  W-Frage: [[2]]", {"1": _variants(ja_nein), "2": accepted_w}, points=2)


# ---------- Uhrzeiten eintragen (p. 108) ----------

_UHREN = [("9:15", "21:15"), ("1:30", "13:30"), ("12:00", "00:00"), ("7:30", "19:30"), ("8:15", "20:15"), ("10:30", "22:30"),
          ("3:45", "15:45"), ("5:00", "17:00"), ("5:00", "17:00"), ("1:45", "13:45"), ("12:00", "00:00"), ("12:30", "00:30")]


def _uhr_forms(t: str) -> list[str]:
    h, m = t.split(":")
    forms = {t, f"{int(h):02d}:{m}", f"{int(h)}.{m}", f"{int(h):02d}.{m}"}
    if h in ("0", "00"):
        forms |= {f"0:{m}", f"00:{m}"}
    return sorted(forms)


def _uhr(n: int, t12: str, t24: str) -> dict:
    return gap(f"Uhr {n}", "[[1]] / [[2]]", {"1": _uhr_forms(t12), "2": _uhr_forms(t24)}, points=2)


# ---------- Lesen (pp. 109-111) ----------

TEXT_TOM = ("Hallo! Ich heiße Tom. Ich bin 20 Jahre alt. Ich studiere an der Universität. Ich stehe um 06:45 Uhr auf, frühstücke um 07:15 Uhr und gehe um 07:45 Uhr zur Uni. "
            "Um 12:15 Uhr esse ich Mittag, danach lerne ich um 13:00 Uhr in der Bibliothek. Um 16:30 Uhr gehe ich nach Hause, spiele um 17:30 Uhr Tennis mit Freunden, "
            "esse um 19:00 Uhr Abendessen, sehe um 20:30 Uhr fern oder höre Musik und gehe um 22:45 Uhr ins Bett.")
TEXT_TOM_UZ = ("Salom! Mening ismim Tom. Men 20 yoshdaman. Men universitetda o'qiyman. Men soat 06:45 da uyg'onaman, 07:15 da nonushta qilaman va 07:45 da universitetga boraman. "
               "12:15 da tushlik qilaman, keyin 13:00 da kutubxonada o'qiyman. 16:30 da uyga qaytaman, 17:30 da do'stlarim bilan tennis o'ynayman, 19:00 da kechki ovqat yeyman, "
               "20:30 da televizor ko'raman yoki musiqa tinglayman va 22:45 da yotaman.")
TEXT_ANNA = ("Hallo! Ich heiße Anna. Ich bin 19 Jahre alt. Ich arbeite in einem Café. Ich stehe um 07:00 Uhr auf, frühstücke um 07:30 Uhr, trinke Kaffee und gehe um 08:00 Uhr zur Arbeit. "
             "Um 12:30 Uhr esse ich Mittag, arbeite weiter bis 16:00 Uhr, gehe dann einkaufen oder treffe Freunde. Um 18:30 Uhr esse ich Abendessen, "
             "lerne um 19:30 Uhr Deutsch oder lese ein Buch, sehe um 21:00 Uhr fern und gehe um 22:30 Uhr ins Bett.")
TEXT_ANNA_UZ = ("Salom! Mening ismim Anna. Men 19 yoshdaman. Men bir kafeda ishlayman. Men soat 07:00 da uyg'onaman, 07:30 da nonushta qilaman, qahva ichaman va 08:00 da ishga boraman. "
                "12:30 da tushlik qilaman, 16:00 gacha ishlayman, so'ng xaridga boraman yoki do'stlarim bilan uchrashaman. 18:30 da kechki ovqat yeyman, 19:30 da nemis tilini o'rganaman "
                "yoki kitob o'qiyman, 21:00 da televizor ko'raman va 22:30 da yotaman.")
_LESEN_Q = [
    (1, "Um wie viel Uhr steht Tom auf?", ["06:00 Uhr", "06:45 Uhr", "07:15 Uhr"], "B"),
    (1, "Was macht Tom um 07:15 Uhr?", ["Er geht zur Universität.", "Er frühstückt.", "Er spielt Tennis."], "B"),
    (2, "Wann frühstückt Anna?", ["Um 07:00 Uhr", "Um 07:30 Uhr", "Um 08:00 Uhr"], "B"),
    (2, "Was macht Anna direkt nach der Arbeit?", ["Sie lernt Deutsch.", "Sie geht einkaufen oder trifft Freunde.", "Sie spielt Tennis."], "B"),
    (2, "Um wie viel Uhr isst Anna Abendessen?", ["Um 18:30 Uhr", "Um 19:30 Uhr", "Um 21:00 Uhr"], "A"),
    (1, "Um wie viel Uhr geht Tom ins Bett?", ["22:45 Uhr", "21:00 Uhr", "23:00 Uhr"], "A"),
]

# ---------- Hören (pp. 112-113; audio A1-5) ----------

HOEREN_DE = (
    "Hallo! Ich heiße Tom. Ich möchte euch von meinem Wochenende erzählen. Am Samstag stehe ich um [[1]] Uhr auf. Ich frühstücke um [[2]] Uhr und danach gehe ich spazieren. "
    "Um [[3]] Uhr treffe ich meine Freunde und wir spielen Fußball im Park. Um [[4]] Uhr esse ich Mittag zu Hause. Am Nachmittag lerne ich ein bisschen Deutsch und lese ein Buch. "
    "Um [[5]] Uhr gehe ich einkaufen und danach esse ich Abendessen. Am Abend sehe ich fern oder höre Musik. Um [[6]] Uhr gehe ich ins Bett.\n"
    "Am Sonntag stehe ich etwas später auf, um [[7]] Uhr. Ich frühstücke gemütlich und danach helfe ich meiner Mutter im Haus. Um [[8]] Uhr gehe ich mit meiner Familie ins Café "
    "oder wir essen zusammen zu Hause. Am Nachmittag gehe ich oft ins Kino oder treffe Freunde. Abends mache ich meine Hausaufgaben und lese ein Buch. Um [[9]] Uhr gehe ich schlafen.\n"
    "Mein Wochenende ist meistens interessant und ich habe viel Spaß mit meiner Familie und meinen Freunden."
)
HOEREN_UZ = (
    "Salom! Mening ismim Tom. Men sizlarga hafta oxirim haqida gapirib bermoqchiman. Shanba kuni men [[1]] da uyg'onaman. Men [[2]] da nonushta qilaman va keyin sayrga chiqaman. "
    "[[3]] da do'stlarim bilan uchrashaman va parkda futbol o'ynaymiz. [[4]] da uyda tushlik qilaman. Tushdan keyin ozgina nemis tilini o'rganaman va kitob o'qiyman. "
    "[[5]] da xaridga boraman va keyin kechki ovqat yeyman. Kechqurun televizor ko'raman yoki musiqa tinglayman. [[6]] da yotaman.\n"
    "Yakshanba kuni biroz kechroq uyg'onaman, [[7]] da. Men shoshilmay nonushta qilaman va keyin onamga uy ishlarida yordam beraman. [[8]] da oilam bilan kafega boraman yoki uyda birga ovqatlanamiz. "
    "Tushdan keyin ko'pincha kinoga boraman yoki do'stlarim bilan uchrashaman. Kechqurun uy vazifalarini qilaman va kitob o'qiyman. [[9]] da yotaman.\n"
    "Mening hafta oxirim odatda qiziqarli o'tadi va men oilam va do'stlarim bilan ko'p zavqlanaman."
)
_HOEREN_DE_KEY = {
    "1": ["8", "acht", "8:00", "08:00", "8.00"], "2": ["8:30", "08:30", "8.30", "acht dreißig", "acht dreissig"], "3": ["11", "elf", "11:00", "11.00"],
    "4": ["13", "dreizehn", "13:00", "13.00"], "5": ["18", "achtzehn", "18:00", "18.00"], "6": ["23", "dreiundzwanzig", "23:00", "23.00"],
    "7": ["9", "neun", "9:00", "09:00", "9.00"], "8": ["12", "zwölf", "zwoelf", "12:00", "12.00"],
    "9": ["22:30", "22.30", "zweiundzwanzig dreißig", "zweiundzwanzig dreissig"],
}
_HOEREN_UZ_KEY = {
    "1": ["8:00", "08:00", "8.00", "8"], "2": ["8:30", "08:30", "8.30"], "3": ["11:00", "11.00", "11"], "4": ["13:00", "13.00", "13"], "5": ["18:00", "18.00", "18"],
    "6": ["23:00", "23.00", "23"], "7": ["9:00", "09:00", "9.00", "9"], "8": ["12:00", "12.00", "12"], "9": ["22:30", "22.30"],
}
HOEREN_INSTRUCTION = ("Hören Sie den Text und ergänzen Sie die Uhrzeiten. – Vaqtlarni yozing. Dann: Hören Sie noch einmal. – Yana tinglang va tarjimadagi bo'sh joylarni to'ldiring.")
HOEREN_TRANSCRIPT = (
    "Mein Wochenende.\n"
    "Mann: Hallo, ich heiße Tom. Ich möchte euch von meinem Wochenende erzählen.\n"
    "Mann: Am Samstag stehe ich um acht Uhr auf. Ich frühstücke um acht Uhr dreißig und danach gehe ich spazieren.\n"
    "Mann: Um elf Uhr treffe ich meine Freunde und wir spielen Fußball im Park.\n"
    "Mann: Um dreizehn Uhr esse ich Mittag zu Hause. Am Nachmittag lerne ich ein bisschen Deutsch und lese ein Buch.\n"
    "Mann: Um achtzehn Uhr gehe ich einkaufen und danach esse ich Abendessen. Am Abend sehe ich fern oder höre Musik.\n"
    "Mann: Um dreiundzwanzig Uhr gehe ich ins Bett.\n"
    "Mann: Am Sonntag stehe ich etwas später auf, um neun Uhr. Ich frühstücke gemütlich und danach helfe ich meiner Mutter im Haus.\n"
    "Mann: Um zwölf Uhr gehe ich mit meiner Familie ins Café oder wir essen zusammen zu Hause.\n"
    "Mann: Am Nachmittag gehe ich oft ins Kino oder treffe Freunde. Abends mache ich meine Hausaufgaben und lese ein Buch.\n"
    "Mann: Um zweiundzwanzig Uhr dreißig gehe ich schlafen.\n"
    "Mann: Mein Wochenende ist meistens interessant und ich habe viel Spaß mit meiner Familie und meinen Freunden."
)

# ---------- Schreiben (p. 114) ----------

SCHREIBEN_PROMPT = (
    "Schreiben Sie über Ihren Tagesablauf. Schreiben Sie vollständige Sätze. – Kun tartibingizni yozing.\n\n"
    "Kirish: Hallo! Ich heiße … . Ich bin … Jahre alt. / Ich bin … . / Ich arbeite als … .\n"
    "Ertalab (Morgen): Ich stehe um … Uhr auf. Ich frühstücke um … Uhr. Ich gehe um … Uhr zur Schule / zur Arbeit.\n"
    "Tushlik (Mittag): Um … Uhr esse ich Mittag. Ich lerne / arbeite / spiele um … Uhr. Ich treffe Freunde um … Uhr.\n"
    "Kechki vaqt (Abend): Ich esse um … Uhr Abendessen. Am Abend sehe ich fern / höre ich Musik / lese ich ein Buch. Um … Uhr gehe ich ins Bett.\n"
    "Yakun (Schluss): Mein Tag ist interessant. / Ich habe viel Spaß."
)
SCHREIBEN_KEY = ("Kalitlar S. 114: erkin javob. Namuna: Hallo! Ich heiße Ali. Ich bin 17 Jahre alt. Ich bin Student. Ich stehe um 6 Uhr auf. Ich frühstücke um 7 Uhr. "
                 "Ich gehe um 8 Uhr zur Schule. Um 13 Uhr esse ich Mittag. Ich lerne um 15 Uhr. Ich treffe Freunde um 17 Uhr. Ich esse um 19 Uhr Abendessen. "
                 "Am Abend lese ich ein Buch. Um 22 Uhr gehe ich ins Bett. Mein Tag ist interessant.")

# ---------- Sprechen (pp. 115-116) ----------

_SPR_JA = [
    "Lernst du Deutsch? – Sen nemis tilini o'rganyapsanmi?", "Arbeitest du heute? – Sen bugun ishlayapsanmi?", "Wohnst du in Berlin? – Sen Berlinda yashaysanmi?",
    "Magst du Pizza? – Sen pitsani yoqtirasanmi?", "Hast du Geschwister? – Aka-uka yoki opa-singillaring bormi?", "Trinkst du Kaffee? – Sen qahva ichasanmi?",
    "Spielst du Fußball? – Sen futbol o'ynaysanmi?", "Gehst du zur Schule? – Sen maktabga borasanmi?", "Isst du gern Obst? – Sen meva yeyishni yoqtirasanmi?",
    "Fährst du mit dem Fahrrad? – Sen velosipedda yurasanmi?",
]
_SPR_JA_SAMPLE = ("1. Ja, ich lerne Deutsch. 2. Nein, ich arbeite heute nicht. 3. Nein, ich wohne in Namangan. 4. Ja, ich mag Pizza. 5. Ja, ich habe zwei Geschwister. "
                  "6. Nein, ich trinke keinen Kaffee. 7. Ja, ich spiele Fußball. 8. Ja, ich gehe zur Schule. 9. Ja, ich esse gern Obst. 10. Ja, ich fahre mit dem Fahrrad.")
_SPR_W = [
    "Wie heißt du? – Isming nima?", "Wo wohnst du? – Qayerda yashaysan?", "Was machst du gern? – Nima qilishni yoqtirasan?", "Wann stehst du auf? – Qachon uyg'onasan?",
    "Mit wem spielst du Fußball? – Kim bilan futbol o'ynaysan?", "Warum lernst du Deutsch? – Nega nemis tilini o'rganyapsan?", "Was isst du zum Frühstück? – Nonushtada nima yeysan?",
    "Wo gehst du einkaufen? – Qayerda xarid qilasan?", "Welche Musik hörst du gern? – Qaysi musiqani tinglashni yoqtirasan?", "Wie spät ist es jetzt? – Hozir soat necha?",
]
_SPR_W_SAMPLE = ("1. Ich heiße Ali. 2. Ich wohne in Namangan. 3. Ich spiele gern Fußball. 4. Ich stehe um 7 Uhr auf. 5. Ich spiele mit meinen Freunden. "
                 "6. Ich lerne Deutsch, denn ich möchte in Deutschland arbeiten. 7. Ich esse Brot und Käse. 8. Ich gehe im Supermarkt einkaufen. 9. Ich höre gern Popmusik. 10. Es ist zehn Uhr.")
_SPR_PROMPT = "Beantworte die Fragen. Sprich in ganzen Sätzen und erzähle mehr! – To'liq gap bilan javob bering."

# ---------- Wortschatz (pp. 117-119) ----------

WORDS = (
    words([("lernen", "o'rganmoq"), ("arbeiten", "ishlamoq"), ("wohnen", "yashamoq"), ("schlafen", "uxlamoq"), ("spielen", "o'ynamoq"), ("tanzen", "raqsga tushmoq"),
           ("lesen", "o'qimoq"), ("schreiben", "yozmoq"), ("essen", "yemoq"), ("trinken", "ichmoq"), ("gehen", "bormoq")], "Verben · Fe'llar")
    + words([("um … Uhr", "soat … da"), ("morgens", "ertalab"), ("mittags", "tush payti"), ("nachmittags", "tushdan keyin"), ("abends", "kechqurun"), ("nachts", "tunda"),
             ("heute", "bugun"), ("am Wochenende", "hafta oxirida")], "Zeit und Tag · Vaqt va kun")
    + words([("das", "Haus", "uy"), ("die", "Straße", "ko'cha"), ("das", "Büro", "idora"), ("das", "Café", "kafe"), ("der", "Park", "park"), ("die", "Bibliothek", "kutubxona"),
             ("die", "Schule", "maktab"), ("die", "Universität", "universitet")], "Orte · Joy nomlari")
    + words([("aufstehen", "uyg'onib turmoq"), ("frühstücken", "nonushta qilmoq"), ("zu Mittag essen", "tushlik qilmoq"), ("zu Abend essen", "kechki ovqat yemoq"),
             ("fernsehen", "televizor ko'rmoq"), ("Musik hören", "musiqa tinglamoq"), ("ins Kino gehen", "kinoga bormoq"), ("Hausaufgaben machen", "uy vazifasini qilmoq"),
             ("spazieren gehen", "sayr qilmoq"), ("einkaufen gehen", "xaridga bormoq")], "Alltag · Kundalik iboralar")
    + words([("wer", "kim"), ("was", "nima"), ("wo", "qayerda"), ("wann", "qachon"), ("warum", "nima uchun"), ("mit wem", "kim bilan"), ("welche", "qaysi"), ("wie", "qanday"),
             ("wohin", "qayerga")], "Fragewörter · So'roq so'zlari")
    + words([("ja", "ha"), ("nein", "yo'q"), ("gern", "yoqtirib, bajonidil"), ("viel Spaß", "yaxshi vaqt o'tkazing"), ("interessant", "qiziqarli"), ("zu Hause", "uyda")],
            "Wichtige Wörter · Boshqa muhim so'zlar")
)


def items() -> list[dict]:
    return [
        base(L, "frage", 1, "Frage des Themas: Warum stellt man in Deutschland die Uhr um?", page=98,
             prompt="Warum stellt man in Deutschland die Uhr um? – Nima uchun Germaniyada soat milini suradilar?",
             questions=["Sommerzeit: Letzter Sonntag im März: + 1 Stunde (02:00 → 03:00).", "Winterzeit: Letzter Sonntag im Oktober: − 1 Stunde (03:00 → 02:00).",
                        "Mehr Tageslicht: Im Sommer bleibt es abends länger hell. / Yozda kech qorong'i tushadi.", "Energie sparen: Weniger künstliches Licht am Abend. / Elektr tejaladi.",
                        "Unser Tagesrhythmus: Im Winter ist es morgens heller, im Sommer abends.", "Tradition und Gewohnheit: Das ist seit vielen Jahren üblich. / Bu odat bo'lib qolgan."],
             min_duration=0, max_duration=RECORDER_CAP_SECONDS,
             metadata={"key_source": "Kalitlar S. 98 (Namuna): Um das Tageslicht besser zu nutzen und Energie zu sparen."}),
        base(L, "grammatik", 1, "Grammatik: Ja/Nein-Fragen · W-Fragen · Die Uhrzeiten", page="99-108",
             rules=[
                 {"title": "Ja/Nein-Fragen (ha/yo'q savollar)", "html": _JA_NEIN},
                 {"title": "Ja/Nein-Fragen: misollar (du, ihr, Sie)", "html": _JA_NEIN_EX},
                 {"title": "W-Fragen: so'roq so'zlar", "html": _W_FRAGEN},
                 {"title": "W-Fragen: misollar", "html": _W_FRAGEN_EX},
                 {"title": "Die Uhrzeiten: rasmiy (formal)", "html": _UHR_FORMAL},
                 {"title": "Die Uhrzeiten: og'zaki (informal)", "html": _UHR_INFORMAL},
                 {"title": "Die Uhrzeiten: og'zaki, misollar", "html": _UHR_INFORMAL_EX},
             ],
             exercises=[
                 exercise("Aufgaben (1–10): Ja/Nein-Frage und W-Frage", [_aufgabe(i + 1, r) for i, r in enumerate(_AUFG[:10])], instruction=_AUFG_INSTR),
                 exercise("Aufgaben (11–20): Ja/Nein-Frage und W-Frage", [_aufgabe(i + 11, r) for i, r in enumerate(_AUFG[10:])], instruction=_AUFG_INSTR),
                 exercise("Wie viel Uhr ist es? (1–12)", [_uhr(i + 1, a, b) for i, (a, b) in enumerate(_UHREN)],
                          instruction="Wie viel Uhr ist es? Trage beide Uhrzeiten ein. – Ikkala vaqtni yozing: 12 soatlik / 24 soatlik (masalan 9:15 / 21:15). Rasmlar yuqorida."),
             ]),
        base(L, "lesen", 1, "Lesen: Tom und Anna", page="109-111",
             instruction="Lesen Sie den Text. Beantworten Sie die Fragen! – Matnni o'qing va savollarga javob bering.",
             passages=[{"title": "Tom", "text": f"{TEXT_TOM}\n\nO'zbekcha tarjima: {TEXT_TOM_UZ}"}, {"title": "Anna", "text": f"{TEXT_ANNA}\n\nO'zbekcha tarjima: {TEXT_ANNA_UZ}"}],
             questions=[mc(q, o, a, passage=p) for p, q, o, a in _LESEN_Q]),
        base(L, "hoeren", 1, "Hören: Mein Wochenende (Uhrzeiten)", page="112-113",
             instruction=HOEREN_INSTRUCTION, metadata={"audio_label": "A1-5"}, audio_file="A1-5.mp3", transcript=HOEREN_TRANSCRIPT,
             questions=gap_paragraphs("Hören Sie den Text und ergänzen Sie die Uhrzeiten. – Vaqtlarni yozing.", HOEREN_DE, _HOEREN_DE_KEY)
             + gap_paragraphs("Hören Sie noch einmal. – Yana tinglang va tarjimadagi bo'sh joylarni to'ldiring.", HOEREN_UZ, _HOEREN_UZ_KEY)),
        base(L, "schreiben", 1, "Schreiben: Mein Tagesablauf", page=114, prompt=SCHREIBEN_PROMPT, task_type="description",
             audience="Mein Tagesablauf – Mening kun tartibim.", ai_instructions=SCHREIBEN_KEY, metadata={"key_source": "Kalitlar S. 114 (erkin javob, Namuna)"}),
        base(L, "sprechen", 1, "Ja/Nein-Fragen (ha/yo'q savollar)", page=115, topic="Ja/Nein-Fragen",
             prompt=_SPR_PROMPT, questions=_SPR_JA, sample_answer=_SPR_JA_SAMPLE, response_type="monolog",
             min_duration=0, max_duration=RECORDER_CAP_SECONDS, metadata={"key_source": "Kalitlar S. 115-116 (namuna javoblar)"}),
        base(L, "sprechen", 2, "W-Fragen (kim, nima, qayerda, qachon, nega)", page=116, topic="W-Fragen",
             prompt=_SPR_PROMPT, questions=_SPR_W, sample_answer=_SPR_W_SAMPLE, response_type="monolog",
             min_duration=0, max_duration=RECORDER_CAP_SECONDS, metadata={"key_source": "Kalitlar S. 115-116 (namuna javoblar)"}),
        base(L, "wortschatz", 1, "Wortschatz Modul 5", page="117-119", words=WORDS, exercises=[], auto_practice=False),
    ]
