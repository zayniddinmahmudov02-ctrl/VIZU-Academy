"""Modul 9 — Meine Reise nach Deutschland — Grammatik: Lokalangaben (book pages 195-217).

195 cover, 196 Frage des Themas (Wie ist der Tourismus in Deutschland?), 197 Lesen: Tourismus in Deutschland (ohne Fragen), 198-201 Wohin? (nach, in, zu, auf) / Wo? (in, bei, auf, an,
von ... aus), 202-204 Aufgaben 1-30, 205-207 Lesen (Brief 1 Max, Brief 2 Paul, Brief 3 Lisa; je 5 Richtig / Falsch), 208-209 Hören (A1-9: Reise der Freunde, 16 Lücken),
210-212 Schreiben (Brief über die Reise), 213-215 Sprechen (Fragen, Beispiel, Tarjima), 216-217 Wortschatz 1-50.

Keys (Kalitlar p. 10-11): Aufgaben 1-30 (Buchstabe + Präposition), Lesen 15 (R / F), Hören 16, Schreiben / Sprechen (erkin javob / Namuna)."""

from . import RECORDER_CAP_SECONDS, base, exercise, gap_paragraphs, html_table, mc, tf, words
from . import wiederholung as wdh

L = 9
LESSON_TITLE = "Meine Reise nach Deutschland"
LESSON_DESCRIPTION = "Thema: Meine Reise nach Deutschland · Grammatik: Lokalangaben"
AUDIO = {"vizu-a1buch-l09-hoeren-01": "A1-9.mp3"}
RESOURCE_AUDIO = wdh.audio_resources(3)  # Wiederholung 3 (book pp. 218-224): audio A1-T3

IMAGES = [
    ("s196_tourismus.webp", "EINFUEHRUNG", "Zwei Bilder: Schloss Neuschwanstein vor Bergen und eine Kirche an einem Bergsee (Buch, S. 196)", "Frage des Themas „Wie ist der Tourismus in Deutschland?“"),
    ("s205_kolosseum.webp", "LESEN", "Zeichnung des Kolosseums in Rom mit Pizza (Buch, S. 205)", "Bild zu Brief 1 – Max (Italien)."),
    ("s207_istanbul.webp", "LESEN", "Zeichnung von Istanbul mit Brücke, Moschee und türkischer Flagge (Buch, S. 207)", "Bild zu Brief 3 – Lisa (Türkei)."),
    ("s208_max_lisa.webp", "HOEREN", "Zwei Zeichnungen: Kolosseum mit italienischer Flagge und Pasta; Istanbul mit Moschee, Brücke und Teeglas (Buch, S. 208)", "Bilder zu Max und Lisa."),
    ("s209_schweiz.webp", "HOEREN", "Zeichnung der Schweiz: Berge, See, Holzhaus und Schweizer Flagge (Buch, S. 209)", "Bild zu Paul (Schweiz)."),
    ("s212_reise.webp", "SCHREIBEN", "Zeichnung von Koffer, Kamera, Hut und Landkarte vor einer Stadtansicht (Buch, S. 212)", "Bild zum Brief „Meine Reise“."),
    ("s214_italien.webp", "SPRECHEN", "Zeichnung vom Kolosseum mit italienischer Flagge, Koffer, Kamera, Hut und Landkarte (Buch, S. 214)", "Bild zum Beispiel „Meine Reise erzählen“."),
]

# ---------- Grammatik (pp. 198-201) ----------

