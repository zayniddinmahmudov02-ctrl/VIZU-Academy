"""B1 12. Unterricht — Technik und Digitalisierung — Grammatik: zweiteilige Konnektoren (book pp. 203-225).

Book: title p.203, Frage des Themas p.204, table of the connectors p.205, Aufgabe 1 (insert the connector) p.206, Aufgaben 2-3 (join two
sentences) p.207-208, Lesen Teil 1 (E-Mail aus Tübingen) p.209, Teil 2 (Zirkus; Mütter) p.210-211, Teil 3 (Anzeigen A-J) p.212-213,
Teil 4 (Hundeführerschein) p.214, Teil 5 (Stadtbibliothek) p.215, Hören Teil 1-4 p.216-219 (no audio in the source), Schreiben Teil 1-2
p.220-221, Sprechen Teil 1-2 p.222-224, Wortschatz p.225.

Book defects: p.205 repeats "sowohl … als auch … nicht" with the meaning of "weder … noch" (left out of the table); p.206 Aufgabe 1 has
several fitting connectors per sentence -> every fitting pair counts; p.207 sentence 5 already contains "weder"; p.220 "Sie besuchen für
Ihre Arbeit einen Laptop … Brauchen Sie 5" -> "Sie suchen … einen Laptop … Was wollen Sie sich anschaffen?"."""

from . import anzeigen, base, completion, exercise, gap, intro_html, key_meta, mc, mc_pending, order, summary_html, tf, vocab_match_sets

L = 12
LESSON_TITLE = "Technik und Digitalisierung"
LESSON_DESCRIPTION = "Thema: Technik und Digitalisierung · Grammatik: zweiteilige Konnektoren"
AUDIO: dict = {}

EINFUEHRUNG_HTML = intro_html(
    12, "Technik und Digitalisierung", "zweiteilige Konnektoren",
    ["juft bog'lovchilar: sowohl … als auch, nicht nur … sondern auch, weder … noch, entweder … oder;",
     "zwar … aber, einerseits … andererseits, je … desto / umso, teils … teils;", "texnika va raqamlashtirishga oid so'zlar."],
    ["qaysi texnik qurilmalardan foydalanishingizni aytasiz;", "xat, gazeta maqolalari, e'lonlar, forum va kutubxona qoidalarini o'qiysiz;",
     "to'rt qismli Hören topshiriqlarini bajarasiz;", "texnika haqida e-mail va fikr yozasiz;", "birga aksiya rejalashtirasiz va taqdimot qilasiz."])

ZUSAMMENFASSUNG_HTML = summary_html(12, [
    "<strong>sowohl … als auch / nicht nur … sondern auch</strong> = beides.",
    "<strong>weder … noch</strong> = keines von beiden · <strong>entweder … oder</strong> = Alternative.",
    "<strong>zwar … aber</strong> und <strong>einerseits … andererseits</strong> = zwei Seiten, Gegensatz.",
    "<strong>je + Komparativ, desto / umso + Komparativ</strong>: Je schneller das Internet ist, desto besser kann man arbeiten.",
    "<strong>Technik:</strong> der Laptop, das WLAN, die Cloud, der Datenschutz, herunterladen, hochladen.",
])

GRAMMAR_HTML = (
    "<h3>Zweiteilige Konnektoren</h3>"
    "<table><thead><tr><th>Konnektor</th><th>Bedeutung</th><th>Beispiel</th></tr></thead><tbody>"
    "<tr><td>sowohl … als auch</td><td>beide</td><td>Ich nutze sowohl das Smartphone als auch den Laptop.</td></tr>"
    "<tr><td>nicht nur … sondern auch</td><td>und mehr</td><td>Ich informiere mich nicht nur online, sondern auch in Büchern.</td></tr>"
    "<tr><td>je … desto</td><td>je mehr, desto mehr</td><td>Je schneller das Internet ist, desto besser kann man arbeiten.</td></tr>"
    "<tr><td>je … umso</td><td>je mehr, umso mehr</td><td>Je mehr ich lerne, umso sicherer fühle ich mich.</td></tr>"
    "<tr><td>zwar … aber</td><td>milder Gegensatz</td><td>Das Smartphone ist zwar praktisch, aber auch ablenkend.</td></tr>"
    "<tr><td>einerseits … andererseits</td><td>zwei Seiten</td><td>Einerseits erleichtert Technik unser Leben, andererseits birgt sie auch Risiken.</td></tr>"
    "<tr><td>weder … noch</td><td>keines von beiden</td><td>Ich nutze weder ein Tablet noch eine Smartwatch.</td></tr>"
    "<tr><td>nicht so sehr … sondern eher</td><td>eher</td><td>Ich nutze soziale Medien nicht so sehr zum Spielen, sondern eher zum Lernen.</td></tr>"
    "<tr><td>schon … aber noch</td><td>zwar schon, aber noch nicht</td><td>Ich habe schon einen Laptop, aber noch kein Tablet.</td></tr>"
    "<tr><td>teils … teils</td><td>zum Teil … zum Teil</td><td>Ich arbeite teils im Homeoffice, teils im Büro.</td></tr>"
    "<tr><td>entweder … oder</td><td>Alternative</td><td>Ich nutze entweder Windows oder macOS.</td></tr>"
    "</tbody></table>"
)

# ---------- Grammatik: Aufgabe 1 (auto-graded; every fitting pair counts) ----------
_PAIRS = ["sowohl … als auch", "nicht nur … sondern auch", "zwar … aber", "weder … noch", "entweder … oder", "einerseits … andererseits",
          "teils … teils"]


