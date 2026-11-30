"""B1 20. Unterricht — Recht und Regeln im Alltag — Grammatik: Präpositionen laut, nach, zufolge (book pp. 386-409; p.410 ends the book).

Book: title p.386, Frage des Themas p.387, laut / nach / zufolge p.388, Aufgaben 1-2 p.389-390, Aufgabe 3 (own sentences) p.391, Lesen Teil 1
(E-Mail Panne im Lift) p.392, Teil 2 (Alternativpädagogik; Cebit) p.393-394, Teil 3 (Kurse, Anzeigen A-J, F = example) p.395-396, Teil 4
(Internet-Ausweis) p.397, Teil 5 (Parkordnung) p.398, Hören Teil 1-4 p.399-402 (no audio in the source), Schreiben Teil 1-3 p.403-405,
Sprechen Teil 1 p.406, Teil 2 p.407-408, Wortschatz p.409.

Book defect: p.393 one printed line is unreadable (read as "Nun erhält die Reformlandschaft Wiens ab dem kommenden Schuljahr …")."""

from . import anzeigen, base, exercise, gap, intro_html, key_meta, mc, mc_pending, order, summary_html, tf, vocab_match_sets

L = 20
LESSON_TITLE = "Recht und Regeln im Alltag"
LESSON_DESCRIPTION = "Thema: Recht und Regeln im Alltag · Grammatik: Präpositionen laut, nach, zufolge"
AUDIO: dict = {}

EINFUEHRUNG_HTML = intro_html(
    20, "Recht und Regeln im Alltag", "Präpositionen laut, nach, zufolge",
    ["ma'lumot manbasini aytish: laut, nach, zufolge + Dativ;", "predlogning gapdagi o'rni (otdan oldin yoki keyin);",
     "huquq va qoidalar so'zlari."],
    ["kundalik qoidalar haqida fikr bildirasiz;", "xat, maqola, kurs e'lonlari, forum va park tartibini o'qiysiz;",
     "to'rt qismli Hören topshiriqlarini bajarasiz;", "xat, fikr va rasmiy uzr xati yozasiz;", "uy bayramini birga rejalashtirasiz va taqdimot qilasiz."])

ZUSAMMENFASSUNG_HTML = summary_html(20, [
    "<strong>laut, nach, zufolge</strong> stehen mit dem <strong>Dativ</strong> und nennen eine Quelle oder Grundlage.",
    "<strong>nach</strong> nennt auch Zeit und Reihenfolge: nach der Arbeit, nach einer Stunde.",
    "<strong>zufolge</strong> steht nach dem Nomen: den Medien zufolge.",
    "<strong>Recht und Regeln:</strong> das Gesetz, die Regel, die Strafe, der Vertrag, das Verbot, die Pflicht.",
])

GRAMMAR_HTML = (
    "<h3>Präpositionen: laut, nach, zufolge</h3><p>Drei wichtige Präpositionen für Informationen und Quellen.</p>"
    "<table><thead><tr><th></th><th>laut</th><th>nach</th><th>zufolge</th></tr></thead><tbody>"
    "<tr><td>Bedeutung</td><td>nach den Angaben einer Person oder eines Dokuments; so wie es in einer Quelle steht</td>"
    "<td>nach einer Zeit; nach einer Reihenfolge; nach einer Methode, Regel oder Meinung</td>"
    "<td>nach den Informationen, Angaben oder Aussagen von jemandem / etwas</td></tr>"
    "<tr><td>Struktur</td><td>laut + Dativ</td><td>nach + Dativ</td><td>zufolge + Dativ</td></tr></tbody></table>"
    "<h4>Beispiele mit laut</h4><ul><li>Laut dem Wetterbericht wird es morgen sonnig.</li><li>Laut meiner Freundin ist der Film sehr "
    "interessant.</li><li>Laut einer Studie schlafen Jugendliche zu wenig.</li></ul>"
    "<h4>Beispiele mit nach</h4><ul><li>Nach der Arbeit gehe ich nach Hause.</li><li>Wir fahren nach dem Plan.</li>"
    "<li>Nach meiner Meinung ist das eine gute Idee.</li><li>Nach den Regeln darf man hier nicht parken.</li></ul>"
    "<h4>Beispiele mit zufolge</h4><ul><li>Den Medien zufolge steigt die Inflation.</li>"
    "<li>Der Statistik zufolge leben immer mehr Menschen in Städten.</li><li>Meinen Informationen zufolge beginnt der Kurs nächste Woche.</li>"
    "<li>Ihren Angaben zufolge ist das Projekt erfolgreich.</li></ul>"
    "<h4>Merke!</h4><ul><li>laut, nach und zufolge werden mit dem Dativ verwendet.</li>"
    "<li>Sie geben die Quelle, den Zeitpunkt, die Reihenfolge oder die Grundlage einer Information an.</li>"
    "<li>Sie stehen meist am Satzanfang, können aber auch mitten im Satz stehen.</li></ul>"
)


def _prep(n: int, sentence: str, answers: str) -> dict:
    """answers: right words separated by "/" (first = the one shown as the key); the choices are written like the gap needs them."""
    accepted = answers.split("/")
    options = ["Laut", "Nach", "Zufolge"] if sentence.startswith("___") else ["laut", "nach", "zufolge"]
    return gap(f"{n}. Welche Präposition passt?", sentence.replace("___", "[[1]]", 1),
               {"1": {"accepted": accepted, "options": options}}, explanation=" / ".join(accepted))


