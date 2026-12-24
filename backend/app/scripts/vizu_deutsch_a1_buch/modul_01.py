"""Modul 1 — Herzlich willkommen! — Grammatik: Das deutsche Alphabet (book pages 3-22).

3 cover (Thema / Grammatik), 4 Frage des Themas, 5-10 Grammatik (alphabet, important
letters, letter combinations, diphthongs), 11-13 Lesen (three texts with translations),
14-16 Hören (the park text, audio A1-1; p. 15 is the translation, p. 16 the same text
again), 17-18 Schreiben (four fill-in tasks with word banks), 19 Sprechen, 20-22 Wortschatz.

Keys (Kalitlar p. 1): Grammatik, Lesen, Hören and Sprechen have no questions; Schreiben 1-4
have the printed answers; Sprechen 19 has a sample answer."""

from . import RECORDER_CAP_SECONDS, base, exercise, gap, html_table, words

L = 1
LESSON_TITLE = "Herzlich willkommen!"
LESSON_DESCRIPTION = "Thema: Herzlich willkommen! · Grammatik: Das deutsche Alphabet"
AUDIO = {"vizu-a1buch-l01-hoeren-01": "A1-1.mp3"}

# book page images (app/data/vizu_deutsch_a1_buch/images/modul_01): file, competency, title (= alt text), description
IMAGES = [
    ("s11_tom.webp", "LESEN", "Tom, ein Junge mit Schulrucksack (Buch, S. 11)", "Zeichnung zum Lesetext 1: Tom, 10 Jahre alt, aus Usbekistan."),
    ("s12_anna.webp", "LESEN", "Anna, ein Mädchen mit Buch und Pinsel (Buch, S. 12)", "Zeichnung zum Lesetext 2: Anna, 9 Jahre alt, aus Usbekistan."),
    ("s13_tom_und_anna.webp", "LESEN", "Tom und Anna stehen nebeneinander (Buch, S. 13)", "Zeichnung zum Lesetext 3: Tom und Anna."),
    ("s14_im_park.webp", "HOEREN", "Tom spielt Fußball, Anna liest, ein Hund läuft zu ihnen (Buch, S. 14)", "Zeichnung zum Hörtext „Im Park“."),
    ("s15_im_park_lesen.webp", "HOEREN", "Tom und Anna lesen im Park Bücher (Buch, S. 15)", "Zeichnung zur Übersetzung des Hörtextes „Im Park“."),
    ("s16_im_park_spaziergang.webp", "HOEREN", "Tom und Anna gehen mit dem Hund durch den Park (Buch, S. 16)", "Zeichnung zum zweiten Hören von „Im Park“."),
    ("s13_tom_und_anna.webp", "SCHREIBEN", "Tom und Anna, die Personen der Schreibaufgaben (Buch, S. 13)", "Tom und Anna aus den Aufgaben 1-4 (Buch, S. 17-18)."),
    ("s04_berlin.webp", "EINFUEHRUNG", "Berlin mit Fernsehturm und Spree (Buch, S. 4)", "Frage des Themas „Warum Deutsch?“: Foto von Berlin."),
    ("s04_berliner_dom.webp", "EINFUEHRUNG", "Berliner Dom an der Spree (Buch, S. 4)", "Frage des Themas „Warum Deutsch?“: Foto vom Berliner Dom."),
    ("s19_stellen_sie_sich_vor.webp", "SPRECHEN", "Ein Junge und ein Mädchen winken zur Begrüßung (Buch, S. 19)", "Sprechen: Stellen Sie sich vor!"),
    ("s13_tom_und_anna.webp", "WORTSCHATZ", "Tom und Anna mit Schulsachen (Buch, S. 13)", "Zeichnung zum Wortschatz Personen · Schule und Lernen."),
]

# ---------- Grammatik (pp. 5-10) ----------

_ALPHABET_CELLS = ["Aa [a]", "Bb [be]", "Cc [tse]", "Dd [de]", "Ee [e]", "Ff [ef]", "Gg [ge]", "Hh [ha]", "Ii [i]", "Jj [yot]", "Kk [ka]", "Ll [el]",
                   "Mm [em]", "Nn [en]", "Oo [o]", "Pp [pe]", "Qq [ku]", "Rr [er]", "Ss [es]", "Tt [te]", "Uu [u]", "Vv [fau]", "Ww [ve]", "Xx [iks]",
                   "Yy [üpsilon]", "Zz [tset]", "Ää [e]", "Öö [ö]", "Üü [ü]", "ß [es-tset]"]
