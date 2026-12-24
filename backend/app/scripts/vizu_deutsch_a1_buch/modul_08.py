"""Modul 8 — Mein Urlaub in Deutschland — Grammatik: Perfekt (book pages 172-194).

172 cover, 173 Frage des Themas (Was machen die Deutschen im Urlaub?), 174-177 Perfekt (Formel, haben oder sein, Partizip II, trennbar / untrennbar), 178-183 Übungen 1-4
(Präsens → Perfekt), 184-185 Lesen (Mein Urlaub in Spanien + 10 Fragen), 186-187 Hören (A1-8: Meine Reise nach Zermatt, 35 Lücken / 18 Aufgaben), 188-190 Schreiben (Mein Urlaub),
191-192 Sprechen (Dialog: Nach dem Urlaub), 193-194 Wortschatz 1-50.

Keys (Kalitlar p. 8-9): Übung 1-4 je Beispiel 1-2 gegeben, Aufgaben 3-20 / 3-10 (Präsens + haben / sein + Partizip II), Lesen 10 (Kurzantworten: Schlüssel + gleichwertige
Kurzformen), Hören 18, Schreiben / Sprechen (Namuna)."""

from . import RECORDER_CAP_SECONDS, base, exercise, gap, gap_paragraphs, html_table, short, words

L = 8
LESSON_TITLE = "Mein Urlaub in Deutschland"
LESSON_DESCRIPTION = "Thema: Mein Urlaub in Deutschland · Grammatik: Perfekt"
AUDIO = {"vizu-a1buch-l08-hoeren-01": "A1-8.mp3"}
RESOURCE_AUDIO: list[tuple] = []

IMAGES = [
    ("s173_urlaub.webp", "EINFUEHRUNG", "Zwei Fotos: Strand mit Palmen und ein voller Strand mit Sonnenschirmen und deutscher Flagge (Buch, S. 173)", "Frage des Themas „Was machen die Deutschen im Urlaub?“"),
    ("s184_spanien.webp", "LESEN", "Foto einer spanischen Küstenstadt mit Strand und Palmen (Buch, S. 184)", "Bild zum Text „Mein Urlaub in Spanien“."),
    ("s186_zermatt.webp", "HOEREN", "Foto von Zermatt in der Schweiz am Abend mit dem Matterhorn (Buch, S. 186)", "Bild zum Hörtext „Meine Reise nach Zermatt“."),
    ("s188_urlaub_orte.webp", "SCHREIBEN", "Zwei Fotos: eine Bucht mit Strand und Zermatt am Abend (Buch, S. 188)", "Bilder zu „Mein Urlaub (1)“."),
    ("s189_tapas.webp", "SCHREIBEN", "Foto von spanischen Tapas, Oliven und einem Glas Orangensaft vor dem Meer (Buch, S. 189)", "Bild zu „Mein Urlaub (2)“."),
    ("s190_wanderer.webp", "SCHREIBEN", "Foto einer Wanderin mit Rucksack und Sonnenhut, die die Arme in den Sonnenuntergang streckt (Buch, S. 190)", "Bild zu „Mein Urlaub (3)“."),
    ("s191_strand_hut.webp", "SPRECHEN", "Foto von gelben Sonnenschirmen und einem Strohhut am Strand (Buch, S. 191)", "Bild zum Dialog „Nach dem Urlaub“."),
]

# ---------- Grammatik (pp. 174-177) ----------