_A1 = [
    ("___ dem Wetterbericht wird es morgen den ganzen Tag regnen.", "Laut/Nach"), ("___ meiner Meinung ist diese Entscheidung nicht richtig.", "Nach"),
    ("Den neuesten Nachrichten ___ ist die Situation unter Kontrolle.", "zufolge/nach"), ("___ der Arbeit gehe ich direkt nach Hause.", "Nach"),
    ("___ einer aktuellen Studie schlafen viele Jugendliche zu wenig.", "Laut/Nach"),
    ("Der Statistik ___ ist die Zahl der Studierenden gestiegen.", "zufolge/nach"), ("___ dem Plan beginnt der Unterricht um 8 Uhr.", "Laut/Nach"),
    ("___ den Angaben der Polizei gab es keine Verletzten.", "Laut/Nach"),
    ("Meinen Informationen ___ findet die Prüfung nächste Woche statt.", "zufolge/nach"), ("___ einer Stunde beginnt unser Deutschkurs.", "Nach"),
    ("___ der Regel darf man hier nicht parken.", "Nach/Laut"), ("Dem Bericht ___ wurde das neue Projekt erfolgreich abgeschlossen.", "zufolge/nach"),
    ("___ meiner Erfahrung ist regelmäßiges Üben sehr wichtig.", "Nach"), ("___ dem Essen trinken wir gemeinsam einen Kaffee.", "Nach"),
    ("Den Experten ___ wird sich das Klima weiter verändern.", "zufolge/nach"),
    ("___ den neuesten Informationen bleibt das Museum heute geschlossen.", "Laut/Nach"),
]
_A2 = [
    ("___ dem Wetterbericht bleibt es heute trocken.", "Laut/Nach"), ("___ dem Unterricht gehen die Studenten in die Bibliothek.", "Nach"),
    ("Den offiziellen Angaben ___ ist die Straße wieder geöffnet.", "zufolge/nach"), ("___ meiner Meinung sollten wir früher anfangen.", "Nach"),
    ("Der Studie ___ bewegen sich viele Menschen zu wenig.", "zufolge/nach"), ("___ den Regeln müssen alle Teilnehmer pünktlich sein.", "Nach/Laut"),
    ("___ einer Stunde beginnt die nächste Prüfung.", "Nach"), ("Den Medien ___ wurde das Gesetz gestern verabschiedet.", "zufolge/nach"),
    ("___ dem Gespräch mit dem Lehrer habe ich die Aufgabe besser verstanden.", "Nach"),
    ("___ einer Umfrage lernen viele Jugendliche Fremdsprachen online.", "Laut/Nach"),
    ("Der Polizei ___ wurde das gestohlene Fahrrad gefunden.", "zufolge/nach"), ("___ dem Abendessen sehen wir einen Film.", "Nach"),
    ("___ den neuesten Berichten ist der Flughafen wieder geöffnet.", "Laut/Nach"), ("___ meiner Ansicht ist die Lösung zu kompliziert.", "Nach"),
    ("Den Prognosen ___ steigen die Preise im nächsten Jahr.", "zufolge/nach"), ("___ dem Gesetz müssen die Angaben korrekt sein.", "Laut/Nach"),
]
GRAMMATIK_SETS = [
    exercise("Aufgabe 1: Die richtige Präposition", [_prep(n, *row) for n, row in enumerate(_A1, start=1)],
             "Ergänzen Sie laut, nach oder zufolge. Achten Sie auf die Bedeutung und den Dativ (Buch S. 389)."),
    exercise("Aufgabe 2: Wählen Sie die Präposition", [_prep(n, *row) for n, row in enumerate(_A2, start=1)],
             "Achten Sie auf die Bedeutung des Satzes und die Stellung der Präposition (Buch S. 390)."),
]
AUFGABE_3 = [
    "Wetterbericht / morgen / sonnig sein", "meine Meinung / diese Idee / sehr gut sein", "Nachrichten / die Regierung / neue Maßnahmen beschließen",
    "der Arbeit / ich / meine Freunde treffen", "eine Studie / viele Menschen / zu wenig schlafen", "Statistik / die Zahl der Touristen / steigen",
    "der Plan / der Zug / um 10 Uhr abfahren", "Polizei / niemand / verletzt werden", "meine Informationen / die Veranstaltung / morgen stattfinden",
    "zwei Stunden / wir / eine Pause machen", "die Regeln / man / hier / nicht rauchen dürfen", "Bericht / das Projekt / erfolgreich sein",
    "meine Erfahrung / regelmäßiges Lernen / wichtig sein", "dem Essen / wir / spazieren gehen", "Experten / die Temperaturen / weiter steigen",
    "neuesten Informationen / die Bibliothek / heute geschlossen bleiben",
]

# ---------- Lesen ----------
LIFT = (
    "Betreff: Panne im Lift — heute, 18:10 Uhr\n"
    "Grüezi Hannelore,\ndu wirst nicht glauben, was mir vorgestern passiert ist!\n"
    "Wie du weißt, bin ich für die Organisation des Internationalen Symposiums für Pathologie verantwortlich, das hier in Luzern stattfindet. Zu dieser "
    "Veranstaltung kommen viele ausländische Gäste, nur kommen sie nicht alle zu vernünftigen Zeiten. So musste ich einer Ärztin aus Vietnam, deren "
    "Maschine nachts um halb vier in Zürich landete und die kein Deutsch und nur etwas Englisch sprach, versprechen, sie abzuholen und ins Hotel zu "
    "bringen.\n"
    "Als ich mit knapp drei Stunden Schlaf aus der Wohnung gehen wollte, warf ich einen Blick durchs Fenster und sah, dass es stark regnete. Da zog ich "
    "automatisch die Cordjacke aus und den Regenmantel an. Da ich in der fünften Etage wohne und in Eile war, nahm ich den Lift. Was dann folgte? Der "
    "verdammte supermoderne Lift blieb zwischen der dritten und der vierten Etage stehen! Verärgert griff ich in die rechte Manteltasche. Kein Handy! In "
    "der linken war es auch nicht. Mein Gott, ich hatte mein Handy in der Cordjacke vergessen!\n"
    "Was tun? Ich konnte nicht warten, bis jemand kommt und merkt, dass der Lift außer Betrieb ist. Ich begann um Hilfe zu schreien, schlug mit den "
    "Fäusten gegen die Wand. Zum Glück bekam ich genug Luft, denn es dauerte eine halbe Stunde, bis ein Bewohner der dritten Etage wach wurde und den "
    "Not-Service rief. Es verging eine weitere halbe Stunde, bis die Techniker kamen und mich befreiten. Ich war verzweifelt, schnappte mein Handy und "
    "fuhr los nach Zürich.\n"
    "Während der Fahrt überlegte ich, dass ich keine Handynummer und auch kein Foto von Frau Hong hatte. Mist! Als ich jedoch kurz nach halb fünf in die "
    "fast menschenleere Wartehalle des Flughafens stürzte, sah ich nur eine Asiatin dort sitzen, die mich freundlich anlächelte. Das war meine Frau Hong! "
    "Wie sie mir sagte, hatte sie meine Verspätung für normal gehalten, und außerdem wusste sie nicht wohin. Warum sie mich nicht auf dem Handy angerufen "
    "hat, hab’ ich nicht gefragt. Ende gut, alles gut!\n"
    "Geh nie ohne Handy aus der Wohnung!\nHorst")