def _paar(n: int, satz: str, right: list[str], options: list[str] | None = None) -> dict:
    """One sentence with two gaps; `right` = the fitting connector pairs ("zwar|aber"), the first is shown as the example."""
    first = [r.split("|")[0] for r in right]
    second = [r.split("|")[1] for r in right]
    opts = options or [p.split(" … ")[0] for p in _PAIRS]
    opts2 = [p.split(" … ")[1] for p in _PAIRS]
    return gap(f"{n}. Setzen Sie den passenden zweiteiligen Konnektor ein.", satz.replace("___", "[[1]]", 1).replace("___", "[[2]]", 1),
               {"1": {"accepted": first, "options": list(dict.fromkeys(first + opts))[:8]},
                "2": {"accepted": second, "options": list(dict.fromkeys(second + opts2))[:8]}},
               points=2, explanation=" / ".join(r.replace("|", " … ") for r in right))


BEIDE = ["sowohl|als auch", "nicht nur|sondern auch"]
GEGEN = ["zwar|aber", "einerseits|andererseits"]
GRAMMATIK_SETS = [exercise("Aufgabe 1: Zweiteilige Konnektoren", [
    _paar(1, "Ich nutze ___ mein Smartphone ___ meinen Laptop, um zu lernen und zu arbeiten.", BEIDE),
    _paar(2, "Online-Kurse sind ___ praktisch, ___ manchmal auch anstrengend.", ["zwar|aber"]),
    _paar(3, "Das Internet bietet ___ viele Möglichkeiten, ___ birgt es auch Risiken.", ["zwar|aber", "einerseits|andererseits"]),
    _paar(4, "Im Homeoffice habe ich ___ mehr Freiheit, ___ weniger direkten Kontakt mit Kollegen.", GEGEN),
    _paar(5, "Für mich ist es wichtig, ___ produktiv zu sein, ___ auch meine Freizeit zu genießen.", ["nicht nur|sondern", "sowohl|als"]),
    _paar(6, "Künstliche Intelligenz hilft uns ___ im Alltag ___ in der Arbeitswelt.", BEIDE),
    _paar(7, "Ich lade ___ Musik ___ Podcasts herunter.", BEIDE + ["entweder|oder", "teils|teils", "weder|noch"]),
    _paar(8, "Digitale Medien sind ___ informativ, ___ manchmal auch ablenkend.", ["zwar|aber"]),
    _paar(9, "Viele Menschen nutzen ___ soziale Netzwerke, ___ Streaming-Dienste.", BEIDE),
    _paar(10, "Ich lese ___ Nachrichten online, ___ in gedruckten Zeitungen.", ["nicht nur|sondern auch", "sowohl|als auch", "entweder|oder"]),
    _paar(11, "Beim Lernen ist es wichtig, ___ Theorie ___ Praxis zu verbinden.", BEIDE),
    _paar(12, "Ich kann ___ ein Tablet ___ einen Desktop-Computer empfehlen.", ["sowohl|als auch", "entweder|oder", "weder|noch"]),
], "Mehrere Konnektoren können passen (Buch S. 206).")]

SAETZE_2 = ["Ich nutze ein Smartphone. + Ich nutze einen Laptop.", "Online-Lernen ist flexibel. + Es kann auch anstrengend sein.",
            "Ich lade Musik herunter. + Ich höre Podcasts.", "Digitale Medien haben Vorteile. + Sie haben auch Nachteile.",
            "Ich kaufe weder ein Tablet. + Ich kaufe einen E-Book-Reader.", "Man kann im Internet lernen. + Man kann arbeiten.",
            "Ich informiere mich online. + Ich treffe mich mit Freunden.", "Die Technik entwickelt sich schnell. + Sie ist nicht immer zuverlässig.",
            "Ich arbeite von zu Hause. + Ich arbeite im Büro.", "Künstliche Intelligenz ist hilfreich. + Sie kann auch Risiken mit sich bringen.",
            "Ich nutze soziale Netzwerke. + Ich lese Online-Nachrichten.", "Ich kann ein neues Programm lernen. + Ich kann einfachere Apps benutzen."]
SAETZE_3 = ["Das Smartphone ist praktisch. + Es kann auch ablenken.", "Ich nutze soziale Netzwerke. + Ich informiere mich dort.",
            "Online-Tools sparen Zeit. + Sie erfordern auch Disziplin.", "Ich arbeite im Büro. + Ich arbeite oft im Homeoffice.",
            "Künstliche Intelligenz bietet Chancen. + Sie bringt auch Risiken mit sich.", "Ich kann einen Laptop kaufen. + Ich kann ein Tablet kaufen.",
            "Digitale Medien sind nützlich. + Sie sind manchmal auch problematisch.", "Ich nutze E-Mails. + Ich nutze Messenger-Dienste.",
            "Die Technik erleichtert das Leben. + Sie ersetzt nicht den persönlichen Kontakt.", "Ich lerne teils online. + Ich lerne teils in der Schule.",
            "Digitalisierung schafft neue Möglichkeiten. + Sie verändert auch die Arbeitswelt.", "Ich finde die Technik spannend. + Manchmal finde ich sie überfordernd."]

