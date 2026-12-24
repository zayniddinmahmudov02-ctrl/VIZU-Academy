"""Modul 2 — Meine Familie — Grammatik: Präsens · Die Zahlen (book pages 23-50).

23 cover, 24 Frage des Themas, 25-29 Grammatik Präsens, 30-31 Yozma mashqlar (20), 32-33 Test (20),
34-37 Lesen (Herr Müller, Frau Müller, Tom, Anna), 38-39 Lesen Test (15), 40-41 Hören (A1-2, Lückentext 25),
42-45 Grammatik Die Zahlen, 46-47 Schreiben (Oilani tanishtirish 1-8), 48 Sprechen, 49-50 Wortschatz.

Keys (Kalitlar p. 1-2): Grammatik 20 + Test 20, Lesen Test 15, Hören 25 gaps; Zahlen, Schreiben, Sprechen are free
(Schreiben / Sprechen have a sample text)."""

import re

from . import RECORDER_CAP_SECONDS, base, exercise, gap, html_table, mc, text_gap, words

L = 2
LESSON_TITLE = "Meine Familie"
LESSON_DESCRIPTION = "Thema: Meine Familie · Grammatik: Präsens · Die Zahlen"
AUDIO = {"vizu-a1buch-l02-hoeren-01": "A1-2.mp3"}

IMAGES = [
    ("s24_familie_spaziergang.webp", "EINFUEHRUNG", "Eine Familie geht Hand in Hand die Straße entlang (Buch, S. 24)", "Frage des Themas „Wie ist das Leben in Deutschland?“: Foto einer Familie."),
    ("s24_altstadt.webp", "EINFUEHRUNG", "Eine deutsche Altstadtgasse mit Fachwerkhäusern und Torturm (Buch, S. 24)", "Frage des Themas: Foto einer deutschen Altstadt."),
    ("s34_herr_und_frau_mueller.webp", "LESEN", "Herr und Frau Müller stehen nebeneinander (Buch, S. 34)", "Zeichnung zum Lesetext 1: Herr Müller, der Vater von Tom und Anna."),
    ("s35_frau_mueller_aerztin.webp", "LESEN", "Frau Müller als Ärztin im Krankenhaus (Buch, S. 35)", "Zeichnung zum Lesetext 2: Frau Müller arbeitet als Ärztin."),
    ("s35_frau_mueller_kocht.webp", "LESEN", "Frau Müller kocht in der Küche (Buch, S. 35)", "Zeichnung zum Lesetext 2: Frau Müller kocht gern."),
    ("s36_tom_im_garten.webp", "LESEN", "Tom gießt Blumen im Garten (Buch, S. 36)", "Zeichnung zum Lesetext 3: Tom hilft seinem Vater im Garten."),
    ("s36_tom_hoert_musik.webp", "LESEN", "Tom hört Musik mit Kopfhörern, neben ihm liegt ein Fußball (Buch, S. 36)", "Zeichnung zum Lesetext 3: Tom hört gern Popmusik."),
    ("s37_anna_mit_katze.webp", "LESEN", "Anna liest ein Buch, neben ihr sitzt eine Katze (Buch, S. 37)", "Zeichnung zum Lesetext 4: Anna liest gern Märchen."),
    ("s37_anna_in_der_kueche.webp", "LESEN", "Anna hilft in der Küche beim Salat (Buch, S. 37)", "Zeichnung zum Lesetext 4: Anna hilft ihrer Mutter in der Küche."),
    ("s40_familie_zeichnung.webp", "HOEREN", "Vater, Mutter, Sohn und Tochter stehen im Wohnzimmer (Buch, S. 40)", "Zeichnung zum Hörtext „Meine Familie“."),
    ("s46_grossfamilie.webp", "SCHREIBEN", "Großeltern, Eltern und Kinder auf einem Familienfoto (Buch, S. 46)", "Zeichnung zu den Schreibaufgaben „Oilani tanishtirish“."),
    ("s48_familie.webp", "SPRECHEN", "Eine Familie mit Vater, Mutter, Sohn und Tochter (Buch, S. 48)", "Sprechen: Sprechen Sie über Ihre Familie!"),
    ("s47_grossfamilie.webp", "WORTSCHATZ", "Eine Großfamilie: Großeltern, Eltern, Kinder (Buch, S. 47)", "Zeichnung zum Wortschatz Oila a'zolari."),
]

# ---------- Grammatik: Präsens (pp. 25-29) ----------