LESEN_1 = [
    tf("1. Horst hat in dieser Nacht nur bis 03:30 Uhr geschlafen.", False,
       "Um halb fünf war er schon in Zürich, davor saß er eine Stunde im Lift."),
    tf("2. Horst hatte sein Handy im Büro vergessen.", False, "„… in der Cordjacke vergessen“"),
    tf("3. Die Schreie von Horst haben einen der Hausbewohner geweckt.", True, "„… bis ein Bewohner der dritten Etage wach wurde“"),
    tf("4. Horst war für eine halbe Stunde im Aufzug gefangen.", False, "Eine halbe Stunde und „eine weitere halbe Stunde“."),
    tf("5. Horst konnte Frau Hong weder kontaktieren noch erkennen.", True, "„keine Handynummer und auch kein Foto“"),
    tf("6. Frau Hong hat sich über die Verspätung von Horst nicht gewundert.", True, "„hatte sie meine Verspätung für normal gehalten“"),
]
BILDUNG = (
    "Alternativpädagogik mit Diplom\n"
    "Eltern, die grundsätzlich an alternativen Schulformen wie Waldorf oder Montessori interessiert wären, entscheiden sich oft dagegen, weil die meisten "
    "der Schulen nicht bis zur Matura (österreichisch für Abitur) führen. Nun erhält die Reformlandschaft Wiens ab dem kommenden Schuljahr ein neues "
    "Angebot: Im „Campus Wien West“ können Jugendliche, die zuvor eine Waldorf- oder Montessori-Schule besucht haben, zwei Jahre lang ein gemeinsames "
    "Programm absolvieren, das mit dem Diplom „International Baccalaureate“ (IB) abschließt, das bis zur Hochschulreife führt. Mit diesem Diplom kann man "
    "an jeder Universität weltweit studieren.\n"
    "Das „International Baccalaureate“ (IB) kommt den Vorstellungen von Alternativpädagogik ziemlich nahe. Einerseits müssen die Schüler aus sechs "
    "Fächergruppen jeweils eine Disziplin wählen. Obligatorisch ist das Belegen der Muttersprache, im Bereich Naturwissenschaft kann aber beispielsweise "
    "Biologie gewählt werden, im Bereich Gesellschaft Geschichte, in der Fächergruppe Kunst Film oder Tanz. Dazu kommen Dinge wie vorwissenschaftliches "
    "Arbeiten, soziales Engagement oder „Theorie des Wissens“.\n"
    "Außerdem ist das IB-Programm bilingual ausgerichtet. Ein Teil des Unterrichts wird auf Englisch absolviert und dann auch in dieser Sprache die "
    "Abschlussprüfung abgelegt. Diese erfolgt übrigens in der Schule selbst – gleichzeitig an allen weltweit rund 2700 IB-Standorten. Die "
    "Prüfungsarbeiten werden allerdings nicht an der Schule korrigiert, sondern an die IB-Zentrale gesandt, die sich in England befindet.\n"
    "(aus einer österreichischen Zeitung)")
CEBIT = (
    "Technik-Ausstellung Cebit eröffnet\n"
    "Für die kommenden Tage schlägt das Herz der Technik in Hannover auf der Cebit, einer der größten und wichtigsten Veranstaltungen für Computer, "
    "Informationstechnologie und Telekommunikation.\n"
    "Unternehmen jeder Größe, vom Weltkonzern bis zum Zwergunternehmen, zeigen auf der Cebit ihre Produkte. Allerdings wird Cebit kleiner – zumindest an "
    "der Zahl der Aussteller gemessen. Auf der Schau in Hannover werden 4.100 Aussteller die Besucher über Neuheiten aus der Technik-Branche informieren "
    "und ihre neuen Entwicklungen vorstellen; das sind etwa 100 weniger als im vergangenen Jahr. Die Hälfte der ausstellenden Unternehmen kommt aus "
    "insgesamt 70 Ländern weltweit, der Rest sind deutsche Firmen. Wie in den vergangenen Jahren wird mit mehr als 300.000 Besuchern gerechnet.\n"
    "Schuld an dem geringeren Interesse der Aussteller an der Cebit ist einerseits der starke Euro, der viele Unternehmen davon abhält, einen Messestand "
    "zu buchen. Zudem stehen besonders südeuropäische Unternehmen infolge der Wirtschaftskrise unter Druck und müssen sparen. Ein weiterer Grund für das "
    "Minus ist die Tatsache, dass zahlreiche kleinere Unternehmen in Asien durch größere aufgekauft worden sind.\n"
    "Heiß diskutiert wird auf der Cebit auch der Mangel an Fachkräften in der Technik-Branche, weil entsprechende Maßnahmen der europäischen Regierungen "
    "ausbleiben. Falls nichts unternommen wird, könnten bald europaweit 900.000 Arbeitsplätze unbesetzt bleiben, was sich als Problem für das "
    "Wirtschaftswachstum erweisen könnte.\n(aus einer deutschen Regionalzeitung)")