# ---------- Lesen ----------
TUEBINGEN = (
    "Betreff: Sprachkurs in Tübingen\nHallo Bianca!\nIch hatte dir doch versprochen, dir gleich nach meiner Rückkehr aus Deutschland zu schreiben, solange "
    "die Erinnerungen noch frisch sind. Wer weiß, vielleicht entscheidest du dich spontan auch für den Besuch so eines Kurses, der Sommer ist ja noch lang.\n"
    "Kurz gesagt, das Ganze war ein unvergessliches Erlebnis in einer traumhaften Atmosphäre. Vielleicht klingt das wie ein Werbeprospekt über Tübingen, "
    "aber glaub mir, es stimmt alles!\n"
    "Tübingen ist weder Groß- noch Kleinstadt, es hat genau die richtige Größe für einen Sommeraufenthalt. Der Fluss Neckar, das prächtige Schloss auf dem "
    "höchsten Punkt Tübingens und die malerische Altstadt bilden eine echte Idylle. Und in der nahen Umgebung kann man viele schöne kleinere Orte besuchen. "
    "Dank der Sparpreise der Deutschen Bahn bin ich viel herumgereist.\n"
    "Gewohnt habe ich bei einer Gastfamilie. Vor der Reise hatte ich oft überlegt, mir doch lieber ein Zimmer in einem Hotel zu nehmen, was etwas teurer "
    "gewesen wäre, aber zum Glück habe ich meine Meinung nicht geändert. Herr und Frau Schmidinger haben mich wie einen Sohn behandelt, ich fühlte mich ganz "
    "wie zu Hause und habe sehr viel Deutsch gesprochen. Frau Schmidinger hat früh entdeckt, wie sehr ich die traditionelle deutsche Küche mag, deswegen "
    "war ich abends oft bei meinen Gasteltern zum Essen eingeladen.\n"
    "Mit dem Unterricht war ich mehr als zufrieden. Nach dem Einstufungstest bin ich in einem B2-Kurs gelandet. Insgesamt hatte mein Kurs nur sieben "
    "Teilnehmer. Wir waren auch nach dem Unterricht viel zusammen und sind an einem Sonntag als geschlossene Gruppe nach Heidelberg gefahren, das auch am "
    "Neckar liegt, aber deutlich mehr Touristen hat.\nIch habe sehr viele Fotos gemacht, die findest du alle auf meiner Facebook-Seite.\nAlles Liebe\nJuan")
LESEN_1 = [
    tf("1. Nach Juans Ansicht ist Tübingen sehr klein.", False, "„Tübingen ist weder Groß- noch Kleinstadt …“"),
    tf("2. Juan fand die Preise der Eisenbahn günstig.", True, "„Dank der Sparpreise der Deutschen Bahn bin ich viel herumgereist.“"),
    tf("3. Zunächst hatte Juan vor, ein Hotelzimmer zu reservieren.", True, "„Vor der Reise hatte ich oft überlegt, mir doch lieber ein Zimmer in einem Hotel zu nehmen …“"),
    tf("4. Juan hat oft bei den Schmidingers zu Abend gegessen.", True, "„… war ich abends oft bei meinen Gasteltern zum Essen eingeladen.“"),
    tf("5. Juan findet, dass sein Kurs zu voll war.", False, "„… nur sieben Teilnehmer“ und er war sehr zufrieden."),
    tf("6. Juan hat auch ein paar Tage in Heidelberg verbracht.", False, "Nur an einem Sonntag."),
]
ZIRKUS = (
    "„Zirkus Knie“ zu Gast in Darmstadt\nMan kann darüber streiten, ob Tiere in einen Zirkus gehören oder ob man in Zukunft Attraktionen mit wilden Tieren "
    "nicht mehr erlauben sollte. Aber mal ehrlich: Was wäre ein Zirkus ohne Tiere?\n"
    "Auch in Darmstadt wird am Freitagabend schnell klar: Die Tiere gehören zu den Lieblingen des Publikums, besonders der sehr vielen Kinder. Gleich nach "
    "Eröffnung der Show folgt die erste Tiernummer, mit Zebras, Kamelen und Lamas. Später treten schöne schwarze Pferde auf und nach der Pause folgen drei "
    "Elefanten.\n"
    "Eins wird am Freitagabend ebenso deutlich: Überraschungen erlebt man kaum. Und das gilt nicht nur für die Tiernummern. Auch bei den Clowns und "
    "Akrobaten hat man das Gefühl, dass das Programm alte, bekannte Traditionen wiederholt. Hinter all dem steckt sehr viel Training, Mühe und Können – "
    "kreativ im Sinne von neu ist es jedoch nicht. Im positiven Sinn aufregend ist, wenn etwas Ungewöhnliches passiert, wenn etwas nicht so klappt wie "
    "erwartet.\n"
    "Momente, wo es richtig spannend wird, sind selten. Das Publikum bleibt dann geduldig, hält den Atem an. In solchen Momenten wird die schwierige Kunst "
    "der Zirkusartisten ganz anders sichtbar – und man freut sich, in den Zirkus gegangen zu sein.\n(aus einer deutschen Regionalzeitung)")
MUETTER = (
    "Mütter wollen immer nur das Beste für ihr Kind\nIn unserer heutigen Zeit ist das eigene Kind längst zu einem Projekt geworden, mit dem sich die Eltern "
    "beschäftigen müssen, bis sie es erfolgreich abgeschlossen haben. Viele Mütter spüren deshalb enormen Stress und brechen manchmal unter dem Druck von "
    "Familie, Beruf und Haushalt zusammen, denn sie denken, sie sind nur dann gute Mütter, wenn sie perfekt sind und immer alles unter Kontrolle haben.\n"
    "Hinter dem Wunsch, perfekt zu sein, stecken jedoch Unsicherheit und viele Ängste. Eine Mutter, die glaubt, nur dann anerkannt und gut zu sein, wenn "
    "sie fehlerlos ist, gibt genau diese Unsicherheit an ihr Kind weiter. Das setzt Kinder unter einen schrecklichen Leistungsdruck.\n"
    "Mütter, die ihre Kinder ganz selbstständig nach eigenen Vorstellungen erziehen und Fehler nicht fürchten, würden ihnen Folgendes sagen: „Du, mein "
    "Kind, bist toll, so wie du bist, und Fehler sind keine Katastrophe.“ Mütter dürfen also auch mal an sich denken, ohne dass es den Kindern gleich "
    "schadet.\n(aus dem Internet)")
