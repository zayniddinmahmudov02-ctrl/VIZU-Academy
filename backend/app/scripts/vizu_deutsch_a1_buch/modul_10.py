"""Modul 10 — Wir sind im Supermarkt — Grammatik: Adjektivdeklination (book pages 225-245).

225 cover, 226 Frage des Themas (Wie kaufen die Deutschen ein?), 227-230 Grammatik (Adjektiv ohne / mit bestimmtem / mit unbestimmtem Artikel / ohne Artikel), 231-233 Aufgaben 1-30
(Endung wählen), 234-235 Lesen (Text 1 Julian, Text 2 Max und Alex; je 6 Richtig / Falsch), 236-237 Hören (Text 1 Supermarkt = A1-10.2, Text 2 Markt = A1-10.1; je 6 a/b/c),
238-239 Transkription (nur Hören-Text), 240-241 Schreiben (6 Schritte, Namuna), 242-243 Sprechen (Dialog 1 Brot und Milch, Dialog 2 Eine neue Jacke), 244-245 Wortschatz 1-50.

Keys (Kalitlar p. 12): Aufgaben 1-30 (Buchstabe + Endung), Lesen 2 x 6 (R / F), Hören 2 x 6, Schreiben / Sprechen (erkin javob / Dialog)."""

from . import RECORDER_CAP_SECONDS, base, exercise, html_table, mc, tf, words

L = 10
LESSON_TITLE = "Wir sind im Supermarkt"
LESSON_DESCRIPTION = "Thema: Wir sind im Supermarkt · Grammatik: Adjektivdeklination"
AUDIO = {"vizu-a1buch-l10-hoeren-01": "A1-10.2.mp3", "vizu-a1buch-l10-hoeren-02": "A1-10.1.mp3"}
RESOURCE_AUDIO: list = []

IMAGES = [
    ("s226_einkauf.webp", "EINFUEHRUNG", "Zwei Fotos: ein älteres Paar und eine Familie mit Kind beim Einkaufen im Supermarkt (Buch, S. 226)", "Frage des Themas „Wie kaufen die Deutschen ein?“"),
    ("s234_julian.webp", "LESEN", "Zeichnung: Eine Familie mit Einkaufswagen im Supermarkt (Buch, S. 234)", "Bild zu Text 1 – Julian kauft für seine Familie ein."),
    ("s235_max_alex.webp", "LESEN", "Zeichnung: Zwei Freunde im Supermarkt mit Brot und Fleisch (Buch, S. 235)", "Bild zu Text 2 – Max und Alex kaufen fürs Wochenende ein."),
    ("s238_supermarkt.webp", "HOEREN", "Schwarz-weiße Zeichnung: Schüler schreiben im Supermarkt neue Wörter auf (Buch, S. 238)", "Bild zu Text 1 – Wir sind im Supermarkt."),
    ("s239_markt.webp", "HOEREN", "Schwarz-weiße Zeichnung: Mutter und Tochter mit Einkaufstüten auf dem Markt (Buch, S. 239)", "Bild zu Text 2 – Wir sind auf dem Markt."),
]

# ---------- Grammatik (pp. 227-230) ----------