LESEN_2 = [
    mc("7. In diesem Text geht es um …", ["die zunehmenden Schülerzahlen an alternativen Schulen.", "eine interessante Alternative zum Abitur.",
                                          "eine neue Hochschule, die in Wien eröffnet wurde."], "B"),
    mc("8. Die Abschlussprüfung …", ["findet in deutscher und englischer Sprache statt.", "wird in England korrigiert.",
                                     "kann man nicht an allen IB-Schulen der Welt ablegen."], "B", "„an die IB-Zentrale gesandt … in England“"),
    mc("9. An den IB-Schulen kann man …", ["aus sechs Gruppen jeweils ein Fach auswählen.", "die Muttersprache durch ein anderes Fach ersetzen.",
                                           "Wissenschaftler bei ihrer Arbeit unterstützen."], "A"),
]
LESEN_2B = [
    mc("10. In diesem Text geht es um …", ["die Zukunft der Cebit in Hannover.",
                                           "neue Produkte und Entwicklungen im Bereich der Hochtechnologie.",
                                           "technische Berufe, die in Gefahr sind."], "B"),
    mc("11. Es wird viel diskutiert über …", ["die vielen offenen Stellen in der Hochtechnologie.", "die zu kleinen Messestände.",
                                              "die vielen neuen asiatischen Firmen."], "A", "„der Mangel an Fachkräften“"),
    mc("12. Dieses Jahr …", ["kommen die meisten Aussteller aus Deutschland.", "gibt es auf der Cebit weniger Teilnehmer.",
                             "werden weniger Besucher als früher erwartet."], "B", "„etwa 100 weniger als im vergangenen Jahr“"),
]
KURSE = "\n".join([
    "A — Frankfurt für Neubürger: In einer Reihe von Spaziergängen lernen die „Neuen“ die Stadt kennen und erfahren Wichtiges zur Stadtgeschichte und "
    "-kultur sowie Wissenswertes zu den Frankfurter Sprach-, Ess- und Trinkgewohnheiten.",
    "B — Spiel der Könige für Anfänger: Wie einfach Schach zu erlernen ist, werden Sie schnell merken. Sie lernen Spielregeln und Züge und entwickeln "
    "ein erstes Verständnis für Taktik und Strategie.",
    "C — Lassen Sie Ihren Kopf arbeiten! Wir müssen unser Gedächtnis trainieren und unsere Konzentrationsfähigkeit verbessern. Spannende Übungen für "
    "das tägliche Fitnesstraining Ihres Gehirns.",
    "D — Kommunikationstraining zu zweit: Das Geheimnis glücklicher Paare ist das gelungene Gespräch. Gute Kommunikation ist erlernbar.",
    "E — Frankfurter Bühnen: Wir sehen uns gemeinsam mehrere Theaterstücke an und diskutieren mit bekannten Theatermenschen über Inszenierungen und "
    "Stücke.",
    "F — (Beispiel) „Do-it-yourself“ für Frauen: Wir zeigen Ihnen, wie Sie alltägliche Arbeiten in Ihrer Wohnung selbst erledigen können.",
    "G — Kunst-Seminar: An wöchentlich wechselnden Orten besuchen Sie Ausstellungen aller Kunstrichtungen und erfahren Neuigkeiten aus der Frankfurter "
    "Kunstszene mit ihren über 50 Galerien und Kunstmuseen.",
    "H — Von der Gruppe 47 bis heute: Die neuere deutschsprachige Literatur ist unser Thema, mit dem Schwerpunkt auf der aktuellen Buchproduktion und "
    "ihren Autoren.",
    "I — Positive Kommunikation in Alltag und Beruf: Der beste Weg zur Konfliktlösung ist die gewaltfreie Kommunikation, die zu einer neuen Form des "
    "Umgangs mit den Mitmenschen führt.",
    "J — Bilder mit Hand und Fuß: Wir ziehen mit dem Fotoapparat durch die Stadt, betrachten unsere Umgebung neu und entdecken das Ungewöhnliche im "
    "Gewöhnlichen.",
])
LESEN_3 = [anzeigen("Welche Anzeige passt zu welcher Situation? (Jede Anzeige nur einmal; F ist das Beispiel; „0“ = keine passt.)", [
    "Kevin möchte seine Computerkenntnisse verbessern.", "Dorothea möchte gern Schach spielen lernen.",
    "Marek hat oft Streit mit Kollegen im Büro.", "Sandra interessiert sich für Kunst im Allgemeinen, besonders für Malerei.",
    "Haralds besonderes Interesse gilt der deutschsprachigen Literatur der Gegenwart.",
    "Irmgard lebt erst seit einem Monat in Frankfurt und kennt die Stadt noch nicht so gut.", "Karstens Hobby ist Fotografieren."],
    "ABCDEFGHIJ", ["0", "B", "I", "G", "H", "A", "J"])]