LESEN_2 = [
    mc("7. In diesem Text geht es um …", ["die Zukunft des Zirkus.", "den Zirkus in früheren Zeiten.", "den heutigen Charakter des Zirkus."], "C"),
    mc("8. Was wird kritisiert?", ["Dass Clowns und Akrobaten nicht wie früher trainieren.", "Dass man im heutigen Zirkus wenig Neues sieht.",
                                   "Dass man die Tiere benutzt, um die Besucher zu überraschen."], "B", "„Überraschungen erlebt man kaum.“"),
    mc("9. In Augenblicken, wo es spannend wird, …", ["verlieren viele Besucher den Mut.", "zeigt sich, dass die Kunst der Zirkusartisten nicht leicht ist.",
                                                     "bleiben die Tiere still."], "B"),
    mc("10. In diesem Text geht es darum, …", ["dass für viele Mütter Kindererziehung einen starken psychologischen Druck bedeutet.",
                                              "welche Forderungen Kinder an ihre Erzieher stellen.",
                                              "wie sich moderne Eltern zu perfekten Erziehern entwickeln können."], "A", passage=2),
    mc("11. Eine unsichere Mutter als Kindererzieherin …", ["kann diese Unsicherheit auf das Kind übertragen.", "kann trotzdem ganz ohne Fehler sein.",
                                                           "hat keine besonderen Wünsche."], "A", passage=2),
    mc("12. Mütter, die ihre Kinder nach eigenen Ideen erziehen und dabei Fehler machen, …",
       ["sind ganz einfach eine Katastrophe.", "wissen nicht, wie sehr sie ihrem Kind schaden.", "erfüllen ihre Aufgabe schon richtig."], "C", passage=2),
]
ANZEIGEN = "\n".join([
    "A — Mein neues Apartment ist dafür zu klein, deswegen verschenke ich Sofa und zwei Sessel in sehr gutem Zustand. Das Sofa ist 2 m breit. Farbe grau "
    "mit rosa Muster.",
    "B — Unser Sohn mag sich nicht mehr damit beschäftigen, drum verschenken wir ein voll funktionsfähiges Vogelhaus. Farbe hellblau, leicht zu befestigen "
    "und zu säubern.",
    "C — Wegen Umzugs zu verschenken: Kleiderschrank, 3-türig, groß genug für zwei Personen. In gutem Zustand. Der Abholer muss ihn selbst abbauen!",
    "D — Mikrowellengerät mit Grillfunktion gratis abzugeben. Habe keinen Platz dafür in meiner Mini-Küche. Funktioniert einwandfrei. Kann nur sonntags "
    "abgeholt werden.",
    "E — (Beispiel) Das Ding muss weg! Großer Schreibtisch (180 x 80 cm) mit Eisenbeinen (sehr schwer!), mehrere Schubladen.",
    "F — Wer zuerst kommt, kriegt alles: Komplettes Schlafzimmer zu verschenken! Bett (mit Matratze) und zwei Nachttische, Eiche massiv.",
    "G — Statt dass er unbenutzt rumsteht, soll unser alter Farbfernseher noch nützlich sein. Das Gerät ist in Ordnung, Breite 60 cm.",
    "H — Vielleicht ist irgendwo Bedarf für alte Möbel für draußen: ein runder Tisch und fünf Stühle, alles Plastik weiß. Ab sofort abholbar.",
    "I — Hurra! Studium beendet, ziehe um und verschenke robusten Eck-Computertisch aus Holz mit ausziehbarer Tastaturablage und Platz für Drucker.",
    "J — Funktionsfähiger Kühlschrank mit Gemüsefach und Gefrierfach, an Selbstabholer aus dem Raum Duisburg gegen null Euro abzugeben. Maße 180 x 60 x 60 cm.",
])
LESEN_3 = [anzeigen("Welche Anzeige passt zu welcher Situation? (Jede Anzeige nur einmal; E ist das Beispiel; „0“ = keine passt.)", [
    "Gerhild möchte ihr Mittagessen in der Teeküche gegenüber ihrem Büro warm machen.",
    "Ian würde sich freuen, wenn er im Gartenhäuschen ein paar Flaschen Bier kalt stellen könnte.",
    "Frauke zieht in eine unmöblierte Wohngemeinschaft ein und sucht Möbel für das gemeinsame Wohnzimmer.",
    "Herbert fängt mit seinem Studium in Köln an und sucht Teller, Gläser und Bestecke für seine Küche.",
    "Ruth möchte das Interesse ihrer Tochter Evelyn (11) für Tiere wecken.",
    "Arthur möchte dem schönen, jedoch leeren Garten hinter seiner neuen Wohnung neues Leben geben.",
    "Claire würde gern ab und zu auch in ihrem Arbeitszimmer fernsehen."], "ABCDEFGHIJ", ["D", "J", "A", "0", "B", "H", "G"])]
