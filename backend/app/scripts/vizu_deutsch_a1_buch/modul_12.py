"""Modul 12 — Das Wetter in Berlin — Grammatik: Die Konjunktionen (book pages 264-282).

264 cover, 265 Frage des Themas (Ist Deutschland regnerisch?), 266-268 Grammatik (und / oder / aber · denn · deshalb / dann), 269-271 sechs Bindewörter - 60 Aufgaben,
272-273 Lesen (Winter, Frühling, Sommer, Herbst - ohne Fragen), 274-275 Hören (Wetterbericht 1 = A1-12.1, Wetterbericht 2 = A1-12.2, je 6 Lücken), 276 Schreiben (Mein Lieblingswetter /
Mein Lieblingsmonat), 277-278 Sprechen (Lieblingsmonat, Lieblingsjahreszeit - A/B/C), 279-282 Wortschatz 1-60 (Verben, Nomen, Adjektive, Adverbien).
Then Wiederholung 4 (book pp. 283-289, audio A1-T4) from wiederholung.py.

Keys (Kalitlar p. 12-15): 60 Sätze (andere richtige Varianten möglich: darum / deswegen, dann / danach), Lesen ohne Fragen, Hören 2 x 6, Schreiben / Sprechen (erkin javob)."""

from . import RECORDER_CAP_SECONDS, base, exercise, gap, html_table, short, words
from . import wiederholung as wdh

L = 12
LESSON_TITLE = "Das Wetter in Berlin"
LESSON_DESCRIPTION = "Thema: Das Wetter in Berlin · Grammatik: Die Konjunktionen"
AUDIO = {"vizu-a1buch-l12-hoeren-01": "A1-12.1.mp3", "vizu-a1buch-l12-hoeren-02": "A1-12.2.mp3"}
RESOURCE_AUDIO = wdh.audio_resources(4)  # Wiederholung 4 (book pp. 283-289): audio A1-T4

IMAGES = [
    ("s265_wetter.webp", "EINFUEHRUNG", "Zwei Bilder: Brandenburger Tor bei bewölktem Himmel und Herbstallee mit Regenschirmen und Fernsehturm (Buch, S. 265)", "Frage des Themas „Ist Deutschland regnerisch?“"),
    ("s272_winter.webp", "LESEN", "Foto: verschneite Altstadt mit Weihnachtsmarkt und Kirchturm (Buch, S. 272)", "Bild zu „Winter in Deutschland“."),
    ("s272_fruehling.webp", "LESEN", "Foto: Kirschblüten an einem Weg vor einer Kirche (Buch, S. 272)", "Bild zu „Frühling in Deutschland“."),
    ("s273_sommer.webp", "LESEN", "Foto: Stadt am Rhein mit Dom im Sommer (Buch, S. 273)", "Bild zu „Sommer in Deutschland“."),
    ("s273_herbst.webp", "LESEN", "Foto: Allee mit gelben und braunen Herbstbäumen (Buch, S. 273)", "Bild zu „Herbst in Deutschland“."),
    ("s274_wetterbericht1.webp", "HOEREN", "Foto: Nachrichtensprecher im dunklen Anzug vor einer Wetterkarte (Buch, S. 274)", "Bild zu Wetterbericht 1."),
    ("s275_wetterbericht2.webp", "HOEREN", "Foto: Nachrichtensprecherin in rotem Kleid vor einer Weltkarte (Buch, S. 275)", "Bild zu Wetterbericht 2."),
    ("s277_lieblingsmonat.webp", "SPRECHEN", "Zwei Zeichnungen: Junge mit Rucksack und Ball im Wald; schwimmender Junge und Fahrrad auf einem Blumenweg (Buch, S. 277)", "Bilder zu „Mein Lieblingsmonat“."),
    ("s278_jahreszeit.webp", "SPRECHEN", "Zwei Zeichnungen: Mädchen am Strand unter einem Sonnenschirm; Skifahrer vor einem Schloss im Schnee (Buch, S. 278)", "Bilder zu „Meine Lieblingsjahreszeit“."),
]

# ---------- Grammatik (pp. 266-271) ----------

