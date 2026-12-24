"""Modul 11 — Wohnen in Deutschland — Grammatik: Adjektive: Steigerung (book pages 246-263).

246 cover, 247 Frage des Themas (Sind Wohnungen in der BRD teuer?), 248-251 Grammatik (Steigerung, Sonderformen / Umlaut, regelmäßige Adjektive, Superlativ vor dem Nomen),
252-254 Die Top-3 Fakten der Welt 1-15 (Komparativ und Superlativ ergänzen), 255-256 Lesen (Die deutschen Städte, 12 Fragen a/b/c), 257 Hören (Unsere Wohngemeinschaft, A1-11, 8 Fragen),
258-259 Schreiben (Was mache ich zu Hause?), 260-261 Sprechen (Mein(e) beste(r) Freund(in), 6 Fragen mit A/B/C-Antworten), 262-263 Wortschatz 1-50.

Keys (Kalitlar p. 12-13): Grammatik 1-15 (Komparativ + Superlativ), Lesen 12, Hören 8, Schreiben / Sprechen (erkin javob / Namuna)."""

from . import RECORDER_CAP_SECONDS, base, exercise, gap, html_table, mc, words

L = 11
LESSON_TITLE = "Wohnen in Deutschland"
LESSON_DESCRIPTION = "Thema: Wohnen in Deutschland · Grammatik: Adjektive: Steigerung"
AUDIO = {"vizu-a1buch-l11-hoeren-01": "A1-11.mp3"}
RESOURCE_AUDIO: list = []

IMAGES = [
    ("s247_wohnungen.webp", "EINFUEHRUNG", "Foto: modernes weißes Wohnhaus mit Balkonen vor blauem Himmel (Buch, S. 247)", "Frage des Themas „Sind Wohnungen in der BRD teuer?“"),
    ("s257_wg.webp", "HOEREN", "Foto: vier junge Leute (zwei Männer, zwei Frauen) sitzen lächelnd auf einem Sofa (Buch, S. 257)", "Bild zum Hörtext „Unsere Wohngemeinschaft“."),
    ("s258_zuhause.webp", "SCHREIBEN", "Drei Fotos: Wohnzimmer mit Sofa, Küche mit Blumen, Schreibtisch mit Lampe und Buch (Buch, S. 258)", "Bilder zum Thema „Was mache ich zu Hause?“"),
    ("s260_freunde.webp", "SPRECHEN", "Zeichnung: ein Junge und ein Mädchen lächeln (Buch, S. 260)", "Bild zum Thema „Mein(e) beste(r) Freund(in)“."),
]

# ---------- Grammatik (pp. 248-254) ----------