_WOHIN1 = (
    "<p><b>Wohin?</b> = Qayerga?</p>"
    "<p><b>1. nach + shahar / davlat (artiklsiz)</b><br><b>nach</b> Deutschland – Germaniyaga<br><b>nach</b> Usbekistan – O'zbekistonga<br><b>nach</b> Berlin – Berlinga<br>"
    "<b>nach Hause</b> – uyga (maxsus holat)<br><i>Ich fahre <b>nach</b> Berlin.</i></p>"
    "<p><b>2. in + Akkusativ (ichiga kirish)</b><br><b>in die</b> Schule – maktabga<br><b>in die</b> Stadt – shaharga<br><b>in den</b> Park – parkka<br><b>ins</b> Kino (in das) – kinoga<br>"
    "<b>ins</b> Krankenhaus – kasalxonaga<br><b>in die</b> Türkei – Turkiyaga<br><b>in die</b> Schweiz – Shveytsariyaga<br><b>in den</b> Iran – Eronga<br>"
    "<i>der → <b>in den</b>, die → <b>in die</b>, das → <b>ins</b></i></p>"
)
_WOHIN2 = (
    "<p><b>3. zu + Dativ (odamga, ishga, maqsadga)</b><br><b>zur</b> Arbeit – ishga<br><b>zum</b> Arzt – shifokorga<br><b>zur</b> Schule – maktabga<br><b>zum</b> Freund – do'stimnikiga<br>"
    "<b>zur</b> Party – bazmga<br><i>zu + der = <b>zur</b>, zu + dem = <b>zum</b></i></p>"
    "<p><b>4. auf + Akkusativ (tadbir, ochiq joy)</b><br><b>auf den</b> Markt – bozorga<br><b>auf die</b> Party – bazmga<br><b>aufs</b> Konzert (auf das) – konsertga<br><b>auf die</b> Messe – ko'rgazmaga<br>"
    "<i>Ich gehe <b>auf den</b> Markt.</i></p>"
)
_WO1 = (
    "<p><b>Wo?</b> = Qayerda?</p>"
    "<p><b>1. in + Dativ (ichida)</b><br><b>in der</b> Schule – maktabda<br><b>in der</b> Küche – oshxonada<br><b>in der</b> Stadt – shaharda<br><b>in</b> Deutschland – Germaniyada (artiklsiz)<br>"
    "<b>in der</b> Türkei, <b>in der</b> Schweiz (artiklli)<br><i>der/das → <b>im</b>, die → <b>in der</b></i></p>"
    "<p><b>2. bei + Dativ (yonida, huzurida)</b><br><b>bei der</b> Arbeit – ishda<br><b>beim</b> Arzt – shifokor huzurida<br><b>bei</b> meiner Mutter – onamnikida<br><b>beim</b> Freund – do'stimnikida<br>"
    "<b>zu Hause</b> – uyda (maxsus holat!)<br><i><b>nach Hause</b> = uyga, <b>zu Hause</b> = uyda</i></p>"
)
_WO2 = (
    "<p><b>3. auf + Dativ (ustida, ochiq joyda)</b><br><b>auf der</b> Straße – ko'chada<br><b>auf dem</b> Markt – bozorda<br><b>auf der</b> Party – ziyofatda<br><b>auf der</b> Arbeit (ba'zan ishlatiladi)</p>"
    "<p><b>4. an + Dativ (yonida, chetida)</b><br><b>am</b> Fenster – deraza yonida<br><b>an der</b> Wand – devorda<br><b>am</b> Meer – dengiz bo'yida<br><b>an der</b> Grenze – chegarada</p>"
    "<p><b>5. von … aus (biror joydan turib)</b><br><b>von</b> zu Hause <b>aus</b> – uydan turib<br><b>von</b> hier <b>aus</b> – shu yerdan</p>"
)
_ESLAB = (
    html_table(["Wohin? (qayerga)", "Wo? (qayerda)"], [["in die Schule", "in der Schule"], ["auf den Markt", "auf dem Markt"], ["ans Meer", "am Meer"], ["zum Arzt", "beim Arzt"],
                                                       ["nach Hause", "zu Hause"]])
    + "<p><b>Wohin?</b> → harakat. <b>Wo?</b> → turgan joy.</p>"
)