HUNDE = "\n".join([
    "Aus einem Internetforum: Sollten alle neuen Hundehalter verpflichtet sein, den „Hundeführerschein“ zu erwerben?",
    "20 — Felicitas, 18, Graz: Ich habe mit meiner Hündin einen solchen Kurs gemacht und viel dabei gelernt. Ich kann nun ohne Stress durch große "
    "Menschenmengen gehen und mit der Straßenbahn fahren. Auch auf der Straße reagiert sie nicht mehr auf Jogger oder Radfahrer.",
    "21 — Lukas, 35, Oberhausen: Viele Menschen, die sich einen Hund anschaffen, wissen nicht, welche Verantwortung damit verbunden ist. Ein "
    "Hundeführerschein würde zur Lösung des Problems führen, der Besuch entsprechender Kurse müsste deshalb obligatorisch sein.",
    "22 — Paula, 52, Leipzig: Sobald Hundehalter etwas tun müssen, was dem Schutz von Menschen dient, fangen die Proteste an. Hundehalter sollen nicht den "
    "Hundeführerschein in Zweifel ziehen, sondern überlegen, welchen Luxus ihnen der Staat gewährt.",
    "23 — Tina, 25, Fulda: Wenn man demnächst mit Hund spazieren geht, heißt es also: „Ihren Führerschein, bitte!“ Nichts wird sich dadurch ändern. Ob mit "
    "oder ohne Führerschein, Hundehalter sind in den Augen bestimmter Leute immer verdächtig.",
    "24 — Marco, 45, Sankt Pölten: Wer möglicherweise gefährliche Tiere in der Öffentlichkeit mit sich führen will, muss dazu geeignet sein. Eine "
    "regelmäßige strenge Prüfung ist somit Pflicht.",
    "25 — Marlies, 33, Kempten: Der Hundeführerschein wird vom Besitzer verlangt – der schickt dann aber seine 12-jährige Tochter mit dem Hund nach "
    "draußen. Es sollte vielmehr jeder einen Schein haben, der einen Hund spazieren führt. Mindestalter 14, mit Theoriestunden und einer echten Prüfung.",
    "26 — Heinrich, 51, Luzern: Das Ganze führt langsam zu einer Staatskontrolle, die übertrieben scheint. Wer außer der Staatskasse hat wirklichen Nutzen "
    "davon? Und wie soll ein alter, einsamer Mensch den Führerschein für den Hund bestehen?",
])
_HUNDE = [("Felicitas", "A"), ("Lukas", "A"), ("Paula", "A"), ("Tina", "B"), ("Marco", "A"), ("Marlies", "A"), ("Heinrich", "B")]
LESEN_4 = [mc(f"{n}. {name}: Ist die Person für einen „Hundeführerschein“?", ["Ja", "Nein"], k) for n, (name, k) in enumerate(_HUNDE, start=20)]
BIBLIOTHEK = "\n".join([
    "Anmeldung – Benutzerausweis: Bei der Anmeldung erhalten alle Benutzer einen Benutzerausweis. Dazu ist ein gültiger Personalausweis oder ein ähnliches "
    "Dokument mit Foto vorzulegen. Der Benutzerausweis muss bei der Ausleihe und der Rückgabe vorgelegt werden und verliert seine Gültigkeit, wenn er fünf "
    "Jahre lang nicht gebraucht worden ist.",
    "Ausleihe: Bücher werden für 28 Tage, Zeitschriften und CDs für 14 Tage und DVDs für 7 Tage ausgeliehen. Die Stadtbibliothek gibt einen Ausgabebeleg "
    "aus, auf dem das jeweilige Rückgabedatum steht. Die Leihfrist kann höchstens zweimal verlängert werden.",
    "Behandlung der Medien: Die Benutzer müssen die entliehenen Medien sorgfältig behandeln. Für Verlust oder Beschädigung muss eine Entschädigung gezahlt "
    "werden.",
    "Internet-Nutzung: Die Stadtbibliothek stellt gegen eine Gebühr Internet-Plätze zur Verfügung. Kinder und Jugendliche brauchen dazu eine "
    "Einverständniserklärung ihrer Eltern. Internet-Shopping und Internet-Spiele sind nicht gestattet. Das Versenden und Lesen von E-Mails ist erlaubt.",
    "Verhalten in den Bibliotheksräumen: Jede Störung anderer Benutzer ist zu vermeiden. Rauchen sowie das Mitbringen und Konsumieren von Speisen und "
    "Getränken sind verboten. Tiere – mit Ausnahme von Blindenhunden – dürfen nicht mitgebracht werden.",
])
LESEN_5 = [
    mc("27. Auf dem Ausgabebeleg steht, …", ["wie oft die Leihfrist verlängert wurde.", "an welchem Tag man etwas ausgeliehen hat.",
                                            "wann man das Entliehene zurückbringen soll."], "C"),
    mc("28. Minderjährige dürfen in der Bibliothek …", ["Internet-Spiele herunterladen.", "das Internet nur mit Erlaubnis der Eltern benutzen.",
                                                       "E-Mails nur mit Freunden austauschen."], "B"),
    mc("29. Den Benutzerausweis …", ["braucht man, wenn man etwas ausleihen möchte.", "kann man wie einen Personalausweis verwenden.",
                                    "muss man alle 5 Jahre erneuern."], "A"),
    mc("30. Bibliothekbenutzer dürfen …", ["in der Bibliothek miteinander diskutieren.", "Tiere in die Bibliothek mitnehmen.",
                                          "in der Bibliothek weder essen noch trinken."], "C"),
]

# ---------- Hören (no audio in the source) ----------
_H1 = [
    ("Samstag und Sonntag ist es in Österreich warm.", "Man erwartet …", ["etwas Regen im Norden.", "Temperaturen um 30 Grad.", "Gewitter über Wien."]),
    ("Der Zug fährt nur bis Frankfurt.", "Die Frankfurter Buchmesse …",
     ["kann man kostenlos besuchen.", "beginnt morgen.", "erreicht man mit öffentlichen Verkehrsmitteln."]),
    ("Die Veranstaltung ist nur für aktive Spieler.", "Kinder und Jugendliche …",
     ["zahlen keinen Eintritt.", "spielen gegen Herren und Damen.", "spielen bis 18:00 Uhr."]),
    ("Die Freunde von Oliver kennen Alberto noch nicht.", "Alberto …", ["hat blaue Augen.", "ist jünger als Rosi.", "ist musikalisch."]),
    ("Der Zoo schließt heute eine Stunde früher.", "Das Konzert dauert …",
     ["von 15:00 bis 16:00 Uhr.", "von 16:00 bis 17:00 Uhr.", "von 17:00 bis 18:00 Uhr."]),
]
HOEREN_1 = [q for t, (s, frage, opts) in enumerate(_H1, start=1)
            for q in (tf(f"Text {t} — {2 * t - 1}. {s}", None), mc_pending(f"Text {t} — {2 * t}. {frage}", opts))]