AUSWEIS = "\n".join([
    "In einem Forum: Sollte jeder Internet-Nutzer einen besonderen Ausweis haben, damit Missbrauch des Netzes verhindert wird?",
    "20 — Roswitha, 55, Augsburg: Ein Internetausweis wäre die Vorstufe zur totalen Internetkontrolle. Die Gedanken sind frei. Das soll so bleiben.",
    "21 — Yvonne, 34, Aachen: Was ist der eigentliche Zweck dieser Geschichte? Wenn die freie Meinungsäußerung auf diese Weise kriminalisiert wird, "
    "dann sehe ich wirklich schwarz für unsere ach so fortschrittliche Gesellschaft.",
    "22 — Dietmar, 57, Mönchengladbach: Warum muss jeder, der Auto fahren möchte, zuerst den Führerschein machen? Damit er bei Verstößen zur "
    "Rechenschaft gezogen werden kann. Warum soll es dann im Internet total anders sein?",
    "23 — Jannik, 42, Gelsenkirchen: Bitte nicht noch mehr Bürokratie! Wir haben schon genug Gesetze. Ein Ausweis ist meines Erachtens absolut unnötig.",
    "24 — Ramona, 46, Braunschweig: Ich habe starke Zweifel, ob die Anonymität im Netz immer von Vorteil ist. Warum sollte man sich im Internet nicht "
    "zu seiner Identität bekennen, wenn man nichts zu verbergen hat?",
    "25 — Bruno, 29, Chemnitz: Diese Diskussion ist völlig sinnlos, denn bereits heute kann man jeden Rechner anhand der IP-Adresse identifizieren. "
    "Diese Art von Big Brother brauchen wir nicht!",
    "26 — Patrizia, 39, Kiel: Dass das Internet der gesamten Menschheit gehört, hat nicht zu bedeuten, dass es keinen Gesetzen folgen muss. Ich würde "
    "für die Einführung eines internationalen Internetausweises plädieren.",
])
_AUSWEIS = [(20, "Roswitha", "B"), (21, "Yvonne", "B"), (22, "Dietmar", "A"), (23, "Jannik", "B"), (24, "Ramona", "A"), (25, "Bruno", "B"),
            (26, "Patrizia", "A")]
LESEN_4 = [mc(f"{n}. {name}: Ist die Person für die Einführung eines Internet-Ausweises?", ["Ja", "Nein"], k) for n, name, k in _AUSWEIS]
PARK = "\n".join([
    "Benutzungsordnung für Parkbesucher",
    "• Der Aufenthalt im Park ist nur während der Öffnungszeiten erlaubt. Wir bitten Sie, den Park bei Einbruch der Dunkelheit zu verlassen. Die "
    "jahreszeitlich wechselnden Öffnungszeiten erfahren Sie an den Eingängen. Bei kommerziellen Veranstaltungen kann die Nutzung kurz eingeschränkt "
    "werden.",
    "• Die Wege werden nicht beleuchtet, ein Winterdienst wird nicht durchgeführt. Die Parkleitung übernimmt keine Verantwortung für etwaige Unfälle und "
    "Verletzungen. Das Betreten von Baustellen ist nicht gestattet.",
    "• Zelten und Campen ist grundsätzlich nicht gestattet. Offenes Feuer ist verboten, Ausnahme bildet das Grillen in den ausgewiesenen "
    "Grillbereichen.",
    "• Das Befahren des Parks mit Fahrrädern und Skates ist auf den befestigten Flächen erlaubt, Kraftfahrzeuge, Motorräder und Mofas sind nicht "
    "gestattet. Hunde müssen außerhalb der ausgewiesenen Bereiche an der Leine geführt werden.",
    "• Nicht gestattet sind der Verkauf von Waren jeder Art sowie unangemeldete Veranstaltungen. Foto- und Filmaufnahmen für kommerzielle Zwecke "
    "bedürfen der vorherigen schriftlichen Einwilligung der Parkleitung.",
    "• Bitte nehmen Sie auf Erholung suchende Parkbesucher, Tiere und Pflanzen Rücksicht.",
])
LESEN_5 = [
    mc("27. Im Park darf man auf keinen Fall …", ["fotografieren oder filmen.", "mit sehr großen Besuchergruppen unterwegs sein.",
                                                  "Sachen zum Verkauf anbieten."], "C"),
    mc("28. Die Parkbesucher müssen wissen, …", ["dass man nur an bestimmten Stellen zelten darf.", "dass man sich im Park leicht verletzen kann.",
                                                 "dass man nicht überall im Park grillen kann."], "C"),
    mc("29. Wann der Park für Besucher geöffnet ist, …", ["hängt von den Wetterbedingungen ab.",
                                                          "entscheiden die Organisatoren der verschiedenen Veranstaltungen.",
                                                          "hängt von der Jahreszeit ab."], "C"),
    mc("30. Nicht in den Park dürfen …", ["Motorradfahrer.", "Tiere jeder Art.", "Rad- und Skateboardfahrer."], "A"),
]

# ---------- Hören (no audio in the source) ----------
_H1 = [
    ("Der Kinderspielplatz und das Restaurant werden bald eröffnet.", "Im Restaurant …",
     ["zahlt man für die Getränke nicht.", "essen Kinder gratis.", "kann die Familie auch Lebensmittel einkaufen."]),
    ("Stefanie wird beim Umzug die Hilfe ihrer Freunde brauchen.", "Stefanies neues Zimmer …",
     ["bietet wenig Platz für ihre Bücher.", "ist weit von der Uni entfernt.", "ist billiger als das alte."]),
    ("Sie hören das Programm einer Touristengruppe in Berlin.", "Der Aufenthalt in Potsdam endet …",
     ["mit einem Spaziergang.", "mit der Schlossbesichtigung.", "mit einer Fahrt auf einem See."]),
    ("Das Angebot deckt alle Ausgaben außer der Anreise.", "Das Angebot gilt …",
     ["den ganzen Winter lang.", "bis zum Monatsende.", "bis Ende der Woche."]),
    ("Patrick weiß noch nicht, wie sein Café heißen soll.", "Zurzeit …",
     ["heißt das Café „Studiosus“.", "sucht Patrick eine Aushilfe.", "wird das Café repariert."]),
]
HOEREN_1 = [q for t, (s, frage, opts) in enumerate(_H1, start=1)
            for q in (tf(f"Text {t} — {2 * t - 1}. {s}", None), mc_pending(f"Text {t} — {2 * t}. {frage}", opts))]