_G1 = (
    "<p>Sifatning <b>3 darajasi</b> bor.</p>"
    "<p><b>Positiv</b> – oddiy shakl: billig (arzon).<br><b>Komparativ</b> – solishtirish: sifat + <b>-er</b>.<br><b>Superlativ</b> – eng …: <b>am</b> + sifat + <b>-sten</b>.</p>"
    + html_table(["Positiv", "Komparativ", "Superlativ"], [["billig (arzon)", "billig<b>er</b> (arzonroq)", "<b>am</b> billig<b>sten</b> (eng arzon)"], ["klein (kichik)", "klein<b>er</b> (kichikroq)", "<b>am</b> klein<b>sten</b> (eng kichik)"],
                                                          ["laut (shovqinli)", "laut<b>er</b> (shovqinliroq)", "<b>am</b> laut<b>esten</b> (eng shovqinli)"]])
    + "<p><i>Mein Zimmer ist klein<b>er</b> <b>als</b> dein Zimmer. (Mening xonam senikidan kichikroq.)</i></p>"
    "<p>„-dan ko'ra“ = <b>als</b>. Sifat <b>d, t, s, ß, z</b> bilan tugasa: <b>-esten</b> (am lautesten). Lekin: am größten.</p>"
)
_G2 = (
    "<p><b>Maxsus shakllar: yodlang!</b></p>"
    + html_table(["Positiv", "Komparativ", "Superlativ"], [["gut (yaxshi)", "besser (yaxshiroq)", "am besten (eng yaxshi)"], ["viel (ko'p)", "mehr (ko'proq)", "am meisten (eng ko'p)"],
                                                          ["gern (xush ko'rib)", "lieber (ko'proq xush ko'rib)", "am liebsten (eng xush ko'rib)"], ["hoch (baland)", "höher (balandroq)", "am höchsten (eng baland)"],
                                                          ["nah (yaqin)", "näher (yaqinroq)", "am nächsten (eng yaqin)"]])
    + "<p><b>Umlaut bilan (ä, ö, ü)</b></p>"
    + html_table(["Positiv", "Komparativ", "Superlativ"], [["alt (eski, qari)", "älter", "am ältesten"], ["jung (yosh)", "jünger", "am jüngsten"], ["groß (katta)", "größer", "am größten"],
                                                          ["lang (uzun)", "länger", "am längsten"], ["kalt (sovuq)", "kälter", "am kältesten"]])
)
_G3 = (
    "<p><b>Oddiy (qoidali) sifatlar</b></p>"
    + html_table(["Positiv", "Komparativ", "Superlativ"], [["schnell (tez)", "schneller", "am schnellsten"], ["billig (arzon)", "billiger", "am billigsten"], ["teuer (qimmat)", "teurer", "am teuersten"],
                                                          ["schön (chiroyli)", "schöner", "am schönsten"], ["klein (kichik)", "kleiner", "am kleinsten"], ["langsam (sekin)", "langsamer", "am langsamsten"],
                                                          ["fleißig (tirishqoq)", "fleißiger", "am fleißigsten"], ["freundlich (xushmuomala)", "freundlicher", "am freundlichsten"],
                                                          ["laut (shovqinli)", "lauter", "am lautesten"], ["sauber (toza)", "sauberer", "am saubersten"]])
    + "<p><i>teuer → teurer: bitta <b>e</b> tushib qoladi.</i></p>"
)
_G4 = (
    "<p>Superlativdan keyin <b>ot</b> kelsa, <b>am</b> ishlatilmaydi: <b>der / die / das</b> + sifat + <b>-ste</b>. Ko'plikda: <b>die</b> + sifat + <b>-sten</b>.</p>"
    + html_table(["Ot yo'q", "Ot bor", "Tarjima"], [["Er ist am jüngsten.", "<b>der</b> jüng<b>ste</b> Sohn", "eng kichik o'g'il"], ["Sie ist am nächsten.", "<b>die</b> näch<b>ste</b> Stadt", "eng yaqin shahar"],
                                                      ["Es ist am billigsten.", "<b>das</b> billig<b>ste</b> Zimmer", "eng arzon xona"], ["Sie sind am neuesten.", "<b>die</b> neue<b>sten</b> Bücher", "eng yangi kitoblar"]])
    + "<p><i>Keyingi mashqda 2-bo'shliqqa shu shakl kerak bo'ladi.</i></p>"
)