HOEREN_2 = [
    mc_pending("11. In der Schweiz …", ["ist an 50% der Hochschulen die Unterrichtssprache Deutsch.", "gibt es nur eine Technische Hochschule.",
                                        "gibt es keine zweisprachigen Kantone."]),
    mc_pending("12. In der Schweiz …", ["ist das Studiensystem anders als in der EU.", "ist die Doktoratsstufe einheitlich geregelt.",
                                        "heißen das Winter- und Sommersemester anders."]),
    mc_pending("13. Wer Medizin studieren möchte, …", ["kann sich nicht online bewerben.", "braucht gute Englischkenntnisse.",
                                                       "muss eine Aufnahmeprüfung machen."]),
    mc_pending("14. Für das Studium zahlt man jährlich …", ["nichts.", "bis über 2.000 Franken.", "21.000 bis 31.000 Franken."]),
    mc_pending("15. Viele Studierende aus Deutschland …", ["trifft man in Zürich.", "können die hohen Kosten nicht tragen.",
                                                          "finden die Landessprache lustig."]),
]
HOEREN_3 = [tf(f"{n}. {s}", None) for n, s in enumerate([
    "Holmar ist gestresst, weil ihm sein Chef zu viel Arbeit gibt.", "Der Fußballplatz ist nicht überdacht.",
    "Auch Nicht-Mitglieder können im Sportzentrum trainieren.", "Die Ernährungsberatung ist für Mitglieder kostenlos.",
    "Nach wichtigen Sportereignissen gibt es immer eine Party.", "Es ist nicht schwer, einen Partner für Squash oder Badminton zu finden.",
    "Samstag und Sonntag hat Holmar Fußballtraining."], start=16)]
HOEREN_4 = [mc_pending(f"{n}. Wer sagt das? „{s}“", ["Moderator", "Andrea Seiler", "Jens Schwarz"]) for n, s in enumerate([
    "Normale Apotheken verkaufen häufig auch Medikamente für Tiere.", "Ein krankes Tier sollte man nicht zuerst in eine Tierapotheke bringen.",
    "Ein Besuch beim Tierarzt ist in der Regel nicht billig.", "Man sollte nicht den Tierarzt spielen, wenn man kein Tierarzt ist.",
    "In Tierapotheken ist die persönliche Beratung besser.", "Online einkaufen ist jederzeit möglich.", "Online-Apotheken bieten niedrigere Preise.",
    "Lieferungen ab einem bestimmten Betrag sind versandkostenfrei."], start=23)]

# ---------- Wortschatz ----------
_WORTE = [
    ("der", "Laptop", "noutbuk", "Ich arbeite viel am Laptop."), ("das", "Smartphone", "smartfon", "Ohne Smartphone geht heute fast nichts."),
    ("das", "WLAN", "simsiz internet", "Das WLAN ist hier sehr schnell."), ("die", "Cloud", "bulutli xotira", "Ich speichere meine Dateien in der Cloud."),
    ("die", "App", "ilova", "Diese App ist sehr nützlich."), ("das", "Internet", "internet", "Das Internet verbindet Menschen auf der ganzen Welt."),
    ("die", "E-Mail", "elektron xat", "Ich schreibe dir morgen eine E-Mail."), ("der", "Datenschutz", "ma'lumotlar himoyasi", "Beim Internet ist Datenschutz sehr wichtig."),
    (None, "die sozialen Medien", "ijtimoiy tarmoqlar", "Viele Menschen nutzen soziale Medien."), ("der", "Computer", "kompyuter", "Der Computer erleichtert uns die Arbeit."),
    (None, "herunterladen", "yuklab olmoq", "Ich lade die Datei herunter."), (None, "hochladen", "yuklab qo'ymoq", "Ich lade das Foto in die Cloud hoch."),
    ("die", "Kommunikation", "muloqot", "Digitale Technik verbessert die Kommunikation."),
    ("die", "Digitalisierung", "raqamlashtirish", "Die Digitalisierung verändert unseren Alltag."),
    ("die", "Künstliche Intelligenz (KI)", "sun'iy intellekt", "KI hilft in vielen Bereichen, zum Beispiel im Unterricht."),
]
WORDS = [{"word": w, **({"article": a} if a else {}), "translation": u, "example": e, "group": "Technik und Digitalisierung"} for a, w, u, e in _WORTE]

UEBUNGEN = [
    exercise("Sätze mit zweiteiligen Konnektoren bauen", [
        order("Ich nutze weder ein Tablet noch eine Smartwatch"),
        order("Ich arbeite teils im Homeoffice, teils im Büro"),
        order("Je mehr ich lerne, umso sicherer fühle ich mich"),
        order("Das Smartphone ist zwar praktisch, aber auch ablenkend"),
        order("Ich nutze entweder Windows oder macOS"),
    ], "Bringen Sie die Wörter in die richtige Reihenfolge (Beispiele aus dem Buch, S. 205).", source="vizu"),
]
ABSCHLUSSTEST = [
    mc("„weder … noch“ bedeutet …", ["keines von beiden", "beides", "eine Alternative"], "A"),
    mc("„entweder … oder“ bedeutet …", ["eine Alternative", "beides", "keines von beiden"], "A"),
    mc("Ich nutze sowohl das Smartphone ___ den Laptop.", ["als auch", "noch", "oder"], "A"),
    mc("Je schneller das Internet ist, ___ besser kann man arbeiten.", ["desto", "aber", "sondern"], "A"),
    mc("Ich informiere mich nicht nur online, ___ in Büchern.", ["sondern auch", "als auch", "noch"], "A"),
    order("Einerseits erleichtert Technik unser Leben, andererseits birgt sie auch Risiken"),
    mc("Wo hat Juan gewohnt?", ["bei einer Gastfamilie", "im Hotel", "im Wohnheim"], "A", "Lesen Teil 1."),
    mc("Wie lange darf man Bücher in der Stadtbibliothek ausleihen?", ["28 Tage", "7 Tage", "14 Tage"], "A", "Lesen Teil 5."),
    mc("„der Datenschutz“ bedeutet auf Usbekisch …", ["ma'lumotlar himoyasi", "bulutli xotira", "simsiz internet"], "A"),
    mc("„hochladen“ bedeutet …", ["yuklab qo'ymoq", "yuklab olmoq", "o'chirmoq"], "A"),
]