_PERFEKT = (
    "<p><b>Perfekt</b> – o'tgan ishni aytish uchun. Ko'proq <b>gapirishda</b> ishlatiladi. O'zbekchasi: <b>qildim, bordim, yedim</b> kabi.</p>"
    "<p><b>Formula:</b> haben / sein + … + Partizip II</p>"
    + html_table(["Kim?", "haben / sein", "boshqa so'zlar", "Partizip II"], [["Ich", "<b>habe</b>", "gestern eine Pizza", "<b>gegessen</b>."], ["Er", "<b>ist</b>", "nach Hause", "<b>gekommen</b>."],
                                                                         ["Ich", "<b>habe</b>", "Deutsch", "<b>gelernt</b>."]])
    + html_table(["", "haben", "sein"], [["ich", "habe", "bin"], ["du", "hast", "bist"], ["er/sie/es", "hat", "ist"], ["wir", "haben", "sind"], ["ihr", "habt", "seid"], ["sie/Sie", "haben", "sind"]])
    + "<p><b>Partizip II</b> doim gap <b>oxirida</b> turadi.</p>"
)
_HABEN_SEIN = (
    "<p><b>haben</b> (ko'pchilik fe'llar)</p>"
    "<p><b>Nimani?</b> deb so'rasa bo'ladi: essen → hat gegessen, kaufen → hat gekauft<br><b>sich</b> fe'llari: sich freuen → hat sich gefreut, sich waschen → hat sich gewaschen<br>"
    "<b>-ieren</b> fe'llari: studieren → hat studiert, telefonieren → hat telefoniert<br><b>Tinch holat:</b> arbeiten → hat gearbeitet, schlafen → hat geschlafen</p>"
    "<p><i>Bilmasangiz – avval <b>haben</b> ni sinab ko'ring!</i></p>"
    "<p><b>sein</b> (harakat va o'zgarish)</p>"
    "<p><b>Joydan joyga harakat:</b> gehen → ist gegangen, kommen → ist gekommen, fahren → ist gefahren, fliegen → ist geflogen<br><b>Holat o'zgarishi:</b> aufstehen → ist aufgestanden</p>"
    "<p><i>Bordingizmi, keldingizmi, turdingizmi? → <b>sein</b>.</i></p>"
)
_PARTIZIP = (
    html_table(["Fe'l turi", "Qoida", "Misol"], [["Kuchsiz (regelmäßig)", "<b>ge</b> + o'zak + <b>t</b>", "machen → <b>ge</b>mach<b>t</b><br>lernen → <b>ge</b>lern<b>t</b>"],
                                                  ["Kuchli (unregelmäßig)", "<b>ge</b> + o'zak (ko'pincha o'zgaradi) + <b>en</b>", "sehen → <b>ge</b>seh<b>en</b><br>essen → <b>ge</b>gess<b>en</b>"],
                                                  ["<b>-ieren</b> bilan tugagan", "ge yo'q, oxiri <b>-t</b>", "studieren → studier<b>t</b><br>telefonieren → telefonier<b>t</b>"]])
    + "<p><b>Kuchli fe'llarni yodlab oling:</b> gehen → gegangen, fahren → gefahren, kommen → gekommen.</p>"
)
_TRENNBAR = (
    "<p><b>Ajraladigan (trennbar):</b> old qism + <b>ge</b> + fe'l<br>auf<b>ge</b>standen (aufstehen) · ein<b>ge</b>kauft (einkaufen)</p>"
    "<p>Ajraladigan qo'shimchalar: <b>ab- · an- · auf- · aus- · bei- · ein- · mit- · nach- · vor- · zu- · zurück- · zusammen-</b></p>"
    "<p><b>Ajralmaydigan (untrennbar):</b> <b>ge</b> qo'shilmaydi!<br>besuchen → <b>be</b>sucht · bezahlen → <b>be</b>zahlt · verstehen → <b>ver</b>standen</p>"
    "<p>Old qo'shimchalar: <b>be- · ge- · er- · ver- · zer- · miss- · ent- · emp-</b></p>"
)

_Q = "Schreibe zuerst Präsens, dann Perfekt. – Avval hozirgi, keyin o'tgan zamon."
_INSTR_PERFEKT = "Schreibe zuerst Präsens, dann Perfekt. – Avval hozirgi zamon, keyin o'tgan zamon. Sie = ular. "


def _row(text: str, k1: str, k2: str, k3: str) -> dict:
    """Präsens (gap 1) → Perfekt: haben / sein (gap 2) + Partizip II (gap 3)."""
    return gap(_Q, text, {"1": [k1], "2": [k2], "3": [k3]}, points=3)