# (Text mit [[1]] Komparativ und [[2]] Superlativ, Übersetzung, Komparativ, Superlativ) — Kalitlar S. 12
_FAKTEN = [
    ("Die USA sind groß, Kanada ist [[1]] (groß), Russland ist das [[2]] Land der Welt.", "AQSh katta, Kanada undan kattaroq, Rossiya esa dunyodagi eng katta davlat.", "größer", "größte"),
    ("Der Rhein ist lang, die Donau ist [[1]] (lang), der [[2]] Fluss der Welt ist der Nil.", "Reyn uzun, Dunay undan uzunroq, dunyodagi eng uzun daryo esa Nil.", "länger", "längste"),
    ("Der Elbrus ist hoch, der Kilimandscharo ist [[1]] (hoch), der Mount Everest ist der [[2]] Berg der Welt.", "Elbrus baland, Kilimanjaro undan balandroq, Everest esa dunyodagi eng baland tog'.", "höher", "höchste"),
    ("Deutsch ist schwierig, Russisch ist [[1]] (schwierig), Chinesisch ist die [[2]] Sprache der Welt.", "Nemis tili qiyin, rus tili undan qiyinroq, xitoy tili esa dunyodagi eng qiyin til.", "schwieriger", "schwierigste"),
    ("Ein Auto ist schnell, ein Zug ist [[1]] (schnell), ein Flugzeug ist das [[2]] Verkehrsmittel.", "Mashina tez, poyezd undan tezroq, samolyot esa eng tez transport vositasi.", "schneller", "schnellste"),
    ("Der Sommer in Deutschland ist warm, der Sommer in Spanien ist [[1]] (warm), der Sommer in der Wüste ist der [[2]].", "Germaniyada yoz iliq, Ispaniyada undan issiqroq, cho'lda esa eng issiq.", "wärmer", "wärmste"),
    ("Silber ist teuer, Gold ist [[1]] (teuer), Diamanten sind die [[2]] Steine der Welt.", "Kumush qimmat, oltin undan qimmatroq, olmoslar esa dunyodagi eng qimmat toshlar.", "teurer", "teuersten"),
    ("Ein Dorf ist groß, eine Stadt ist [[1]] (groß), eine Metropole ist die [[2]] Stadt.", "Qishloq katta, shahar undan kattaroq, megapolis esa eng katta shahar.", "größer", "größte"),
    ("Ein See ist tief, das Schwarze Meer ist [[1]] (tief), der Pazifik ist der [[2]] Ozean der Welt.", "Ko'l chuqur, Qora dengiz undan chuqurroq, Tinch okeani esa dunyodagi eng chuqur okean.", "tiefer", "tiefste"),
    ("Ein Hund ist intelligent, ein Delfin ist [[1]] (intelligent), der Mensch ist das [[2]] Lebewesen.", "It aqlli, delfin undan aqlliroq, inson esa eng aqlli mavjudot.", "intelligenter", "intelligenteste"),
    ("Ein Nashorn ist schwer, ein Elefant ist [[1]] (schwer), der Blauwal ist das [[2]] Tier der Welt.", "Karkidon og'ir, fil undan og'irroq, ko'k kit esa dunyodagi eng og'ir hayvon.", "schwerer", "schwerste"),
    ("Eine Kleinstadt ist ruhig, ein Dorf ist [[1]] (ruhig), ein Bergdorf ist der [[2]] Ort.", "Kichik shahar tinch, qishloq undan tinchroq, tog' qishlog'i esa eng tinch joy.", "ruhiger", "ruhigste"),
    ("Ein Buch ist interessant, ein Film ist [[1]] (interessant), eine Serie ist das [[2]] Medium.", "Kitob qiziqarli, film undan qiziqroq, serial esa eng qiziqarli vosita.", "interessanter", "interessanteste"),
    ("Ein Haus ist alt, ein Schloss ist [[1]] (alt), eine Pyramide ist das [[2]] Bauwerk der Welt.", "Uy eski, saroy undan eskiroq, piramida esa dunyodagi eng eski inshoot.", "älter", "älteste"),
    ("Ein Fluss ist breit, ein Meer ist [[1]] (breit), ein Ozean ist das [[2]] Gewässer der Welt.", "Daryo keng, dengiz undan kengroq, okean esa dunyodagi eng keng suv havzasi.", "breiter", "breiteste"),
]


def _fset(title: str, a: int, b: int, instruction: str) -> dict:
    qs = [gap(f"{i + 1}. Ergänzen Sie Komparativ und Superlativ. – {uz}", text, {"1": [k1], "2": [k2]}, points=2) for i, (text, uz, k1, k2) in enumerate(_FAKTEN[a:b], start=a)]
    return exercise(title, qs, instruction=instruction)


# ---------- Lesen (pp. 255-256) ----------