def _folien(frage: str, titel: str, heimat: str) -> str:
    return (f"Sie sollen Ihren Zuhörern ein aktuelles Thema präsentieren: {titel}\nFolie 1: Stellen Sie das Thema vor („{frage}“) und erklären Sie "
            "Inhalt und Struktur.\nFolie 2: Berichten Sie von Ihrer Situation oder einem Erlebnis (Meine persönlichen Erfahrungen).\n"
            f"Folie 3: Berichten Sie von der Situation in Ihrem Heimatland ({heimat}) und geben Sie Beispiele.\nFolie 4: Nennen Sie Vor- und Nachteile "
            "und Ihre Meinung, mit Beispielen.\nFolie 5: Beenden Sie die Präsentation und bedanken Sie sich bei den Zuhörern.")


def _hoeren(n: int, title: str, page: int, instruction: str, questions: list[dict]) -> dict:
    return base(L, "hoeren", n, title, page=page, key_pending=True, instruction=instruction, questions=questions, max_score=len(questions),
                metadata=key_meta("pending", "Audio und Lösung fehlen im Quellmaterial — Audio hochladen und Lösung festlegen."))


def items() -> list[dict]:
    lesen = [
        (1, "Lesen Teil 1: E-Mail aus Tübingen", 209, "Lesen Sie den Text. Sind die Aussagen richtig oder falsch?",
         [{"title": "Sprachkurs in Tübingen", "text": TUEBINGEN}], LESEN_1, 6),
        (2, "Lesen Teil 2: Zirkus Knie und Mütter", "210-211", "Wählen Sie bei jeder Aufgabe die richtige Lösung a, b oder c.",
         [{"title": "„Zirkus Knie“ zu Gast in Darmstadt", "text": ZIRKUS}, {"title": "Mütter wollen immer nur das Beste", "text": MUETTER}], LESEN_2, 6),
        (3, "Lesen Teil 3: Zu verschenken", "212-213", "Welche Anzeige passt? Für eine Situation gibt es keine passende Anzeige (0).",
         [{"title": "Anzeigen A–J", "text": ANZEIGEN}], LESEN_3, 7),
        (4, "Lesen Teil 4: Hundeführerschein", 214, "Ist die Person für einen „Hundeführerschein“? Ja oder Nein?",
         [{"title": "Aus einem Internetforum", "text": HUNDE}], LESEN_4, 7),
        (5, "Lesen Teil 5: Benutzungsordnung der Stadtbibliothek", 215, "Lesen Sie die Ordnung und wählen Sie die richtige Lösung.",
         [{"title": "Benutzungsordnung der Stadtbibliothek", "text": BIBLIOTHEK}], LESEN_5, 4),
    ]
    return [
        base(L, "kompetenz", 1, "Einführung: B1 12. Unterricht", source="vizu", page=203, competency="EINFUEHRUNG", html=EINFUEHRUNG_HTML),
        base(L, "frage", 1, "Frage des Themas: Welche technischen Geräte nutzen Sie oft?", page=204, prompt="Welche technischen Geräte nutzen Sie oft?",
             questions=["Smartphone", "Laptop / Computer", "Tablet"], min_duration=30, max_duration=150, metadata={"book_samples": {
                 "Smartphone": "Ich nutze mein Smartphone oft, weil ich damit kommuniziere, surfe und viele Apps benutze.",
                 "Laptop / Computer": "Ich nutze meinen Laptop oft, weil ich damit lerne, arbeite und im Internet Informationen suche.",
                 "Tablet": "Ich nutze mein Tablet oft, weil ich damit Videos schaue, lese und Online-Kurse mache."}}),
        base(L, "grammatik", 1, "Grammatik: Zweiteilige Konnektoren", page="205-206", rules=[{"title": "Zweiteilige Konnektoren", "html": GRAMMAR_HTML}],
             exercises=GRAMMATIK_SETS, metadata={"note": "Lösungen von VIZU: mehrere passende Konnektoren werden anerkannt."}),
        completion(L, 4, "Grammatik Aufgabe 2: Sätze verbinden", 207, "Verbinden Sie die zwei Sätze mit dem passenden zweiteiligen Konnektor.", SAETZE_2),
        completion(L, 5, "Grammatik Aufgabe 3: Sätze verbinden", 208, "Verbinden Sie die zwei Sätze mit dem passenden zweiteiligen Konnektor.", SAETZE_3),
        *[base(L, "lesen", n, title, page=page, instruction=instruction, passages=passages, questions=questions, max_score=score,
               metadata=key_meta("vizu")) for n, title, page, instruction, passages, questions, score in lesen],
        _hoeren(1, "Hören Teil 1: Fünf kurze Texte", 216, "Sie hören fünf kurze Texte zweimal. Zu jedem Text lösen Sie zwei Aufgaben.", HOEREN_1),
        _hoeren(2, "Hören Teil 2: Studieren in der Schweiz", 217, "Sie hören einen Vortrag über Studienmöglichkeiten in der Schweiz einmal.", HOEREN_2),
        _hoeren(3, "Hören Teil 3: Gespräch über Sport", 218, "In der U-Bahn unterhalten sich ein junger Mann und eine junge Frau über Sport. Richtig oder falsch?",
                HOEREN_3),
        _hoeren(4, "Hören Teil 4: Diskussion — Medikamente für Tiere", 219, "Sie hören die Diskussion zweimal. Wer sagt was?", HOEREN_4),
        base(L, "schreiben", 1, "Schreiben Teil 1: E-Mail — Ein neuer Laptop", page=220, task_type="email",
             prompt="Sie suchen für Ihre Arbeit einen Laptop. Schreiben Sie an einen Freund / eine Freundin eine E-Mail (circa 80 Wörter):\n"
                    "1. Was wollen Sie sich anschaffen?\n2. Begründen Sie, warum der Computer, den Sie jetzt haben, nicht mehr ausreicht.\n"
                    "3. Machen Sie einen Vorschlag, wo man solche Sachen finden kann (im Internet / in Geschäften).\n4. Bitten Sie um Rat.\n"
                    "Achten Sie auf Anrede, Einleitung, Reihenfolge und Schluss.",
             audience="Freund / Freundin (informell)", min_words=60, max_words=130, time_limit=20,
             metadata={"note": "Buch S. 220 ist stellenweise unvollständig — Aufgabe sinngemäß ergänzt (Punkt 4)."}),
        base(L, "schreiben", 2, "Schreiben Teil 2: Gästebuch — Die Zukunft der Großstädte", page=221, task_type="opinion",
             prompt="Nach einer Fernsehdiskussion „Die Zukunft der Großstädte“ lesen Sie im Online-Gästebuch: Karla: „In früheren Zeiten schien das Leben in "
                    "der Großstadt klare Vorteile zu bieten. Auch ich, aufgewachsen in einer langweiligen Kleinstadt, habe nach der Schule mein Glück in der "
                    "Großstadt gesucht. Heute würde ich es mir wahrscheinlich anders überlegen.“\n\nSchreiben Sie Ihre Meinung (circa 80 Wörter). Beziehen "
                    "Sie sich auf Karlas Beitrag, gehen Sie auf Chancen und Probleme von Großstädten ein und begründen Sie Ihre Meinung.",
             audience="Online-Gästebuch", min_words=60, max_words=150, time_limit=25),
        base(L, "sprechen", 1, "Sprechen Teil 1: Gemeinsam planen — Aktion für ein Schulprojekt", page=222, topic="Spendenaktion für ein Schulprojekt",
             prompt="Ein Projekt fördert den Bau von Kindergärten und Grundschulen in Entwicklungsländern. Sie wollen eine Aktion organisieren. Planen Sie "
                    "gemeinsam: Wer kann mitmachen? Wann und wo? Wie auf die Aktion aufmerksam machen? Wie Geld sammeln?",
             questions=["Wer macht mit?", "Wann und wo?", "Werbung", "Geld sammeln"], response_type="dialog", min_duration=90, max_duration=180,
             speech_goal="Vorschläge machen, reagieren, gemeinsam entscheiden."),
        base(L, "sprechen", 2, "Sprechen Teil 2: Präsentation — Reicht Englisch?", page=223, topic="„Ich kann Englisch – das reicht doch!“",
             prompt=_folien("Ich kann Englisch – das reicht doch!", "Braucht man noch weitere Fremdsprachen außer Englisch?", "die Beliebtheit von Englisch"),
             questions=["Thema", "Erfahrungen", "Heimatland", "Vor- und Nachteile", "Abschluss"], response_type="monolog", preparation_time=300,
             min_duration=120, max_duration=180, speech_goal="Präsentation mit fünf Folien."),
        base(L, "sprechen", 3, "Sprechen Teil 2: Präsentation — Studium und Berufschancen", page=224, topic="„Ich möchte unbedingt studieren!“",
             prompt=_folien("Ich möchte unbedingt studieren!", "Bedeutet ein Studium bessere Berufschancen?", "die Beliebtheit von Universitätsstudien"),
             questions=["Thema", "Erfahrungen", "Heimatland", "Vor- und Nachteile", "Abschluss"], response_type="monolog", preparation_time=300,
             min_duration=120, max_duration=180, speech_goal="Präsentation mit fünf Folien."),
        base(L, "wortschatz", 1, "Wortschatz: Technik und Digitalisierung — 15 Wörter", page=225, words=WORDS, exercises=vocab_match_sets(WORDS),
             auto_practice=False, metadata={"note": "Das Buch gibt Beispielsätze; die usbekischen Übersetzungen stammen von VIZU."}),
        base(L, "schreiben", 6, "Wortschatz-Aufgabe: 5 Wörter — eigene Sätze", page=225, task_type="other",
             prompt="Wählen Sie 5 Wörter aus der Liste und schreiben Sie je einen eigenen Satz zum Thema „Technik und Digitalisierung“. Redemittel: Ich "
                    "nutze …, um … zu … · Das finde ich (nicht) wichtig, weil … · In Zukunft möchte ich …\n\n"
                    + "\n".join(f"{i}. {(a + ' ') if a else ''}{w}" for i, (a, w, _, _) in enumerate(_WORTE, start=1)),
             min_words=30, max_words=200, time_limit=15),
        base(L, "uebungen", 1, "Übungen: B1 12. Unterricht", source="vizu", exercises=UEBUNGEN),
        base(L, "yakuniy", 1, "Abschlusstest: B1 12. Unterricht", source="vizu",
             instruction="Abschlusstest zu zweiteiligen Konnektoren, Lesen und Wortschatz.", questions=ABSCHLUSSTEST),
        base(L, "kompetenz", 2, "Zusammenfassung: B1 12. Unterricht", source="vizu", competency="ZUSAMMENFASSUNG", html=ZUSAMMENFASSUNG_HTML),
    ]
