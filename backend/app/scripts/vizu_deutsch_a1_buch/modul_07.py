"""Modul 7 — Meine letzte Woche — Grammatik: Präteritum (book pages 151-170).

151 cover, 152 Frage des Themas (Wie ist die Geschichte von Deutschland?), 153 Lesen: Eine kurze Zeitlinie, 154-156 Präteritum (haben / sein, schwache, starke Verben),
157-159 Übungen 1-4, 160-164 Lesen (Brief 1 / Brief 2, 8 Fragen, Präsens und Präteritum vergleichen, Tarjima), 165 Hören (A1-7: Mein Tag in Taschkent, 18 Lücken),
166-167 Schreiben (Meine letzte Woche), 168-169 Sprechen (Meine Kindheit), 170-171 Wortschatz (Wörter, Wochentage und Monate).

Keys (Kalitlar p. 6-8): Übung 1 (20), Übung 2 (6), Übung 3 (Beispielpaare), Übung 4 (6), Lesen 8 (Kurzantworten: Schlüssel + gleichwertige Kurzformen), Hören 18,
Schreiben / Sprechen (Namuna). Die Zeitlinie (p. 153) und die Texte p. 163-164 haben keine Fragen."""

from . import RECORDER_CAP_SECONDS, base, exercise, gap, gap_paragraphs, html_table, match, short, text_gap, words

L = 7
LESSON_TITLE = "Meine letzte Woche"
LESSON_DESCRIPTION = "Thema: Meine letzte Woche · Grammatik: Präteritum"
AUDIO = {"vizu-a1buch-l07-hoeren-01": "A1-7.mp3"}
RESOURCE_AUDIO: list[tuple] = []

IMAGES = [
    ("s152_brandenburger_tor.webp", "EINFUEHRUNG", "Zeichnung des Brandenburger Tors in Berlin (Buch, S. 152)", "Frage des Themas „Wie ist die Geschichte von Deutschland?“"),
    ("s160_eiffelturm.webp", "LESEN", "Foto des Eiffelturms in Paris (Buch, S. 160)", "Bild zu Brief 1: Mein erster Tag in Paris."),
    ("s161_triumphbogen.webp", "LESEN", "Foto des Triumphbogens in Paris (Buch, S. 161)", "Bild zu Brief 2: Mein Tag in Paris."),
    ("s168_kindheit.webp", "SPRECHEN", "Vier Zeichnungen zur Kindheit: Storch mit Baby, Haus mit Garten, Kinder mit Drachen und Buch, Geschwister (Buch, S. 168)", "Fragen zum Thema „Meine Kindheit“."),
]

# ---------- Grammatik (pp. 154-156) ----------

