"""Wiederholung 1-4 of the A1 book (the test pages after lessons 3, 6, 9, 12) — a small section of its own.

On the site the section is the A1 "Wiederholung" competency of lessons 3 / 6 / 9 / 12 (stored in the UEBUNGEN slot, which the
book edition does not otherwise show): the graded parts — Grammatik 1 / 2, Wortschatz A / B, Lesen, Hören — as exercise sets, the
Hören audio (A1-T<n>.mp3) as an audio resource of that competency. The two free-answer parts (Schreiben, Sprechen) have no key:
they are ordinary writing / speaking tasks of the lesson, titled "Wiederholung <n> · …".

Keys: Kalitlar "Wiederholung <n>" (answers by number); free answers are not graded."""

from . import RECORDER_CAP_SECONDS, base, exercise, mc, text_gap, tf

LESSON_OF = {1: 3, 2: 6, 3: 9, 4: 12}
AUDIO_OF = {1: "A1-T1.mp3", 2: "A1-T2.mp3", 3: "A1-T3.mp3", 4: "A1-T4.mp3"}


def audio_resources(n: int) -> list[tuple]:
    """(file, competency, title, description) of the audio resource of Wiederholung n."""
    return [(AUDIO_OF[n], "UEBUNGEN", f"Wiederholung {n} · Hören ({AUDIO_OF[n].removesuffix('.mp3')})", f"Audio zum Hörtest der Wiederholung {n} (Buch).")]


def _mc_set(title: str, rows, instruction: str | None = None) -> dict:
    return exercise(title, [mc(q, o, a) for q, o, a in rows], instruction=instruction)


def _tf_set(title: str, statements, instruction: str) -> dict:
    return exercise(title, [tf(s, v) for s, v in statements], instruction=instruction)


def _gap_set(title: str, rows, question: str, instruction: str | None = None) -> dict:
    return exercise(title, [text_gap(s, a, question=question) for s, a in rows], instruction=instruction)


# ---------- Wiederholung 1 (pp. 72-78; Lektion 1-3) ----------

_W1_TEXT = ("Aziz und seine Familie\n\nHallo, ich heiße Aziz. Ich bin 17 Jahre alt.\nIch wohne in Namangan.\nMeine Mutter ist Lehrerin. Mein Vater arbeitet in einer Firma.\n"
            "Ich habe eine Schwester. Sie heißt Nodira und ist 10 Jahre alt.\nAm Sonntag spiele ich Fußball.")