TEXT_STAEDTE = (
    "Deutschland hat viele Städte. Jede Stadt ist anders. Manche Städte sind groß, andere sind ruhig oder teuer. Hier sind einige bekannte Städte in Deutschland.\n"
    "Berlin ist die Hauptstadt von Deutschland. Die Stadt ist sehr lebendig. Berlin ist größer als viele andere Städte. Es gibt viele Museen, Geschichte und Kultur. Das Leben in Berlin ist günstiger als in München.\n"
    "München liegt im Süden von Deutschland. München ist eine saubere Stadt. Sie ist teurer als Berlin. Die Stadt ist ruhig und gut organisiert. Viele Menschen mögen München.\n"
    "Hamburg liegt im Norden von Deutschland. Hamburg ist eine große Stadt. Sie ist kleiner als Berlin. Die Stadt hat einen großen Hafen. Hamburg ist ruhiger als Berlin.\n"
    "Köln liegt am Rhein. Die Stadt ist bekannt für den Kölner Dom. Köln ist lebendig und freundlich. Die Stadt ist nicht so groß wie Berlin.\n"
    "Heidelberg ist eine kleine Stadt. Sie ist ruhiger als Berlin und Hamburg. Viele Studierende leben dort. Die Altstadt ist sehr schön.\n"
    "Frankfurt am Main liegt in der Mitte von Deutschland. Die Stadt ist sehr modern. Frankfurt ist bekannt für Banken und hohe Häuser. Die Stadt ist größer als Heidelberg.\n"
    "Stuttgart liegt im Süden von Deutschland. Stuttgart ist eine ruhige Stadt. Viele Autos kommen aus Stuttgart. Die Stadt ist kleiner als München.\n"
    "Düsseldorf liegt am Rhein. Die Stadt ist modern und sauber. Düsseldorf ist bekannt für Mode und Messen. Sie ist ruhiger als Berlin."
)
_LESEN = [
    ("Welche Stadt ist die Hauptstadt?", ["Hamburg", "Berlin", "München"], "B"), ("Welche Stadt liegt im Süden?", ["Köln", "Hamburg", "München"], "C"),
    ("Welche Stadt hat einen großen Hafen?", ["Frankfurt", "Hamburg", "Stuttgart"], "B"), ("Welche Stadt ist größer als Hamburg?", ["München", "Berlin", "Köln"], "B"),
    ("Welche Stadt liegt am Rhein und hat den Dom?", ["Düsseldorf", "Köln", "Frankfurt"], "B"), ("Welche Stadt ist klein und ruhig?", ["Berlin", "Hamburg", "Heidelberg"], "C"),
    ("Welche Stadt ist modern und bekannt für Banken?", ["Stuttgart", "Düsseldorf", "Frankfurt"], "C"), ("Welche Stadt ist bekannt für Mode und Messen?", ["Köln", "Hamburg", "Düsseldorf"], "C"),
    ("Welche Stadt ist größer als Heidelberg?", ["Heidelberg", "Frankfurt", "Dorf"], "B"), ("Welche Stadt ist teurer als Berlin?", ["Heidelberg", "München", "Köln"], "B"),
    ("Welche Stadt liegt im Norden?", ["Hamburg", "München", "Stuttgart"], "A"), ("Welche Stadt ist ruhiger als Berlin?", ["Berlin", "Köln", "Hamburg"], "C"),
]

# ---------- Hören (p. 257; audio A1-11) ----------