_WAS_IST = (
    "<p><b>Präteritum</b> – o'tgan zamon. Ko'proq hikoya va yozma matnlarda ishlatiladi.</p>"
    "<p>Eng kerakli ikkita so'z: <b>hatte</b> (bor edi) va <b>war</b> (edi).</p>"
    + html_table(["", "haben → hatte", "sein → war"], [["ich", "hatte", "war"], ["du", "hattest", "warst"], ["er/sie/es", "hatte", "war"], ["wir", "hatten", "waren"],
                                                       ["ihr", "hattet", "wart"], ["sie/Sie", "hatten", "waren"]])
)
_HATTE_WAR = (
    "<p><b>hatte – bor edi</b></p>"
    "<p>ich <b>hatte</b> Zeit. – Vaqtim bor edi.<br>du <b>hattest</b> Hunger. – Qorning och edi.<br>er <b>hatte</b> ein Auto. – Uning mashinasi bor edi.<br>"
    "wir <b>hatten</b> Unterricht. – Darsimiz bor edi.<br>ihr <b>hattet</b> Glück. – Omadingiz bor edi.<br>sie <b>hatten</b> Probleme. – Ularda muammo bor edi.</p>"
    "<p><b>war – edi</b></p>"
    "<p>ich <b>war</b> müde. – Charchagan edim.<br>du <b>warst</b> zu Hause. – Uyda eding.<br>er <b>war</b> krank. – U kasal edi.<br>wir <b>waren</b> im Park. – Parkda edik.<br>"
    "ihr <b>wart</b> pünktlich. – O'z vaqtida edingiz.<br>sie <b>waren</b> glücklich. – Xursand edilar.</p>"
)
_SCHWACH = (
    "<p><b>Oson qoida:</b> Fe'l o'zagi + <b>-te</b> + qo'shimcha. spielen → spiel + te → ich spielte.</p>"
    + html_table(["Shaxs", "Präsens (hozir)", "Präteritum (o'tgan)", "Tarjima"], [["ich", "spiele", "spiel<b>te</b>", "o'ynadim"], ["du", "spielst", "spiel<b>test</b>", "o'ynading"],
                                                                                  ["er/sie/es", "spielt", "spiel<b>te</b>", "o'ynadi"], ["wir", "spielen", "spiel<b>ten</b>", "o'ynadik"],
                                                                                  ["ihr", "spielt", "spiel<b>tet</b>", "o'ynadingiz"], ["sie/Sie", "spielen", "spiel<b>ten</b>", "o'ynadilar"]])
    + "<p>Misollar:<br>Gestern <b>spielte</b> ich Fußball. – Kecha futbol o'ynadim.<br>Wir <b>machten</b> Hausaufgaben. – Uy vazifasini qildik.</p>"
    "<p><b>Tipp:</b> ich va er/sie/es shakli bir xil: ich spielte, er spielte.</p>"
)
_STARK = (
    "<p><b>Oson qoida:</b> Kuchli fe'lda <b>o'zak o'zgaradi</b>. ich va er/sie/es da qo'shimcha yo'q: ich <b>sah</b>.</p>"
    + html_table(["", "sehen", "machen (kuchsiz)", "auf·stehen"], [["ich", "<b>sah</b>", "machte", "<b>stand</b> auf"], ["du", "<b>sahst</b>", "machtest", "<b>standst</b> auf"],
                                                                  ["er/sie/es", "<b>sah</b>", "machte", "<b>stand</b> auf"], ["wir", "<b>sahen</b>", "machten", "<b>standen</b> auf"],
                                                                  ["ihr", "<b>saht</b>", "machtet", "<b>standet</b> auf"], ["sie/Sie", "<b>sahen</b>", "machten", "<b>standen</b> auf"]])
    + "<p>Er <b>sah</b> einen Film. – U film ko'rdi.<br>Ich <b>war</b> zu Hause. – Uyda edim.</p>"
)
_YODLAB = (
    "<p><b>Yodlab oling</b> – infinitiv → er/sie/es (Präteritum):</p>"
    + html_table(["Infinitiv", "er/sie/es"], [["gehen", "<b>ging</b>"], ["kommen", "<b>kam</b>"], ["essen", "<b>aß</b>"], ["trinken", "<b>trank</b>"], ["lesen", "<b>las</b>"],
                                              ["schreiben", "<b>schrieb</b>"], ["bleiben", "<b>blieb</b>"], ["helfen", "<b>half</b>"], ["an·rufen", "<b>rief</b> an"],
                                              ["fern·sehen", "<b>sah</b> fern"], ["sitzen", "<b>saß</b>"]])
    + "<p><b>auf·stehen</b> – ajraladigan fe'l: <b>auf</b> gap oxiriga boradi. Ich stand früh <b>auf</b>.</p>"
)
_MERKE = (
    "<p><b>Merke dir:</b> Präteritum benutzen wir für die Vergangenheit.</p>"
    "<p>Beispiele:<br>Ich hatte Zeit.<br>Wir spielten Fußball.<br>Er sah einen Film.<br>Sie war krank.</p>"
    "<p><b>Ziel:</b> Ich kann Sätze im Präteritum bilden und verstehen.</p>"
)

# ---------- Übungen (pp. 157-159) ----------