_REGULAR = (
    "<p>Präsens = hozirgi zamon: hozir yoki har doim bo'ladigan ish.</p>"
    "<p>Fe'l oxiridagi <b>-en</b> ni olib tashlang va qo'shimcha qo'shing: lern(en) → ich lern<b>e</b>.</p>"
    + html_table(
        ["Kim?", "Qo'shimcha", "lernen (o'rganmoq)"],
        [["ich (men)", "-e", "ich lern<b>e</b>"], ["du (sen)", "-st", "du lern<b>st</b>"], ["er / sie / es (u)", "-t", "er lern<b>t</b>"],
         ["wir (biz)", "-en", "wir lern<b>en</b>"], ["ihr (sizlar)", "-t", "ihr lern<b>t</b>"], ["sie / Sie (ular / Siz)", "-en", "sie lern<b>en</b>"]],
    )
    + "<h3>Misollar</h3>"
    "<p>Ich spiel<b>e</b> Fußball. – Men futbol o'ynayman.</p><p>Du geh<b>st</b> zur Schule. – Sen maktabga borasan.</p>"
    "<p>Wir les<b>en</b> ein Buch. – Biz kitob o'qiymiz.</p><p>Sie wohn<b>en</b> in Berlin. – Ular Berlinda yashaydi.</p>"
    "<p><i>wir va sie/Sie shakli lug'atdagi fe'l bilan bir xil: lernen.</i></p>"
)
_STRONG = (
    "<p>Ba'zi fe'llarda unli harf o'zgaradi – faqat <b>du</b> va <b>er / sie / es</b> da.</p>"
    + html_table(["a → ä", "du", "er / sie"], [["fahren", "fährst", "fährt"], ["schlafen", "schläfst", "schläft"], ["tragen", "trägst", "trägt"],
                                              ["waschen", "wäschst", "wäscht"]])
    + "<p>Du fährst zur Schule. – Sen maktabga (transportda) borasan.</p><p>Er fährt zur Schule. – U maktabga boradi.</p>"
    + html_table(["e → i / ie", "du", "er / sie"], [["sprechen", "sprichst", "spricht"], ["helfen", "hilfst", "hilft"], ["essen", "isst", "isst"],
                                                    ["nehmen", "nimmst", "nimmt"], ["lesen", "liest", "liest"]])
    + "<p>Du sprichst Deutsch. – Sen nemischa gapirasan.</p><p>Sie spricht Deutsch. – U (ayol) nemischa gapiradi.</p>"
    "<p>Er liest ein Buch. – U kitob o'qiydi.</p>"
    "<p><i>Uchlab yodlang: fahren – du fährst – er fährt.</i></p>"
)
_SEPARABLE = (
    "<p>Fe'l ikki bo'lakka ajraladi: asosiy fe'l <b>2-o'rinda</b>, old qo'shimcha (auf, los …) <b>gap oxirida</b>.</p>"
    + html_table(["aufstehen – uyg'onib turmoq", ""], [["ich stehe <b>auf</b>", "wir stehen <b>auf</b>"], ["du stehst <b>auf</b>", "ihr steht <b>auf</b>"],
                                                     ["er steht <b>auf</b>", "sie stehen <b>auf</b>"]])
    + "<h3>Misollar</h3><p>Ich stehe jeden Morgen um 7 Uhr <b>auf</b>. – Men har kuni ertalab soat 7 da turaman.</p>"
    "<p>Wir gehen um 8 Uhr <b>los</b>. – Biz soat 8 da yo'lga chiqamiz.</p>"
    "<p><i>Gapning oxiriga qarang: u yerda fe'lning birinchi bo'lagi turadi.</i></p>"
)
_E_INSERT = (
    "<p>Ba'zi fe'llarda talaffuz oson bo'lishi uchun qo'shimcha oldiga <b>-e-</b> qo'yiladi. Faqat <b>du, er/sie/es, ihr</b> da; "
    "ich, wir, sie/Sie o'zgarmaydi.</p>"
    + html_table(["Oxiri", "Fe'l", "du", "er / ihr"],
                 [["-t", "arbeiten", "arbeit<b>e</b>st", "arbeit<b>e</b>t"], ["-t", "warten", "wart<b>e</b>st", "wart<b>e</b>t"],
                  ["-d", "reden", "red<b>e</b>st", "red<b>e</b>t"], ["-chn", "zeichnen", "zeichn<b>e</b>st", "zeichn<b>e</b>t"],
                  ["-gn", "regnen", "–", "es regn<b>e</b>t"], ["-ffn", "öffnen", "öffn<b>e</b>st", "öffn<b>e</b>t"],
                  ["-tm", "atmen", "atm<b>e</b>st", "atm<b>e</b>t"], ["-dm", "widmen", "widm<b>e</b>st", "widm<b>e</b>t"]])
    + "<p><i>-e- faqat talaffuz uchun, ma'no o'zgarmaydi.</i></p>"
)
_SZ = (
    "<p>Fe'l o'zagi <b>-ß</b> yoki <b>-z</b> bilan tugasa, <b>du</b> shaklida ortiqcha <b>s</b> yozilmaydi: faqat <b>-t</b>.</p>"
    + html_table(["", "heißen (atalmoq)", "tanzen (raqsga tushmoq)"],
                 [["ich", "heiße", "tanze"], ["du", "heiß<b>t</b>", "tanz<b>t</b>"], ["er / sie", "heißt", "tanzt"], ["ihr", "heißt", "tanzt"]])
    + "<h3>Misollar</h3><p>Ich heiße Max. – Mening ismim Maks.</p><p>Ich tanze gern. – Men raqsga tushishni yaxshi ko'raman.</p>"
    "<p>Wie heißt du? – Isming nima?</p>"
)