_K1 = (
    "<p><b>und, oder, aber</b> ikki gapni yoki so'zni bog'laydi. Ulardan keyin so'z tartibi <b>o'zgarmaydi</b>: ega + fe'l.</p>"
    + html_table(["Bog'lovchi", "Ma'nosi", "Tuzilishi"], [["<b>und</b>", "va", "Gap + und + gap"], ["<b>oder</b>", "yoki", "Gap + oder + gap"], ["<b>aber</b>", "lekin", "Gap, aber + gap"]])
    + "<p><b>und – va</b><br>Ich lerne Deutsch <b>und</b> Englisch. – Men nemis va ingliz tillarini o'rganaman.<br>Wir trinken Tee <b>und</b> Kaffee. – Biz choy va qahva ichamiz.</p>"
    "<p><b>oder – yoki</b><br>Möchtest du Tee <b>oder</b> Kaffee? – Choy yoki qahva xohlaysanmi?<br>Kommst du heute <b>oder</b> morgen? – Bugun yoki ertaga kelasanmi?</p>"
    "<p><b>aber – lekin</b><br>Die Wohnung ist klein, <b>aber</b> billig. – Kvartira kichkina, lekin arzon.<br>Er arbeitet viel, <b>aber</b> er verdient wenig. – U ko'p ishlaydi, lekin kam topadi.</p>"
    "<p><i><b>aber</b> oldidan doim vergul qo'yiladi.</i></p>"
)
_K2 = (
    "<p><b>denn</b> sababni aytadi: „chunki“. Savol: <b>Warum?</b> (Nega?) <b>denn</b> dan keyin: ega + fe'l.</p>"
    + html_table(["1-gap", "denn", "ega", "fe'l …"], [["Ich bleibe zu Hause,", "<b>denn</b>", "ich", "bin krank."], ["Wir bleiben zu Hause,", "<b>denn</b>", "es", "regnet."]])
    + "<p><b>Misollar</b><br>Ich gehe nicht zur Arbeit, <b>denn</b> ich bin krank. – Men ishga bormayman, chunki kasalman.<br>Wir bleiben zu Hause, <b>denn</b> es regnet. – Biz uyda qolamiz, chunki yomg'ir yog'yapti.<br>"
    "Ich lerne Deutsch, <b>denn</b> es ist wichtig. – Men nemis tilini o'rganaman, chunki u muhim.</p>"
    "<p><i><b>denn</b> oldidan vergul qo'ying. Fe'l o'z joyida qoladi.</i></p>"
)
_K3 = (
    "<p><b>deshalb / deswegen / darum</b> = shuning uchun.<br><b>dann / danach</b> = keyin.<br>Bu so'zlardan keyin darhol <b>fe'l</b> keladi, keyin ega.</p>"
    + html_table(["1-gap", "so'z", "fe'l", "ega …"], [["Ich bin krank.", "<b>Deshalb</b>", "bleibe", "ich zu Hause."], ["Ich frühstücke.", "<b>Dann</b>", "gehe", "ich zur Arbeit."]])
    + "<p><b>shuning uchun</b><br>Ich bin krank. <b>Deshalb</b> gehe ich nicht zur Arbeit. – Men kasalman. Shuning uchun ishga bormayman.<br>Es ist kalt. <b>Darum</b> bleiben wir zu Hause. – Sovuq. Shuning uchun uyda qolamiz.<br>"
    "Ich habe viel Arbeit. <b>Deswegen</b> komme ich spät. – Ishim ko'p. Shuning uchun kech kelaman.</p>"
    "<p><b>keyin</b><br>Wir essen zu Mittag. <b>Danach</b> gehen wir spazieren. – Tushlik qilamiz. Keyin sayr qilamiz.<br>Ich lerne Deutsch. <b>Dann</b> mache ich Hausaufgaben. – Nemis tilini o'rganaman. Keyin uy vazifasini qilaman.<br>"
    "Er arbeitet am Morgen. <b>Danach</b> ruht er sich aus. – U ertalab ishlaydi. Keyin dam oladi.</p>"
    "<p><i>Yodda tuting: Deshalb + fe'l + ega.</i></p>"
)