HOEREN_2 = [
    mc_pending("11. Die Geschichte des Museum Ludwig beginnt …", ["nicht in Köln.", "kurz vor Kriegsende.", "in einer Kunstausstellung."]),
    mc_pending("12. Peter Ludwig hatte in seiner Jugend …", ["keinen Kontakt zu moderner Kunst.",
                                                            "viele Persönlichkeiten seiner Zeit kennen gelernt.",
                                                            "nationalsozialistische Ansichten."]),
    mc_pending("13. Für die Sammlung des Ehepaars Ludwig …", ["gab es zunächst kein eigenes Gebäude.",
                                                             "wurde sofort ein eigenes Gebäude gebaut.", "zeigten viele Sammler Interesse."]),
    mc_pending("14. Weltbekannt ist das Museum Ludwig …", ["für seinen Konzertsaal, der unter der Erde liegt.",
                                                          "für seine Ähnlichkeit mit dem Kölner Dom.",
                                                          "für seine Sammlung von Werken von Picasso."]),
    mc_pending("15. Die Besucher des Museums …", ["müssen dem vorgezeichneten Weg folgen.", "haben Blick auf die Stadt.",
                                                  "können zwischen 9.000 Werken wählen."]),
]
HOEREN_3 = [tf(f"{n}. {s}", None) for n, s in enumerate([
    "Andreas war eigentlich nie ein guter Schüler.", "Udo ist umgezogen, weil er in der Nähe seiner Mutter wohnen wollte.",
    "Andreas verbringt in letzter Zeit viele Stunden allein zu Hause.", "Für Udo ist es beruhigend zu wissen, dass Andreas zu Hause sitzt.",
    "Ines hätte erwartet, dass der Klassenlehrer Kontakt mit Udo aufnimmt.",
    "Wenn Lehrer sehr viel Arbeit haben, finden sie keine Zeit für die Eltern.", "Ines hat mit Andreas’ Klassenlehrer zusammen studiert."], start=16)]
HOEREN_4 = [mc_pending(f"{n}. Wer sagt das? „{s}“", ["Moderator", "Erwin Jäger", "Margret Graf"]) for n, s in enumerate([
    "Es werden immer mehr für Senioren geeignete Wohnungen gebaut.",
    "Ältere Menschen mögen gemeinsame Aktivitäten mit den anderen Mitbewohnern.", "Senioren leisten im Notfall einander Hilfe.",
    "Viel Bewegung ist gut für die Gesundheit.", "Freizeitangebote für Senioren dürfen nicht zu teuer sein.",
    "Senioren brauchen Handys mit einfacher Bedienung.", "Viele Senioren können mit einem Computer nichts anfangen.",
    "Über-50-Jährige finden keine Arbeit, nur weil sie nicht mehr jung sind."], start=23)]

# ---------- Wortschatz ----------
_WORTE = [
    ("das", "Gesetz", "qonun", "In Deutschland gelten viele Gesetze."), ("die", "Regel", "qoida", "In der Schule gibt es klare Regeln."),
    ("die", "Strafe", "jarima, jazo", "Wer zu schnell fährt, bekommt eine Strafe."),
    ("die", "Polizei", "politsiya", "Bei Problemen rufe ich die Polizei."),
    ("der", "Führerschein", "haydovchilik guvohnomasi", "Ich habe vor einem Jahr meinen Führerschein gemacht."),
    ("der", "Vertrag", "shartnoma", "Wir schließen einen Vertrag."),
    ("die", "Versicherung", "sug'urta", "Eine Versicherung schützt mich im Notfall."),
    ("die", "Pflicht", "majburiyat", "Es ist meine Pflicht, die Steuern zu zahlen."),
    ("das", "Recht", "huquq", "Jeder Mensch hat das Recht auf Bildung."), ("das", "Verbot", "taqiq", "Hier gilt ein Verbot zu rauchen."),
    ("die", "Erlaubnis", "ruxsat", "Ich habe die Erlaubnis, länger zu bleiben."),
    ("die", "Ordnung", "tartib", "Wir halten die Ordnung im Klassenzimmer ein."),
    ("der", "Ausweis", "shaxsiy guvohnoma", "Bitte zeigen Sie Ihren Ausweis."),
    ("die", "Vorschrift", "ko'rsatma, nizom", "Es gibt strenge Vorschriften im Verkehr."),
    ("die", "Steuern", "soliqlar", "Alle Bürger müssen Steuern zahlen."),
    ("die", "Verantwortung", "mas'uliyat", "Wir tragen Verantwortung für die Umwelt."),
]
WORDS = [{"word": w, "article": a, "translation": u, "example": e, "group": "Recht und Regeln im Alltag"} for a, w, u, e in _WORTE]