_VERBS = "haben · sein · spielen · schreiben · kommen · sehen · bleiben · essen · helfen · aufstehen · machen · anrufen · lesen · gehen · arbeiten"
_U1 = [
    ("Gestern ___ ich viel zu tun. (haben)", ["hatte"]), ("Letzte Woche ___ meine Eltern im Urlaub. (sein)", ["waren"]), ("Wir ___ Fußball im Park. (spielen)", ["spielten"]),
    ("Ich ___ gestern einen Brief. (schreiben)", ["schrieb"]), ("Du ___ spät nach Hause. (kommen)", ["kamst"]), ("Er ___ einen Film im Fernsehen. (sehen)", ["sah"]),
    ("Wir ___ letzte Nacht lange wach. (bleiben)", ["blieben"]), ("Ihr ___ gestern Pizza zum Mittagessen. (essen)", ["aßt", "asst"]), ("Anna ___ mir beim Umzug. (helfen)", ["half"]),
    (None, None),
    ("Letztes Wochenende ___ ich viele Hausaufgaben. (machen)", ["machte"]), (None, None),
    ("Er ___ letzte Woche krank. (sein)", ["war"]), ("Wir ___ gestern eine schöne Wanderung. (machen)", ["machten"]), ("Ihr ___ am Samstag im Kino. (sein)", ["wart"]),
    ("Lisa ___ gestern das neue Buch. (lesen)", ["las"]), ("Ich ___ gestern spät ins Bett. (gehen)", ["ging"]), ("Du ___ gestern deine Hausaufgaben. (machen)", ["machtest"]),
    ("Er ___ am Sonntag im Garten. (arbeiten)", ["arbeitete"]), ("Wir ___ gestern einen tollen Film. (sehen)", ["sahen"]),
]
_Q1 = "Setze die richtige Form im Präteritum ein. – Fe'lni Präteritumda yozing."


def _u1(i: int) -> dict:
    """Item i (1-based) of Übung 1; 10 and 12 have two gaps (aufstehen / anrufen)."""
    if i == 10:
        return gap(_Q1, "Ich [[1]] gestern früh [[2]]. (aufstehen)", {"1": ["stand"], "2": ["auf"]}, points=2)
    if i == 12:
        return gap(_Q1, "Du [[1]] gestern einen Freund [[2]]. (anrufen)", {"1": ["riefst"], "2": ["an"]}, points=2)
    s, a = _U1[i - 1]
    return text_gap(s, a, question=_Q1)


def _short_sets(rows: list[tuple[str, list[str]]], question: str) -> list[dict]:
    return [short(f"{q}", a, max_length=120) for q, a in rows]


_U2 = [
    ("ich / gestern / Schule / haben", ["Ich hatte gestern Schule.", "Gestern hatte ich Schule."]),
    ("wir / am Wochenende / Ausflug / machen", ["Wir machten am Wochenende einen Ausflug.", "Am Wochenende machten wir einen Ausflug.", "Wir machten einen Ausflug am Wochenende."]),
    ("du / spät / nach Hause / kommen", ["Du kamst spät nach Hause.", "Spät kamst du nach Hause."]),
    ("er / ein Buch / lesen", ["Er las ein Buch."]),
    ("sie (ular) / im Park / sitzen", ["Sie saßen im Park.", "Im Park saßen sie."]),
    ("ihr / am Abend / fernsehen", ["Ihr saht am Abend fern.", "Am Abend saht ihr fern."]),
]
_U4 = [
    ("Ich habe einen Hund.", ["Ich hatte einen Hund."]), ("Wir gehen ins Kino.", ["Wir gingen ins Kino."]), ("Er spielt Gitarre.", ["Er spielte Gitarre."]),
    ("Sie macht Hausaufgaben.", ["Sie machte Hausaufgaben."]), ("Du hilfst mir.", ["Du halfst mir."]), ("Ihr seid müde.", ["Ihr wart müde."]),
]
_U3_ITEMS = ["ich hatte", "du warst", "er war", "wir hatten", "ihr wart", "sie hatte", "Sie hatten", "sie (Plural) waren"]
_U3_TARGETS = ["viel zu tun.", "im Urlaub.", "gestern frei.", "spät zu Hause.", "gestern krank.", "gestern Geburtstag.", "gestern Glück.", "gestern im Kino."]
_U3_PAIRS = {"1": "A", "2": "B", "3": "E", "4": "C", "5": "D", "6": "F", "7": "G", "8": "H"}