# ---------- Grammatik: Die Zahlen (pp. 42-45) ----------

_ZAHLEN_1_19 = (
    "<p>1–12 ni yodlang. 13–19 = son + <b>zehn</b>: vier + zehn = vierzehn.</p>"
    + html_table(["Son", "1–12: yodlang"],
                 [["1", "eins"], ["2", "zwei"], ["3", "drei"], ["4", "vier"], ["5", "fünf"], ["6", "sechs"], ["7", "sieben"], ["8", "acht"],
                  ["9", "neun"], ["10", "zehn"], ["11", "elf"], ["12", "zwölf"]])
    + html_table(["Son", "13–19: … + zehn"],
                 [["13", "drei<b>zehn</b>"], ["14", "vier<b>zehn</b>"], ["15", "fünf<b>zehn</b>"], ["16", "sech<b>zehn</b> (s tushadi)"],
                  ["17", "sieb<b>zehn</b> (en tushadi)"], ["18", "acht<b>zehn</b>"], ["19", "neun<b>zehn</b>"]])
)
_ZAHLEN_TENS = (
    "<p>O'nliklar: son + <b>zig</b>.</p>"
    + html_table(["Son", "O'nliklar: … + zig"],
                 [["20", "zwan<b>zig</b>"], ["30", "drei<b>ßig</b>"], ["40", "vier<b>zig</b>"], ["50", "fünf<b>zig</b>"], ["60", "sech<b>zig</b>"],
                  ["70", "sieb<b>zig</b>"], ["80", "acht<b>zig</b>"], ["90", "neun<b>zig</b>"], ["100", "hundert"]])
    + "<h3>Qoida: 21–99</h3><p>Avval <b>birlik</b>, keyin <b>und</b>, keyin <b>o'nlik</b>: 21 = ein + und + zwanzig.</p>"
    + html_table(["Son", "Nemischa"], [["21", "ein<b>und</b>zwanzig"], ["35", "fünf<b>und</b>dreißig"], ["48", "acht<b>und</b>vierzig"],
                                       ["99", "neun<b>und</b>neunzig"]])
    + "<p><i>21 da eins emas, ein: einundzwanzig. Hammasi bitta so'z qilib yoziladi.</i></p>"
)
_ZAHLEN_TABLE = (
    "<p>Lesen Sie laut. – Ovoz chiqarib o'qing.</p>"
    + html_table(["Die Zahlen 21–29", "31–49", "51–99"],
                 [["21 einundzwanzig", "31 einunddreißig", "51 einundfünfzig"], ["22 zweiundzwanzig", "32 zweiunddreißig", "59 neunundfünfzig"],
                  ["23 dreiundzwanzig", "33 dreiunddreißig", "61 einundsechzig"], ["24 vierundzwanzig", "34 vierunddreißig", "69 neunundsechzig"],
                  ["25 fünfundzwanzig", "35 fünfunddreißig", "71 einundsiebzig"], ["26 sechsundzwanzig", "39 neununddreißig", "99 neunundneunzig"],
                  ["27 siebenundzwanzig", "41 einundvierzig", ""], ["28 achtundzwanzig", "42 zweiundvierzig", ""],
                  ["29 neunundzwanzig", "49 neunundvierzig", ""]])
)
_ZAHLEN_HIGH = (
    "<p>Avval ming, keyin yuz, keyin qolgan son – hammasi bitta so'z.</p>"
    + html_table(["Son", "Hunderter und Tausender"],
                 [["100", "(ein)hundert"], ["200", "zweihundert"], ["300", "dreihundert"], ["900", "neunhundert"], ["1.000", "(ein)tausend"],
                  ["2.000", "zweitausend"]])
    + html_table(["Son", "Misol"], [["350", "dreihundertfünfzig"], ["1.500", "eintausendfünfhundert"]])
    + "<p><i>Tipp: Die Zahlen 1–12 sind einfach. 13–19 haben „zehn“ am Ende. Ab 21 steht „und“ zwischen Einern und Zehnern.</i></p>"
)

# ---------- Grammatik: mashqlar (pp. 30-33) ----------