# the book prints 6 per row; 3 per row keeps the table inside a phone screen (same order, same letters)
_ALPHABET = "<table><tbody>" + "".join(
    "<tr>" + "".join("<td><b>" + c.split(" ")[0] + "</b><br>" + c.split(" ")[1] + "</td>" for c in _ALPHABET_CELLS[i:i + 3]) + "</tr>"
    for i in range(0, len(_ALPHABET_CELLS), 3)) + "</tbody></table>"


def _letters(title: str, lines: list[str]) -> str:
    return f"<h3>{title}</h3>" + "".join(f"<p>{x}</p>" for x in lines)


_RULES_C_H_J_Q = (
    _letters("1. C c", ["a, o, u va undosh oldidan → <b>[k]</b>", "<b>Café</b> [kafe] – qahvaxona", "<b>Clown</b> [klaun] – masxaraboz",
                          "e, i, ä oldidan → ko'pincha <b>[ts]</b>", "<b>Celsius</b> [tselzius] – selsiy"])
    + _letters("2. H h", ["So'z boshida va unli oldida → <b>[h]</b>", "<b>Haus</b> [haus] – uy", "<b>heute</b> [hoyte] – bugun",
                          "Unlidan keyin o'qilmaydi, unli cho'ziladi:", "<b>sehen</b> [ze:en] – ko'rmoq", "<b>gehen</b> [ge:en] – bormoq",
                          "<b>Uhr</b> [u:r] – soat, <b>Zahn</b> [tsa:n] – tish"])
    + _letters("3. J j", ["Nemischa so'zlarda → <b>[y]</b>", "<b>Jahr</b> [ya:r] – yil", "<b>Junge</b> [yunge] – o'g'il bola",
                          "Chet so'zlarda → <b>[j]</b> (o'zbekcha J)", "<b>Job</b> – ish, <b>joggen</b> – yugurmoq", "<b>Jeans</b> – jinsi"])
    + _letters("4. Q q", ["Har doim u bilan keladi: qu → <b>[kv]</b>", "<b>Qualität</b> [kvalite:t] – sifat", "<b>Quelle</b> [kvele] – manba, buloq"])
)
_RULES_R_S_V_W = (
    _letters("5. R r", ["So'z yoki bo'g'in boshida → tomoqda aytiladi:", "<b>rot</b> [ro:t] – qizil", "<b>Brief</b> [bri:f] – xat",
                          "So'z oxiridagi -er → <b>[a]</b> ga yaqin:", "<b>Lehrer</b> [le:ra] – o'qituvchi", "<b>Mutter</b> [muta] – ona"])
    + _letters("6. S s", ["So'z boshida, unli oldidan → <b>[z]</b>", "<b>Sonne</b> [zone] – quyosh", "<b>sieben</b> [zi:ben] – yetti",
                          "So'z oxirida yoki undosh oldidan → <b>[s]</b>", "<b>Haus</b> [haus] – uy, <b>ist</b> [ist]",
                          "So'z boshida sp → <b>[shp]</b>, st → <b>[sht]</b>", "<b>Sport</b> [shport] – sport", "<b>Student</b> [shtudent] – talaba"])
    + _letters("7. V v", ["Ko'pincha → <b>[f]</b>", "<b>Vater</b> [fa:ta] – ota", "<b>Volk</b> [folk] – xalq", "Ba'zi chet so'zlarda → <b>[v]</b>",
                          "<b>Video</b> [vi:deo], <b>Virus</b> [vi:rus]"])
    + _letters("8. W w", ["Har doim → <b>[v]</b>", "<b>Wasser</b> [vasa] – suv", "<b>Winter</b> [vinta] – qish"])
)
_RULES_Y_Z_UMLAUT = (
    _letters("9. Y y", ["Ko'pincha → <b>[ü]</b>", "<b>Physik</b> [füzi:k] – fizika", "<b>Psychologie</b> [psüxologi:] – psixologiya",
                          "Ba'zi chet so'zlarda → <b>[y]</b>", "<b>Yoga</b> [yo:ga] – yoga"])
    + _letters("10. Z z", ["Har doim → <b>[ts]</b>", "<b>Zeit</b> [tsayt] – vaqt", "<b>Zimmer</b> [tsima] – xona"])
    + _letters("11. Ä ä", ["a bilan e oralig'ida, „e“ ga yaqin", "<b>Mädchen</b> [me:tçen] – qizcha"])
    + _letters("12. Ö ö", ["Lab „o“, til „e“ holatida", "<b>schön</b> [shö:n] – chiroyli"])
    + _letters("13. Ü ü", ["Lab „u“, til „i“ holatida", "<b>Tür</b> [tü:r] – eshik"])
    + _letters("14. ß (Eszett, scharfes S)", ["Har doim → <b>[s]</b>", "<b>Straße</b> [shtra:se] – ko'cha", "<b>Fußball</b> [fu:sbal] – futbol"])
    + "<p><i>Ä, Ö, Ü ni aytishni kuniga 2 daqiqa mashq qiling.</i></p>"
)
_COMBINATIONS = (
    "<p>O'qing va takrorlang – Lesen Sie und sprechen Sie nach.</p>"
    + html_table(
        ["Birikma", "O'qilishi", "Misollar"],
        [["1. ch", "[ç] yumshoq „x“", "<b>ich</b> [iç] – men, <b>Küche</b> [küçe] – oshxona<br>a, o, u, au dan keyin [x]: <b>Bach</b> – soy, "
          "<b>Buch</b> – kitob<br>ba'zi chet so'zlarda [k]: <b>Charakter</b> – xarakter"],
         ["2. sch", "[sh]", "<b>Schule</b> [shu:le] – maktab, <b>Schnee</b> [shne:] – qor"],
         ["3. sp", "[shp]", "<b>Sport</b> [shport] – sport, <b>Sprache</b> [shpra:xe] – til"],
         ["4. st", "[sht]", "<b>Student</b> [shtudent] – talaba, <b>Stadt</b> [shtat] – shahar"],
         ["5. ph", "[f]", "<b>Philosophie</b> [filozofi:] – falsafa, <b>Physik</b> [füzi:k] – fizika"],
         ["6. th", "[t]", "<b>Theater</b> [tea:ta] – teatr, <b>Thema</b> [te:ma] – mavzu"],
         ["7. ck", "[k]", "<b>Jacke</b> [yake] – kurtka, <b>Zucker</b> [tsuka] – shakar"],
         ["8. ng", "[ŋ]", "<b>singen</b> [ziŋen] – kuylamoq, <b>Finger</b> [fiŋa] – barmoq"]],
    )
)
_DIPHTHONGS = (
    "<p>O'qing va takrorlang – Lesen Sie und sprechen Sie nach.</p>"
    + html_table(
        ["Birikma", "O'qilishi", "Misollar"],
        [["1. ei / ai", "[ay]", "<b>mein</b> [mayn] – mening, <b>Kaiser</b> [kayza] – imperator"],
         ["2. eu / äu", "[oy]", "<b>neu</b> [noy] – yangi, <b>Häuser</b> [hoyza] – uylar"],
         ["3. au", "[au]", "<b>Haus</b> [haus] – uy, <b>Auto</b> [auto] – mashina"],
         ["4. ie", "[i:] cho'ziq i", "<b>Liebe</b> [li:be] – muhabbat, <b>vier</b> [fi:r] – to'rt"],
         ["5. eu (so'z boshida)", "[oy]", "<b>Europa</b> [oyro:pa] – Yevropa, <b>Eule</b> [oyle] – boyo'g'li"]],
    )
    + "<p><i>ie = cho'ziq „i“, ei = „ay“. Solishtiring: Liebe – mein.</i></p>"
)