# ---------- Lesen (pp. 153, 160-164) ----------

TEXT_ZEITLINIE = (
    "Früher: Es gab viele kleine Königreiche und Fürstentümer. – Ko'plab kichik qirollik va knyazliklar bor edi.\n"
    "1871: Deutschland wird ein Kaiserreich. – Germaniya imperiyaga aylanadi.\n"
    "1914–1945: Es gab zwei Weltkriege. Viele Menschen hatten schwere Zeiten. – Ikki jahon urushi bo'ldi. Ko'p odamlar og'ir kunlarni boshdan kechirdi.\n"
    "1949: Deutschland hat jetzt zwei Teile: West und Ost. – Germaniya ikki qismga bo'linadi: G'arbiy va Sharqiy.\n"
    "1990–heute: Deutschland ist wieder ein Land. Wir leben in Frieden. – Germaniya yana yagona davlat. Tinchlikda yashayapmiz.\n\n"
    "Merke: Geschichte hilft uns, die Gegenwart zu verstehen und die Zukunft besser zu machen.\n"
    "Sprich mal! Was weißt du über die Geschichte von Deutschland?"
)
TEXT_BRIEF1 = (
    "Liebe Anna,\nich bin heute in Paris. Das Wetter ist schön. Ich gehe spazieren und sehe viele schöne Gebäude. Ich esse Croissants und trinke Kaffee. "
    "Ich besuche den Eiffelturm und mache Fotos. Ich kaufe auch Souvenirs für dich.\nViele Grüße\nLili\n\n"
    "Tarjima:\nAziz Anna,\nmen bugun Parijdaman. Ob-havo chiroyli. Men sayr qilaman va ko'p chiroyli binolarni ko'raman. Men kruassan yeyman va qahva ichaman. "
    "Men Eyfel minorasiga boraman va suratlar olaman. Men sen uchun sovg'alar ham sotib olaman.\nKo'p salomlar bilan\nLili"
)
TEXT_BRIEF2 = (
    "Liebe Anna,\nich war gestern in Paris. Das Wetter war schön. Ich ging spazieren und sah viele schöne Gebäude. Ich aß Croissants und trank Kaffee. "
    "Ich besuchte den Eiffelturm und machte Fotos. Ich kaufte auch Souvenirs für dich.\nViele Grüße\nLili\n\n"
    "Tarjima:\nAziz Anna,\nmen kecha Parijda edim. Ob-havo chiroyli edi. Men sayr qildim va ko'p chiroyli binolarni ko'rdim. Men kruassan yedim va qahva ichdim. "
    "Men Eyfel minorasiga bordim va suratlar oldim. Men sen uchun sovg'alar ham sotib oldim.\nKo'p salomlar bilan\nLili"
)
TEXT_VERGLEICH = (
    "Mein erster Tag in Paris (Präsens) → Mein Tag in Paris (Präteritum):\n"
    "ich bin → ich war · das Wetter ist → das Wetter war · ich gehe → ich ging · ich sehe → ich sah · ich esse → ich aß · ich trinke → ich trank · "
    "ich besuche → ich besuchte · ich mache → ich machte · ich kaufe → ich kaufte"
)


def _v(*forms: str) -> list[str]:
    return list(forms)