_GAP_TASKS = [
    ("Ich ___ (arbeiten – ishlamoq) jeden Tag.", ["arbeite"]),
    ("Du ___ (warten – kutmoq) auf den Bus.", ["wartest"]),
    ("Er ___ (reden – gapirmoq) mit seiner Freundin.", ["redet"]),
    ("Wir ___ (lernen – o'rganmoq) Deutsch.", ["lernen"]),
    ("Ihr ___ (tanzen – raqsga tushmoq) gern.", ["tanzt"]),
    ("Sie (u, ayol) ___ (öffnen – ochmoq) die Tür.", ["öffnet"]),
    ("Ich ___ (atmen – nafas olmoq) tief.", ["atme"]),
    ("Du ___ (zeichnen – chizmoq) ein Haus.", ["zeichnest"]),
    ("Es ___ (regnen – yomg'ir yog'moq) oft hier.", ["regnet"]),
    ("Wir ___ (heißen – atalmoq) Anna und Tom.", ["heißen"]),
    ("Du ___ (fahren – transportda bormoq) nach Berlin.", ["fährst"]),
    ("Er ___ (schlafen – uxlamoq) lange.", ["schläft"]),
    ("Ich ___ (lesen – o'qimoq) ein Buch.", ["lese"]),
    ("Du ___ (sehen – ko'rmoq) den Film.", ["siehst"]),
]
_GAP_SEPARABLE = [
    gap("Fe'lni to'g'ri shaklga keltiring (Präsens).", "Wir [[1]] (anfangen – boshlamoq) die Arbeit [[2]].", {"1": ["fangen"], "2": ["an"]}, points=2),
    gap("Fe'lni to'g'ri shaklga keltiring (Präsens).", "Ihr [[1]] (mitkommen – birga kelmoq) zur Party [[2]].", {"1": ["kommt"], "2": ["mit"]}, points=2),
]
_GAP_TASKS_2 = [
    ("Er ___ (tanzen – raqsga tushmoq) auf dem Fest.", ["tanzt"]),
    ("Du ___ (heißen – atalmoq) Markus.", ["heißt"]),
    ("Ich ___ (machen – qilmoq) die Hausaufgaben.", ["mache"]),
    ("Sie (ular) ___ (öffnen – ochmoq) das Fenster.", ["öffnen"]),
]
_INSTR = "Fe'lni to'g'ri shaklga keltiring (Präsens)."


def _gap_set() -> list[dict]:
    return [text_gap(s, a, question=_INSTR) for s, a in _GAP_TASKS] + _GAP_SEPARABLE + [text_gap(s, a, question=_INSTR) for s, a in _GAP_TASKS_2]


_TEST = [
    ("Du ___ (o'rganmoq) Deutsch.", ["lerne", "lernst", "lernt"], "B"),
    ("Er ___ (ochmoq) die Tür.", ["öffnet", "öffnen", "öffnest"], "A"),
    ("Ihr ___ (ishlamoq) am Montag.", ["arbeitet", "arbeitest", "arbeite"], "A"),
    ("Ich ___ (o'qimoq) ein Buch.", ["lese", "liest", "lesen"], "A"),
    ("Du ___ (bormoq) nach Hause.", ["fährt", "fahren", "fährst"], "C"),
    ("Er ___ (uxlamoq) lange.", ["schläfst", "schläft", "schlafen"], "B"),
    ("Wir ___ (boshlamoq) jetzt.", ["fängst an", "fangt an", "fangen an"], "C"),
    ("Du ___ (o'qimoq) das Buch.", ["lesen", "liest", "ließt"], "B"),
    ("Sie (u, qiz) ___ (o'ynamoq) gern Fußball.", ["spielst", "spielt", "spielen"], "B"),
    ("Ich ___ (ko'rmoq) dich.", ["sieht", "sehe", "siehst"], "B"),
    ("Du ___ (kesib o'tmoq) die Straße.", ["überquert", "überquerst", "überquere"], "B"),
    ("Er ___ (qilmoq) die Hausaufgaben.", ["macht", "machst", "machen"], "A"),
    ("Ihr ___ (eshitmoq) Musik.", ["hören", "hört", "hörst"], "B"),
    ("Wir ___ (bormoq) nach Deutschland.", ["fährt", "fahrst", "fahren"], "C"),
    ("Du ___ (ko'rmoq) den Film.", ["sieht", "siehst", "sehen"], "B"),
    ("Ich ___ (qilmoq) die Aufgabe.", ["machst", "mache", "macht"], "B"),
    ("Du ___ (yordam bermoq) mir.", ["hilft", "hilfst", "helfen"], "B"),
    ("Er ___ (dasturxon tuzamoq) den Tisch.", ["deckst", "deckt", "decke"], "B"),
    ("Wir ___ (ochmoq) die Fenster.", ["öffnest", "öffnen", "öffnet"], "B"),
    ("Ihr ___ (raqsga tushmoq) am Samstag.", ["tanzen", "tanze", "tanzt"], "C"),
]


def _test_set(rows) -> list[dict]:
    return [mc(q, opts, ans) for q, opts, ans in rows]


# ---------- Lesen (pp. 34-39) ----------