# ---------- Lesen (pp. 11-13) ----------

TEXT_1 = ("Hallo! Ich heiße Tom und ich bin 10 Jahre alt. Ich komme aus Usbekistan und wohne in Taschkent. Ich gehe in die Schule und lerne Deutsch. "
          "Ich mag Fußball. Danke!")
TEXT_1_UZ = ("Salom! Mening ismim Tom va men 10 yoshdaman. Men O'zbekistondanman va Toshkentda yashayman. Men maktabga boraman va nemis tilini "
             "o'rganaman. Menga futbol yoqadi. Rahmat!")
TEXT_2 = ("Hallo! Ich heiße Anna und ich bin 9 Jahre alt. Ich komme aus Usbekistan und wohne in Taschkent. Ich gehe in die Schule und lerne Deutsch. "
          "Ich mag Malen und Musik. Danke!")
TEXT_2_UZ = ("Salom! Mening ismim Anna va men 9 yoshdaman. Men O'zbekistondanman va Toshkentda yashayman. Men maktabga boraman va nemis tilini "
             "o'rganaman. Menga rasm chizish va musiqa yoqadi. Rahmat!")
TEXT_3 = ("Hallo! Wir heißen Tom und Anna. Wir sind 10 und 9 Jahre alt. Wir kommen aus Usbekistan und wohnen in Taschkent. Wir gehen in die Schule und "
          "lernen Deutsch. Wir mögen Fußball, Malen und Musik. Danke!")