_LESEN_Q = [
    ("Wo ist Lili?", _v("Lili ist in Paris.", "Lili war in Paris.", "Sie ist in Paris.", "Sie war in Paris.", "In Paris", "Paris")),
    ("Wie ist das Wetter?", _v("Das Wetter ist schön.", "Das Wetter war schön.", "Schön", "Es ist schön.", "Es war schön.")),
    ("Was isst sie?", _v("Sie isst Croissants.", "Sie aß Croissants.", "Croissants", "Lili isst Croissants.", "Lili aß Croissants.")),
    ("Was trinkt sie?", _v("Sie trinkt Kaffee.", "Sie trank Kaffee.", "Kaffee", "Lili trinkt Kaffee.", "Lili trank Kaffee.")),
    ("Was besucht sie?", _v("Sie besucht den Eiffelturm.", "Sie besuchte den Eiffelturm.", "Den Eiffelturm", "Der Eiffelturm", "Eiffelturm", "Lili besucht den Eiffelturm.",
                            "Lili besuchte den Eiffelturm.")),
    ("Was macht sie?", _v("Sie geht spazieren und macht Fotos.", "Sie ging spazieren und machte Fotos.", "Sie macht Fotos.", "Sie geht spazieren.", "Spazieren und Fotos",
                          "Lili geht spazieren und macht Fotos.", "Lili ging spazieren und machte Fotos.", "Sie sieht viele schöne Gebäude und macht Fotos.")),
    ("Was kauft sie?", _v("Sie kauft Souvenirs.", "Sie kaufte Souvenirs.", "Souvenirs", "Lili kauft Souvenirs.", "Lili kaufte Souvenirs.", "Sie kauft Souvenirs für Anna.",
                          "Sie kaufte Souvenirs für Anna.")),
]
_LESEN_Q8 = ("Wann war sie im zweiten Brief in Paris?", _v("Sie war gestern in Paris.", "Gestern", "Gestern war sie in Paris.", "Lili war gestern in Paris.", "Im zweiten Brief war sie gestern in Paris.",
                                                          "Sie war gestern dort."))

# ---------- Hören (p. 165; audio A1-7) ----------

_HOEREN_TEXT = (
    "Gestern [[1]] ich in Taschkent. Ich [[2]] am Morgen an und das Wetter [[3]] schön. Zuerst [[4]] ich in einem kleinen Café. Ich [[5]] ein Brötchen und [[6]] einen Tee.\n"
    "Danach [[7]] ich in die Stadt und [[8]] viele interessante Gebäude. Ich [[9]] den Amir-Temur-Platz und [[10]] viele Fotos. Später [[11]] ich in einen Park und [[12]] mich ein bisschen aus.\n"
    "Ich [[13]] auch Souvenirs für meine Familie und meine Freunde. Am Abend [[14]] ich in einem Restaurant und [[15]] usbekisches Essen. "
    "Danach [[16]] ich zurück nach Hause und ich [[17]] müde, aber glücklich. Es [[18]] ein sehr schöner Tag in Taschkent."
)
_HOEREN_KEY = ["war", "kam", "war", "frühstückte", "aß", "trank", "ging", "sah", "besuchte", "machte", "ging", "ruhte", "kaufte", "aß", "probierte", "ging", "war", "war"]
HOEREN_INSTRUCTION = (
    "Höre den Text und ergänze die Lücken mit den passenden Wörtern. – Tinglang va to'ldiring.\n\n"
    "Wörter: sah · aß · ging · war · kaufte · probierte · machte · trank · frühstückte · besuchte · ruhte · kam · war · ging · aß · ging · war · war"
)
HOEREN_TRANSCRIPT = (
    "Mein Tag in Taschkent.\nMann: Gestern war ich in Taschkent.\nMann: Ich kam am Morgen an und das Wetter war schön.\nMann: Zuerst frühstückte ich in einem kleinen Café.\n"
    "Mann: Ich aß ein Brötchen und trank einen Tee.\nMann: Danach ging ich in die Stadt und sah viele interessante Gebäude.\nMann: Ich besuchte den Amir-Temur-Platz und machte viele Fotos.\n"
    "Mann: Später ging ich in einen Park und ruhte mich ein bisschen aus.\nMann: Ich kaufte auch Souvenirs für meine Familie und meine Freunde.\n"
    "Mann: Am Abend aß ich in einem Restaurant und probierte usbekisches Essen.\nMann: Danach ging ich zurück nach Hause und ich war müde, aber glücklich.\n"
    "Mann: Es war ein sehr schöner Tag in Taschkent."
)