def _w1() -> list[dict]:
    sets = [
        _mc_set("Grammatik 1 · A. Kreuzen Sie an.", [
            ("Ich ___ in Namangan.", ["wohne", "wohnst", "wohnt"], "A"), ("Du ___ Fußball.", ["spiele", "spielst", "spielt"], "B"),
            ("Er ___ Deutsch.", ["lerne", "lernst", "lernt"], "C"), ("Wir ___ Tee.", ["trinken", "trinkt", "trinke"], "A"),
            ("___ ist meine Mutter. Sie kocht gern.", ["Er", "Sie", "Es"], "B")],
            "Lektionen 1–2: Pronomen und Präsens. – Olmoshlar va hozirgi zamon."),
        _gap_set("Grammatik 1 · B. Ergänzen Sie das Verb.", [
            ("Ich ___ aus Usbekistan. (kommen)", ["komme"]), ("Du ___ ein Buch. (lesen)", ["liest"]), ("Meine Schwester ___ gern. (tanzen)", ["tanzt"]),
            ("Ihr ___ viel. (arbeiten)", ["arbeitet"]), ("Er ___ bis 7 Uhr. (schlafen)", ["schläft"])], "Ergänzen Sie das Verb. – Fe'lni to'ldiring."),
        _mc_set("Grammatik 2 · C. haben oder sein?", [
            ("Ich ___ Schüler.", ["bin", "habe", "ist"], "A"), ("Du ___ ein Handy.", ["bist", "hast", "hat"], "B"), ("Das Kind ___ klein.", ["ist", "hat", "sind"], "A"),
            ("Wir ___ Zeit.", ["sind", "haben", "habt"], "B"), ("Ihr ___ sehr nett.", ["habt", "sind", "seid"], "C")],
            "Lektion 3: haben, sein und Artikel."),
        _gap_set("Grammatik 2 · D. der, die oder das?", [("___ Buch", ["das"]), ("___ Lampe", ["die"]), ("___ Schlüssel", ["der"]), ("___ Auto", ["das"]), ("___ Frau", ["die"])],
                 "der, die oder das? – Artiklni yozing.", "Lektion 3: haben, sein und Artikel."),
        _gap_set("Wortschatz · A. Auf Usbekisch", [
            ("die Mutter – ___", ["ona"]), ("der Bruder – ___", ["aka / uka", "aka", "uka"]), ("die Schule – ___", ["maktab"]), ("kochen – ___", ["pishirmoq"]),
            ("die Tante – ___", ["xola / amma", "xola", "amma"]), ("lecker – ___", ["mazali"])], "Übersetzen Sie. – O'zbek tiliga tarjima qiling."),
        _gap_set("Wortschatz · B. Auf Deutsch", [
            ("ota – ___", ["der Vater", "Vater"]), ("opa / singil – ___", ["die Schwester", "Schwester"]), ("daftar – ___", ["das Heft", "Heft"]),
            ("o'rganmoq – ___", ["lernen"]), ("do'st – ___", ["der Freund", "Freund"]), ("ichmoq – ___", ["trinken"])],
                 "Übersetzen Sie. – Nemis tiliga tarjima qiling (otlarni artikli bilan)."),
        _tf_set("Lesen · Aziz und seine Familie", [("Aziz ist 17 Jahre alt.", True), ("Er wohnt in Taschkent.", False), ("Die Mutter ist Lehrerin.", True),
                                                     ("Aziz hat einen Bruder.", False), ("Am Sonntag spielt er Fußball.", True)],
                "Lesen Sie den Text. Richtig (R) oder falsch (F)? – Matnni o'qing.\n\n" + _W1_TEXT),
        _mc_set("Hören · Jonas (A1-T1.mp3)", [
            ("Wie alt ist Jonas?", ["12", "20", "22"], "B"), ("Wo wohnt er?", ["in Berlin", "in Bonn", "in Bremen"], "A"),
            ("Was hat Jonas?", ["eine Schwester", "einen Bruder", "ein Kind"], "B"), ("Die Mutter ist …", ["Lehrerin", "Köchin", "Ärztin"], "C"),
            ("Was macht Jonas gern?", ["Er hört Musik.", "Er malt.", "Er schwimmt."], "A")],
            "Hören Sie zu und kreuzen Sie an. – Tinglang va belgilang (audio yuqorida: A1-T1)."),
    ]
    schreiben = base(3, "schreiben", 2, "Wiederholung 1 · Schreiben: Das bin ich", page=77, task_type="description",
                     prompt="Schreiben Sie ca. 30 Wörter. – Taxminan 30 ta so'z yozing.\n\nDas bin ich: Stellen Sie sich und Ihre Familie vor.\n\nPunkte:\n"
                            "• Wie heißen Sie? Wie alt sind Sie?\n• Wo wohnen Sie?\n• Wer ist in Ihrer Familie?\n• Was machen Sie gern?",
                     audience="Stellen Sie sich und Ihre Familie vor.", metadata={"key_source": "Kalitlar S. 3 (Wiederholung 1: erkin javob)", "wiederholung": 1})
    sprechen = base(3, "sprechen", 3, "Wiederholung 1 · Sprechen: Karten A, B, C", page=78, topic="Wiederholung 1 · Sprechen",
                    prompt="Wählen Sie eine Karte und sprechen Sie. – Kartani tanlab gapiring.",
                    questions=["Karte A · Ich: Wie heißt du? Woher kommst du? Was machst du gern?",
                               "Karte B · Familie: Hast du Geschwister? Wie heißt deine Mutter? Was macht dein Vater?",
                               "Karte C · Sachen: Was hast du in der Tasche? Ist das ein Buch? Wie ist dein Handy?"],
                    response_type="dialog", min_duration=0, max_duration=RECORDER_CAP_SECONDS, metadata={"key_source": "Kalitlar S. 3 (Wiederholung 1: erkin javob)", "wiederholung": 1})
    uebungen = base(3, "uebungen", 1, "Wiederholung 1 · Test (Lektion 1–3)", page="72-76", exercises=sets, metadata={"wiederholung": 1})
    return [uebungen, schreiben, sprechen]