_TEXTS = [
    ("1. Herr Müller",
     "Das ist Herr Müller, der Vater von Tom und Anna. Er arbeitet als Ingenieur in einer Firma. Seine Muttersprache ist Deutsch. Er spricht auch Englisch. "
     "Herr Müller ist verheiratet und liebt seine Familie sehr. In seiner Freizeit liest er gern Zeitung und fährt Fahrrad.",
     "Bu janob Müller, Tom va Annaning otasi. U bir firmada muhandis bo'lib ishlaydi. Uning ona tili nemis tili. U ingliz tilida ham gapiradi. "
     "Janob Müller uylangan va oilasini juda yaxshi ko'radi. Bo'sh vaqtida gazeta o'qishni va velosiped haydashni yaxshi ko'radi."),
    ("2. Frau Müller",
     "Das ist Frau Müller, die Mutter von Tom und Anna. Sie arbeitet als Ärztin in einem Krankenhaus. Ihre Muttersprache ist Deutsch. Sie spricht auch ein "
     "bisschen Französisch. Frau Müller kocht gern und hört abends gern ruhige Musik. Sie liebt ihre Kinder sehr.",
     "Bu Müller xonim, Tom va Annaning onasi. U shifoxonada shifokor bo'lib ishlaydi. Uning ona tili nemis tili. U fransuz tilini ham ozgina biladi. "
     "Müller xonim ovqat pishirishni yaxshi ko'radi va kechqurun sokin musiqa tinglashni yoqtiradi. U bolalarini juda yaxshi ko'radi."),
    ("3. Tom",
     "Das ist Tom, der Sohn von Herrn und Frau Müller und der Bruder von Anna. Er ist 14 Jahre alt und geht in die Schule. Tom spielt gern Fußball und hört gern "
     "Popmusik. Seine Lieblingsfächer sind Sport und Englisch. Er hilft seinem Vater oft im Garten.",
     "Bu Tom, janob va xonim Müllerlarning o'g'li va Annaning akasi. U 14 yoshda va maktabga boradi. Tom futbol o'ynashni va pop musiqa tinglashni yaxshi "
     "ko'radi. Uning sevimli fanlari sport va ingliz tili. U ko'pincha otasiga bog'da yordam beradi."),
    ("4. Anna",
     "Das ist Anna, die Tochter von Herrn und Frau Müller und die Schwester von Tom. Sie ist 11 Jahre alt und geht auch in die Schule. Anna malt gern und liest "
     "gern Märchen. Sie spielt gern mit ihrer Katze und hilft ihrer Mutter in der Küche.",
     "Bu Anna, janob va xonim Müllerlarning qizi va Tomning singlisi. U 11 yoshda va u ham maktabga boradi. Anna rasm chizishni va ertak o'qishni yaxshi "
     "ko'radi. U mushugi bilan o'ynashni yaxshi ko'radi va onasiga oshxonada yordam beradi."),
]

_LESEN_Q = [
    (1, "Wer ist Herr Müller? (Herr Müller kim?)", ["Der Bruder von Tom", "Der Vater von Tom und Anna", "Der Lehrer"], "B"),
    (1, "Wo arbeitet Herr Müller? (Herr Müller qayerda ishlaydi?)", ["In einer Schule", "In einer Firma", "Im Krankenhaus"], "B"),
    (1, "Welche Sprachen spricht Herr Müller? (Herr Müller qaysi tillarni biladi?)", ["Deutsch und Englisch", "Deutsch und Französisch", "Nur Deutsch"], "A"),
    (1, "Ist Herr Müller verheiratet? (Herr Müller uylanganmi?)", ["Ja", "Nein", "Weiß nicht"], "A"),
    (1, "Was macht Herr Müller gern in seiner Freizeit? (Herr Müller bo'sh vaqtida nima qilishni yaxshi ko'radi?)", ["Kochen", "Zeitung lesen und Fahrrad fahren", "Fußball spielen"], "B"),
    (2, "Wer ist Frau Müller? (Frau Müller kim?)", ["Die Schwester von Tom", "Die Mutter von Tom und Anna", "Die Lehrerin"], "B"),
    (2, "Wo arbeitet Frau Müller? (Frau Müller qayerda ishlaydi?)", ["In einer Firma", "In einem Krankenhaus", "In der Schule"], "B"),
    (2, "Welche Fremdsprache spricht Frau Müller? (Frau Müller qaysi chet tilini biladi?)", ["Englisch", "Französisch", "Italienisch"], "B"),
    (2, "Was macht Frau Müller gern? (Frau Müller nima qilishni yaxshi ko'radi?)", ["Musik hören und kochen", "Fußball spielen", "Zeitung lesen"], "A"),
    (3, "Wie alt ist Tom? (Tom necha yoshda?)", ["14 Jahre", "12 Jahre", "10 Jahre"], "A"),
    (3, "Was macht Tom gern? (Tom nima qilishni yaxshi ko'radi?)", ["Fußball spielen und Musik hören", "Malen", "Lesen"], "A"),
    (3, "Welche Lieblingsfächer hat Tom? (Tomning sevimli fanlari qaysilar?)", ["Sport und Englisch", "Mathematik und Deutsch", "Musik und Kunst"], "A"),
    (4, "Wer ist Anna? (Anna kim?)", ["Die Schwester von Tom", "Die Mutter von Tom", "Die Lehrerin"], "A"),
    (4, "Wie alt ist Anna? (Anna necha yoshda?)", ["11 Jahre", "12 Jahre", "10 Jahre"], "A"),
    (4, "Was macht Anna gern in ihrer Freizeit? (Anna bo'sh vaqtida nima qilishni yaxshi ko'radi?)", ["Computerspiele spielen", "Malen und Märchen lesen", "Fußball spielen"], "B"),
]