# ---------- Schreiben (pp. 166-167) / Sprechen (pp. 168-169) ----------

SCHREIBEN_PROMPT = (
    "Schreibe einen kurzen Text über deine letzte Woche. Benutze die Struktur unten. – Matn yozing.\n\n"
    "1. Einleitung (Kirish) – kirishda haftangiz haqida nima yozayotganingizni bildirasiz:\n"
    "• Letzte Woche war ich sehr beschäftigt. – Men o'tgan hafta juda band edim.\n• Meine letzte Woche war interessant. – Mening o'tgan haftam qiziqarli edi.\n\n"
    "2. Hauptteil (Asosiy qism) – haftaning har bir kunida qilgan ishlaringizni bayon qilasiz:\n"
    "• Am Montag ging ich zur Schule und lernte Deutsch. – Dushanba kuni men maktabga bordim va nemis tilini o'rgandim.\n"
    "• Am Dienstag arbeitete ich zu Hause und machte meine Hausaufgaben. – Seshanba kuni men uyda ishladim va uy vazifamni qildim.\n"
    "• Am Mittwoch besuchte ich meine Freunde und spielte Fußball. – Chorshanba kuni men do'stlarimnikiga bordim va futbol o'ynadim.\n"
    "• … va hafta davomida shunday davom ettirish mumkin …\n\n"
    "3. Schluss (Xulosa) – haftaning umumiy hissiyoti yoki natijasi haqida bir gap:\n"
    "• Es war eine schöne Woche. – Bu yaxshi hafta bo'ldi.\n• Ich freute mich über meine Woche. – Men haftamdan xursand bo'ldim.\n• Ich war müde, aber glücklich. – Men charchagan, lekin baxtli edim."
)
SCHREIBEN_KEY = "Kalitlar S. 166-167: erkin javob (namuna gaplar sahifada). Bewerte Präteritum, Einleitung – Hauptteil – Schluss."
_SPRECHEN = ["Wann bist du geboren?", "Wo bist du aufgewachsen?", "Was hast du als Kind gern gemacht?", "Hattest du Geschwister?"]
SPRECHEN_SAMPLE = (
    "Als Kind war ich sehr glücklich. Ich wurde 2008 in Taschkent geboren und wuchs dort auf. Ich hatte eine Schwester. Ich spielte gern mit meinen Freunden im Park. "
    "Ich aß oft Eis und trank Saft. Am Wochenende besuchte ich meine Großeltern und half meiner Mutter im Garten. Ich hatte auch einen kleinen Hund. "
    "Ich ging jeden Tag zur Schule und lernte viele neue Sachen. Meine Kindheit war schön und spannend."
)
SPRECHEN_PROMPT = (
    "Sprich über deine Kindheit. Benutze die Fragen und Texte. – Bolaligingiz haqida gapiring.\n\n"
    "Beispiel (Namuna): Als Kind war ich sehr glücklich. Ich wurde 2008 in Taschkent geboren und wuchs dort auf. Ich hatte eine Schwester. "
    "Ich spielte gern mit meinen Freunden im Park. Ich aß oft Eis und trank Saft. Am Wochenende besuchte ich meine Großeltern und half meiner Mutter im Garten. "
    "Ich hatte auch einen kleinen Hund. Ich ging jeden Tag zur Schule und lernte viele neue Sachen. Meine Kindheit war schön und spannend.\n\n"
    "Tarjima: Bolaligimda men juda baxtli edim. Men 2008-yilda Toshkentda tug'ildim va shu yerda o'sdim. Mening bitta opam bor edi. Men do'stlarim bilan parkda o'ynashni yoqtirardim. "
    "Men tez-tez muzqaymoq yerdim va sharbat ichardim. Haftaning oxirida men buvim va bobomnikiga borardim va onamga bog'da yordam berardim. Menda kichik bir it ham bor edi. "
    "Men har kuni maktabga borardim va ko'p yangi narsalarni o'rganardim. Mening bolaligim chiroyli va qiziqarli edi."
)