_G = [
    ("Ich bin ___ Schule.", ["in die", "in der", "zur"], "B"), ("Ich gehe ___ Schule.", ["in der", "zur", "bei der"], "B"), ("Er ist ___ Arbeit.", ["in die", "bei der", "zur"], "B"),
    ("Wir gehen ___ Arbeit.", ["bei der", "zur", "in der"], "B"), ("Sie lebt ___ Deutschland.", ["nach", "in", "zu"], "B"), ("Er fährt ___ Deutschland.", ["zu", "in", "nach"], "C"),
    ("Das Buch liegt ___ Tisch.", ["auf den", "auf dem", "in dem"], "B"), ("Ich lege das Buch ___ Tisch.", ["auf dem", "auf den", "in den"], "B"),
    ("Die Kinder sind ___ Park.", ["in dem", "in den", "zu dem"], "A"), ("Die Kinder gehen ___ Park.", ["in dem", "bei dem", "in den"], "C"),
    ("Meine Mutter ist ___ Küche.", ["in die", "in der", "zur"], "B"), ("Meine Mutter geht ___ Küche.", ["in der", "bei der", "in die"], "C"),
    ("Wir sind ___ Markt.", ["auf dem", "auf den", "in den"], "A"), ("Wir gehen ___ Markt.", ["auf dem", "auf den", "bei dem"], "B"),
    ("Er ist ___ Arzt.", ["beim", "zum", "bei den"], "A"), ("Er geht ___ Arzt.", ["beim", "zum", "bei dem"], "B"),
    ("Sie sind ___ Party.", ["auf der", "auf die", "zur"], "A"), ("Sie gehen ___ Party.", ["auf der", "bei der", "auf die"], "C"),
    ("Ich bin ___ Hause.", ["in", "nach", "zu"], "C"), ("Ich gehe ___ Hause.", ["zu", "nach", "in"], "B"),
    ("Das Bild hängt ___ Wand.", ["an der", "an die", "auf der"], "A"), ("Ich hänge das Bild ___ Wand.", ["an der", "auf die", "an die"], "C"),
    ("Wir sind ___ Schweiz.", ["in die", "in der", "nach"], "B"), ("Wir fahren ___ Schweiz.", ["nach", "in der", "in die"], "C"),
    ("Er ist ___ Meer.", ["am", "an das", "ans"], "A"), ("Wir fahren ___ Meer.", ["am", "an der", "ans"], "C"),
    ("Sie arbeitet ___ Hause aus.", ["von zu", "von dem", "bei"], "A"), ("Er sitzt ___ Fenster.", ["ans", "am", "in das"], "B"),
    ("Ich gehe ___ Kino.", ["im", "ins", "in dem"], "B"), ("Wir sind ___ Kino.", ["im", "ins", "zum"], "A"),
]
_G_INSTR = "Wählen Sie die richtige Präposition und ergänzen Sie die Sätze. – To'g'risini tanlang."


def _gset(title: str, a: int, b: int, instruction: str) -> dict:
    return exercise(title, [mc(f"{i + 1}. {q}", o, k) for i, (q, o, k) in enumerate(_G[a:b], start=a)], instruction=instruction)


# ---------- Lesen (pp. 197, 205-207) ----------