# (Stichwörter aus dem Buch, Lösung aus Kalitlar S. 13-14)
_UND = [("ich / Deutsch lernen / Englisch lernen", "Ich lerne Deutsch und Englisch."), ("meine Mutter / kochen / mein Vater / arbeiten", "Meine Mutter kocht und mein Vater arbeitet."),
        ("ich / Kaffee trinken / Musik hören", "Ich trinke Kaffee und höre Musik."), ("wir / Fußball spielen / Tennis spielen", "Wir spielen Fußball und Tennis."),
        ("Anna / lesen / Peter / schreiben", "Anna liest und Peter schreibt."), ("ich / in Berlin wohnen / Deutsch studieren", "Ich wohne in Berlin und studiere Deutsch."),
        ("er / früh aufstehen / zur Arbeit gehen", "Er steht früh auf und geht zur Arbeit."), ("wir / am Wochenende lernen / Freunde treffen", "Wir lernen am Wochenende und treffen Freunde."),
        ("sie / Brot kaufen / Milch kaufen", "Sie kauft Brot und Milch."), ("ich / ein Buch lesen / einen Film sehen", "Ich lese ein Buch und sehe einen Film.")]
_ODER = [("Tee / Kaffee trinken", "Trinkst du Tee oder Kaffee?"), ("heute / morgen kommen", "Kommst du heute oder morgen?"), ("zu Hause / in der Schule lernen", "Lernst du zu Hause oder in der Schule?"),
         ("mit dem Bus / mit dem Zug fahren", "Fährst du mit dem Bus oder mit dem Zug?"), ("Pizza / Hamburger essen", "Isst du Pizza oder Hamburger?"), ("Deutsch / Englisch sprechen", "Sprichst du Deutsch oder Englisch?"),
         ("am Samstag / am Sonntag arbeiten", "Arbeitest du am Samstag oder am Sonntag?"), ("einen Film / eine Serie sehen", "Siehst du einen Film oder eine Serie?"),
         ("im Sommer / im Winter reisen", "Reist du im Sommer oder im Winter?"), ("morgens / abends lernen", "Lernst du morgens oder abends?")]
_ABER = [("die Wohnung ist klein / sie ist schön", "Die Wohnung ist klein, aber sie ist schön."), ("ich bin müde / ich lerne Deutsch", "Ich bin müde, aber ich lerne Deutsch."),
         ("das Wetter ist schlecht / wir gehen spazieren", "Das Wetter ist schlecht, aber wir gehen spazieren."), ("der Kaffee ist teuer / er schmeckt gut", "Der Kaffee ist teuer, aber er schmeckt gut."),
         ("ich habe wenig Zeit / ich helfe dir", "Ich habe wenig Zeit, aber ich helfe dir."), ("er arbeitet viel / er verdient wenig", "Er arbeitet viel, aber er verdient wenig."),
         ("Deutsch ist schwierig / ich lerne es gern", "Deutsch ist schwierig, aber ich lerne es gern."), ("das Auto ist alt / es funktioniert gut", "Das Auto ist alt, aber es funktioniert gut."),
         ("sie ist krank / sie geht zur Arbeit", "Sie ist krank, aber sie geht zur Arbeit."), ("der Film ist lang / er ist interessant", "Der Film ist lang, aber er ist interessant.")]
_DENN = [("ich gehe nicht zur Arbeit / ich bin krank", "Ich gehe nicht zur Arbeit, denn ich bin krank."), ("wir bleiben zu Hause / es regnet", "Wir bleiben zu Hause, denn es regnet."),
         ("ich lerne Deutsch / Deutsch ist wichtig", "Ich lerne Deutsch, denn Deutsch ist wichtig."), ("er geht früh ins Bett / er ist müde", "Er geht früh ins Bett, denn er ist müde."),
         ("sie kauft einen Regenschirm / es regnet", "Sie kauft einen Regenschirm, denn es regnet."), ("ich trinke keinen Kaffee / ich mag Kaffee nicht", "Ich trinke keinen Kaffee, denn ich mag Kaffee nicht."),
         ("wir fahren nicht mit dem Auto / das Auto ist kaputt", "Wir fahren nicht mit dem Auto, denn das Auto ist kaputt."),
         ("er lernt jeden Tag / er möchte die Prüfung bestehen", "Er lernt jeden Tag, denn er möchte die Prüfung bestehen."), ("ich esse jetzt / ich habe Hunger", "Ich esse jetzt, denn ich habe Hunger."),
         ("sie bleibt heute zu Hause / sie fühlt sich nicht gut", "Sie bleibt heute zu Hause, denn sie fühlt sich nicht gut.")]