# ---------- Wortschatz (p. 170) ----------

WORDS = words([
    ("die", "Stadt", "shahar"), ("das", "Gebäude", "bino"), ("der", "Eiffelturm", "Eyfel minorasi"), ("der", "Amir-Temur-Platz", "Amir Temur maydoni"), ("die", "Großeltern", "bobo va buvi"),
    ("der", "Hund", "it"), ("das", "Eis", "muzqaymoq"), ("der", "Saft", "sharbat"), ("das", "Restaurant", "restoran"), ("der", "Tag", "kun"), ("die", "Woche", "hafta"),
    ("die", "Kindheit", "bolalik"), ("gestern", "kecha"), ("heute", "bugun"), ("morgen", "ertaga"), ("am Morgen", "ertalab"), ("am Abend", "kechqurun"), ("letzte Woche", "o'tgan hafta"),
    ("letztes Jahr", "o'tgan yil"), ("am Wochenende", "hafta oxirida"), ("vorher", "oldin"), ("danach", "keyin"),
], "Wörter (S. 170)") + words([
    ("Montag", "dushanba"), ("Dienstag", "seshanba"), ("Mittwoch", "chorshanba"), ("Donnerstag", "payshanba"), ("Freitag", "juma"), ("Samstag", "shanba"), ("Sonntag", "yakshanba"),
], "Wochentage – hafta kunlari (S. 171)") + words([
    ("Januar", "yanvar"), ("Februar", "fevral"), ("März", "mart"), ("April", "aprel"), ("Mai", "may"), ("Juni", "iyun"), ("Juli", "iyul"), ("August", "avgust"),
    ("September", "sentyabr"), ("Oktober", "oktyabr"), ("November", "noyabr"), ("Dezember", "dekabr"),
], "Monate – oy nomlari (S. 171)")