_U1 = [
    ("Wir [[1]] oft im Park. (spielen) → Wir [[2]] oft im Park [[3]].", "spielen", "haben", "gespielt"),
    ("Er [[1]] heute Abend Pizza. (kochen) → Er [[2]] heute Abend Pizza [[3]].", "kocht", "hat", "gekocht"),
    ("Ihr [[1]] gern zur Musik. (tanzen) → Ihr [[2]] gern zur Musik [[3]].", "tanzt", "habt", "getanzt"),
    ("Sie [[1]] auf den Bus. (warten) → Sie [[2]] auf den Bus [[3]].", "warten", "haben", "gewartet"),
    ("Ich [[1]] immer auf Fragen. (antworten) → Ich [[2]] immer auf Fragen [[3]].", "antworte", "habe", "geantwortet"),
    ("Du [[1]] viele Fragen. (fragen) → Du [[2]] viele Fragen [[3]].", "fragst", "hast", "gefragt"),
    ("Wir [[1]] unsere Freunde. (besuchen) → Wir [[2]] unsere Freunde [[3]].", "besuchen", "haben", "besucht"),
    ("Er [[1]] Radio. (hören) → Er [[2]] Radio [[3]].", "hört", "hat", "gehört"),
    ("Ihr [[1]] miteinander. (sprechen) → Ihr [[2]] miteinander [[3]].", "sprecht", "habt", "gesprochen"),
    ("Ich [[1]] Brot im Supermarkt. (kaufen) → Ich [[2]] Brot im Supermarkt [[3]].", "kaufe", "habe", "gekauft"),
    ("Du [[1]] jeden Tag Klavier. (üben) → Du [[2]] jeden Tag Klavier [[3]].", "übst", "hast", "geübt"),
    ("Wir [[1]] lange im Garten. (arbeiten) → Wir [[2]] lange im Garten [[3]].", "arbeiten", "haben", "gearbeitet"),
    ("Sie [[1]] viel für die Schule. (lernen) → Sie [[2]] viel für die Schule [[3]].", "lernen", "haben", "gelernt"),
    ("Ich [[1]] jeden Morgen Sport. (machen) → Ich [[2]] jeden Morgen Sport [[3]].", "mache", "habe", "gemacht"),
    ("Er [[1]] gern Fußball. (spielen) → Er [[2]] gern Fußball [[3]].", "spielt", "hat", "gespielt"),
    ("Ihr [[1]] oft am Wochenende. (tanzen) → Ihr [[2]] oft am Wochenende [[3]].", "tanzt", "habt", "getanzt"),
    ("Du [[1]] für das Abendessen. (kochen) → Du [[2]] für das Abendessen [[3]].", "kochst", "hast", "gekocht"),
    ("Wir [[1]] auf den Zug. (warten) → Wir [[2]] auf den Zug [[3]].", "warten", "haben", "gewartet"),
]
_U2 = [
    ("Wir [[1]] das Buch. (lesen) → Wir [[2]] das Buch [[3]].", "lesen", "haben", "gelesen"),
    ("Er [[1]] heute ins Kino. (gehen, sein) → Er [[2]] heute ins Kino [[3]].", "geht", "ist", "gegangen"),
    ("Ihr [[1]] hoch in den Himmel. (fliegen, sein) → Ihr [[2]] hoch in den Himmel [[3]].", "fliegt", "seid", "geflogen"),
    ("Sie [[1]] den Ball. (nehmen) → Sie [[2]] den Ball [[3]].", "nehmen", "haben", "genommen"),
    ("Ich [[1]] den Hund. (finden) → Ich [[2]] den Hund [[3]].", "finde", "habe", "gefunden"),
    ("Du [[1]] spät nach Hause. (kommen, sein) → Du [[2]] spät nach Hause [[3]].", "kommst", "bist", "gekommen"),
    ("Wir [[1]] das Geschenk. (geben) → Wir [[2]] das Geschenk [[3]].", "geben", "haben", "gegeben"),
    ("Er [[1]] die Aufgabe. (vergessen) → Er [[2]] die Aufgabe [[3]].", "vergisst", "hat", "vergessen"),
    ("Ihr [[1]] im Garten. (laufen, sein) → Ihr [[2]] im Garten [[3]].", "lauft", "seid", "gelaufen"),
    ("Sie [[1]] die Stadt. (sehen) → Sie [[2]] die Stadt [[3]].", "sehen", "haben", "gesehen"),
    ("Ich [[1]] meine Schlüssel. (verlieren) → Ich [[2]] meine Schlüssel [[3]].", "verliere", "habe", "verloren"),
    ("Du [[1]] heute Abend Pizza. (essen) → Du [[2]] heute Abend Pizza [[3]].", "isst", "hast", "gegessen"),
    ("Wir [[1]] viel im Urlaub. (fahren, sein) → Wir [[2]] viel im Urlaub [[3]].", "fahren", "sind", "gefahren"),
    ("Er [[1]] nach Hause. (gehen, sein) → Er [[2]] nach Hause [[3]].", "geht", "ist", "gegangen"),
    ("Ich [[1]] die Zeitung. (lesen) → Ich [[2]] die Zeitung [[3]].", "lese", "habe", "gelesen"),
    ("Ihr [[1]] den Ball. (werfen) → Ihr [[2]] den Ball [[3]].", "werft", "habt", "geworfen"),
    ("Sie [[1]] auf die Idee. (kommen, sein) → Sie [[2]] auf die Idee [[3]].", "kommen", "sind", "gekommen"),
    ("Du [[1]] das Lied. (singen) → Du [[2]] das Lied [[3]].", "singst", "hast", "gesungen"),
]
_U3 = [
    ("Wir [[1]] die Tür zu. (zumachen) → Wir [[2]] die Tür [[3]].", "machen", "haben", "zugemacht"),
    ("Er [[1]] das Geschenk mit. (mitbringen) → Er [[2]] das Geschenk [[3]].", "bringt", "hat", "mitgebracht"),
    ("Ihr [[1]] früh am Morgen auf. (aufstehen, sein) → Ihr [[2]] früh [[3]].", "steht", "seid", "aufgestanden"),
    ("Sie (u, ayol) [[1]] mich heute an. (anrufen) → Sie [[2]] mich [[3]].", "ruft", "hat", "angerufen"),
    ("Ich [[1]] die Wohnung auf. (aufräumen) → Ich [[2]] die Wohnung [[3]].", "räume", "habe", "aufgeräumt"),
    ("Du [[1]] Lebensmittel ein. (einkaufen) → Du [[2]] Lebensmittel [[3]].", "kaufst", "hast", "eingekauft"),
    ("Wir [[1]] zusammen im Projekt mit. (mitmachen) → Wir [[2]] im Projekt [[3]].", "machen", "haben", "mitgemacht"),
    ("Er [[1]] aufmerksam zu. (zuhören) → Er [[2]] aufmerksam [[3]].", "hört", "hat", "zugehört"),
]
_U4 = [
    ("Wir [[1]] unsere Freunde. (besuchen) → Wir [[2]] unsere Freunde [[3]].", "besuchen", "haben", "besucht"),
    ("Er [[1]] die Rechnung. (bezahlen) → Er [[2]] die Rechnung [[3]].", "bezahlt", "hat", "bezahlt"),
    ("Ihr [[1]] den Plan. (erklären) → Ihr [[2]] den Plan [[3]].", "erklärt", "habt", "erklärt"),
    ("Sie (u, ayol) [[1]] die Regeln. (wiederholen) → Sie [[2]] die Regeln [[3]].", "wiederholt", "hat", "wiederholt"),
    ("Ich [[1]] ein Paket. (bekommen) → Ich [[2]] ein Paket [[3]].", "bekomme", "habe", "bekommen"),
    ("Du [[1]] den Schlüssel. (verlieren) → Du [[2]] den Schlüssel [[3]].", "verlierst", "hast", "verloren"),
    ("Wir [[1]] eine tolle Erfahrung. (erleben) → Wir [[2]] eine tolle Erfahrung [[3]].", "erleben", "haben", "erlebt"),
    ("Er [[1]] ein neues Museum. (entdecken) → Er [[2]] ein neues Museum [[3]].", "entdeckt", "hat", "entdeckt"),
]
_STARK_BANK = "gelesen · gegangen · geflogen · genommen · gefunden · gekommen · gegeben · vergessen · gelaufen · gesehen · verloren · gegessen · gefahren · geworfen · gesungen"