_DESHALB = [("ich bin krank / ich gehe nicht zur Arbeit", "Ich bin krank. Deshalb gehe ich nicht zur Arbeit."), ("es ist kalt / wir bleiben zu Hause", "Es ist kalt. Deshalb bleiben wir zu Hause."),
            ("ich habe viel Arbeit / ich komme spät", "Ich habe viel Arbeit. Deshalb komme ich spät."), ("er ist müde / er geht früh ins Bett", "Er ist müde. Deshalb geht er früh ins Bett."),
            ("es regnet / wir nehmen einen Regenschirm", "Es regnet. Deshalb nehmen wir einen Regenschirm."), ("sie hat Hunger / sie macht ein Sandwich", "Sie hat Hunger. Deshalb macht sie ein Sandwich."),
            ("Deutsch ist wichtig / ich lerne jeden Tag", "Deutsch ist wichtig. Deshalb lerne ich jeden Tag."), ("das Auto ist kaputt / wir fahren mit dem Bus", "Das Auto ist kaputt. Deshalb fahren wir mit dem Bus."),
            ("morgen ist eine Prüfung / ich lerne heute viel", "Morgen ist eine Prüfung. Deshalb lerne ich heute viel."),
            ("ich habe keine Zeit / ich kann dir nicht helfen", "Ich habe keine Zeit. Deshalb kann ich dir nicht helfen.")]
_DANN = [("ich stehe auf / ich frühstücke", "Ich stehe auf. Dann frühstücke ich."), ("ich frühstücke / ich gehe zur Arbeit", "Ich frühstücke. Dann gehe ich zur Arbeit."),
         ("wir essen zu Mittag / wir gehen spazieren", "Wir essen zu Mittag. Dann gehen wir spazieren."), ("ich lerne Deutsch / ich mache Hausaufgaben", "Ich lerne Deutsch. Dann mache ich Hausaufgaben."),
         ("er arbeitet am Morgen / er ruht sich aus", "Er arbeitet am Morgen. Danach ruht er sich aus."), ("sie macht Sport / sie duscht", "Sie macht Sport. Danach duscht sie."),
         ("ich komme nach Hause / ich esse zu Abend", "Ich komme nach Hause. Dann esse ich zu Abend."), ("wir sehen einen Film / wir gehen ins Bett", "Wir sehen einen Film. Danach gehen wir ins Bett."),
         ("er kauft ein Buch / er liest das Buch", "Er kauft ein Buch. Dann liest er das Buch."),
         ("ich mache meine Hausaufgaben / ich treffe meine Freunde", "Ich mache meine Hausaufgaben. Danach treffe ich meine Freunde.")]


def _accepted(answer: str) -> list[str]:
    """The key plus the equivalent connector forms the key book names (darum / deswegen, dann / danach)."""
    out = [answer]
    for a, bs in (("Deshalb", ("Deswegen", "Darum")), ("Dann", ("Danach",)), ("Danach", ("Dann",))):
        if f". {a} " in answer:
            out += [answer.replace(f". {a} ", f". {b} ") for b in bs]
    return out


def _sset(title: str, rows: list[tuple[str, str]], instruction: str) -> dict:
    return exercise(title, [short(f"{i}. {cue}", _accepted(ans)) for i, (cue, ans) in enumerate(rows, start=1)], instruction=instruction)


# ---------- Lesen (pp. 272-273) ----------