TEXT_3_UZ = ("Salom! Bizning ismimiz Tom va Anna. Biz 10 va 9 yoshdamiz. Biz O'zbekistondanmiz va Toshkentda yashaymiz. Biz maktabga boramiz va nemis "
             "tilini o'rganamiz. Bizga futbol, rasm chizish va musiqa yoqadi. Rahmat!")


def _with_translation(de: str, uz: str) -> str:
    return f"{de}\n\nO'zbekcha tarjima: {uz}"


# ---------- Hören (pp. 14-16; audio A1-1) ----------

HOEREN_TEXT = ("Es ist Samstag. Tom und Anna gehen in den Park. Es ist sonnig und warm. Tom spielt Fußball und Anna liest ein Buch. Ein Hund kommt und "
               "läuft zu ihnen. Sie lachen und spielen mit dem Hund. Nach zwei Stunden gehen sie nach Hause. Sie sind müde, aber glücklich.")
HOEREN_TEXT_UZ = ("Shanba kuni. Tom va Anna parkka borishadi. Havo quyoshli va iliq. Tom futbol o'ynaydi, Anna esa kitob o'qiydi. Bir it kelib ularning "
                  "oldiga yuguradi. Ular kulib, it bilan o'ynashadi. Ikki soatdan so'ng uyga ketishadi. Ular charchagan, lekin baxtli.")

# ---------- Schreiben (pp. 17-18) ----------

_BANK_1 = ["10", "Fußball", "Usbekistan", "Tom", "Taschkent", "Deutsch"]
_BANK_2 = ["10", "futbol", "O'zbekiston", "Tom", "Toshkent", "nemis"]
_BANK_3 = ["Usbekistan", "Anna", "Malen und Musik", "Taschkent", "9", "Deutsch"]
_BANK_4 = ["Anna", "9", "O'zbekiston", "Toshkent", "nemis", "rasm chizish va musiqa"]


def _bank_gaps(answers: list[str], bank: list[str]) -> dict:
    return {str(n): {"accepted": [a], "options": bank} for n, a in enumerate(answers, start=1)}