def _set(title: str, rows: list[tuple], instruction: str) -> dict:
    return exercise(title, [_row(*r) for r in rows], instruction=instruction)


# ---------- Lesen (pp. 184-185) ----------

TEXT_SPANIEN = (
    "Letzten Sommer bin ich nach Spanien gereist. Ich habe in einem Hotel am Strand gewohnt. Das Wetter war sehr schön und warm.\n"
    "Ich habe jeden Tag im Meer gebadet und habe viel Sonne getankt. Manchmal habe ich auch Volleyball am Strand gespielt.\n"
    "Ich habe Tapas gegessen und habe spanische Paella probiert. Jeden Abend bin ich spazieren gegangen und habe schöne Fotos gemacht. "
    "Ich habe viele nette Leute getroffen und wir haben zusammen gelacht.\n"
    "Ich habe auch eine Stadtbesichtigung gemacht. Ich habe viele interessante Gebäude gesehen und habe Souvenirs gekauft. "
    "Außerdem habe ich ein Museum besucht und habe viel über die Geschichte Spaniens gelernt.\n"
    "Mein Urlaub hat mir sehr gut gefallen. Ich habe mich entspannt und habe viel Spaß gehabt. Ich habe neue Freunde gefunden und ich habe schöne Erinnerungen gesammelt."
)
_LESEN_Q = [
    ("Wohin bist du letzten Sommer gereist?", ["Ich bin nach Spanien gereist.", "Nach Spanien", "Spanien", "Ich bin letzten Sommer nach Spanien gereist.", "Ich bin nach Spanien gereist"]),
    ("Wo hast du gewohnt?", ["Ich habe in einem Hotel am Strand gewohnt.", "In einem Hotel am Strand", "In einem Hotel", "Ich habe in einem Hotel gewohnt.", "Am Strand", "Im Hotel am Strand"]),
    ("Wie war das Wetter?", ["Das Wetter war sehr schön und warm.", "Sehr schön und warm", "Schön und warm", "Das Wetter war schön und warm.", "Es war sehr schön und warm.", "Das Wetter war sehr schön."]),
    ("Was hast du jeden Tag gemacht?", ["Ich habe im Meer gebadet und viel Sonne getankt.", "Ich habe im Meer gebadet", "Ich habe jeden Tag im Meer gebadet und viel Sonne getankt.",
                                         "Ich habe jeden Tag im Meer gebadet und habe viel Sonne getankt.", "Ich habe im Meer gebadet und habe viel Sonne getankt.", "Im Meer gebadet"]),
    ("Hast du am Strand gespielt?", ["Ja, ich habe manchmal Volleyball am Strand gespielt.", "Ja", "Ja, ich habe Volleyball gespielt.", "Ja, ich habe manchmal Volleyball gespielt.",
                                     "Ja, ich habe Volleyball am Strand gespielt.", "Ja, manchmal", "Ich habe manchmal Volleyball am Strand gespielt."]),
    ("Was hast du gegessen?", ["Ich habe Tapas gegessen und Paella probiert.", "Tapas und Paella", "Ich habe Tapas gegessen und habe Paella probiert.", "Ich habe Tapas und Paella gegessen.",
                               "Ich habe Tapas gegessen und spanische Paella probiert.", "Ich habe Tapas gegessen und habe spanische Paella probiert.", "Tapas"]),
    ("Was hast du abends gemacht?", ["Ich bin spazieren gegangen und habe Fotos gemacht.", "Ich bin spazieren gegangen und habe schöne Fotos gemacht.",
                                     "Ich bin jeden Abend spazieren gegangen und habe schöne Fotos gemacht.", "Ich bin spazieren gegangen.", "Spazieren gegangen"]),
    ("Hast du neue Leute getroffen?", ["Ja, ich habe viele nette Leute getroffen.", "Ja", "Ja, ich habe neue Leute getroffen.", "Ja, ich habe nette Leute getroffen.",
                                       "Ja, ich habe viele neue Leute getroffen.", "Ja, ich habe viele nette Leute getroffen und wir haben zusammen gelacht."]),
    ("Hast du Souvenirs gekauft?", ["Ja, ich habe Souvenirs gekauft.", "Ja", "Ja, ich habe viele Souvenirs gekauft."]),
    ("Hat dir dein Urlaub gefallen?", ["Ja, mein Urlaub hat mir sehr gut gefallen.", "Ja", "Ja, er hat mir sehr gut gefallen.", "Ja, mein Urlaub hat mir gut gefallen.",
                                       "Ja, der Urlaub hat mir sehr gut gefallen.", "Ja, es hat mir sehr gut gefallen."]),
]