_ADJ1 = (
    "<p>Sifat <b>ot oldida</b> tursa, unga <b>qo'shimcha</b> qo'shiladi. Sifat <b>ist / sind</b> dan keyin kelsa, qo'shimcha <b>yo'q</b>.</p>"
    + html_table(["Qo'shimchasiz", "Qo'shimchali", "Tarjima"], [["Der Mann ist gut.", "der gut<b>e</b> Mann", "yaxshi erkak"], ["Die Frau ist schön.", "die schön<b>e</b> Frau", "chiroyli ayol"],
                                                                 ["Das Kind ist klein.", "das klein<b>e</b> Kind", "kichik bola"], ["Die Bücher sind neu.", "die neu<b>en</b> Bücher", "yangi kitoblar"]])
    + "<p><i>3 ta savol bering: Artikel bormi? Rod qaysi (der, die, das, ko'plik)? Kelishik qaysi?</i></p>"
)
_ADJ2 = (
    "<p><b>der, die, das</b> bo'lsa, qo'shimcha faqat ikkita: <b>-e</b> yoki <b>-en</b>.</p>"
    + html_table(["Kelishik", "erkak (der)", "ayol (die)", "o'rta (das)", "ko'plik"],
                 [["Nominativ (kim? nima?)", "der gut<b>e</b> Mann", "die gut<b>e</b> Frau", "das gut<b>e</b> Kind", "die gut<b>en</b> Leute"],
                  ["Akkusativ (kimni? nimani?)", "den gut<b>en</b> Mann", "die gut<b>e</b> Frau", "das gut<b>e</b> Kind", "die gut<b>en</b> Leute"],
                  ["Dativ (kimga?)", "dem gut<b>en</b> Mann", "der gut<b>en</b> Frau", "dem gut<b>en</b> Kind", "den gut<b>en</b> Leuten"],
                  ["Genitiv (kimning?)", "des gut<b>en</b> Mannes", "der gut<b>en</b> Frau", "des gut<b>en</b> Kindes", "der gut<b>en</b> Leute"]])
    + "<p><i>Der gut<b>e</b> Mann arbeitet. (Yaxshi erkak ishlayapti.)<br>Ich sehe den gut<b>en</b> Mann. (Men yaxshi erkakni ko'ryapman.)</i></p>"
    "<p>Birlikda <b>-e</b>: Nominativ (der, die, das) va Akkusativ (die, das). Qolgan hamma joyda (ko'plikda ham) <b>-en</b>.</p>"
)
_ADJ3 = (
    "<p><b>ein</b> rodni ko'rsatmasa, rodni <b>sifat</b> ko'rsatadi: <b>-er</b> (der), <b>-es</b> (das).</p>"
    + html_table(["Kelishik", "erkak (der)", "ayol (die)", "o'rta (das)", "ko'plik"],
                 [["Nominativ", "ein gut<b>er</b> Mann", "eine gut<b>e</b> Frau", "ein gut<b>es</b> Kind", "meine gut<b>en</b> Leute"],
                  ["Akkusativ", "einen gut<b>en</b> Mann", "eine gut<b>e</b> Frau", "ein gut<b>es</b> Kind", "meine gut<b>en</b> Leute"],
                  ["Dativ", "einem gut<b>en</b> Mann", "einer gut<b>en</b> Frau", "einem gut<b>en</b> Kind", "meinen gut<b>en</b> Leuten"],
                  ["Genitiv", "eines gut<b>en</b> Mannes", "einer gut<b>en</b> Frau", "eines gut<b>en</b> Kindes", "meiner gut<b>en</b> Leute"]])
    + "<p><i>Das ist ein klein<b>es</b> Kind. (Bu kichkina bola.)<br>Ich habe einen neu<b>en</b> Freund. (Mening yangi do'stim bor.)</i></p>"
    "<p>Ko'plikda <b>ein</b> ishlatilmaydi, shuning uchun jadvalda <b>meine</b> (mening) berilgan.</p>"
)
_ADJ4 = (
    "<p>Artikel bo'lmasa, sifat <b>artikelning qo'shimchasini</b> oladi: der → gut<b>er</b>, das → gut<b>es</b>.</p>"
    + html_table(["Kelishik", "erkak (der)", "ayol (die)", "o'rta (das)", "ko'plik"],
                 [["Nominativ", "gut<b>er</b> Kaffee", "gut<b>e</b> Milch", "gut<b>es</b> Brot", "gut<b>e</b> Leute"],
                  ["Akkusativ", "gut<b>en</b> Kaffee", "gut<b>e</b> Milch", "gut<b>es</b> Brot", "gut<b>e</b> Leute"],
                  ["Dativ", "gut<b>em</b> Kaffee", "gut<b>er</b> Milch", "gut<b>em</b> Brot", "gut<b>en</b> Leuten"],
                  ["Genitiv", "gut<b>en</b> Kaffees", "gut<b>er</b> Milch", "gut<b>en</b> Brotes", "gut<b>er</b> Leute"]])
    + "<p><i>Frisch<b>es</b> Brot ist lecker. (Yangi non mazali.)<br>Ich trinke kalt<b>en</b> Saft. (Men sovuq sharbat ichaman.)</i></p>"
    "<p>Artikelsiz shakl ko'pincha ovqat, ichimlik va ko'plik bilan keladi.</p>"
)