HOEREN_INSTRUCTION = "Hören Sie und wählen Sie A, B oder C. – Tinglang va to'g'ri javobni tanlang."
_HOEREN = [
    ("Wie viele Personen wohnen zusammen?", ["Drei", "Vier", "Fünf"], "B"), ("Wer erzählt die Geschichte?", ["Max", "Tom", "Anna"], "A"),
    ("Was studiert Max?", ["Design", "Informatik", "Deutsch"], "B"), ("Wer putzt oft die Küche?", ["Tom", "Lisa", "Max"], "A"),
    ("Wer kocht gern?", ["Anna", "Tom", "Max"], "A"), ("Wer ist kreativ?", ["Max", "Lisa", "Anna"], "B"),
    ("Wo essen sie zusammen?", ["Küche", "Zimmer", "Bad"], "A"), ("Wie ist die WG?", ["Laut", "Ruhig", "Alt"], "B"),
]
HOEREN_TRANSCRIPT = (
    "Unsere Wohngemeinschaft.\nWir wohnen in einer Wohngemeinschaft. Wir sind vier Studierende. Zwei Mädchen und zwei Jungen wohnen zusammen in einer großen Wohnung. "
    "Die Wohnung hat vier Zimmer, eine Küche, ein Bad und ein Wohnzimmer. Ich heiße Max und erzähle unsere Geschichte.\n"
    "Das ist Max, das bin ich. Ich studiere Informatik. Mein Zimmer ist klein, aber gemütlich. Ich lerne oft am Schreibtisch und arbeite am Laptop. Am Abend koche ich manchmal Pasta oder Reis für meine Mitbewohner.\n"
    "Das ist Tom. Er ist mein Mitbewohner. Tom studiert Wirtschaft. Er ist sehr ordentlich. In der Wohnung putzt er oft die Küche und das Bad. Am Morgen trinkt er Kaffee und liest Nachrichten. "
    "Am Wochenende hört er Musik im Wohnzimmer.\n"
    "Das ist Anna. Sie studiert Deutsch. Anna ist freundlich und hilfsbereit. Sie ist oft in der Küche. Dort kocht sie gern und backt Kuchen. Am Abend lernt sie Deutsch und schreibt Hausaufgaben in ihrem Zimmer.\n"
    "Das ist Lisa. Sie studiert Design. Lisa ist kreativ. In ihrem Zimmer malt sie Bilder oder arbeitet am Computer. Sie dekoriert das Wohnzimmer mit Pflanzen und Bildern. Am Abend sieht sie oft Serien.\n"
    "Wir essen oft zusammen in der Küche. Wir sprechen über die Universität und unseren Alltag. Unsere Wohngemeinschaft ist ruhig und freundlich. Wir fühlen uns hier sehr wohl."
)

# ---------- Schreiben (pp. 258-259) / Sprechen (pp. 260-261) ----------

SCHREIBEN_NAMUNA = (
    "Ich heiße Ali und ich bin oft zu Hause. In diesem Text schreibe ich über meine Hausarbeit. "
    "Am Morgen mache ich mein Bett und frühstücke in der Küche. Danach putze ich mein Zimmer und räume meine Sachen auf. Am Nachmittag lerne ich zu Hause und mache meine Hausaufgaben. "
    "Am Abend koche ich mit meiner Familie und wasche das Geschirr ab. Ich helfe zu Hause gern, weil Hausarbeit wichtig ist."
)
SCHREIBEN_PROMPT = (
    "Schreiben Sie einen Text. – Uch qismli matn yozing. Thema: Was mache ich zu Hause?\n\n"
    "Einleitung – Kirish\nNima yoziladi: ismingiz, uyda ekaningiz, uy ishlaringiz haqida.\nIch heiße Ali und ich bin oft zu Hause. In diesem Text schreibe ich über meine Hausarbeit. "
    "– Mening ismim Ali va men ko'pincha uyda bo'laman. Bu matnda uy ishlarim haqida yozaman.\n\n"
    "Hauptteil – Asosiy qism\nNima yoziladi: uyda nima qilasiz, qachon va qayerda qilasiz.\n"
    "✓ Am Morgen mache ich mein Bett und frühstücke in der Küche. – Ertalab o'rnimni yig'aman va oshxonada nonushta qilaman.\n"
    "✓ Danach putze ich mein Zimmer und räume meine Sachen auf. – Shundan keyin xonamni tozalayman va buyumlarimni joyiga qo'yaman.\n"
    "✓ Am Nachmittag lerne ich zu Hause und mache meine Hausaufgaben. – Tushdan keyin uyda o'qiyman va uy vazifalarimni qilaman.\n"
    "✓ Am Abend koche ich mit meiner Familie und wasche das Geschirr ab. – Kechqurun oilam bilan ovqat pishiraman va idishlarni yuvaman.\n\n"
    "Schluss – Xulosa\nNima yoziladi: uy ishlariga munosabatingiz, qisqa fikr.\nIch helfe zu Hause gern, weil Hausarbeit wichtig ist. – Men uyda yordam berishni yoqtiraman, chunki uy ishlari muhim.\n\n"
    "Mein Text: ________"
)
SCHREIBEN_KEY = "Kalitlar S. 258-259: erkin javob (Einleitung – Hauptteil – Schluss, namuna sahifada). Bewerte die drei Teile, Zeitangaben (am Morgen, danach, am Abend) und Satzbau (weil-Satz im Schluss)."