TEXT_WINTER = (
    "Im Winter ist das Wetter in Deutschland sehr kalt. Die Temperaturen sind oft unter null Grad und es schneit viel. Die Tage sind kurz und die Nächte sind lang. "
    "Viele Menschen bleiben gern zu Hause, trinken heißen Tee oder Kaffee und verbringen Zeit mit der Familie. Im Winter kann man Nürnberg besuchen. Die Stadt ist bekannt für ihren großen Weihnachtsmarkt. "
    "Dort gibt es viele Lichter, Musik und traditionelles Essen. Auch Dresden ist im Winter sehr beliebt, weil der Weihnachtsmarkt dort alt und sehr schön ist. "
    "Der Winter ist kalt, aber ideal für Weihnachtsmärkte, Kultur und gemütliche Zeit."
)
TEXT_FRUEHLING = (
    "Im Frühling wird das Wetter langsam wärmer. Die Sonne scheint öfter und die Natur wird grün. Blumen blühen überall und die Menschen sind wieder mehr draußen. "
    "Es regnet manchmal, aber die Luft ist frisch und angenehm. Im Frühling ist Bonn sehr schön, weil viele Bäume und Blumen blühen. Besonders die Kirschblüten sind sehr bekannt. "
    "Auch Freiburg ist im Frühling beliebt, denn die Stadt ist sonnig und liegt nah an der Natur. Der Frühling ist perfekt für Spaziergänge, Natur und frische Luft."
)
TEXT_SOMMER = (
    "Im Sommer ist es in Deutschland warm oder manchmal sehr heiß. Die Tage sind lang und viele Menschen haben Urlaub. Man reist viel, geht schwimmen oder sitzt draußen im Café. "
    "Parks und Seen sind sehr beliebt. Im Sommer fahren viele Leute nach Berlin, weil es dort viele Feste, Parks und Seen gibt. Auch Hamburg ist im Sommer interessant, "
    "denn der Hafen, die Alster und die Spaziergänge am Wasser sind sehr schön. Der Sommer ist die beste Zeit für Reisen, Freizeit und Aktivitäten im Freien."
)
TEXT_HERBST = (
    "Im Herbst wird das Wetter kühler. Die Blätter werden gelb, rot und braun. Es regnet öfter und die Tage werden kürzer. Viele Menschen trinken gern warmen Tee und genießen ruhige Abende. "
    "Im Herbst kann man Heidelberg besuchen, weil die Stadt ruhig und romantisch ist. Auch Weimar kann man im Herbst gut besuchen, denn dort gibt es viel Kultur und Geschichte. "
    "Der Herbst ist ruhig und ideal für Kultur, Natur und Entspannung."
)

# ---------- Hören (pp. 274-275; A1-12.1 = Wetterbericht 1, A1-12.2 = Wetterbericht 2) ----------

HOEREN_INSTRUCTION = "Hören Sie und ergänzen Sie. – Tinglang va to'ldiring."
_WB1 = (
    "Guten Morgen! Hier ist der Wetterbericht für heute in Deutschland. Heute ist das Wetter kalt und wechselhaft. Am Morgen ist es bewölkt und es regnet leicht. "
    "In [[1]] sind es am Morgen [[2]] Grad. In [[3]] sind es nur [[4]] Grad und es ist windig. Am Mittag steigen die Temperaturen ein bisschen. Am Nachmittag bleibt es kühl. "
    "In [[5]] sind es [[6]] Grad und es gibt wenig Regen. Am Abend wird es wieder kälter. Ziehen Sie eine warme Jacke an. Das war der Wetterbericht. Vielen Dank fürs Zuhören."
)
_WB2 = (
    "Guten Tag! Hier ist der Wetterbericht für morgen in Deutschland. Morgen ist das Wetter sehr schön und sonnig. Am Morgen scheint die Sonne. "
    "In [[1]] sind es [[2]] Grad. In [[3]] sind es [[4]] Grad. Am Mittag wird es warm. Am Nachmittag ist das Wetter angenehm. In [[5]] steigen die Temperaturen auf [[6]] Grad. "
    "Am Abend bleibt es mild. Ein perfekter Tag für einen Spaziergang. Das war der Wetterbericht. Auf Wiederhören!"
)
_WB1_KEY = {"1": ["Berlin"], "2": ["8"], "3": ["Hamburg"], "4": ["7"], "5": ["Köln"], "6": ["12"]}
_WB2_KEY = {"1": ["München"], "2": ["16"], "3": ["Stuttgart"], "4": ["17"], "5": ["Frankfurt"], "6": ["24"]}
TRANSCRIPT_1 = (
    "Wetterbericht 1.\nGuten Morgen! Hier ist der Wetterbericht für heute in Deutschland.\nHeute ist das Wetter kalt und wechselhaft. Am Morgen ist es bewölkt und es regnet leicht.\n"
    "In Berlin sind es am Morgen 8 Grad. In Hamburg sind es nur 7 Grad und es ist windig.\nAm Mittag steigen die Temperaturen ein bisschen. In Berlin sind es 11 Grad, in Hamburg 10 Grad.\n"
    "Am Nachmittag bleibt es kühl. In Köln sind es 12 Grad und es gibt wenig Regen.\nAm Abend wird es wieder kälter. Die Temperaturen sinken auf 9 Grad. Ziehen Sie eine warme Jacke an.\n"
    "Das war der Wetterbericht. Vielen Dank fürs Zuhören."
)
TRANSCRIPT_2 = (
    "Wetterbericht 2.\nGuten Tag! Hier ist der Wetterbericht für morgen in Deutschland.\nMorgen ist das Wetter sehr schön und sonnig. Am Morgen scheint die Sonne.\n"
    "In München sind es 16 Grad. In Stuttgart sind es 17 Grad.\nAm Mittag wird es warm. In München sind es 22 Grad, in Stuttgart 23 Grad.\n"
    "Am Nachmittag ist das Wetter angenehm. In Frankfurt steigen die Temperaturen auf 24 Grad.\nAm Abend bleibt es mild. Die Temperaturen sind zwischen 18 und 19 Grad. Ein perfekter Tag für einen Spaziergang.\n"
    "Das war der Wetterbericht. Auf Wiederhören!"
)