# (Satz mit ___ statt der Endung, Optionen, Lösung) — Kalitlar S. 12
_G = [
    ("Der gut___ Mann arbeitet im Büro.", ["-er", "-e", "-en"], "B"), ("Die schön___ Frau wohnt in Berlin.", ["-e", "-er", "-en"], "A"),
    ("Das klein___ Kind schläft jetzt.", ["-es", "-e", "-en"], "B"), ("Ich sehe den alt___ Mann im Park.", ["-er", "-en", "-e"], "B"),
    ("Ich helfe dem gut___ Freund heute.", ["-em", "-en", "-er"], "B"), ("Das Dach der neu___ Schule ist groß.", ["-e", "-er", "-en"], "C"),
    ("Die jung___ Leute lernen Deutsch.", ["-e", "-er", "-en"], "C"), ("Ich spreche mit den gut___ Kindern.", ["-e", "-en", "-er"], "B"),
    ("Das groß___ Haus steht am See.", ["-e", "-es", "-en"], "A"), ("Die alt___ Bücher liegen auf dem Tisch.", ["-e", "-er", "-en"], "C"),
    ("Ein gut___ Mann hilft mir.", ["-e", "-er", "-en"], "B"), ("Eine schön___ Stadt gefällt mir.", ["-e", "-er", "-en"], "A"),
    ("Ein klein___ Kind spielt draußen.", ["-e", "-es", "-en"], "B"), ("Das Auto eines alt___ Mannes ist blau.", ["-er", "-en", "-em"], "B"),
    ("Ich danke einem gut___ Freund.", ["-en", "-em", "-er"], "A"), ("Ich kenne einen jung___ Lehrer.", ["-e", "-er", "-en"], "C"),
    ("Ich spreche mit meiner gut___ Mutter.", ["-e", "-er", "-en"], "C"), ("Mein neu___ Auto ist schnell.", ["-e", "-es", "-en"], "B"),
    ("Meine alt___ Tasche ist kaputt.", ["-e", "-er", "-en"], "A"), ("Ich besuche meinen klein___ Bruder.", ["-e", "-en", "-er"], "B"),
    ("Gut___ Käse ist teuer.", ["-er", "-e", "-en"], "A"), ("Frisch___ Milch ist gesund.", ["-e", "-er", "-en"], "A"),
    ("Kalt___ Wasser schmeckt gut.", ["-e", "-es", "-en"], "B"), ("Das ist der Duft frisch___ Kaffees.", ["-er", "-en", "-em"], "B"),
    ("Ich trinke Tee mit gut___ Honig.", ["-em", "-en", "-er"], "A"), ("Alt___ Brot ist hart.", ["-e", "-es", "-en"], "B"),
    ("Jung___ Leute reisen viel.", ["-e", "-er", "-en"], "A"), ("Ich spreche mit gut___ Kindern.", ["-e", "-en", "-er"], "B"),
    ("Neu___ Bücher sind interessant.", ["-e", "-er", "-en"], "A"), ("Groß___ Hitze ist ungesund.", ["-e", "-er", "-en"], "A"),
]


def _gset(title: str, a: int, b: int, instruction: str) -> dict:
    return exercise(title, [mc(f"{i + 1}. {q}", o, k) for i, (q, o, k) in enumerate(_G[a:b], start=a)], instruction=instruction)


# ---------- Lesen (pp. 234-235) ----------