_SPRECHEN = [
    ("Wie heißt dein(e) beste(r) Freund(in)?", ["Mein bester Freund heißt Ali.", "Meine beste Freundin heißt Anna.", "Er/Sie heißt Max."]),
    ("Wie alt ist er/sie?", ["Er/Sie ist 18 Jahre alt.", "Er/Sie ist 20 Jahre alt.", "Er/Sie ist 22 Jahre alt."]),
    ("Wo wohnt er/sie?", ["Er/Sie wohnt in der Stadt.", "Er/Sie wohnt in einem Dorf.", "Er/Sie wohnt in einer Wohnung."]),
    ("Wie sieht er/sie aus?", ["Er/Sie ist groß und freundlich.", "Er/Sie ist klein und nett.", "Er/Sie hat kurze Haare."]),
    ("Was macht er/sie gern?", ["Er/Sie liest gern Bücher.", "Er/Sie hört gern Musik.", "Er/Sie spielt gern Fußball."]),
    ("Wie ist dein(e) beste(r) Freund(in)?", ["Er/Sie ist sehr hilfsbereit.", "Er/Sie ist immer ehrlich.", "Wir verstehen uns sehr gut."]),
]
SPRECHEN_PROMPT = (
    "Fragen und antworten Sie. – Savol bering va javob qaytaring. Wählen Sie bei jeder Frage eine Antwort (A, B oder C) oder antworten Sie mit eigenen Worten.\n\n"
    + "\n\n".join(f"{n}. {q}\n" + "\n".join(f"{'ABC'[i]}) {a}" for i, a in enumerate(opts)) for n, (q, opts) in enumerate(_SPRECHEN, start=1))
)
SPRECHEN_SAMPLE = " ".join(opts[0] for _q, opts in _SPRECHEN)

# ---------- Wortschatz (pp. 262-263) ----------

WORDS = (
    words([("groß", "katta"), ("klein", "kichik"), ("teuer", "qimmat"), ("billig", "arzon"), ("ruhig", "tinch"), ("laut", "shovqinli"), ("sauber", "toza"), ("alt", "eski"), ("neu", "yangi"),
           ("modern", "zamonaviy"), ("gemütlich", "shinam"), ("hell", "yorug'"), ("dunkel", "qorong'i"), ("großzügig", "keng"), ("nah", "yaqin"), ("fern", "uzoq"), ("hoch", "baland"),
           ("niedrig", "past"), ("warm", "iliq"), ("kalt", "sovuq"), ("schön", "chiroyli"), ("hässlich", "xunuk"), ("bequem", "qulay"), ("ordentlich", "tartibli"), ("freundlich", "xushmuomala")],
          "Adjektive 1–25 (S. 262)")
    + words([("die", "Wohnung", "kvartira"), ("das", "Haus", "uy"), ("das", "Zimmer", "xona"), ("die", "Miete", "ijara haqi"), ("der", "Balkon", "balkon"), ("die", "Küche", "oshxona"),
             ("das", "Bad", "hammom"), ("das", "Wohnzimmer", "mehmonxona"), ("der", "Vermieter", "uy egasi"), ("der", "Mieter", "ijarachi"), ("wohnen", "yashamoq, turmoq"),
             ("leben", "yashamoq, hayot kechirmoq"), ("mieten", "ijaraga olmoq"), ("bezahlen", "to'lamoq"), ("suchen", "qidirmoq"), ("finden", "topmoq"), ("der", "Nachbar", "qo'shni"),
             ("die", "Stadt", "shahar"), ("das", "Dorf", "qishloq"), ("das", "Gebäude", "bino"), ("der", "Aufzug", "lift"), ("die", "Heizung", "isitish tizimi"), ("das", "Fenster", "deraza"),
             ("die", "Tür", "eshik"), ("der", "Boden", "pol")], "Wörter 26–50 (S. 263)")
)