# ---------- Wiederholung 2 (pp. 144-150; Lektion 4-6) ----------

_W2_TEXT = ("Lauras Tag\n\nLaura steht um 7 Uhr auf.\nSie frühstückt: Brot, Käse und Tee.\nDann geht sie in die Bibliothek und lernt.\nAm Nachmittag arbeitet sie in einem Café.\n"
            "Am Abend liest sie in ihrem Zimmer. Ihr Zimmer ist klein, aber gemütlich.")


def _w2() -> list[dict]:
    sets = [
        _mc_set("Grammatik 1 · A. Kreuzen Sie an.", [
            ("Ich habe ein Zimmer. Das ist ___ Zimmer.", ["mein", "dein", "sein"], "A"), ("Du hast eine Lampe. Ist das ___ Lampe?", ["dein", "deine", "meine"], "B"),
            ("Er hat einen Hund. Das ist ___ Hund.", ["ihr", "sein", "dein"], "B"), ("___ wohnst du?", ["Wo", "Wer", "Was"], "A"), ("___ spät ist es?", ["Wann", "Wie", "Wer"], "B")],
            "Lektion 4–5: Possessivartikel und Fragen."),
        _gap_set("Grammatik 1 · B. Bilden Sie Fragen.", [
            ("Du lernst Deutsch. → ___", ["Lernst du Deutsch?"]), ("Er kommt heute. → ___", ["Kommt er heute?"]), ("Sie heißt Anna. (Wie) → ___", ["Wie heißt sie?"]),
            ("Wir essen um 1 Uhr. (Wann) → ___", ["Wann essen wir?"]), ("14:30 – Es ist halb ___.", ["drei"])],
            "Bilden Sie Fragen. – Savol tuzing. (Uhr: 14:30 = halb drei)", "Lektion 4–5: Possessivartikel und Fragen."),
        _mc_set("Grammatik 2 · C. Kreuzen Sie an.", [
            ("Ich ___ Deutsch sprechen.", ["kann", "kannst", "können"], "A"), ("Du ___ heute lernen.", ["muss", "musst", "müssen"], "B"),
            ("Wir ___ Pizza essen.", ["will", "wollt", "wollen"], "C"), ("Ich habe ___ Auto.", ["nicht", "kein", "keine"], "B"),
            ("Er trinkt ___ Kaffee gern. Er mag Tee.", ["kein", "keine", "nicht"], "C")],
            "Lektion 6: Modalverben, nicht und kein."),
        _gap_set("Grammatik 2 · D. nicht oder kein(e)?", [("Ich komme ___.", ["nicht"]), ("Das ist ___ Apfel.", ["kein"]), ("Sie hat ___ Zeit.", ["keine"]),
                                                          ("Der Salat ist ___ frisch.", ["nicht"]), ("Wir haben ___ Brot.", ["kein"])],
                 "nicht oder kein(e)? – nicht, kein yoki keine yozing.", "Lektion 6: Modalverben, nicht und kein."),
        _gap_set("Wortschatz · A. Auf Usbekisch", [
            ("das Regal – ___", ["javon"]), ("der Spiegel – ___", ["ko'zgu", "ko\u2018zgu", "ko\u02bczgu", "ko\u2019zgu"]),
            ("aufstehen – ___", ["uyg'onib turmoq", "uyg\u2018onib turmoq", "uyg\u02bconib turmoq", "uyg\u2019onib turmoq"]), ("das Frühstück – ___", ["nonushta"]),
            ("die Kartoffeln – ___", ["kartoshka"]), ("abends – ___", ["kechqurun"])], "Übersetzen Sie. – O'zbek tiliga tarjima qiling."),
        _gap_set("Wortschatz · B. Auf Deutsch", [
            ("karavot – ___", ["das Bett", "Bett"]), ("deraza – ___", ["das Fenster", "Fenster"]), ("oshxona – ___", ["die Küche", "Küche"]),
            ("sabzavot – ___", ["das Gemüse", "Gemüse"]), ("sut – ___", ["die Milch", "Milch"]), ("bugun – ___", ["heute"])],
                 "Übersetzen Sie. – Nemis tiliga tarjima qiling (otlarni artikli bilan)."),
        _tf_set("Lesen · Lauras Tag", [("Laura steht um 8 Uhr auf.", False), ("Sie trinkt Tee.", True), ("Sie lernt in der Bibliothek.", True),
                                       ("Am Nachmittag spielt sie Fußball.", False), ("Ihr Zimmer ist gemütlich.", True)],
                "Lesen Sie den Text. Richtig (R) oder falsch (F)? – Matnni o'qing.\n\n" + _W2_TEXT),
        _mc_set("Hören · Max (A1-T2.mp3)", [
            ("Wann steht Max auf?", ["um 7 Uhr", "um 8 Uhr", "um 9 Uhr"], "B"), ("Was isst er?", ["ein Brötchen", "ein Ei", "Reis"], "A"),
            ("Was muss Max heute machen?", ["arbeiten", "kochen", "lernen"], "C"), ("Wohin will er am Abend?", ["ins Kino", "ins Café", "in den Park"], "A"),
            ("Wann beginnt der Film?", ["um 6 Uhr", "um 7 Uhr", "um 8 Uhr"], "B")],
            "Hören Sie zu und kreuzen Sie an. – Tinglang va belgilang (audio yuqorida: A1-T2)."),
    ]
    schreiben = base(6, "schreiben", 2, "Wiederholung 2 · Schreiben: Mein Tag", page=149, task_type="description",
                     prompt="Schreiben Sie ca. 30 Wörter. – Taxminan 30 ta so'z yozing.\n\nMein Tag: Schreiben Sie über Ihren Tag.\n\nPunkte:\n"
                            "• Wann stehen Sie auf?\n• Was essen Sie zum Frühstück?\n• Was müssen Sie heute machen?\n• Was machen Sie am Abend?",
                     audience="Schreiben Sie über Ihren Tag.", metadata={"key_source": "Kalitlar S. 5 (Wiederholung 2: erkin javob)", "wiederholung": 2})
    sprechen = base(6, "sprechen", 3, "Wiederholung 2 · Sprechen: Karten A, B, C", page=150, topic="Wiederholung 2 · Sprechen",
                    prompt="Wählen Sie eine Karte und sprechen Sie. – Kartani tanlab gapiring.",
                    questions=["Karte A · Zimmer: Wie ist dein Zimmer? Was ist in deinem Zimmer?", "Karte B · Tagesablauf: Wann stehst du auf? Was machst du am Abend?",
                               "Karte C · Essen: Was isst du gern? Was kannst du kochen?"],
                    response_type="dialog", min_duration=0, max_duration=RECORDER_CAP_SECONDS, metadata={"key_source": "Kalitlar S. 5 (Wiederholung 2: erkin javob)", "wiederholung": 2})
    uebungen = base(6, "uebungen", 1, "Wiederholung 2 · Test (Lektion 4–6)", page="144-148", exercises=sets, metadata={"wiederholung": 2})
    return [uebungen, schreiben, sprechen]