TEXT_1 = (
    "Ich heiße Julian und ich kaufe oft im Supermarkt für meine Familie ein. Heute gehe ich nach der Arbeit einkaufen. Ich nehme meinen Einkaufswagen und gehe zuerst zum Brot und zur Milch. "
    "Ich kaufe frisches Brot, Milch, Eier und Käse. Für meine Kinder kaufe ich Äpfel, Bananen und Saft. Meine Frau möchte Reis, Nudeln und Gemüse. Manchmal gibt es Rabatte auf Obst und Gemüse, "
    "und heute gibt es 10 % Rabatt auf Äpfel, das ist gut für meine Familie.\n"
    "Im Supermarkt ist es sauber und groß. Die Preise sind gut, besonders die Angebote an der Kasse. Ich bezahle mit Karte und bekomme eine Quittung. Danach gehe ich nach Hause. "
    "Meine Kinder freuen sich über die Früchte und meine Frau kocht ein gesundes Abendessen. Ich mag den Einkauf im Supermarkt, weil er schnell und einfach ist und es immer viele gute Angebote gibt."
)
TEXT_2 = (
    "Max und Alex sind gute Freunde und wohnen zusammen in einer Wohnung. Am Samstag gehen sie zusammen in den Supermarkt. Max kauft Brot, Butter und Käse, und Alex kauft Nudeln, Tomaten und Fleisch. "
    "Sie schauen auch auf Sonderangebote, zum Beispiel gibt es bei Cola 2 zum Preis von 1. Sie kaufen außerdem Wasser, Kekse und Snacks, weil sie heute Abend zusammen kochen wollen.\n"
    "Der Supermarkt ist groß und modern, aber es sind viele Menschen da. Die Freunde sprechen und lachen viel. Sie achten auf die Preise und vergleichen Angebote. Am Ende bezahlen sie zusammen an der Kasse. "
    "Zu Hause kochen sie ein leckeres Abendessen und genießen es. Der Einkauf macht Spaß, besonders wenn es gute Rabatte und frische Lebensmittel gibt."
)
_LESEN = [
    (1, [("Julian kauft oft im Supermarkt für seine Familie ein.", True), ("Heute kauft er nur Süßigkeiten für sich selbst.", False), ("Er kauft Brot, Milch, Eier und Käse.", True),
         ("Seine Kinder bekommen Äpfel, Bananen und Saft.", True), ("Im Supermarkt gibt es keine Rabatte auf Obst und Gemüse.", False), ("Julian bezahlt an der Kasse mit Karte.", True)]),
    (2, [("Max und Alex sind gute Freunde und wohnen zusammen.", True), ("Sie gehen am Samstag alleine spazieren, nicht einkaufen.", False),
         ("Max kauft Brot, Butter und Käse, Alex kauft Nudeln, Tomaten und Fleisch.", True), ("Sie schauen auf Sonderangebote, z. B. 2 zum Preis von 1 bei Cola.", True),
         ("Der Supermarkt ist leer und es sind keine anderen Kunden da.", False), ("Am Ende bezahlen sie zusammen an der Kasse und kochen zu Hause.", True)]),
]

# ---------- Hören (pp. 236-239; audio A1-10.2 = Text 1, A1-10.1 = Text 2) ----------