# ---------- Hören (pp. 40-41; audio A1-2) ----------

_HOEREN_P40 = (
    "Hallo! Ich heiße [[1]]. Ich bin 12 Jahre alt. Ich [[2]] in Berlin.\n"
    "Ich möchte euch meine [[3]] vorstellen. Das ist mein [[4]]. Er heißt Peter. Er arbeitet als [[5]] in einer großen Firma. Er ist sehr [[6]] und liest gern "
    "[[7]]. Am Wochenende spielt er oft mit mir [[8]].\n"
    "Das ist meine [[9]]. Sie heißt Maria. Sie arbeitet als [[10]] in einer Schule. Sie [[11]] gern und hört gern [[12]]. Jeden Samstag [[13]] sie Kuchen für uns."
)
_HOEREN_P41 = (
    "Das ist mein [[14]]. Er heißt Tom. Er ist 14 Jahre alt. Tom spielt gern [[15]] und hört gern [[16]]. Er hilft oft meinem Vater im [[17]].\n"
    "Das ist meine [[18]]. Sie heißt Anna. Sie ist 10 Jahre alt. Anna [[19]] gern und liest gern [[20]]. Sie spielt gern mit unserer [[21]].\n"
    "Wir wohnen zusammen in einem großen [[22]] mit einem Garten. Ich liebe meine [[23]] sehr! Wir machen oft [[24]] und feiern zusammen [[25]] und Weihnachten."
)
_BANK_40 = ["Musik (musiqa)", "Vater (ota)", "backt (pishiradi)", "Lisa (Liza)", "Lehrerin (o'qituvchi)", "Bücher (kitoblar)", "Familie (oila)",
            "liest (o'qiydi)", "Fußball (futbol)", "Ingenieur (muhandis)", "Mutter (ona)", "wohne (yashayman)", "freundlich (do'stona)"]
_BANK_41 = ["Haus (uy)", "Musik (musiqa)", "Katze (mushuk)", "Bruder (aka)", "Ausflüge (sayrlar)", "malt (chizadi)", "Garten (bog')",
            "Geburtstage (tug'ilgan kunlar)", "Fußball (futbol)", "Schwester (singil)", "Familie (oila)", "Bücher (kitoblar)"]
_KEY_40 = ["Lisa", "wohne", "Familie", "Vater", "Ingenieur", "freundlich", "Bücher", "Fußball", "Mutter", "Lehrerin", "liest", "Musik", "backt"]
_KEY_41 = ["Bruder", "Fußball", "Musik", "Garten", "Schwester", "malt", "Bücher", "Katze", "Haus", "Familie", "Ausflüge", "Geburtstage"]
# a gap offers at most 8 choices, the book's word bank has 12-13 words: the bank is printed in the question, the gaps take typed answers
_HOEREN_GAPS = {**{str(n): [a] for n, a in enumerate(_KEY_40, start=1)}, **{str(n): [a] for n, a in enumerate(_KEY_41, start=14)}}


def _hoeren_questions() -> list[dict]:
    out = []
    for text in (_HOEREN_P40, _HOEREN_P41):
        for para in text.split("\n"):
            ids = re.findall(r"\[\[([0-9]+)\]\]", para)
            out.append(gap("Ergänzen Sie. – To'ldiring.", para, {i: _HOEREN_GAPS[i] for i in ids}, points=len(ids)))
    return out


HOEREN_INSTRUCTION = ("Hören Sie und ergänzen Sie. – Tinglang va to'ldiring.\n\nWörter (S. 40, Lücken 1–13): " + " · ".join(_BANK_40)
                      + "\nWörter (S. 41, Lücken 14–25): " + " · ".join(_BANK_41))