# ---------- Schreiben (p. 276) / Sprechen (pp. 277-278) ----------

SCHREIBEN_1 = (
    "Mein Lieblingswetter\nWas ist dein Lieblingswetter? Warum? Beschreibe das Wetter und was du gern bei diesem Wetter machst. Schreibe 4–5 Sätze. "
    "– Sevimli ob-havoingiz qanday? Nega? Ob-havoni va shu ob-havoda nima qilishni yoqtirishingizni yozing. 4–5 ta gap yozing."
)
SCHREIBEN_2 = (
    "Mein Lieblingsmonat\nWelcher ist dein Lieblingsmonat? Beschreibe den Monat, das Wetter, die Feste oder Aktivitäten. Schreibe 4–5 Sätze. "
    "– Sevimli oyingiz qaysi? Oyni, ob-havoni, bayramlar yoki mashg'ulotlarni yozing. 4–5 ta gap yozing."
)
SAMPLE_1 = "Mein Lieblingswetter ist sonnig. Es ist warm. Ich gehe gern spazieren. Ich spiele gern Fußball."
SAMPLE_2 = "Mein Lieblingsmonat ist Mai. Im Mai ist es warm. Die Blumen blühen. Ich fahre gern Fahrrad."

_MONAT = [
    ("Welcher ist dein Lieblingsmonat?", ["Mein Lieblingsmonat ist Juli.", "Mein Lieblingsmonat ist Dezember.", "Mein Lieblingsmonat ist Mai."]),
    ("Warum ist es dein Lieblingsmonat?", ["Im Juli haben wir Sommerferien.", "Im Dezember gibt es Schnee und Weihnachten.", "Im Mai blühen die Blumen."]),
    ("Was machst du dann gerne?", ["Im Juli gehe ich gerne schwimmen.", "Im Dezember baue ich Schneemänner.", "Im Mai fahre ich gerne Fahrrad."]),
]
_JAHRESZEIT = [
    ("Welche ist deine Lieblingsjahreszeit?", ["Meine Lieblingsjahreszeit ist der Sommer.", "Meine Lieblingsjahreszeit ist der Winter.", "Meine Lieblingsjahreszeit ist der Frühling."]),
    ("Warum ist das deine Lieblingsjahreszeit?", ["Im Sommer ist das Wetter schön und warm.", "Im Winter liebe ich den Schnee.", "Der Frühling bringt viele Blumen."]),
    ("Was machst du gerne in dieser Jahreszeit?", ["Im Sommer gehe ich gerne an den See.", "Im Winter laufe ich gerne Ski.", "Im Frühling mache ich gerne Spaziergänge."]),
]


def _qa(title: str, rows: list[tuple[str, list[str]]]) -> str:
    return title + "\n" + "\n".join(f"{n}. {q}\n" + "\n".join(f"{'ABC'[i]}) {a}" for i, a in enumerate(opts)) for n, (q, opts) in enumerate(rows, start=1))


SPRECHEN_PROMPT = ("Fragen und antworten Sie. – Savol-javob qiling. Wählen Sie bei jeder Frage eine Antwort (A, B oder C) oder antworten Sie mit eigenen Worten.\n\n"
                   + _qa("Mein Lieblingsmonat", _MONAT) + "\n\n" + _qa("Meine Lieblingsjahreszeit", _JAHRESZEIT))
SPRECHEN_SAMPLE = " ".join(o[2] for _q, o in _MONAT) + " " + " ".join(o[0] for _q, o in _JAHRESZEIT)

# ---------- Wortschatz (pp. 279-282) ----------