HOEREN_INSTRUCTION = "Hören Sie und wählen Sie a, b oder c. – Tinglang va to'g'ri javobni tanlang."
_H1 = [
    ("Wohin sind die Schüler heute gegangen?", ["In die Schule", "In den Supermarkt", "In den Park"], "B"),
    ("Mit wem sind die Schüler in den Supermarkt gegangen?", ["Mit ihren Eltern", "Mit ihrem Freund", "Mit ihrem Deutschlehrer"], "C"),
    ("Was war die Aufgabe der Schüler?", ["10 neue Wörter schreiben", "20 neue Wörter schreiben", "30 neue Wörter schreiben"], "B"),
    ("Was mussten die Schüler aufschreiben?", ["Nur deutsche Wörter", "Nur usbekische Wörter", "Deutsche und usbekische Wörter"], "C"),
    ("Was hat der Lehrer am Ende gemacht?", ["Er hat Hausaufgaben gegeben", "Er hat einen Test geschrieben", "Er hat Geschenke gekauft"], "C"),
    ("Wie fühlen sich die Schüler am Ende?", ["Sie sind müde", "Sie sind traurig", "Sie freuen sich"], "C"),
]
_H2 = [
    ("Wie alt ist Zayd?", ["10 Jahre alt", "12 Jahre alt", "14 Jahre alt"], "B"),
    ("Warum ist die Familie auf den Markt gegangen?", ["Um Essen zu kaufen", "Um Kleidung für die Schule zu kaufen", "Um Geschenke zu kaufen"], "B"),
    ("Für wen hat die Mutter schöne Kleidung gekauft?", ["Nur für sich selbst", "Für die Kinder und für den Vater", "Nur für die Kinder"], "C"),
    ("Was hat die Familie für die Mutter gekauft?", ["Eine Jacke", "Ein Kopftuch", "Schuhe"], "B"),
    ("Was hat der Vater für sich selbst gekauft?", ["Kleidung", "Schuhe", "Nichts"], "C"),
    ("Wie reagiert Zayd zu Hause?", ["Er lacht", "Er ist wütend", "Er weint"], "C"),
]
HOEREN_TRANSCRIPT_1 = (
    "Wir sind im Supermarkt.\nHeute sind wir mit unserem Deutschlehrer in den Supermarkt gegangen. Der Lehrer hat uns mitgenommen, damit wir neue Wörter lernen. "
    "Unsere Aufgabe war, 20 neue Wörter zu schreiben. Wir mussten die Namen von Produkten, die wir noch nicht kannten, auf Deutsch und auf Usbekisch aufschreiben. "
    "Im Supermarkt haben wir viele neue Sachen gesehen und viel gelernt. Am Ende hat unser Lehrer jedem von uns ein kleines Geschenk gekauft. Wir haben uns sehr gefreut. "
    "Heute haben wir 20 neue Wörter gelernt und Geschenke bekommen. Vielen Dank an unseren Lehrer!\n\n"
    "O'zbekcha tarjima: Bugun biz nemis tili ustozimiz bilan supermarketga bordik. Ustoz bizni yangi so'zlarni o'rganishimiz uchun olib bordi. Bizning vazifamiz 20 ta yangi so'z yozish edi. "
    "Biz hali bilmagan mahsulotlarning nomlarini nemischa va o'zbekcha yozishimiz kerak edi. Supermarketda biz juda ko'p yangi narsalarni ko'rdik va ko'p narsa o'rgandik. "
    "Oxirida ustozimiz har birimizga kichkina sovg'a olib berdi. Biz juda xursand bo'ldik. Bugun biz 20 ta yangi so'z o'rgandik va sovg'alar oldik. Ustozimizga katta rahmat!"
)
HOEREN_TRANSCRIPT_2 = (
    "Wir sind auf dem Markt.\nIch heiße Zayd und ich bin 12 Jahre alt. Heute sind wir als Familie auf den Markt gegangen. Wir wollten Kleidung für die Schule kaufen. "
    "Meine Mutter hat schöne Kleidung für uns Kinder gekauft. Für meine Mutter haben wir auch ein Kopftuch gekauft. Wir waren alle glücklich. Aber mein Vater hat für sich selbst nichts gekauft. "
    "Er hat nur auf uns geachtet. Er hat immer gesagt: „Das ist nicht wichtig.“ Als wir nach Hause gekommen sind, habe ich gesehen, dass mein Vater keine neue Kleidung hat. "
    "Ich war traurig und habe geweint. Ich habe gesagt: „Papa, du hast für alle Kleidung gekauft, aber für dich nichts.“ Mein Vater hat mich umarmt und gelächelt. "
    "Er hat gesagt, dass unsere Freude für ihn das Wichtigste ist. Ich liebe meinen Vater sehr.\n\n"
    "O'zbekcha tarjima: Mening ismim Zayd, men 12 yoshdaman. Bugun biz oilamiz bilan bozorga bordik. Biz maktab uchun kiyim sotib olmoqchi edik. Onam biz bolalarga chiroyli kiyimlar oldi. "
    "Onam uchun ham ro'mol sotib oldik. Biz hammamiz xursand edik. Lekin dadam o'zi uchun hech narsa olmadi. U faqat bizni o'yladi. U doim: «Bu muhim emas», derdi. "
    "Uyga qaytganimizda dadamning yangi kiyimi yo'qligini ko'rdim. Men xafa bo'ldim va yig'ladim. Men: «Dada, siz hammaga kiyim oldingiz, lekin o'zingizga hech narsa olmadingiz», dedim. "
    "Dadam meni quchoqladi va jilmaydi. U bizning quvonchimiz uning uchun eng muhim narsa ekanini aytdi. Men dadamni juda yaxshi ko'raman."
)

# ---------- Schreiben (pp. 240-241) / Sprechen (pp. 242-243) ----------