def items() -> list[dict]:
    return [
        base(L, "frage", 1, "Frage des Themas: Sind Wohnungen in der BRD teuer?", page=247, prompt="Sind Wohnungen in der BRD teuer? – Germaniyada (GFR) kvartiralar qimmatmi?",
             questions=["Wir werden: Preise vergleichen, Gründe analysieren und unsere Meinung sagen.",
                        "Schlüsselfrage 1: Wie hoch sind die Mietpreise in verschiedenen Städten Deutschlands?",
                        "Schlüsselfrage 2: Warum sind die Wohnungen in manchen Städten teuer?",
                        "Schlüsselfrage 3: Was kann man tun, um eine günstige Wohnung zu finden?"],
             min_duration=0, max_duration=RECORDER_CAP_SECONDS, metadata={"key_source": "Buch S. 247 (Fragen ohne Kalitlar-Schlüssel: freie Antwort)"}),
        base(L, "grammatik", 1, "Grammatik: Adjektive – Steigerung", page="248-254",
             rules=[
                 {"title": "Steigerung: Positiv, Komparativ, Superlativ", "html": _G1},
                 {"title": "Maxsus shakllar va umlaut (ä, ö, ü)", "html": _G2},
                 {"title": "Oddiy (qoidali) sifatlar", "html": _G3},
                 {"title": "Superlativ ot oldida: der, die, das + …ste", "html": _G4},
             ],
             exercises=[
                 _fset("Die Top-3 Fakten der Welt 1–5", 0, 5, "Ergänzen Sie Komparativ und Superlativ. – Komparativ va superlativni yozing. Namuna: billig → billiger → das billigste Zimmer."),
                 _fset("Die Top-3 Fakten der Welt 6–10", 5, 10, "Ergänzen Sie Komparativ und Superlativ. Eslang: ko'p qisqa sifatlar umlaut oladi (jung → jünger)."),
                 _fset("Die Top-3 Fakten der Welt 11–15", 10, 15, "Ergänzen Sie Komparativ und Superlativ. der, die, das dan keyin: …ste (die neueste Wohnung)."),
             ]),
        base(L, "lesen", 1, "Lesen: Die deutschen Städte", page="255-256", instruction="Lesen Sie den Text und wählen Sie A, B oder C. – Matnni o'qing va to'g'ri javobni tanlang.",
             metadata={"key_source": "Kalitlar S. 13 (12 Fragen a/b/c)"}, passages=[{"title": "Die deutschen Städte", "text": TEXT_STAEDTE}],
             questions=[mc(f"{i}. {q}", o, k) for i, (q, o, k) in enumerate(_LESEN, start=1)]),
        base(L, "hoeren", 1, "Hören: Unsere Wohngemeinschaft", page=257, instruction=HOEREN_INSTRUCTION, metadata={"audio_label": "A1-11"}, audio_file="A1-11.mp3", transcript=HOEREN_TRANSCRIPT,
             questions=[mc(f"{i}. {q}", o, k) for i, (q, o, k) in enumerate(_HOEREN, start=1)]),
        base(L, "schreiben", 1, "Schreiben: Was mache ich zu Hause?", page="258-259", prompt=SCHREIBEN_PROMPT, task_type="description",
             audience="Text in drei Teilen: Einleitung, Hauptteil, Schluss. – Uch qismli matn.", ai_instructions=SCHREIBEN_KEY, metadata={"key_source": "Kalitlar S. 258-259 (erkin yozma ish)"}),
        base(L, "sprechen", 1, "Mein(e) beste(r) Freund(in)", page="260-261", topic="Mein(e) beste(r) Freund(in)", prompt=SPRECHEN_PROMPT, questions=[q for q, _o in _SPRECHEN],
             sample_answer=SPRECHEN_SAMPLE, response_type="dialog", min_duration=0, max_duration=RECORDER_CAP_SECONDS, metadata={"key_source": "Buch S. 260-261 (Antwortmöglichkeiten A/B/C, freie Wahl)"}),
        base(L, "wortschatz", 1, "Wortschatz Modul 11", page="262-263", words=WORDS, exercises=[], auto_practice=False),
    ]