WORDS = (
    words([("regnen", "yomg'ir yog'moq"), ("schneien", "qor yog'moq"), ("scheinen", "porlamoq (quyosh)"), ("wehen", "esmoq (shamol)"), ("frieren", "sovqotmoq"), ("schwitzen", "terlamoq"),
           ("steigen", "ko'tarilmoq"), ("sinken", "pasaymoq"), ("blitzen", "chaqmoq chaqnamoq"), ("donnern", "momaqaldiroq gumburlamoq"), ("bewölkt sein", "bulutli bo'lmoq"),
           ("aufklaren", "ochilmoq (osmon)"), ("hageln", "do'l yog'moq"), ("tauen", "erimoq"), ("sich ändern", "o'zgarmoq")], "Verben – fe'llar (S. 279)")
    + words([("der", "Regen", "yomg'ir"), ("der", "Schnee", "qor"), ("die", "Sonne", "quyosh"), ("der", "Wind", "shamol"), ("die", "Kälte", "sovuq"), ("die", "Hitze", "jazirama, issiq"),
             ("die", "Temperatur", "harorat"), ("die", "Wolke", "bulut"), ("das", "Gewitter", "momaqaldiroq"), ("der", "Sturm", "bo'ron"), ("der", "Nebel", "tuman"), ("der", "Himmel", "osmon"),
             ("der", "Hagel", "do'l"), ("das", "Eis", "muz"), ("das", "Klima", "iqlim")], "Nomen – otlar (S. 280)")
    + words([("kalt", "sovuq"), ("warm", "iliq"), ("heiß", "issiq"), ("kühl", "salqin"), ("sonnig", "quyoshli"), ("windig", "shamolli"), ("regnerisch", "yomg'irli"), ("neblig", "tumanli"),
             ("trocken", "quruq"), ("nass", "ho'l"), ("bewölkt", "bulutli"), ("stürmisch", "bo'ronli"), ("angenehm", "yoqimli"), ("mild", "mayin (ob-havo)"), ("wechselhaft", "o'zgaruvchan")],
            "Adjektive – sifatlar (S. 281)")
    + words([("heute", "bugun"), ("morgen", "ertaga"), ("gestern", "kecha"), ("draußen", "tashqarida"), ("drinnen", "ichkarida"), ("überall", "hamma joyda"), ("manchmal", "ba'zan"), ("oft", "tez-tez"),
             ("selten", "kamdan-kam"), ("plötzlich", "to'satdan"), ("langsam", "sekin"), ("schnell", "tez"), ("abends", "kechqurunlari"), ("tagsüber", "kunduzi"), ("nachts", "tunda")],
            "Adverbien – ravishlar (S. 282)")
)