# ---------- Wiederholung 3 (pp. 218-224; Lektion 7-9) ----------

_W3_TEXT = ("Mein Urlaub\n\nLetzten Sommer war ich in Berlin.\nIch bin mit dem Flugzeug geflogen.\nIch habe in einem Hotel gewohnt.\n"
            "Ich habe das Brandenburger Tor gesehen und viele Fotos gemacht.\nDas Wetter war warm. Ich hatte viel Spaß.")


def _w3() -> list[dict]:
    sets = [
        _mc_set("Grammatik 1 · A. Kreuzen Sie an.", [
            ("Gestern ___ ich zu Hause.", ["war", "hatte", "bin"], "A"), ("Wir ___ keine Zeit.", ["waren", "hatten", "habt"], "B"), ("Ich ___ eine Pizza gegessen.", ["bin", "habe", "hatte ich"], "B"),
            ("Er ___ nach Bonn gefahren.", ["hat", "ist", "sind"], "B"), ("Du hast Deutsch ___.", ["lernen", "lernt", "gelernt"], "C")],
            "Lektion 7–8: Präteritum (war, hatte) und Perfekt."),
        _gap_set("Grammatik 1 · B. Schreiben Sie im Perfekt.", [
            ("Ich spiele Fußball. → ___", ["Ich habe Fußball gespielt."]), ("Er kauft Obst. → ___", ["Er hat Obst gekauft."]), ("Wir gehen ins Museum. → ___", ["Wir sind ins Museum gegangen."]),
            ("Sie liest ein Buch. → ___", ["Sie hat ein Buch gelesen."]), ("Du kommst spät. → ___", ["Du bist spät gekommen."])],
                 "Schreiben Sie im Perfekt. – Perfektda yozing.", "Lektion 7–8: Präteritum (war, hatte) und Perfekt."),
        _mc_set("Grammatik 2 · C. Kreuzen Sie an.", [
            ("Ich fliege ___ Deutschland.", ["nach", "in", "zu"], "A"), ("Er geht ___ Arzt.", ["nach", "zum", "in die"], "B"), ("Wir gehen ___ Schule.", ["in die", "im", "nach"], "A"),
            ("Sie ist ___ Schule.", ["in die", "nach", "in der"], "C"), ("Ich gehe ___ den Markt.", ["auf", "nach", "zu"], "A")],
            "Lektion 9: Wohin? Wo?"),
        _gap_set("Grammatik 2 · D. nach, zur, zum, in, im?", [("Morgen fahre ich ___ Berlin.", ["nach"]), ("Er geht ___ Arbeit.", ["zur"]), ("Wir sind ___ Park.", ["im"]),
                                                              ("Sie geht ___ die Stadt.", ["in"]), ("Du gehst ___ Supermarkt.", ["zum"])],
                 "nach, zur, zum, in oder im? – To'g'ri so'zni yozing.", "Lektion 9: Wohin? Wo?"),
        _gap_set("Wortschatz · A. Auf Usbekisch", [
            ("die Reise – ___", ["sayohat"]), ("gestern – ___", ["kecha"]), ("die Woche – ___", ["hafta"]), ("das Meer – ___", ["dengiz"]),
            ("besuchen – ___", ["tashrif buyurmoq"]), ("die Natur – ___", ["tabiat"])], "Übersetzen Sie. – O'zbek tiliga tarjima qiling."),
        _gap_set("Wortschatz · B. Auf Deutsch", [
            ("ta'til – ___", ["der Urlaub", "Urlaub"]), ("bobo va buvi – ___", ["die Großeltern", "Großeltern", "die Grosseltern", "Grosseltern"]), ("bozor – ___", ["der Markt", "Markt"]),
            ("tog'lar – ___", ["die Berge", "Berge"]), ("yetib kelmoq – ___", ["ankommen"]), ("chiroyli – ___", ["schön"])],
                 "Übersetzen Sie. – Nemis tiliga tarjima qiling (otlarni artikli bilan)."),
        _tf_set("Lesen · Mein Urlaub", [("Die Reise war im Winter.", False), ("Er ist mit dem Zug gefahren.", False), ("Er hat im Hotel gewohnt.", True), ("Er hat Fotos gemacht.", True),
                                         ("Das Wetter war kalt.", False)],
                "Lesen Sie den Text. Richtig (R) oder falsch (F)? – Matnni o'qing.\n\n" + _W3_TEXT),
        _mc_set("Hören · Sara (A1-T3.mp3)", [
            ("Wo war Sara?", ["in Spanien", "in Italien", "in der Schweiz"], "B"), ("Wie ist sie gefahren?", ["mit dem Auto", "mit dem Bus", "mit dem Zug"], "C"),
            ("Wo hat sie gewohnt?", ["bei einer Gastfamilie", "im Hotel", "im Hostel"], "A"), ("Was hat sie gegessen?", ["Pizza", "Pasta", "Paella"], "B"),
            ("Wie war das Wetter?", ["kalt", "regnerisch", "sonnig und warm"], "C")],
            "Hören Sie zu und kreuzen Sie an. – Tinglang va belgilang (audio yuqorida: A1-T3)."),
    ]
    schreiben = base(9, "schreiben", 2, "Wiederholung 3 · Schreiben: Meine letzte Reise", page=223, task_type="description",
                     prompt="Schreiben Sie ca. 30 Wörter. – Taxminan 30 ta so'z yozing.\n\nMeine letzte Reise: Schreiben Sie im Perfekt.\n\nPunkte:\n"
                            "• Wohin sind Sie gefahren?\n• Wie sind Sie gefahren?\n• Was haben Sie dort gemacht?\n• Wie war das Wetter?",
                     audience="Schreiben Sie im Perfekt über Ihre letzte Reise.", metadata={"key_source": "Kalitlar S. 11 (Wiederholung 3: erkin javob)", "wiederholung": 3})
    sprechen = base(9, "sprechen", 3, "Wiederholung 3 · Sprechen: Karten A, B, C", page=224, topic="Wiederholung 3 · Sprechen",
                    prompt="Wählen Sie eine Karte und sprechen Sie. – Kartani tanlab gapiring.",
                    questions=["Karte A · Gestern: Wo warst du gestern? Was hast du gemacht?", "Karte B · Urlaub: Wohin bist du gefahren? Was hat dir gefallen?",
                               "Karte C · Stadt: Wohin gehst du gern? Was gibt es in deiner Stadt?"],
                    response_type="dialog", min_duration=0, max_duration=RECORDER_CAP_SECONDS, metadata={"key_source": "Kalitlar S. 11 (Wiederholung 3: erkin javob)", "wiederholung": 3})
    uebungen = base(9, "uebungen", 1, "Wiederholung 3 · Test (Lektion 7–9)", page="218-222", exercises=sets, metadata={"wiederholung": 3})
    return [uebungen, schreiben, sprechen]