SCHREIBEN_NAMUNA = (
    "Ich möchte einkaufen gehen. Heute gehe ich mit meinem Freund in den Supermarkt. Wir wollen Brot, Milch, Obst und Gemüse kaufen. Wir schreiben die Namen der Produkte in unser Heft. "
    "Im Supermarkt sehen wir viele neue Sachen: Äpfel, Bananen, Tomaten und Käse. Danach helfen wir meiner Mutter, die Taschen nach Hause zu bringen. Mein Freund hilft mir auch. "
    "Ich freue mich, weil ich meiner Mutter geholfen habe. Heute habe ich viele neue Wörter gelernt und es war ein schöner Tag zum Einkaufen. Danke an meinen Freund für die Hilfe!"
)
SCHREIBEN_PROMPT = (
    "Schreiben Sie über Ihren Einkauf. – Xaridingiz haqida yozing. Lesen Sie das Beispiel und schreiben Sie. – Namunani o'qing va yozing.\n\n"
    "6 qadam:\n"
    "1. Matnni boshlash\n   Ich möchte einkaufen gehen. – Men xarid qilgani bormoqchiman.\n   Heute gehe ich in den Supermarkt. – Bugun men supermarketga boraman.\n"
    "2. Kim bilan borayotganingizni yozish\n   Ich gehe mit meinem Freund einkaufen. – Men do'stim bilan xarid qilgani boraman.\n"
    "3. Nima sotib olmoqchisiz\n   Ich kaufe Brot, Milch und Obst. – Men non, sut va meva sotib olaman.\n"
    "4. Xarid jarayoni\n   Ich gehe zum Obststand und kaufe Äpfel. – Men meva rastasiga boraman va olma sotib olaman.\n"
    "5. His-tuyg'ular\n   Ich freue mich, weil ich meiner Mutter geholfen habe. – Men xursandman, chunki onamga yordam berdim.\n"
    "6. Xulosa / Rahmat\n   Danke an meinen Freund für die Hilfe. – Yordami uchun do'stimga rahmat.\n\n"
    "Namuna:\n" + SCHREIBEN_NAMUNA
)
SCHREIBEN_KEY = "Kalitlar S. 240-241: erkin javob (6 qadam va namuna sahifada). Bewerte die 6 Schritte, Adjektivendungen (frisches Brot, neue Wörter, mit meinem Freund) und Satzbau."

_D1 = [
    ("Kunde", "Guten Tag! Ich möchte Brot und Milch kaufen."), ("Verkäufer", "Guten Tag! Welches Brot möchten Sie? Weißbrot oder Vollkornbrot?"),
    ("Kunde", "Ich nehme das Vollkornbrot, bitte."), ("Verkäufer", "Möchten Sie noch Milch?"), ("Kunde", "Ja, zwei Liter Milch, bitte."),
    ("Verkäufer", "Möchten Sie auch Obst oder Gemüse?"), ("Kunde", "Ja, ich nehme Äpfel und Tomaten."), ("Verkäufer", "Sehr gut. Haben Sie eine Tasche?"), ("Kunde", "Ja, danke."),
    ("Verkäufer", "Das macht zusammen 15 Euro, bitte."), ("Kunde", "Hier sind 15 Euro. Danke!"), ("Verkäufer", "Vielen Dank! Einen schönen Tag noch!"), ("Kunde", "Danke, Ihnen auch!"),
]
_D2 = [
    ("Kunde", "Guten Tag! Ich möchte eine neue Jacke kaufen."), ("Verkäufer", "Guten Tag! Welche Größe haben Sie?"), ("Kunde", "Ich habe Größe M."),
    ("Verkäufer", "Möchten Sie eine blaue oder schwarze Jacke?"), ("Kunde", "Ich nehme die blaue Jacke, bitte."), ("Verkäufer", "Möchten Sie auch eine Hose oder ein T-Shirt?"),
    ("Kunde", "Ja, ich möchte eine schwarze Hose."), ("Verkäufer", "Sehr gut. Welche Größe?"), ("Kunde", "Größe 38, bitte."), ("Verkäufer", "Möchten Sie die Kleidung anprobieren?"),
    ("Kunde", "Ja, gern. Wo ist die Umkleidekabine?"), ("Verkäufer", "Dort vorne, bitte."), ("Kunde", "Danke!"), ("Verkäufer", "Das macht zusammen 75 Euro, bitte."),
    ("Kunde", "Hier sind 75 Euro. Danke schön!"), ("Verkäufer", "Vielen Dank! Einen schönen Tag noch!"), ("Kunde", "Danke, Ihnen auch!"),
]