HOEREN_TRANSCRIPT = (
    "Hallo! Ich heiße Lisa. Ich bin 12 Jahre alt. Ich wohne in Berlin.\n"
    "Ich möchte euch meine Familie vorstellen. Das ist mein Vater. Er heißt Peter. Er arbeitet als Ingenieur in einer großen Firma. Er ist sehr freundlich und liest "
    "gern Bücher. Am Wochenende spielt er oft mit mir Fußball.\n"
    "Das ist meine Mutter. Sie heißt Maria. Sie arbeitet als Lehrerin in einer Schule. Sie liest gern und hört gern Musik. Jeden Samstag backt sie Kuchen für uns.\n"
    "Das ist mein Bruder. Er heißt Tom. Er ist 14 Jahre alt. Tom spielt gern Fußball und hört gern Musik. Er hilft oft meinem Vater im Garten.\n"
    "Das ist meine Schwester. Sie heißt Anna. Sie ist 10 Jahre alt. Anna malt gern und liest gern Bücher. Sie spielt gern mit unserer Katze.\n"
    "Wir wohnen zusammen in einem großen Haus mit einem Garten. Ich liebe meine Familie sehr! Wir machen oft Ausflüge und feiern zusammen Geburtstage und Weihnachten."
)

# ---------- Schreiben (pp. 46-47) ----------

SCHREIBEN_PROMPT = (
    "Ergänzen Sie. – „Hallo! Ich möchte meine Familie vorstellen.“ Bo'sh joylarga ism va yoshni yozing.\n\n"
    "1. Mein Großvater (bobom) heißt … und er ist … Jahre alt. Meine Großmutter (buvim) heißt … und sie ist … Jahre alt.\n"
    "2. Mein Vater (otam) heißt … und er ist … Jahre alt. Meine Mutter (onam) heißt … und sie ist … Jahre alt.\n"
    "3. Mein Bruder (ukam) heißt … und er ist … Jahre alt. Meine Schwester (singlim) heißt … und sie ist … Jahre alt.\n"
    "4. Mein Onkel (amakim / tog'am) heißt … und er ist … Jahre alt. Meine Tante (xolam / ammam) heißt … und sie ist … Jahre alt.\n"
    "5. Mein Cousin (amakivachcham / tog'avachcham) heißt … und er ist … Jahre alt. Meine Cousine (xolavachcham / ammavachcham) heißt … und sie ist … Jahre alt.\n"
    "6. Mein Sohn (o'g'lim) heißt … und er ist … Jahre alt. Meine Tochter (qizim) heißt … und sie ist … Jahre alt.\n"
    "7. Mein Enkel (nabiram, o'g'il) heißt … und er ist … Jahre alt. Meine Enkelin (nabiram, qiz) heißt … und sie ist … Jahre alt.\n"
    "8. Mein Neffe (jiyanim, o'g'il) heißt … und er ist … Jahre alt. Meine Nichte (jiyanim, qiz) heißt … und sie ist … Jahre alt."
)
SCHREIBEN_KEY = (
    "Kalitlar S. 46-47: erkin javob (ism va yosh). Namuna: Mein Großvater heißt Karim und er ist 70 Jahre alt. Meine Großmutter heißt Salima und sie ist 65 Jahre alt. "
    "2-8-bandlar shu qolipda to'ldiriladi."
)

# ---------- Wortschatz (pp. 49-50) ----------

WORDS = (
    words([("wohnen", "yashamoq"), ("gehen", "bormoq, yurmoq"), ("kommen", "kelmoq"), ("arbeiten", "ishlamoq"), ("lernen", "o'rganmoq"), ("lesen", "o'qimoq"),
           ("spielen", "o'ynamoq"), ("essen", "yemoq"), ("trinken", "ichmoq"), ("kochen", "pishirmoq"), ("schlafen", "uxlamoq"), ("sehen", "ko'rmoq"),
           ("sprechen", "gapirmoq"), ("lieben", "sevmoq"), ("helfen", "yordam bermoq"), ("tanzen", "raqsga tushmoq")], "A1 daraja fe'llari")
    + words([("der", "Vater", "ota"), ("die", "Mutter", "ona"), ("der", "Sohn", "o'g'il (farzand)"), ("die", "Tochter", "qiz (farzand)"),
             ("der", "Bruder", "aka / uka"), ("die", "Schwester", "opa / singil"), ("der", "Großvater / Opa", "bobo"), ("die", "Großmutter / Oma", "buvi"),
             ("der", "Onkel", "amaki / tog'a"), ("die", "Tante", "xola / amma"), ("der", "Cousin", "amakivachcha, xolavachcha (o'g'il)"),
             ("die", "Cousine", "amakivachcha, xolavachcha (qiz)"), ("der", "Neffe", "jiyan (o'g'il)"), ("die", "Nichte", "jiyan (qiz)"),
             ("der", "Ehemann", "er (turmush o'rtog'i)"), ("die", "Ehefrau", "xotin"), ("die", "Schwiegermutter", "qaynona"),
             ("der", "Schwiegervater", "qaynota"), ("die", "Schwägerin", "qaynopa / qaynsingil"), ("der", "Schwager", "qaynog'a / qayni"),
             ("der", "Enkel", "nabira (o'g'il)"), ("die", "Enkelin", "nabira (qiz)")], "Oila a'zolari")
)