SCHREIBEN_SETS = [
    exercise("O'zingiz haqingizda yozing (Tom)", [
        gap("Ergänzen Sie. – Bo'sh joylarni to'ldiring.",
            "Hallo! Ich heiße [[1]], ich bin [[2]] Jahre alt, ich komme aus [[3]] und wohne in [[4]]. Ich gehe in die Schule und lerne [[5]]. Ich mag [[6]].",
            _bank_gaps(["Tom", "10", "Usbekistan", "Taschkent", "Deutsch", "Fußball"], _BANK_1), points=6)]),
    exercise("O'zingiz haqingizda yozing (Tom, o'zbekcha)", [
        gap("Ergänzen Sie. – Bo'sh joylarni to'ldiring.",
            "Salom! Mening ismim [[1]], men [[2]] yoshdaman, men [[3]]danman va [[4]]da yashayman. Men maktabga boraman va [[5]] tilini o'rganaman. "
            "Menga [[6]] yoqadi.",
            _bank_gaps(["Tom", "10", "O'zbekiston", "Toshkent", "nemis", "futbol"], _BANK_2), points=6)]),
    exercise("Do'stingiz haqida yozing (Anna)", [
        gap("Ergänzen Sie. – Bo'sh joylarni to'ldiring.",
            "Das ist meine Freundin [[1]]. Sie ist [[2]] Jahre alt. Sie kommt aus [[3]] und wohnt in [[4]]. Sie geht in die Schule und lernt [[5]]. "
            "Sie mag [[6]].",
            _bank_gaps(["Anna", "9", "Usbekistan", "Taschkent", "Deutsch", "Malen und Musik"], _BANK_3), points=6)]),
    exercise("Do'stingiz haqida yozing (Anna, o'zbekcha)", [
        gap("Ergänzen Sie. – Bo'sh joylarni to'ldiring.",
            "Bu mening dugonam [[1]]. U [[2]] yoshda, u [[3]]dan keladi va [[4]]da yashaydi. U maktabga boradi va [[5]] tilini o'rganadi. Unga [[6]] yoqadi.",
            _bank_gaps(["Anna", "9", "O'zbekiston", "Toshkent", "nemis", "rasm chizish va musiqa"], _BANK_4), points=6)]),
]

# ---------- Wortschatz (pp. 20-22) ----------

WORDS = (
    words([("ich", "men"), ("du", "sen"), ("er", "u (o'g'il/erkak)"), ("sie", "u (qiz/ayol)"), ("wir", "biz"), ("ihr", "sizlar"), ("sie", "ular")],
          "Personen")
    + words([("die", "Schule", "maktab"), ("lernen", "o'rganmoq"), ("der", "Deutschunterricht", "nemis tili darsi"), ("das", "Buch", "kitob"),
             ("das", "Heft", "daftar"), ("der", "Stift", "ruchka")], "Schule und Lernen")
    + words([("die", "Mutter", "ona"), ("der", "Vater", "ota"), ("der", "Bruder", "aka / uka"), ("die", "Schwester", "opa / singil"),
             ("die", "Familie", "oila"), ("der", "Freund", "do'st (o'g'il)"), ("die", "Freundin", "do'st (qiz)")], "Familie")
    + words([("Fußball spielen", "futbol o'ynamoq"), ("malen", "rasm chizmoq"), ("Musik hören", "musiqa tinglamoq"), ("lesen", "o'qimoq"),
             ("schwimmen", "suzmoq"), ("Rad fahren", "velosiped haydamoq")], "Hobbys und Freizeit")
    + words([("der", "Morgen", "tong"), ("der", "Tag", "kun"), ("der", "Abend", "kechqurun"), ("die", "Nacht", "tun"), ("der", "Montag", "dushanba"),
             ("der", "Dienstag", "seshanba"), ("der", "Mittwoch", "chorshanba"), ("der", "Donnerstag", "payshanba"), ("der", "Freitag", "juma"),
             ("der", "Samstag", "shanba"), ("der", "Sonntag", "yakshanba")], "Tageszeiten und Tage")
    + words([("sonnig", "quyoshli"), ("warm", "iliq"), ("kalt", "sovuq"), ("regnerisch", "yomg'irli"), ("windig", "shamolli"),
             ("der", "Frühling", "bahor"), ("der", "Sommer", "yoz"), ("der", "Herbst", "kuz"), ("der", "Winter", "qish")], "Wetter und Jahreszeiten")
    + words([("kommen", "kelmoq"), ("wohnen", "yashamoq"), ("gehen", "bormoq"), ("mögen", "yoqtirmoq"), ("danke", "rahmat"), ("bitte", "iltimos"),
             ("ja", "ha"), ("nein", "yo'q")], "Wichtige Wörter")
)