def _dialog(rows: list[tuple[str, str]]) -> str:
    return "\n".join(f"{who}: {text}" for who, text in rows)


SPRECHEN_PROMPT = (
    "Lesen und spielen Sie die Dialoge. – Dialoglarni o'qing va rol o'ynang (Kunde / Verkäufer). Sprechen Sie danach beide Rollen laut.\n\n"
    "Dialog 1: Brot und Milch\n" + _dialog(_D1) + "\n\nDialog 2: Eine neue Jacke\n" + _dialog(_D2)
)
SPRECHEN_SAMPLE = _dialog(_D1)
SPRECHEN_QUESTIONS = ["Was möchten Sie im Supermarkt kaufen?", "Welches Brot möchten Sie?", "Wie viel Milch möchten Sie?", "Haben Sie eine Tasche?", "Welche Größe haben Sie?",
                      "Welche Jacke möchten Sie: die blaue oder die schwarze?", "Wo ist die Umkleidekabine?"]

# ---------- Wortschatz (pp. 244-245) ----------

WORDS = (
    words([("der", "Supermarkt", "supermarket"), ("der", "Laden", "do'kon"), ("der", "Verkäufer", "sotuvchi"), ("die", "Verkäuferin", "sotuvchi ayol"), ("der", "Kunde", "mijoz"),
           ("die", "Kundin", "mijoz ayol"), ("einkaufen", "xarid qilmoq"), ("der", "Einkaufswagen", "xarid aravachasi"), ("die", "Tasche", "sumka"), ("das", "Brot", "non"),
           ("das", "Weißbrot", "oq non"), ("das", "Vollkornbrot", "to'liq donli non"), ("die", "Milch", "sut"), ("die", "Butter", "sariyog'"), ("der", "Käse", "pishloq"),
           ("die", "Eier (Pl.)", "tuxumlar"), ("das", "Obst", "meva"), ("der", "Apfel", "olma"), ("die", "Banane", "banan"), ("die", "Tomate", "pomidor"), ("die", "Gurke", "bodring"),
           ("das", "Gemüse", "sabzavot"), ("der", "Reis", "guruch"), ("die", "Nudeln (Pl.)", "makaron"), ("das", "Fleisch", "go'sht")], "Wörter 1–25 (S. 244)")
    + words([("das", "Wasser", "suv"), ("der", "Saft", "sharbat"), ("die", "Cola", "kola"), ("der", "Snack", "yengil gazak"), ("das", "Angebot", "aksiya, taklif"), ("die", "Kasse", "kassa"),
             ("bezahlen", "to'lamoq"), ("die", "Karte", "karta (to'lov)"), ("der", "Preis", "narx"), ("das", "Produkt", "mahsulot"), ("frisch", "yangi (mahsulot)"), ("alt", "eski"),
             ("groß", "katta"), ("klein", "kichik"), ("blau", "ko'k"), ("schwarz", "qora"), ("rot", "qizil"), ("die", "Jacke", "kurtka"), ("die", "Hose", "shim"), ("das", "T-Shirt", "futbolka"),
             ("die", "Schuhe (Pl.)", "poyabzal"), ("anprobieren", "kiyib ko'rmoq"), ("die", "Umkleidekabine", "kiyinish xonasi"), ("gesund", "sog'lom"), ("lecker", "mazali")],
            "Wörter 26–50 (S. 245)")
)