TEXT_TOURISMUS = (
    "Gute Infrastruktur: Hotels, Restaurants und öffentliche Verkehrsmittel sind modern und zuverlässig. – Mehmonxona, restoran va jamoat transporti zamonaviy va ishonchli.\n"
    "Wirtschaftlicher Beitrag: Der Tourismus schafft viele Arbeitsplätze und ist ein wichtiger Teil der deutschen Wirtschaft. – Turizm ko'p ish o'rni yaratadi va iqtisodiyotning muhim qismidir.\n"
    "Sicher und gastfreundlich: Deutschland ist ein sicheres Land mit freundlichen Menschen und hoher Servicequalität. – Germaniya – xavfsiz va mehmondo'st mamlakat, xizmat sifati yuqori."
)
TEXT_BRIEF_MAX = (
    "Lieber Tom,\nwie geht es dir? Ich hoffe, es geht dir gut. Mir geht es sehr gut.\nIch bin jetzt in Italien, in Rom. Die Stadt ist sehr alt und schön. Ich wohne in einem kleinen Hotel im Zentrum. "
    "Jeden Tag gehe ich durch die Stadt spazieren.\nIch besuche Museen und alte Gebäude. Das Kolosseum gefällt mir sehr. Ich esse Pizza und Pasta und trinke Kaffee. Das Essen ist lecker. "
    "Am Abend sitze ich in einem Café und höre Musik. Das Wetter ist warm und sonnig. Die Reise macht mir viel Spaß.\nViele Grüße\nMax"
)
TEXT_BRIEF_PAUL = (
    "Sehr geehrter Herr Müller,\nwie geht es Ihnen? Mir geht es gut, vielen Dank. Ich bin zurzeit in der Schweiz, in Zürich. Die Stadt ist sehr sauber und ruhig. Ich wohne in einem kleinen Hostel.\n"
    "Jeden Tag fahre ich mit dem Zug. Ich sehe die Berge und die Natur. Ich gehe viel spazieren und mache Notizen. Ich lerne neue Wörter und übe Deutsch.\n"
    "Am Nachmittag lese ich ein Buch oder schreibe E-Mails. Die Reise ist sehr schön und lehrreich.\nVielen Dank für Ihren Unterricht.\nMit freundlichen Grüßen\nPaul Schneider"
)
TEXT_BRIEF_LISA = (
    "Liebe Schwester Anna,\nwie geht es dir? Ich hoffe, du bist gesund.\nIch bin jetzt in der Türkei, in Istanbul. Die Stadt ist sehr groß und lebendig. Ich wohne bei einer Gastfamilie. Die Leute sind freundlich.\n"
    "Am Morgen gehe ich in die Stadt. Ich besichtige Moscheen und alte Häuser. Ich mache viele Fotos. Am Mittag esse ich türkisches Essen und trinke Tee. "
    "Am Abend gehe ich am Meer spazieren. Das Wetter ist schön, aber manchmal heiß. Die Reise ist sehr interessant.\nLiebe Grüße\nLisa"
)
_LESEN = [
    (2, [("Max ist in Rom.", True), ("Er wohnt in einem kleinen Hotel im Zentrum.", True), ("Max besucht Museen und hört Musik im Café.", True), ("Er isst Pizza und Pasta und trinkt Kaffee.", True),
         ("Das Wetter ist warm und sonnig.", True)]),
    (3, [("Paul ist in Zürich.", True), ("Er wohnt in einem großen Hotel.", False), ("Paul fährt jeden Tag mit dem Zug und sieht die Berge.", True),
         ("Paul liest ein Buch oder schreibt E-Mails.", True), ("Die Reise ist langweilig.", False)]),
    (4, [("Lisa ist in Istanbul.", True), ("Sie wohnt bei einer Gastfamilie.", True), ("Lisa macht viele Fotos in der Stadt.", True), ("Sie trinkt Tee zum Mittagessen.", True),
         ("Am Abend geht sie am Meer spazieren.", True)]),
]

# ---------- Hören (pp. 208-209; audio A1-9) ----------

_HOEREN_TEXT = (
    "Letzten Sommer haben drei Freunde aus Deutschland eine Reise gemacht. Max, Lisa und Paul haben neue Länder gesehen und viele Dinge erlebt. "
    "Max ist [[1]] Italien gefahren. Er war [[2]] Rom und hat in einem kleinen Hotel [[3]] Zentrum gewohnt. Die Stadt war sehr alt und schön. Max hat viele Museen besucht und Musik [[4]] Café gehört. "
    "Er hat Pizza und Pasta gegessen und Kaffee getrunken. Am Nachmittag ist er [[5]] Markt gegangen und hat Fotos gemacht. Am Abend ist er noch [[6]] Straße spazieren gegangen.\n"
    "Lisa ist [[7]] Türkei gefahren. Sie war [[8]] Istanbul und hat bei einer Gastfamilie gewohnt. Die Stadt war groß und lebendig. Sie hat viele Fotos gemacht und alte Häuser besichtigt. "
    "Lisa hat türkisches Essen gegessen und Tee getrunken. Am Abend ist sie [[9]] Meer spazieren gegangen. Am Wochenende ist sie noch [[10]] Party gegangen.\n"
    "Paul ist [[11]] Schweiz gefahren. Er war [[12]] Zürich und hat in einem kleinen Hostel gewohnt. Die Stadt war sauber und ruhig. Paul hat jeden Tag mit dem Zug die Berge gesehen. "
    "Er hat viele Notizen geschrieben und Deutsch geübt. Am Morgen ist er [[13]] Messe gegangen und hat etwas Neues gelernt.\n"
    "Alle drei Freunde haben eine schöne Reise gehabt. Sie haben viel gesehen, gegessen und fotografiert. Sie haben neue Länder, Städte und Kulturen kennengelernt. "
    "Sie sind oft [[14]] Straße, [[15]] Kino oder [[16]] Park gegangen."
)
_HOEREN_KEY = {"1": ["nach"], "2": ["in"], "3": ["im"], "4": ["im"], "5": ["auf den"], "6": ["auf der"], "7": ["in die"], "8": ["in"], "9": ["am"], "10": ["auf die"], "11": ["in die"],
               "12": ["in"], "13": ["zur"], "14": ["auf die"], "15": ["ins"], "16": ["in den"]}