def items() -> list[dict]:
    return [
        base(L, "frage", 1, "Frage des Themas: Warum Deutsch?", page=4,
             prompt="Warum Deutsch? – Nima uchun nemis tili?",
             questions=["Arbeit: Ich arbeite in Deutschland. / Men Germaniyada ishlayman.",
                        "Studium: Ich studiere in Deutschland. / Men Germaniyada o'qiyman.",
                        "Reisen: Ich reise gern. / Men sayohat qilishni yaxshi ko'raman.",
                        "Freunde: Ich finde neue Freunde. / Men yangi do'stlar topaman."],
             min_duration=0, max_duration=RECORDER_CAP_SECONDS),
        base(L, "grammatik", 1, "Grammatik: Das deutsche Alphabet", page="5-10",
             rules=[
                 {"title": "Nemis tili alifbosi", "html": "<p>Lesen Sie laut! – Harflarni ovoz chiqarib o'qing.</p>" + _ALPHABET
                  + "<p><i>26 ta harf + 4 ta maxsus harf: Ä, Ö, Ü, ß. Ismingizni harflab ayting: A – N – N – A.</i></p>"},
                 {"title": "Muhim harflar: C, H, J, Q", "html": _RULES_C_H_J_Q},
                 {"title": "Muhim harflar: R, S, V, W", "html": _RULES_R_S_V_W},
                 {"title": "Muhim harflar: Y, Z, Ä, Ö, Ü, ß", "html": _RULES_Y_Z_UMLAUT},
                 {"title": "A. Harf birikmalari", "html": _COMBINATIONS},
                 {"title": "B. Diftonglar (ikki unli birikmasi)", "html": _DIPHTHONGS},
             ]),
        base(L, "lesen", 1, "Lesen: Tom und Anna", page="11-13",
             instruction="Lesen Sie den Text. – Matnni o'qing.",
             metadata={"note": "Kitobda bu matnlar uchun savol yo'q (Kalitlar, S. 11-13): matn va tarjima savolsiz ko'rsatiladi."},
             passages=[{"title": "1. Tom", "text": _with_translation(TEXT_1, TEXT_1_UZ)},
                       {"title": "2. Anna", "text": _with_translation(TEXT_2, TEXT_2_UZ)},
                       {"title": "3. Tom und Anna", "text": _with_translation(TEXT_3, TEXT_3_UZ)}],
             questions=[]),
        base(L, "hoeren", 1, "Hören: Im Park", page="14-16",
             instruction="Hören Sie und lesen Sie. – Tinglang va o'qing.",
             metadata={"audio_label": "A1-1", "note": "Kitobda bu matn uchun savol yo'q (Kalitlar, S. 14-16): audio va matn savolsiz."},
             audio_file="A1-1.mp3", transcript=f"{HOEREN_TEXT}\n\nO'zbekcha tarjima: {HOEREN_TEXT_UZ}", questions=[]),
        base(L, "schreiben_uebungen", 1, "Schreiben: Aufgaben 1-4", page="17-18", exercises=SCHREIBEN_SETS),
        base(L, "sprechen", 1, "Stellen Sie sich vor!", page=19, topic="Stellen Sie sich vor!",
             prompt="Erzählen Sie über sich! – O'zingiz haqingizda gapiring.\n\nTipp: Sprechen Sie über sich! Seien Sie mutig und lächeln Sie!",
             questions=["Hallo! Ich heiße …, ich bin … Jahre alt,", "ich komme aus … und wohne in …", "Ich gehe in die Schule und lerne …",
                        "Ich mag … (z. B. Fußball, Musik, Bücher).", "Meine Hobbys sind …", "Mein Lieblingsfach ist …",
                        "Ich habe … (einen Bruder / zwei Brüder).", "Ich habe … (eine Schwester / zwei Schwestern).", "Meine Familie ist …",
                        "Ich freue mich, Deutsch zu lernen!"],
             sample_answer=("Ich heiße Ali, ich bin 16 Jahre alt, ich komme aus Usbekistan und wohne in Namangan. Ich gehe in die Schule und lerne Deutsch. "
                            "Ich mag Fußball. Meine Hobbys sind Musik und Sport. Mein Lieblingsfach ist Deutsch. Ich habe einen Bruder. "
                            "Ich habe eine Schwester. Meine Familie ist nett."),
             response_type="monolog", min_duration=0, max_duration=RECORDER_CAP_SECONDS,
             metadata={"key_source": "Kalitlar S. 1 (Namuna)"}),
        base(L, "wortschatz", 1, "Wortschatz Modul 1", page="20-22", words=WORDS, exercises=[], auto_practice=False),
    ]