UEBUNGEN = [
    exercise("Sätze mit laut, nach, zufolge bauen", [
        order("Laut dem Wetterbericht wird es morgen sonnig", tokens=["Laut dem Wetterbericht", "wird", "es", "morgen", "sonnig"]),
        order("Nach der Arbeit gehe ich nach Hause", also=["Ich gehe nach der Arbeit nach Hause"],
              tokens=["Nach der Arbeit", "gehe", "ich", "nach Hause"]),
        order("Den Medien zufolge steigt die Inflation", tokens=["Den Medien zufolge", "steigt", "die Inflation"]),
        order("Ihren Angaben zufolge ist das Projekt erfolgreich", tokens=["Ihren Angaben zufolge", "ist", "das Projekt", "erfolgreich"]),
    ], "Bringen Sie die Satzteile in die richtige Reihenfolge (Beispiele aus dem Buch, S. 388).", source="vizu"),
]
ABSCHLUSSTEST = [
    mc("Welchen Kasus verlangen laut, nach und zufolge?", ["Dativ", "Akkusativ", "Genitiv"], "A"),
    mc("Wo steht „zufolge“?", ["nach dem Nomen", "immer vor dem Nomen", "am Satzende"], "A"),
    mc("___ meiner Meinung ist das richtig.", ["Nach", "Zufolge", "Laut"], "A"),
    mc("___ einer Stunde beginnt der Kurs.", ["Nach", "Laut", "Zufolge"], "A"),
    mc("Der Statistik ___ steigen die Preise.", ["zufolge", "laut", "trotz"], "A"),
    order("Den Experten zufolge wird sich das Klima verändern",
          tokens=["Den Experten zufolge", "wird", "sich", "das Klima", "verändern"]),
    mc("Warum hatte Horst kein Handy dabei?", ["Es war in der Cordjacke.", "Es war im Büro.", "Es war kaputt."], "A", "Lesen Teil 1."),
    mc("Was ist im Park verboten?", ["Waren verkaufen", "spazieren gehen", "auf befestigten Wegen Rad fahren"], "A", "Lesen Teil 5."),
    mc("„das Verbot“ bedeutet auf Usbekisch …", ["taqiq", "ruxsat", "qoida"], "A"),
    mc("„der Vertrag“ bedeutet …", ["shartnoma", "sug'urta", "jarima"], "A"),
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
        (1, "Lesen Teil 1: Panne im Lift", 392, "Lesen Sie den Text. Richtig oder Falsch?", [{"title": "Panne im Lift", "text": LIFT}],
         LESEN_1, 6),
        (2, "Lesen Teil 2: Alternativpädagogik mit Diplom", 393, "Wählen Sie bei jeder Aufgabe die richtige Lösung a, b oder c.",
         [{"title": "Alternativpädagogik mit Diplom", "text": BILDUNG}], LESEN_2, 3),
        (3, "Lesen Teil 2: Technik-Ausstellung Cebit", 394, "Wählen Sie bei jeder Aufgabe die richtige Lösung a, b oder c.",
         [{"title": "Technik-Ausstellung Cebit eröffnet", "text": CEBIT}], LESEN_2B, 3),
        (4, "Lesen Teil 3: Kurse in Frankfurt", "395-396", "Welche Anzeige passt? Für eine Situation gibt es keine passende Anzeige (0).",
         [{"title": "Anzeigen A–J", "text": KURSE}], LESEN_3, 7),
        (5, "Lesen Teil 4: Internet-Ausweis", 397, "Ist die Person für die Einführung eines Internet-Ausweises? Ja oder Nein?",
         [{"title": "Aus einem Internetforum", "text": AUSWEIS}], LESEN_4, 7),
        (6, "Lesen Teil 5: Benutzungsordnung für Parkbesucher", 398, "Lesen Sie die Benutzungsordnung und wählen Sie die richtige Lösung.",
         [{"title": "Benutzungsordnung für Parkbesucher", "text": PARK}], LESEN_5, 4),
    ]
    notes = {2: "Buch S. 393: eine Zeile ist unleserlich gedruckt (sinngemäß ergänzt)."}
    return [
        base(L, "kompetenz", 1, "Einführung: B1 20. Unterricht", source="vizu", page=386, competency="EINFUEHRUNG", html=EINFUEHRUNG_HTML),
        base(L, "frage", 1, "Frage des Themas: Welche Regeln sind in Ihrem Alltag wichtig?", page=387,
             prompt="Welche Regeln sind in Ihrem Alltag besonders wichtig und warum?",
             questions=["Verkehr", "Zusammenleben", "Schule und Beruf"], min_duration=30, max_duration=150),
        base(L, "grammatik", 1, "Grammatik: laut, nach, zufolge", page="388-391",
             rules=[{"title": "Präpositionen: laut, nach, zufolge", "html": GRAMMAR_HTML}], exercises=GRAMMATIK_SETS,
             metadata={"note": "Lösungen von VIZU nach den Regeln im Buch; wo zwei Präpositionen richtig sind, werden beide angenommen."}),
        base(L, "schreiben", 4, "Grammatik Aufgabe 3: Eigene Sätze mit laut, nach, zufolge", page=391, task_type="other",
             prompt="Formulieren Sie mit den vorgegebenen Informationen vollständige Sätze. Verwenden Sie laut, nach oder zufolge in der richtigen "
                    "Struktur.\n\n" + "\n".join(f"{i}. {s}" for i, s in enumerate(AUFGABE_3, start=1)),
             min_words=64, max_words=400, time_limit=20,
             metadata={"note": "Kitobdagi ochiq topshiriq (o'z gaplaringiz) — o'qituvchi / AI tekshiradi."}),
        *[base(L, "lesen", n, title, page=page, instruction=instruction, passages=passages, questions=questions, max_score=score,
               metadata=key_meta("vizu", notes.get(n)))
          for n, title, page, instruction, passages, questions, score in lesen],
        _hoeren(1, "Hören Teil 1: Fünf kurze Texte", 399, "Sie hören fünf kurze Texte zweimal. Zu jedem Text lösen Sie zwei Aufgaben.", HOEREN_1),
        _hoeren(2, "Hören Teil 2: Museum Ludwig", 400, "Sie besuchen das Museum Ludwig in Köln und hören den Audio-Guide (einmal).", HOEREN_2),
        _hoeren(3, "Hören Teil 3: Gespräch über Schulprobleme", 401,
                "Ein Vater spricht mit einer befreundeten Lehrerin über Schulprobleme seines Sohnes. Richtig oder falsch?", HOEREN_3),
        _hoeren(4, "Hören Teil 4: Diskussion — Alltag älterer Menschen", 402, "Sie hören die Diskussion zweimal. Wer sagt was?", HOEREN_4),
        base(L, "schreiben", 1, "Schreiben Teil 1: E-Mail — Aktion für saubere Umwelt", page=403, task_type="email",
             prompt="Sie haben letztes Wochenende bei einer Aktion für saubere Umwelt mitgemacht und wollen einem guten Freund / einer guten Freundin "
                    "darüber berichten. Schreiben Sie eine E-Mail (circa 80 Wörter):\n- Beschreiben Sie: Wie ist die Aktion abgelaufen?\n- Begründen "
                    "Sie: Warum würden Sie gern an weiteren solchen Aktionen teilnehmen?\n- Schlagen Sie vor, Sie bei der nächsten Aktion zu "
                    "begleiten.\nAchten Sie auf Anrede, Einleitung, Reihenfolge und Schluss.", audience="Freund / Freundin (informell)", min_words=60,
             max_words=130, time_limit=20),
        base(L, "schreiben", 2, "Schreiben Teil 2: Blog — Leben im multikulturellen Deutschland", page=404, task_type="opinion",
             prompt="Arno schrieb: „Die Zeiten, in denen das Nebeneinander von Deutschen und Ausländern eher problematisch war, sind zum Glück vorbei. "
                    "Die Deutschen haben viel dazugelernt und viele ausländische Mitbürger haben, glaube ich, positive Aspekte der deutschen Kultur "
                    "akzeptiert und übernommen.“\n\nSchreiben Sie nun Ihre Meinung (circa 80 Wörter).", audience="Blog-Leser", min_words=60,
             max_words=150, time_limit=25),
        base(L, "schreiben", 3, "Schreiben Teil 3: Formelle E-Mail — Termin beim Zahnarzt absagen", page=405, task_type="email",
             prompt="Übermorgen haben Sie einen Termin bei Ihrem Zahnarzt Dr. Dent, den Sie wegen eines unerwarteten Ereignisses nicht wahrnehmen "
                    "können. Schreiben Sie an Dr. Dent: Entschuldigen Sie sich höflich und berichten Sie, warum Sie nicht kommen können (circa 40 "
                    "Wörter). Vergessen Sie nicht die Anrede und die Grußformel.", audience="Dr. Dent (formell)", min_words=30, max_words=80,
             time_limit=15),
        base(L, "sprechen", 1, "Sprechen Teil 1: Gemeinsam planen — Ein Haus-Fest", page=406, topic="Ein Haus-Fest",
             prompt="Sie wohnen in einem Hochhaus mit 120 Wohnungen. Deutsche und ausländische Familien haben kaum Kontakt zueinander. Planen Sie mit "
                    "Ihrem Nachbarn / Ihrer Nachbarin ein Haus-Fest: Wann und wo? Wen und wie informieren und einladen? Essen und Trinken: Wer bringt "
                    "was mit? Musikalische Unterhaltung?", questions=["Wann und wo?", "Einladung", "Essen und Trinken", "Musik"],
             response_type="dialog", min_duration=90, max_duration=180, speech_goal="Vorschläge machen, reagieren, gemeinsam entscheiden."),
        base(L, "sprechen", 2, "Sprechen Teil 2: Präsentation — Leben ohne Handy", page=407, topic="„Ich schick’ dir ’ne SMS!“",
             prompt=_folien("Ich schick’ dir ’ne SMS!", "Leben ohne Handy: unmöglich?!", "die Beliebtheit des Handys"),
             questions=["Thema", "Erfahrungen", "Heimatland", "Vor- und Nachteile", "Abschluss"], response_type="monolog", preparation_time=300,
             min_duration=120, max_duration=180, speech_goal="Präsentation mit fünf Folien."),
        base(L, "sprechen", 3, "Sprechen Teil 2: Präsentation — Online einkaufen", page=408, topic="„Davor habe ich immer noch Angst.“",
             prompt=_folien("Davor habe ich immer noch Angst.", "Sachen über das Internet kaufen", "die Verbreitung von Online-Käufen"),
             questions=["Thema", "Erfahrungen", "Heimatland", "Vor- und Nachteile", "Abschluss"], response_type="monolog", preparation_time=300,
             min_duration=120, max_duration=180, speech_goal="Präsentation mit fünf Folien."),
        base(L, "wortschatz", 1, "Wortschatz: Recht und Regeln im Alltag — 16 Wörter", page=409, words=WORDS, exercises=vocab_match_sets(WORDS),
             auto_practice=False, metadata={"note": "Usbekische Übersetzungen von VIZU."}),
        base(L, "schreiben", 6, "Wortschatz-Aufgabe: 5 Wörter — eigene Sätze", page=409, task_type="other",
             prompt="Wählen Sie 5 Wörter aus der Liste und schreiben Sie je einen eigenen Satz zum Thema „Recht und Regeln im Alltag“.\n\n"
                    + "\n".join(f"{i}. {a} {w}" for i, (a, w, _, _) in enumerate(_WORTE, start=1)),
             min_words=30, max_words=200, time_limit=15),
        base(L, "uebungen", 1, "Übungen: B1 20. Unterricht", source="vizu", exercises=UEBUNGEN),
        base(L, "yakuniy", 1, "Abschlusstest: B1 20. Unterricht", source="vizu",
             instruction="Abschlusstest zu laut, nach, zufolge, Lesen und Wortschatz.", questions=ABSCHLUSSTEST),
        base(L, "kompetenz", 2, "Zusammenfassung: B1 20. Unterricht", source="vizu", competency="ZUSAMMENFASSUNG", html=ZUSAMMENFASSUNG_HTML),
    ]