HOEREN_INSTRUCTION = (
    "Hören Sie den Text und ergänzen Sie die Lücken. – Tinglang va to'ldiring. Tipp: bo'sh joyga bitta yoki ikkita so'z yoziladi: in, in die, auf den … "
    "Reise der Freunde: Max und Lisa (S. 208), Paul (S. 209)."
)
HOEREN_TRANSCRIPT = (
    "Reise der Freunde.\nLetzten Sommer haben drei Freunde aus Deutschland eine Reise gemacht.\nMax, Lisa und Paul haben neue Länder gesehen und viele Dinge erlebt.\nMax ist nach Italien gefahren.\n"
    "Er war in Rom und hat in einem kleinen Hotel im Zentrum gewohnt.\nDie Stadt war sehr alt und schön.\nMax hat viele Museen besucht und Musik im Café gehört.\n"
    "Er hat Pizza und Pasta gegessen und Kaffee getrunken.\nAm Nachmittag ist er auf den Markt gegangen und hat Fotos gemacht.\nAm Abend ist er noch auf der Straße spazieren gegangen.\n"
    "Lisa ist in die Türkei gefahren.\nSie war in Istanbul und hat bei einer Gastfamilie gewohnt.\nDie Stadt war groß und lebendig.\nSie hat viele Fotos gemacht und alte Häuser besichtigt.\n"
    "Lisa hat türkisches Essen gegessen und Tee getrunken.\nAm Abend ist sie am Meer spazieren gegangen.\nAm Wochenende ist sie noch auf die Party gegangen.\nPaul ist in die Schweiz gefahren.\n"
    "Er war in Zürich und hat in einem kleinen Hostel gewohnt.\nDie Stadt war sauber und ruhig.\nPaul hat jeden Tag mit dem Zug die Berge gesehen.\nEr hat viele Notizen geschrieben und Deutsch geübt.\n"
    "Am Morgen ist er zur Messe gegangen und hat etwas Neues gelernt.\nAlle drei Freunde haben eine schöne Reise gehabt.\nSie haben viel gesehen, gegessen und fotografiert.\n"
    "Sie haben neue Länder, Städte und Kulturen kennengelernt.\nSie sind oft auf die Straße, ins Kino oder in den Park gegangen."
)

# ---------- Schreiben (pp. 210-212) / Sprechen (pp. 213-215) ----------