def items() -> list[dict]:
    return [
        base(L, "frage", 1, "Frage des Themas: Wie ist die Geschichte von Deutschland?", page=152,
             prompt="Wie ist die Geschichte von Deutschland? – Germaniya tarixi qanday?",
             questions=["Was ist Geschichte? Geschichte ist die Vergangenheit. Wir lernen, was früher passiert ist. – Tarix – bu o'tmish.",
                        "Deutschland heute: Deutschland ist ein Land in Europa. Die Hauptstadt ist Berlin. Viele Menschen leben hier und sprechen Deutsch.",
                        "Wichtige Punkte: Deutschland hat eine lange Geschichte. Es gab Könige und Kaiser. Es gab Kriege. Deutschland ist heute ein demokratisches Land. "
                        "Wir lernen aus der Geschichte für die Zukunft."],
             min_duration=0, max_duration=RECORDER_CAP_SECONDS,
             metadata={"key_source": "Buch S. 152 (Fragen ohne Kalitlar-Schlüssel: freie Antwort)"}),
        base(L, "grammatik", 1, "Grammatik: Präteritum", page="154-159",
             rules=[
                 {"title": "Präteritum: haben und sein", "html": _WAS_IST},
                 {"title": "hatte – bor edi · war – edi", "html": _HATTE_WAR},
                 {"title": "Präteritum: schwache Verben (kuchsiz fe'llar)", "html": _SCHWACH},
                 {"title": "Präteritum: starke Verben (kuchli fe'llar)", "html": _STARK},
                 {"title": "Yodlab oling", "html": _YODLAB},
                 {"title": "Merke dir · Beispiele · Ziel", "html": _MERKE},
             ],
             exercises=[
                 exercise("Übung 1: Präteritum (1–10)", [_u1(i) for i in range(1, 11)],
                          instruction=f"Setze die richtige Form im Präteritum ein! – Fe'lni Präteritumda yozing. Namuna: Gestern hatte ich viel zu tun. Achte auf die Endungen! Verben: {_VERBS}"),
                 exercise("Übung 1: Präteritum (11–20)", [_u1(i) for i in range(11, 21)], instruction=f"Verben: {_VERBS}"),
                 exercise("Übung 2: Bilde Sätze im Präteritum", _short_sets(_U2, ""),
                          instruction="Schreibe die Sätze im Präteritum. – Gaplarni o'tgan zamonda yozing. Namuna: ich / gestern / Schule / haben → Ich hatte gestern Schule."),
                 exercise("Übung 3: Was passt zusammen?", [match("Was passt zusammen? Verbinde! – Moslarini birlashtiring. (ich hatte … / du warst …)", _U3_ITEMS, _U3_TARGETS, _U3_PAIRS, points=8)],
                          instruction="Person + Verb (hatte / warst / war / hatten / wart) → Ende. Kalitlar: namunaviy juftliklar."),
                 exercise("Übung 4: Wandle die Sätze in das Präteritum um", _short_sets(_U4, ""), instruction="Schreibe die Sätze im Präteritum. – Gaplarni o'tgan zamonda yozing."),
             ]),
        base(L, "lesen", 1, "Lesen: Zeitlinie und Briefe aus Paris", page="153, 160-164",
             instruction="Lies die beiden Briefe und beantworte die Fragen. – Xatlarni o'qing va savollarga javob bering. (Wörterhilfe: spazieren = sayr qilmoq · Gebäude = binolar · "
                         "Croissants = kruassanlar · besuchen = bormoq, tashrif buyurmoq · Eiffelturm = Eyfel minorasi · Fotos machen = suratga olmoq · Souvenirs = esdalik sovg'alar · "
                         "kaufen = sotib olmoq · schön = chiroyli)",
             metadata={"key_source": "Kalitlar S. 160-162 (Schlüssel + gleichwertige Kurzformen); S. 153 und 163-164 ohne Fragen"},
             passages=[{"title": "Eine kurze Zeitlinie", "text": TEXT_ZEITLINIE}, {"title": "Brief 1: Mein erster Tag in Paris", "text": TEXT_BRIEF1},
                       {"title": "Brief 2: Mein Tag in Paris", "text": TEXT_BRIEF2}, {"title": "Präsens und Präteritum – vergleiche!", "text": TEXT_VERGLEICH}],
             questions=[short(q, a, max_length=200, passage=2) for q, a in _LESEN_Q] + [short(_LESEN_Q8[0], _LESEN_Q8[1], max_length=200, passage=3)]),
        base(L, "hoeren", 1, "Hören: Mein Tag in Taschkent", page=165, instruction=HOEREN_INSTRUCTION, metadata={"audio_label": "A1-7"}, audio_file="A1-7.mp3",
             transcript=HOEREN_TRANSCRIPT,
             questions=gap_paragraphs("Höre den Text und ergänze die Lücken.", _HOEREN_TEXT, {str(i + 1): [w] for i, w in enumerate(_HOEREN_KEY)})),
        base(L, "schreiben", 1, "Schreiben: Meine letzte Woche", page="166-167", prompt=SCHREIBEN_PROMPT, task_type="description",
             audience="Meine letzte Woche. – Mening o'tgan haftam.", ai_instructions=SCHREIBEN_KEY, metadata={"key_source": "Kalitlar S. 166-167 (erkin yozma ish)"}),
        base(L, "sprechen", 1, "Thema: Meine Kindheit", page="168-169", topic="Meine Kindheit", prompt=SPRECHEN_PROMPT, questions=_SPRECHEN, sample_answer=SPRECHEN_SAMPLE,
             response_type="dialog", min_duration=0, max_duration=RECORDER_CAP_SECONDS, metadata={"key_source": "Kalitlar S. 168-169 (namuna matn sahifada)"}),
        base(L, "wortschatz", 1, "Wortschatz Modul 7", page="170-171", words=WORDS, exercises=[], auto_practice=False),
    ]