# ---------- Wiederholung 4 (pp. 283-289; Lektion 10-12) ----------

_W4_TEXT = ("Die neue Wohnung\n\nFamilie Weber hat eine neue Wohnung.\nDie Wohnung ist größer als die alte Wohnung.\nSie hat drei Zimmer und einen kleinen Balkon.\n"
            "Die Miete ist teuer, aber die Straße ist ruhig.\nDer Supermarkt ist nah.")


def _w4() -> list[dict]:
    sets = [
        _mc_set("Grammatik 1 · A. Kreuzen Sie an.", [
            ("der ___ Apfel", ["gute", "guter", "guten"], "A"), ("Ich sehe den ___ Mann.", ["alte", "alten", "alter"], "B"), ("Die Wohnung ist ___.", ["teure", "teuer", "teuren"], "B"),
            ("Mein Haus ist ___ als dein Haus.", ["groß", "größer", "am größten"], "B"), ("Ich trinke ___ Tee als Kaffee.", ["gern", "lieber", "am liebsten"], "B")],
            "Lektion 10–11: Adjektive und Steigerung."),
        _gap_set("Grammatik 1 · B. Ergänzen Sie.", [
            ("billig – billiger – am ___", ["billigsten"]), ("alt – ___ – am ältesten", ["älter"]), ("gut – ___ – am besten", ["besser"]), ("viel – mehr – am ___", ["meisten"]),
            ("Das Zimmer ist klein___ als die Küche. (Endung)", ["er", "kleiner"])],
                 "Ergänzen Sie. – To'ldiring.", "Lektion 10–11: Adjektive und Steigerung."),
        _mc_set("Grammatik 2 · C. Kreuzen Sie an.", [
            ("Ich lerne Deutsch ___ Englisch.", ["und", "aber", "weil"], "A"), ("Möchtest du Tee ___ Kaffee?", ["denn", "oder", "aber"], "B"), ("Das Zimmer ist klein, ___ schön.", ["oder", "weil", "aber"], "C"),
            ("Ich bleibe zu Hause, ___ es regnet.", ["weil", "denn", "und"], "A"), ("Er trägt eine Jacke, ___ es ist kalt.", ["weil", "denn", "oder"], "B")],
            "Lektion 12: und, oder, aber, weil, denn."),
        _gap_set("Grammatik 2 · D. Verbinden Sie.", [
            ("Es ist warm. Die Sonne scheint. (und) → ___", ["Es ist warm und die Sonne scheint."]), ("Ich habe ein Auto. Ich fahre Rad. (aber) → ___", ["Ich habe ein Auto, aber ich fahre Rad."]),
            ("Ich komme nicht. Ich bin krank. (weil) → ___", ["Ich komme nicht, weil ich krank bin."]), ("Er schwitzt. Es ist heiß. (denn) → ___", ["Er schwitzt, denn es ist heiß."])],
                 "Verbinden Sie die Sätze. – Gaplarni bog'lang.", "Lektion 12: und, oder, aber, weil, denn."),
        _gap_set("Wortschatz · A. Auf Usbekisch", [
            ("der Kunde – ___", ["mijoz"]), ("die Miete – ___", ["ijara haqi", "ijara"]), ("billig – ___", ["arzon"]), ("der Schnee – ___", ["qor"]), ("die Wolke – ___", ["bulut"]),
            ("der Vermieter – ___", ["uy egasi"])], "Übersetzen Sie. – O'zbek tiliga tarjima qiling."),
        _gap_set("Wortschatz · B. Auf Deutsch", [
            ("meva – ___", ["das Obst", "Obst"]), ("kassa – ___", ["die Kasse", "Kasse"]), ("qimmat – ___", ["teuer"]), ("tinch – ___", ["ruhig"]), ("yomg'ir – ___", ["der Regen", "Regen"]),
            ("shamol – ___", ["der Wind", "Wind"])], "Übersetzen Sie. – Nemis tiliga tarjima qiling (otlarni artikli bilan)."),
        _tf_set("Lesen · Die neue Wohnung", [("Die Wohnung ist kleiner als die alte.", False), ("Die Wohnung hat drei Zimmer.", True), ("Es gibt einen Balkon.", True), ("Die Miete ist billig.", False),
                                              ("Der Supermarkt ist fern.", False)],
                "Lesen Sie den Text. Richtig (R) oder falsch (F)? – Matnni o'qing.\n\n" + _W4_TEXT),
        _mc_set("Hören · Wetter (A1-T4.mp3)", [
            ("Wie ist das Wetter heute in Berlin?", ["kalt und windig", "warm und sonnig", "heiß"], "A"), ("Wie viel Grad sind es?", ["15", "5", "25"], "B"),
            ("Was passiert in Hamburg?", ["Es schneit.", "Die Sonne scheint.", "Es regnet."], "C"), ("Wo schneit es?", ["in München", "in Berlin", "in Hamburg"], "A"),
            ("Wie ist es morgen in Berlin?", ["neblig", "sonnig", "regnerisch"], "B")],
            "Hören Sie zu und kreuzen Sie an. – Tinglang va belgilang (audio yuqorida: A1-T4)."),
    ]
    schreiben = base(12, "schreiben", 3, "Wiederholung 4 · Schreiben: Meine Wohnung", page=288, task_type="description",
                     prompt="Schreiben Sie ca. 30 Wörter. – Taxminan 30 ta so'z yozing.\n\nMeine Wohnung: Beschreiben Sie Ihre Wohnung oder Ihr Haus.\n\nPunkte:\n"
                            "• Wie groß ist die Wohnung?\n• Wie viele Zimmer gibt es?\n• Was gefällt Ihnen? (weil …)\n• Was ist schöner: die Küche oder Ihr Zimmer?",
                     audience="Beschreiben Sie Ihre Wohnung oder Ihr Haus.", metadata={"key_source": "Kalitlar S. 15 (Wiederholung 4: erkin javob)", "wiederholung": 4})
    sprechen = base(12, "sprechen", 3, "Wiederholung 4 · Sprechen: Karten A, B, C", page=289, topic="Wiederholung 4 · Sprechen",
                    prompt="Wählen Sie eine Karte und sprechen Sie. – Kartani tanlab gapiring.",
                    questions=["Karte A · Einkaufen: Was kaufst du im Supermarkt? Was ist billig, was ist teuer?", "Karte B · Wohnen: Wie ist deine Wohnung? Was ist besser: Stadt oder Dorf?",
                               "Karte C · Wetter: Wie ist das Wetter heute? Welche Jahreszeit magst du?"],
                    response_type="dialog", min_duration=0, max_duration=RECORDER_CAP_SECONDS, metadata={"key_source": "Kalitlar S. 15 (Wiederholung 4: erkin javob)", "wiederholung": 4})
    uebungen = base(12, "uebungen", 1, "Wiederholung 4 · Test (Lektion 10–12)", page="283-287", exercises=sets, metadata={"wiederholung": 4})
    return [uebungen, schreiben, sprechen]


def items(n: int) -> list[dict]:
    return {1: _w1, 2: _w2, 3: _w3, 4: _w4}[n]()