SCHREIBEN_PROMPT = (
    "Schreiben Sie einen Brief über Ihre Reise. Nutzen Sie die Tabelle. – Sayohatingiz haqida xat yozing.\n\n"
    "Brief: Meine Reise\nLiebe/r Alex/Alexandra, …\n… (asosiy qism: reja 1–8)\nLiebe Grüße / Mit freundlichen Grüßen (Name)\n\n"
    "Plan:\n"
    "1. Kirish / Dastlabki ma'lumot – qachon va qayerda sayohat qilganingiz; kim bilan sayohat qilganingiz.\n   Letzten Sommer habe ich eine Reise gemacht. Ich bin mit meinen Freunden gereist.\n"
    "2. Yo'nalish / Qayerga borish – qaysi mamlakat, shahar yoki joyga borganingiz; predloglar bilan.\n   Ich bin nach Berlin gefahren. Ich war in der Stadt und habe viele Sehenswürdigkeiten besucht.\n"
    "3. Qayerda qolish / mehmonxona – mehmonxona yoki joyni aytish; in + Dativ predlogi.\n   Ich habe in einem kleinen Hotel gewohnt.\n"
    "4. Nimalar qilganingiz – kun davomida qilgan ishlar; joy predloglari bilan.\n   Ich habe viele Fotos gemacht und Musik im Café gehört. Am Nachmittag bin ich auf den Markt gegangen.\n"
    "5. Ovqat, ichimlik – mahalliy taomlar va ichimliklar.\n   Ich habe Pizza und Pasta gegessen und Kaffee getrunken.\n"
    "6. Havo va atmosfera – havo holati, sayohat hissi.\n   Das Wetter war schön und sonnig.\n"
    "7. Maxsus voqealar / dam olish – maxsus tadbir, ziyofat, sayr.\n   Am Abend bin ich am Meer spazieren gegangen. Am Wochenende bin ich auf die Party gegangen.\n"
    "8. Xulosa – sayohatdan umumiy taassurot, yangi narsalarni o'rganish.\n   Meine Reise war sehr schön. Ich habe neue Länder, Städte und Kulturen kennengelernt."
)
SCHREIBEN_KEY = "Kalitlar S. 210-212: erkin javob (reja va namuna gaplar sahifada). Bewerte Brief-Form, Perfekt und Lokalangaben (nach / in / auf / zu / bei / an)."
_SPRECHEN = ["Wann war die Reise?", "Mit wem bist du gereist?", "Wohin bist du gefahren?", "Wo hast du gewohnt?", "Was hast du gemacht?", "Wo hast du diese Dinge gemacht?",
             "Wie war das Wetter?", "Wie war die Reise?"]
SPRECHEN_SAMPLE = (
    "Guten Tag! Heute möchte ich über meine Reise erzählen. Letzten Sommer habe ich eine Reise gemacht. Ich bin mit meinen Freunden gereist. Wir sind zusammen von Deutschland losgefahren. "
    "Ich bin nach Italien gefahren und war in Rom. Ich habe in einem kleinen Hotel im Zentrum gewohnt. Die Stadt war sehr alt und schön. Ich habe viele Museen besucht und Musik im Café gehört. "
    "Am Nachmittag bin ich auf den Markt gegangen und habe viele Fotos gemacht. Am Abend bin ich auf der Straße spazieren gegangen. Ich habe Pizza und Pasta gegessen und Kaffee getrunken. "
    "Das Wetter war warm und sonnig. Die Reise war sehr schön. Ich habe viel gesehen und neue Orte kennengelernt. Vielen Dank fürs Zuhören!"
)
SPRECHEN_PROMPT = (
    "Sprechen Sie über Ihre Reise nach dem Plan. – Reja bo'yicha gapiring. Lesen Sie das Beispiel und erzählen Sie. – Namunani o'qing va gapirib bering.\n\n"
    "Fragen und Beispielantworten:\n"
    "1. Wann war die Reise? – Letzten Sommer habe ich eine Reise gemacht.\n2. Mit wem bist du gereist? – Ich bin mit meinen Freunden gereist.\n"
    "3. Wohin bist du gefahren? – Ich bin nach Italien gefahren. Ich war in Rom.\n4. Wo hast du gewohnt? – Ich habe in einem kleinen Hotel im Zentrum gewohnt.\n"
    "5. Was hast du gemacht? – Ich habe viele Museen besucht und Fotos gemacht.\n6. Wo hast du diese Dinge gemacht? – Ich habe Musik im Café gehört. Am Abend bin ich im Park spazieren gegangen.\n"
    "7. Wie war das Wetter? – Das Wetter war schön und sonnig.\n8. Wie war die Reise? – Die Reise war sehr schön. Vielen Dank fürs Zuhören!\n\n"
    "Beispiel: Meine Reise erzählen\n" + SPRECHEN_SAMPLE + "\n\n"
    "Tarjima: Xayrli kun! Bugun men o'z sayohatim haqida gapirib bermoqchiman. O'tgan yozda men sayohat qildim. Men do'stlarim bilan sayohat qildim. Biz Germaniyadan birga yo'lga chiqdik. "
    "Men Italiyaga bordim va Rimda bo'ldim. Men shahar markazidagi kichik mehmonxonada qoldim. Shahar juda eski va chiroyli edi. Men ko'p muzeylarga bordim va kafeda musiqa tingladim. "
    "Tushdan keyin men bozorga bordim va ko'p suratlar tushirdim. Kechqurun men ko'chada sayr qildim. Men pitsa va pasta yedim va qahva ichdim. Havo iliq va quyoshli edi. "
    "Sayohat juda yaxshi o'tdi. Men ko'p narsalarni ko'rdim va yangi joylarni kashf qildim. E'tiboringiz uchun rahmat!"
)