# ---------- Hören (pp. 186-187; audio A1-8) ----------

_HOEREN_TEXT = (
    "Vor einem Monat wollte ich nach Island reisen, aber ich [[1]] (sein) zuerst in die Schweiz [[2]] (fliegen). Ich [[3]] (sein) nach Zermatt [[4]] (fahren), weil ich die Berge sehen wollte. "
    "Zermatt ist eine kleine Stadt in den Alpen.\n"
    "Ich [[5]] (haben) in einem Hotel in der Nähe des Matterhorns [[6]] (übernachten). Das Hotel [[7]] (haben) mir sehr gut [[8]] (gefallen). "
    "Ich [[9]] (sein) jeden Tag in der Natur spazieren [[10]] (gehen) und [[11]] (haben) die schöne Landschaft [[12]] (bewundern).\n"
    "Ich [[13]] (haben) viele Fotos [[14]] (machen). Ich [[15]] (haben) ein paar Wanderungen [[16]] (machen) und [[17]] (haben) frische Bergluft [[18]] (genießen). "
    "Ich [[19]] (haben) auch Schokolade und Käse [[20]] (probieren).\n"
    "Ich [[21]] (haben) neue Leute [[22]] (treffen) und wir [[23]] (haben) zusammen [[24]] (lachen). Ich [[25]] (haben) Souvenirs [[26]] (kaufen), zum Beispiel kleine Schokoladen und Postkarten.\n"
    "Meine Reise [[27]] (haben) mir sehr gut [[28]] (gefallen). Ich [[29]] (haben) mich [[30]] (entspannen) und [[31]] (haben) viele schöne Erinnerungen [[32]] (sammeln). "
    "Zermatt in der Schweiz [[33]] (sein) ein wunderbarer Ort, und ich [[34]] (möchten) dort wieder [[35]] (hinfahren)."
)
_HOEREN_KEY = ["bin", "geflogen", "bin", "gefahren", "habe", "übernachtet", "hat", "gefallen", "bin", "gegangen", "habe", "bewundert", "habe", "gemacht", "habe", "gemacht", "habe", "genossen",
               "habe", "probiert", "habe", "getroffen", "haben", "gelacht", "habe", "gekauft", "hat", "gefallen", "habe", "entspannt", "habe", "gesammelt", "ist", "möchte", "hinfahren"]