def items() -> list[dict]:
    return [
        base(L, "frage", 1, "Frage des Themas: Wie ist das Leben in Deutschland?", page=24,
             prompt="Wie ist das Leben in Deutschland? – Germaniyada hayot qanday?",
             questions=["Familie: Die Familie ist wichtig. / Oila muhim.", "Wohnen: Die Häuser sind schön. / Uylar chiroyli.",
                        "Städte: Berlin und Köln sind groß. / Berlin va Kyoln katta shaharlar.", "Freizeit: Viele Menschen fahren Rad. / Ko'p odamlar velosiped haydaydi."],
             min_duration=0, max_duration=RECORDER_CAP_SECONDS),
        base(L, "grammatik", 1, "Grammatik: Präsens · Die Zahlen", page="25-33, 42-45",
             rules=[
                 {"title": "Präsens: oddiy (kuchsiz) fe'llar", "html": _REGULAR},
                 {"title": "Präsens: kuchli fe'llar (a → ä, e → i / ie)", "html": _STRONG},
                 {"title": "Präsens: ajraladigan fe'llar (trennbare Verben)", "html": _SEPARABLE},
                 {"title": "Präsens: qo'shimcha -e- (arbeitest, wartet …)", "html": _E_INSERT},
                 {"title": "Präsens: du + ß / z (heißt, tanzt)", "html": _SZ},
                 {"title": "Die Zahlen: 1–19", "html": _ZAHLEN_1_19},
                 {"title": "Die Zahlen: o'nliklar va 21–99", "html": _ZAHLEN_TENS},
                 {"title": "Die Zahlen 21–99 (jadval)", "html": _ZAHLEN_TABLE},
                 {"title": "Höhere Zahlen: yuzlar va minglar", "html": _ZAHLEN_HIGH},
             ],
             exercises=[
                 exercise("Yozma mashqlar (20 ta)", _gap_set(), instruction="Fe'lni to'g'ri shaklga keltiring (Präsens). – Namuna: Ich ... (kommen) aus Taschkent. → Ich komme aus Taschkent."),
                 exercise("Test mashqlar 1–10", _test_set(_TEST[:10]), instruction="To'g'ri javobni belgilang: a, b yoki c."),
                 exercise("Test mashqlar 11–20", _test_set(_TEST[10:]), instruction="To'g'ri javobni belgilang: a, b yoki c."),
             ]),
        base(L, "lesen", 1, "Lesen: Familie Müller", page="34-39",
             instruction="Lesen Sie den Text. – Matnni o'qing. Antworten Sie: A, B oder C? – To'g'ri javobni tanlang.",
             passages=[{"title": t, "text": f"{de}\n\nO'zbekcha tarjima: {uz}"} for t, de, uz in _TEXTS],
             questions=[mc(q, o, a, passage=p) for p, q, o, a in _LESEN_Q]),
        base(L, "hoeren", 1, "Hören: Meine Familie (Lückentext)", page="40-41",
             instruction=HOEREN_INSTRUCTION,
             metadata={"audio_label": "A1-2"},
             audio_file="A1-2.mp3", transcript=HOEREN_TRANSCRIPT,
             questions=_hoeren_questions()),
        base(L, "schreiben", 1, "Schreiben: Oilani tanishtirish", page="46-47", prompt=SCHREIBEN_PROMPT, task_type="description",
             audience="Hallo! Ich möchte meine Familie vorstellen. – Salom! Men oilamni tanishtirmoqchiman.",
             ai_instructions=SCHREIBEN_KEY, metadata={"key_source": "Kalitlar S. 46-47 (erkin javob, Namuna)"}),
        base(L, "sprechen", 1, "Sprechen Sie über Ihre Familie!", page=48, topic="Sprechen Sie über Ihre Familie!",
             prompt="Ergänzen Sie und sprechen Sie. – Oilangiz haqida gapiring.",
             questions=["Meine Familie besteht aus … Personen.", "In meiner Familie gibt es …", "Mein Vater heißt …", "Meine Mutter heißt …", "Ich habe … Geschwister.",
                        "Mein Bruder / Meine Schwester heißt …", "Wir wohnen in …", "Am Wochenende … wir gerne zusammen.", "Ich liebe meine Familie, weil …"],
             sample_answer=("Meine Familie besteht aus 5 Personen. In meiner Familie gibt es Vater, Mutter und drei Kinder. Mein Vater heißt Anvar. Meine Mutter heißt Nodira. "
                            "Ich habe zwei Geschwister. Mein Bruder heißt Aziz. Wir wohnen in Namangan. Am Wochenende kochen wir gerne zusammen. "
                            "Ich liebe meine Familie, weil sie nett ist."),
             response_type="monolog", min_duration=0, max_duration=RECORDER_CAP_SECONDS, metadata={"key_source": "Kalitlar S. 2 (Namuna)"}),
        base(L, "wortschatz", 1, "Wortschatz Modul 2", page="49-50", words=WORDS, exercises=[], auto_practice=False),
    ]