# ---------- Wortschatz (pp. 216-217) ----------

WORDS = (
    words([("die", "Reise", "sayohat"), ("reisen", "sayohat qilmoq"), ("der", "Tourist", "sayyoh"), ("der", "Tourismus", "turizm"), ("das", "Land", "mamlakat"), ("die", "Stadt", "shahar"),
           ("das", "Zentrum", "markaz"), ("das", "Hotel", "mehmonxona"), ("das", "Hostel", "xostel"), ("die", "Gastfamilie", "mezbon oila"), ("wohnen", "yashamoq, qolmoq"),
           ("fahren", "(transportda) bormoq"), ("gehen", "piyoda bormoq"), ("ankommen", "yetib kelmoq"), ("bleiben", "qolmoq"), ("besuchen", "tashrif buyurmoq"),
           ("besichtigen", "tomosha qilmoq"), ("das", "Museum", "muzey"), ("der", "Markt", "bozor"), ("der", "Park", "park"), ("die", "Straße", "ko'cha"), ("das", "Café", "kafe"),
           ("das", "Kino", "kino"), ("das", "Meer", "dengiz"), ("die", "Berge", "tog'lar")], "Wörter 1–25 (S. 216)")
    + words([("spazieren gehen", "sayr qilmoq"), ("Fotos machen", "suratga olmoq"), ("essen", "yemoq"), ("trinken", "ichmoq"), ("das", "Essen", "ovqat"), ("der", "Tee", "choy"),
             ("der", "Kaffee", "qahva"), ("die", "Pizza", "pitsa"), ("die", "Pasta", "pasta"), ("das", "Wetter", "ob-havo"), ("sonnig", "quyoshli"), ("warm", "iliq"), ("schön", "chiroyli"),
             ("ruhig", "tinch"), ("lebendig", "jonli, gavjum"), ("lernen", "o'rganmoq"), ("kennenlernen", "tanishmoq"), ("erleben", "boshdan kechirmoq"), ("die", "Kultur", "madaniyat"),
             ("die", "Party", "bazm"), ("die", "Messe", "ko'rgazma"), ("der", "Zug", "poyezd"), ("die", "Sehenswürdigkeit", "diqqatga sazovor joy"), ("der", "Urlaub", "ta'til"),
             ("die", "Erinnerung", "xotira")], "Wörter 26–50 (S. 217)")
)