HOEREN_INSTRUCTION = (
    "Höre den Text und ergänze das Perfekt. – Tinglang va to'ldiring. Hörtipp: avval haben / sein, oxirida Partizip II: Ich habe gelacht. "
    "Meine Reise nach Zermatt in der Schweiz (1) und (2)."
)
HOEREN_TRANSCRIPT = (
    "Meine Reise nach Zermatt in der Schweiz.\nFrau: Vor einem Monat wollte ich nach Island reisen, aber ich bin zuerst in die Schweiz geflogen.\n"
    "Frau: Ich bin nach Zermatt gefahren, weil ich die Berge sehen wollte.\nFrau: Zermatt ist eine kleine Stadt in den Alpen.\n"
    "Frau: Ich habe in einem Hotel in der Nähe des Matterhorns übernachtet.\nFrau: Das Hotel hat mir sehr gut gefallen.\n"
    "Frau: Ich bin jeden Tag in der Natur spazieren gegangen und habe die schöne Landschaft bewundert.\nFrau: Ich habe viele Fotos gemacht.\n"
    "Frau: Ich habe ein paar Wanderungen gemacht und habe frische Bergluft genossen.\nFrau: Ich habe auch Schokolade und Käse probiert.\n"
    "Frau: Ich habe neue Leute getroffen und wir haben zusammen gelacht.\nFrau: Ich habe Souvenirs gekauft, zum Beispiel kleine Schokoladen und Postkarten.\n"
    "Frau: Meine Reise hat mir sehr gut gefallen.\nFrau: Ich habe mich entspannt und habe viele schöne Erinnerungen gesammelt.\n"
    "Frau: Zermatt in der Schweiz ist ein wunderbarer Ort und ich möchte dort wieder hinfahren."
)

# ---------- Schreiben (pp. 188-190) / Sprechen (pp. 191-192) ----------

SCHREIBEN_PROMPT = (
    "Schreibe über deinen Urlaub. – Ta'tilingiz haqida yozing.\n\n"
    "1. Wohin bist du gereist? – Qayerga bordingiz? Mamlakat, shahar, plyaj, tog' yoki shahar markazi.\nMisol: Ich bin nach Spanien gefahren.\n\n"
    "2. Wann war dein Urlaub? – Ta'til qachon bo'lgan? Oy yoki fasl.\nMisol: Letzten Sommer habe ich Urlaub gemacht.\n\n"
    "3. Wo hast du gewohnt? – Qayerda qoldingiz? Mehmonxona, kvartira, uyingiz, lager.\nMisol: Ich habe in einem Hotel gewohnt.\n\n"
    "4. Mit wem warst du? – Kim bilan bo'ldingiz? Oila, do'stlar, yolg'iz.\nMisol: Ich bin mit meiner Familie gereist.\n\n"
    "5. Was hast du gemacht? – Nimalar qilgansiz? Cho'milish, sayr, sport, muzeyga borish, suratga olish.\nMisol: Ich habe am Strand gebadet und viele Fotos gemacht.\n\n"
    "6. Was hast du gegessen und getrunken? – Nimalar yedingiz va ichdingiz? Mahalliy taomlar, ichimliklar.\nMisol: Ich habe Tapas gegessen und Kaffee getrunken.\n\n"
    "7. Was hat dir besonders gefallen? – Eng yoqqan narsa nima? Manzaralar, odamlar, muhit, sport.\nMisol: Die Landschaft hat mir sehr gut gefallen.\n\n"
    "8. Hast du Souvenirs gekauft? – Sovg'alar sotib oldingizmi? Agar olgan bo'lsangiz, nima.\nMisol: Ich habe Postkarten und kleine Geschenke gekauft.\n\n"
    "9. Wie hast du dich gefühlt? – O'zingizni qanday his qildingiz? Dam olish, baxtli, hayajonli.\nMisol: Ich habe mich entspannt und hatte viel Spaß.\n\n"
    "10. Möchtest du wieder dorthin fahren? – Qaytishni xohlaysizmi?\nMisol: Ich möchte nächstes Jahr wieder dorthin fahren."
)
SCHREIBEN_KEY = "Kalitlar S. 188-190: erkin javob (namuna gaplar sahifada). Bewerte Perfekt (haben / sein + Partizip II), Satzstellung, 5-10 Sätze."
_DIALOG1 = (
    "Lehrer: Hallo, Lisa! Wie war dein Urlaub?\nStudentin: Hallo, Herr Müller! Mein Urlaub war sehr schön.\nLehrer: Wohin bist du gereist?\nStudentin: Ich bin nach Spanien gereist.\n"
    "Lehrer: Wo hast du gewohnt?\nStudentin: Ich habe in einem Hotel am Strand gewohnt.\nLehrer: Mit wem bist du gereist?\nStudentin: Ich bin mit meiner Familie gereist.\n"
    "Lehrer: Was hast du gemacht?\nStudentin: Ich habe am Strand gebadet, ich habe Tapas gegessen und ich habe viele Fotos gemacht."
)
_DIALOG2 = (
    "Lehrer: Hast du neue Leute getroffen?\nStudentin: Ja, ich habe neue Freunde getroffen.\nLehrer: Welche Städte oder Orte hast du besucht?\n"
    "Studentin: Ich habe Barcelona besucht und ich habe den Park Güell gesehen.\nLehrer: Hast du etwas Besonderes gemacht?\n"
    "Studentin: Ja, ich habe eine Bootsfahrt gemacht und ich habe Souvenirs gekauft.\nLehrer: Hat dir dein Urlaub gefallen?\n"
    "Studentin: Ja, sehr! Ich habe mich entspannt und ich habe viel Spaß gehabt.\nLehrer: Was hast du gegessen und getrunken?\nStudentin: Ich habe Paella gegessen und ich habe Saft getrunken.\n"
    "Lehrer: Möchtest du wieder dorthin reisen?\nStudentin: Ja, ich möchte nächstes Jahr wieder nach Spanien reisen."
)
_SPRECHEN = ["Wie war dein Urlaub?", "Wohin bist du gereist?", "Wo hast du gewohnt?", "Mit wem bist du gereist?", "Was hast du gemacht?", "Hast du neue Leute getroffen?",
             "Welche Städte oder Orte hast du besucht?", "Hast du etwas Besonderes gemacht?", "Hat dir dein Urlaub gefallen?", "Was hast du gegessen und getrunken?",
             "Möchtest du wieder dorthin reisen?"]