def items() -> list[dict]:
    lesen_q: list[dict] = []
    for passage, rows in _LESEN:
        lesen_q += [tf(s, v, passage=passage) for s, v in rows]
    return [
        base(L, "frage", 1, "Frage des Themas: Wie kaufen die Deutschen ein?", page=226, prompt="Wie kaufen die Deutschen ein? – Nemislar qanday xarid qiladi?",
             questions=["Im Supermarkt: Viele Deutsche kaufen Lebensmittel und andere Produkte im Supermarkt ein.",
                        "Gute Qualität: Deutsche achten auf Qualität, Frische und faire Preise.",
                        "Angebote nutzen: Viele nutzen Angebote und Rabatte, um Geld zu sparen.",
                        "Regional & Bio: Viele bevorzugen regionale Produkte und kaufen Bio-Lebensmittel.",
                        "Planvoll einkaufen: Die meisten machen eine Einkaufsliste und kaufen gezielt ein."],
             min_duration=0, max_duration=RECORDER_CAP_SECONDS, metadata={"key_source": "Buch S. 226 (Fragen ohne Kalitlar-Schlüssel: freie Antwort)"}),
        base(L, "grammatik", 1, "Grammatik: Adjektivdeklination", page="227-233",
             rules=[
                 {"title": "Sifat + ot: qo'shimcha qachon qo'shiladi", "html": _ADJ1},
                 {"title": "Aniq artikel bilan: der, die, das", "html": _ADJ2},
                 {"title": "Noaniq artikel bilan: ein, eine, mein", "html": _ADJ3},
                 {"title": "Artikelsiz: artikel yo'q", "html": _ADJ4},
             ],
             exercises=[
                 _gset("Aufgaben 1–10: aniq artikel", 0, 10, "Wählen Sie die richtige Endung. – To'g'ri qo'shimchani tanlang. Namuna: der nett_ Lehrer → -e (der + Nominativ)."),
                 _gset("Aufgaben 11–20: ein, eine, mein", 10, 20, "Wählen Sie die richtige Endung. – To'g'ri qo'shimchani tanlang. Namuna: ein nett_ Lehrer → -er (ein + der-so'z, Nominativ)."),
                 _gset("Aufgaben 21–30: artikelsiz", 20, 30, "Wählen Sie die richtige Endung. – To'g'ri qo'shimchani tanlang. Namuna: heiß_ Tee → -er (artikel yo'q, der Tee)."),
             ]),
        base(L, "lesen", 1, "Lesen: Einkaufen im Supermarkt", page="234-235",
             instruction="Lesen Sie. Richtig oder falsch? – O'qing. To'g'rimi yoki noto'g'ri?", metadata={"key_source": "Kalitlar S. 12 (Text 1 und Text 2: je 6 R / F)"},
             passages=[{"title": "Text 1: Mein Einkauf im Supermarkt (Familie)", "text": TEXT_1}, {"title": "Text 2: Mein Einkauf fürs Wochenende", "text": TEXT_2}],
             questions=lesen_q),
        base(L, "hoeren", 1, "Hören Text 1: Wir sind im Supermarkt", page="236, 238", instruction=HOEREN_INSTRUCTION, metadata={"audio_label": "A1-10.2"}, audio_file="A1-10.2.mp3",
             transcript=HOEREN_TRANSCRIPT_1, questions=[mc(f"{i}. {q}", o, k) for i, (q, o, k) in enumerate(_H1, start=1)]),
        base(L, "hoeren", 2, "Hören Text 2: Wir sind auf dem Markt", page="237, 239", instruction=HOEREN_INSTRUCTION, metadata={"audio_label": "A1-10.1"}, audio_file="A1-10.1.mp3",
             transcript=HOEREN_TRANSCRIPT_2, questions=[mc(f"{i}. {q}", o, k) for i, (q, o, k) in enumerate(_H2, start=1)]),
        base(L, "schreiben", 1, "Schreiben: Über meinen Einkauf", page="240-241", prompt=SCHREIBEN_PROMPT, task_type="description", audience="Text über Ihren Einkauf. – Xaridingiz haqida matn.",
             ai_instructions=SCHREIBEN_KEY, metadata={"key_source": "Kalitlar S. 240-241 (erkin yozma ish)"}),
        base(L, "sprechen", 1, "Dialoge: Brot und Milch · Eine neue Jacke", page="242-243", topic="Einkaufen", prompt=SPRECHEN_PROMPT, questions=SPRECHEN_QUESTIONS, sample_answer=SPRECHEN_SAMPLE,
             response_type="dialog", min_duration=0, max_duration=RECORDER_CAP_SECONDS, metadata={"key_source": "Buch S. 242-243 (Dialoge werden in Rollen gelesen; keine Einzelantwort)"}),
        base(L, "wortschatz", 1, "Wortschatz Modul 10", page="244-245", words=WORDS, exercises=[], auto_practice=False),
    ]