def items() -> list[dict]:
    lesen_q: list[dict] = []
    for passage, rows in _LESEN:
        lesen_q += [tf(s, v, passage=passage) for s, v in rows]
    return [
        base(L, "frage", 1, "Frage des Themas: Wie ist der Tourismus in Deutschland?", page=196, prompt="Wie ist der Tourismus in Deutschland? – Germaniyada turizm qanday?",
             questions=["Beliebte Reiseziele: Berlin, München, Hamburg, Köln, Frankfurt sowie Schlösser, Berge und Seen ziehen viele Touristen an.",
                        "Vielfältige Natur: Von der Nordsee bis zu den Alpen – Deutschland bietet wunderschöne Landschaften.",
                        "Viele Besucher: Jedes Jahr besuchen Millionen von Menschen Deutschland wegen Kultur, Geschichte und Natur.",
                        "Attraktionen & Kultur: Museen, historische Städte, Feste, Konzerte und traditionelle Küche sind sehr beliebt."],
             min_duration=0, max_duration=RECORDER_CAP_SECONDS, metadata={"key_source": "Buch S. 196 (Fragen ohne Kalitlar-Schlüssel: freie Antwort)"}),
        base(L, "grammatik", 1, "Grammatik: Lokalangaben (Wohin? Wo?)", page="198-204",
             rules=[
                 {"title": "Wohin? (1): nach und in", "html": _WOHIN1},
                 {"title": "Wohin? (2): zu und auf", "html": _WOHIN2},
                 {"title": "Wo? (1): in und bei", "html": _WO1},
                 {"title": "Wo? (2): auf, an, von … aus", "html": _WO2},
                 {"title": "Eslab qoling: Wohin? oder Wo?", "html": _ESLAB},
             ],
             exercises=[
                 _gset("Aufgaben 1–10", 0, 10, _G_INSTR + " Namuna: Er wohnt … Stadt. → Wo? → in der"),
                 _gset("Aufgaben 11–20", 10, 20, "Wählen Sie die richtige Präposition. – To'g'risini tanlang. Wo? → Dativ (in der). Wohin? → Akkusativ (in die)."),
                 _gset("Aufgaben 21–30", 20, 30, "Wählen Sie die richtige Präposition. – To'g'risini tanlang. an + dem = am, an + das = ans, in + dem = im, in + das = ins"),
             ]),
        base(L, "lesen", 1, "Lesen: Tourismus und drei Briefe", page="197, 205-207",
             instruction="Lesen Sie den Text und entscheiden Sie: richtig oder falsch? – To'g'ri yoki noto'g'ri?",
             metadata={"key_source": "Kalitlar S. 205-207 (Richtig / Falsch je Brief); S. 197 ohne Fragen"},
             passages=[{"title": "Tourismus in Deutschland", "text": TEXT_TOURISMUS}, {"title": "Brief 1 – Max (Italien)", "text": TEXT_BRIEF_MAX}, {"title": "Brief 2 – Paul (Schweiz)", "text": TEXT_BRIEF_PAUL},
                       {"title": "Brief 3 – Lisa (Türkei)", "text": TEXT_BRIEF_LISA}],
             questions=lesen_q),
        base(L, "hoeren", 1, "Hören: Reise der Freunde", page="208-209", instruction=HOEREN_INSTRUCTION, metadata={"audio_label": "A1-9"}, audio_file="A1-9.mp3", transcript=HOEREN_TRANSCRIPT,
             questions=gap_paragraphs("Hören Sie den Text und ergänzen Sie die Lücken.", _HOEREN_TEXT, _HOEREN_KEY)),
        base(L, "schreiben", 1, "Schreiben: Brief über die Reise", page="210-212", prompt=SCHREIBEN_PROMPT, task_type="description", audience="Brief: Meine Reise. – Mening sayohatim haqida xat.",
             ai_instructions=SCHREIBEN_KEY, metadata={"key_source": "Kalitlar S. 210-212 (erkin yozma ish)"}),
        base(L, "sprechen", 1, "Über die Reise erzählen", page="213-215", topic="Meine Reise", prompt=SPRECHEN_PROMPT, questions=_SPRECHEN, sample_answer=SPRECHEN_SAMPLE, response_type="dialog",
             min_duration=0, max_duration=RECORDER_CAP_SECONDS, metadata={"key_source": "Kalitlar S. 213-215 (namuna matn sahifada)"}),
        base(L, "wortschatz", 1, "Wortschatz Modul 9", page="216-217", words=WORDS, exercises=[], auto_practice=False),
    ] + wdh.items(3)