SPRECHEN_PROMPT = (
    "Lest den Dialog zu zweit und sprecht über euren Urlaub. – Dialogni juft bo'lib o'qing, so'ng o'z ta'tilingiz haqida o'z javoblaringiz bilan gapiring.\n"
    "Tipp: Wohin? → nach Spanien. Wo? → in einem Hotel. Hast du …? → Ja, ich habe …\n\n"
    f"Dialog: Nach dem Urlaub (1)\n{_DIALOG1}\n\nDialog: Nach dem Urlaub (2)\n{_DIALOG2}"
)
SPRECHEN_SAMPLE = "Mein Urlaub war sehr schön. " + " ".join(l.removeprefix("Studentin: ") for l in (_DIALOG1 + "\n" + _DIALOG2).split("\n") if l.startswith("Studentin: "))

# ---------- Wortschatz (pp. 193-194) ----------

WORDS = (
    words([("der", "Urlaub", "ta'til"), ("reisen", "sayohat qilmoq"), ("reisen nach", "...ga sayohat qilmoq"), ("letzten Sommer", "o'tgan yozda"), ("wohnen", "yashamoq, qolmoq"),
           ("das", "Hotel", "mehmonxona"), ("am Strand", "plyajda"), ("das", "Wetter", "ob-havo"), ("schön", "chiroyli, yaxshi"), ("warm", "issiq"), ("baden", "cho'milmoq"),
           ("Sonne tanken", "quyoshda toblanmoq"), ("Volleyball spielen", "voleybol o'ynamoq"), ("essen", "yemoq"), ("die", "Tapas", "tapas (ispan taomi)"),
           ("die", "Paella", "paelya (ispan taomi)"), ("abends", "kechqurun"), ("spazieren gehen", "sayr qilmoq"), ("Fotos machen", "suratga olmoq"), ("nette Leute", "yoqimli odamlar"),
           ("lachen", "kulmoq"), ("die", "Stadtbesichtigung", "shahar bo'ylab ekskursiya"), ("interessant", "qiziqarli"), ("die", "Gebäude", "binolar"),
           ("Souvenirs kaufen", "sovg'a sotib olmoq")], "Wörter 1–25 (S. 193)")
    + words([("das", "Museum", "muzey"), ("die", "Geschichte", "tarix"), ("gefallen", "yoqmoq"), ("sich entspannen", "dam olmoq"), ("Spaß haben", "zavqlanmoq"),
             ("neue Freunde finden", "yangi do'stlar topmoq"), ("Erinnerungen sammeln", "xotiralar to'plamoq"), ("die", "Alpen", "Alp tog'lari"), ("das", "Matterhorn", "Matterhorn tog'i"),
             ("die", "Natur", "tabiat"), ("bewundern", "hayratlanib tomosha qilmoq"), ("die", "Wanderung", "piyoda sayr"), ("die frische Luft", "toza havo"),
             ("Schokolade probieren", "shokolad tatib ko'rmoq"), ("Käse probieren", "pishloq tatib ko'rmoq"), ("zusammen lachen", "birga kulmoq"), ("hinfahren", "(o'sha joyga) bormoq"),
             ("möchten", "xohlamoq, istamoq"), ("zuerst", "avval"), ("weiterreisen", "sayohatni davom ettirmoq"), ("klein", "kichik"), ("überall", "hamma joyda"), ("die", "Stadt", "shahar"),
             ("sehr gut", "juda yaxshi"), ("besonders", "ayniqsa, maxsus")], "Wörter 26–50 (S. 194)")
)