def items() -> list[dict]:
    return [
        base(L, "frage", 1, "Frage des Themas: Ist Deutschland regnerisch?", page=265, prompt="Ist Deutschland regnerisch? – Germaniyada yomg'ir ko'p yog'adimi? Wie oft regnet es in Deutschland?",
             questions=["Das ganze Jahr: In Deutschland regnet es das ganze Jahr, aber nicht überall gleich viel.",
                        "Norden und Süden: Im Norden und Westen regnet es häufiger, im Süden ist es oft trockener.",
                        "Herbst und Winter: Besonders im Herbst und Winter gibt es viele regnerische Tage.",
                        "Vier Jahreszeiten: Frühling: gelegentlicher Regen · Sommer: Schauer und Gewitter · Herbst: häufiger Regen · Winter: Schnee und Regen.",
                        "Ja, aber …: Deutschland ist regnerisch, aber es gibt auch viele schöne trockene und sonnige Tage!"],
             min_duration=0, max_duration=RECORDER_CAP_SECONDS, metadata={"key_source": "Buch S. 265 (Fragen ohne Kalitlar-Schlüssel: freie Antwort)"}),
        base(L, "grammatik", 1, "Grammatik: Die Konjunktionen", page="266-271",
             rules=[
                 {"title": "Die Konjunktionen (1): und · oder · aber", "html": _K1},
                 {"title": "Die Konjunktionen (2): denn – chunki", "html": _K2},
                 {"title": "Die Konjunktionen (3): deshalb · dann", "html": _K3},
             ],
             exercises=[
                 _sset("1 UND – va", _UND, "Bilden Sie Sätze mit „und“. – „und“ bilan gap tuzing. Namuna: Ich singe und tanze."),
                 _sset("2 ODER – yoki", _ODER, "Bilden Sie Fragen mit „oder“. – „oder“ bilan savol tuzing. Namuna: Möchtest du Saft oder Wasser?"),
                 _sset("3 ABER – lekin", _ABER, "Verbinden Sie die Sätze mit „aber“. – Gaplarni „aber“ bilan bog'lang. Namuna: Das Haus ist alt, aber es ist schön."),
                 _sset("4 DENN – chunki", _DENN, "Verbinden Sie die Sätze mit „denn“. – Gaplarni „denn“ bilan bog'lang. Namuna: Ich trinke Wasser, denn ich habe Durst."),
                 _sset("5 DESHALB / DARUM – shuning uchun", _DESHALB, "Bilden Sie zwei Sätze mit „deshalb“ (fe'l darhol keladi). Namuna: Ich habe Durst. Deshalb trinke ich Wasser."),
                 _sset("6 DANN / DANACH – keyin", _DANN, "Bilden Sie zwei Sätze mit „dann“ oder „danach“. Namuna: Ich dusche. Dann gehe ich ins Bett."),
             ]),
        base(L, "lesen", 1, "Lesen: Das Wetter in den vier Jahreszeiten", page="272-273", instruction="Lesen Sie die Texte. – Matnlarni o'qing.",
             metadata={"note": "Kitobda bu matnlar uchun savol yo'q (Kalitlar, S. 272-273): matnlar savolsiz ko'rsatiladi."},
             passages=[{"title": "Winter in Deutschland", "text": TEXT_WINTER}, {"title": "Frühling in Deutschland", "text": TEXT_FRUEHLING}, {"title": "Sommer in Deutschland", "text": TEXT_SOMMER},
                       {"title": "Herbst in Deutschland", "text": TEXT_HERBST}], questions=[]),
        base(L, "hoeren", 1, "Hören: Wetterbericht 1", page=274, instruction=HOEREN_INSTRUCTION, metadata={"audio_label": "A1-12.1"}, audio_file="A1-12.1.mp3", transcript=TRANSCRIPT_1,
             questions=[gap("Hören Sie den Wetterbericht 1 und ergänzen Sie die Lücken.", _WB1, _WB1_KEY, points=6)]),
        base(L, "hoeren", 2, "Hören: Wetterbericht 2", page=275, instruction=HOEREN_INSTRUCTION, metadata={"audio_label": "A1-12.2"}, audio_file="A1-12.2.mp3", transcript=TRANSCRIPT_2,
             questions=[gap("Hören Sie den Wetterbericht 2 und ergänzen Sie die Lücken.", _WB2, _WB2_KEY, points=6)]),
        base(L, "schreiben", 1, "Schreiben: Mein Lieblingswetter", page=276, prompt=SCHREIBEN_1 + "\n\nNamuna:\n" + SAMPLE_1, task_type="description", audience="4–5 Sätze. – 4–5 ta gap.",
             ai_instructions="Kalitlar S. 276: erkin javob (namuna: " + SAMPLE_1 + "). Bewerte 4–5 Sätze, Wetterwörter und Satzbau.", metadata={"key_source": "Kalitlar S. 276 (erkin yozma ish)"}),
        base(L, "schreiben", 2, "Schreiben: Mein Lieblingsmonat", page=276, prompt=SCHREIBEN_2 + "\n\nNamuna:\n" + SAMPLE_2, task_type="description", audience="4–5 Sätze. – 4–5 ta gap.",
             ai_instructions="Kalitlar S. 276: erkin javob (namuna: " + SAMPLE_2 + "). Bewerte 4–5 Sätze, Monat, Wetter und Aktivitäten.", metadata={"key_source": "Kalitlar S. 276 (erkin yozma ish)"}),
        base(L, "sprechen", 1, "Mein Lieblingsmonat · Meine Lieblingsjahreszeit", page="277-278", topic="Wetter und Jahreszeiten", prompt=SPRECHEN_PROMPT,
             questions=[q for q, _o in _MONAT] + [q for q, _o in _JAHRESZEIT], sample_answer=SPRECHEN_SAMPLE, response_type="dialog", min_duration=0, max_duration=RECORDER_CAP_SECONDS,
             metadata={"key_source": "Kalitlar S. 277-278 (erkin javob: A, B yoki C variant)"}),
        base(L, "wortschatz", 1, "Wortschatz Modul 12", page="279-282", words=WORDS, exercises=[], auto_practice=False),
    ] + wdh.items(4)