def items() -> list[dict]:
    return [
        base(L, "frage", 1, "Frage des Themas: Was machen die Deutschen im Urlaub?", page=173,
             prompt="Was machen die Deutschen im Urlaub? – Nemislar ta'tilda nima qilishadi?",
             questions=["Reisen: Viele Deutsche reisen gern. – Ko'p nemislar sayohatni yoqtiradi.", "Am Strand: Sie liegen in der Sonne und baden. – Ular quyoshda yotib, cho'milishadi.",
                        "In den Bergen: Sie wandern in den Bergen. – Ular tog'da piyoda yurishadi.", "Städte: Sie besuchen Städte und machen Fotos. – Ular shaharlarni ko'rib, suratga olishadi."],
             min_duration=0, max_duration=RECORDER_CAP_SECONDS, metadata={"key_source": "Buch S. 173 (Fragen ohne Kalitlar-Schlüssel: freie Antwort)"}),
        base(L, "grammatik", 1, "Grammatik: Perfekt", page="174-183",
             rules=[
                 {"title": "Perfekt nima?", "html": _PERFEKT},
                 {"title": "haben oder sein?", "html": _HABEN_SEIN},
                 {"title": "Partizip II: kuchsiz, kuchli, -ieren", "html": _PARTIZIP},
                 {"title": "Ajraladigan va ajralmaydigan fe'llar", "html": _TRENNBAR},
             ],
             exercises=[
                 _set("Übung 1 (3–10)", _U1[:8], _INSTR_PERFEKT + "Namuna: Ich lerne jeden Tag Deutsch. → Ich habe Deutsch gelernt. · Du arbeitest jeden Morgen im Büro. → Du hast im Büro gearbeitet."),
                 _set("Übung 1 (11–20)", _U1[8:], _INSTR_PERFEKT + "Namuna: Wir lachen oft. → Wir haben oft gelacht. (schreiben → geschrieben)"),
                 _set("Übung 2: starke Verben (3–10)", _U2[:8], _INSTR_PERFEKT + "Ko'pchiligi kuchli fe'llar. Namuna: Ich sehe heute Morgen viel. → Ich habe viel gesehen. · Du fährst nach Berlin. → Du bist nach Berlin gefahren. "
                                                                                  f"Partizip II: {_STARK_BANK}"),
                 _set("Übung 2: starke Verben (11–20)", _U2[8:], _INSTR_PERFEKT + f"Partizip II: {_STARK_BANK}"),
                 _set("Übung 3: trennbare Verben", _U3, _INSTR_PERFEKT + "Ajraladigan fe'llar. Namuna: Ich kaufe im Supermarkt ein. → Ich habe im Supermarkt eingekauft. · Wir machen das Fenster auf. → Wir haben das Fenster aufgemacht."),
                 _set("Übung 4: untrennbare Verben", _U4, _INSTR_PERFEKT + "Ajralmaydigan fe'llar: ge yo'q. Namuna: Ich verstehe die Aufgabe. → Ich habe die Aufgabe verstanden. · Wir erzählen eine Geschichte. → Wir haben eine Geschichte erzählt. "
                                                                          "Präfix: be- · ge- · er- · ver- · zer- · miss- · ent- · emp-"),
             ]),
        base(L, "lesen", 1, "Lesen: Mein Urlaub in Spanien", page="184-185", instruction="Lies den Text. Beantworte die Fragen. – Matnni o'qing va savollarga javob bering.",
             metadata={"key_source": "Kalitlar S. 184-185 (Schlüssel + gleichwertige Kurzformen)"}, passages=[{"title": "Mein Urlaub in Spanien", "text": TEXT_SPANIEN}],
             questions=[short(q, a, max_length=250) for q, a in _LESEN_Q]),
        base(L, "hoeren", 1, "Hören: Meine Reise nach Zermatt", page="186-187", instruction=HOEREN_INSTRUCTION, metadata={"audio_label": "A1-8"}, audio_file="A1-8.mp3",
             transcript=HOEREN_TRANSCRIPT, questions=gap_paragraphs("Höre den Text und ergänze das Perfekt.", _HOEREN_TEXT, {str(i + 1): [w] for i, w in enumerate(_HOEREN_KEY)})),
        base(L, "schreiben", 1, "Schreiben: Mein Urlaub", page="188-190", prompt=SCHREIBEN_PROMPT, task_type="description", audience="Mein Urlaub. – Mening ta'tilim.",
             ai_instructions=SCHREIBEN_KEY, metadata={"key_source": "Kalitlar S. 188-190 (erkin yozma ish)"}),
        base(L, "sprechen", 1, "Dialog: Nach dem Urlaub", page="191-192", topic="Dialog: Nach dem Urlaub", prompt=SPRECHEN_PROMPT, questions=_SPRECHEN, sample_answer=SPRECHEN_SAMPLE,
             response_type="dialog", min_duration=0, max_duration=RECORDER_CAP_SECONDS, metadata={"key_source": "Kalitlar S. 191-192 (Dialog lesen und mit eigenen Antworten wiederholen)"}),
        base(L, "wortschatz", 1, "Wortschatz Modul 8", page="193-194", words=WORDS, exercises=[], auto_practice=False),
    ]
