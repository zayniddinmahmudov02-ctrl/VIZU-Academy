"""B1 19. Unterricht — Feste und Traditionen — Grammatik: Indirekte Rede, Konjunktiv I (book pp. 362-385).

Book: title p.362, Frage des Themas p.363, indirekte Rede p.364, Aufgaben 1-3 p.365-367, Lesen Teil 1 (Alfreds Blog) p.368, Teil 2 (Junge
Autoren; Not bringt Probleme) p.369-370, Teil 3 (Filme A-J, C = example) p.371-372, Teil 4 (Managergehälter) p.373, Teil 5 (Veloparking)
p.374, Hören Teil 1-4 p.375-378 (no audio in the source), Schreiben Teil 1-3 p.379-381 (the book prints model texts; they are not shown to
students), Sprechen Teil 1 p.382, Teil 2 p.383-384, Wortschatz p.385.

Book defects: p.364 "dass sie nach Berlin fuhren" -> führen (Konjunktiv II); p.367 item 16 is cut off at the page edge ("das Recht auf freie
…"); p.368 one printed line of the blog is unreadable (replaced by "Dort saß ich im Warmen"); p.385 "der Brauch" is listed twice (once
here) and "Bräuch" -> Bräuche; p.382 "informieen" -> informieren."""

from . import anzeigen, base, exercise, gap, intro_html, key_meta, mc, mc_pending, order, summary_html, tf, vocab_match_sets

L = 19
LESSON_TITLE = "Feste und Traditionen"
LESSON_DESCRIPTION = "Thema: Feste und Traditionen · Grammatik: Indirekte Rede (Konjunktiv I)"
AUDIO: dict = {}

EINFUEHRUNG_HTML = intro_html(
    19, "Feste und Traditionen", "Indirekte Rede — Konjunktiv I",
    ["boshqaning gapini yetkazish: dass, ob, W-so'z + Konjunktiv I;", "shakl Indikativ bilan bir xil bo'lsa — Konjunktiv II;",
     "bayram va urf-odat so'zlari."],
    ["qaysi bayram siz uchun muhimligini aytasiz;", "blog, maqola, film e'lonlari, o'quvchi xatlari va qoidalarni o'qiysiz;",
     "to'rt qismli Hören topshiriqlarini bajarasiz;", "xat, fikr va rasmiy uzr xati yozasiz;", "aksiyani birga rejalashtirasiz va taqdimot qilasiz."])

ZUSAMMENFASSUNG_HTML = summary_html(19, [
    "Die <strong>indirekte Rede</strong> gibt wieder, was jemand gesagt, gedacht oder gefragt hat — mit dem <strong>Konjunktiv I</strong>.",
    "Aussage: <strong>dass</strong> · Ja/Nein-Frage: <strong>ob</strong> · W-Frage: W-Fragewort; das Verb steht am Ende.",
    "Sind Konjunktiv I und Indikativ gleich, verwendet man den <strong>Konjunktiv II</strong>.",
    "<strong>Feste:</strong> die Tradition, der Feiertag, der Brauch, das Festessen, die Feierlichkeit.",
])

GRAMMAR_HTML = (
    "<h3>Indirekte Rede — Konjunktiv I</h3><p>Mit der indirekten Rede geben wir wieder, was jemand gesagt, gedacht oder gefragt hat. Wir benutzen "
    "dafür den Konjunktiv I. Sie wird oft in Nachrichten, Berichten und formellen Texten verwendet.</p>"
    "<h4>Struktur: Hauptsatz + dass / ob / W-Fragewort … Verb im Konjunktiv I</h4><ul>"
    "<li>Aussagesatz: Er sagt, dass er keine Zeit habe.</li><li>Fragesatz: Sie fragt, ob er komme.</li>"
    "<li>W-Frage: Er möchte wissen, wann sie ankomme.</li></ul>"
    "<h4>Formen: meist Präsens-Stamm + Endungen</h4><table><thead><tr><th>Person</th><th>machen</th><th>sein / haben</th></tr></thead><tbody>"
    "<tr><td>ich</td><td>mache</td><td>sei / habe</td></tr><tr><td>du</td><td>machest</td><td>seiest / habest</td></tr>"
    "<tr><td>er / sie / es</td><td>mache</td><td>sei / habe</td></tr><tr><td>wir</td><td>machen</td><td>seien / haben</td></tr>"
    "<tr><td>ihr</td><td>machet</td><td>seiet / habet</td></tr><tr><td>sie / Sie</td><td>machen</td><td>seien / haben</td></tr></tbody></table>"
    "<h4>Direkte → indirekte Rede</h4><table><thead><tr><th>Art</th><th>direkt</th><th>indirekt</th></tr></thead><tbody>"
    "<tr><td>Aussagesatz</td><td>„Ich habe keine Zeit.“</td><td>Er sagt, dass er keine Zeit habe.</td></tr>"
    "<tr><td>Ja / Nein-Frage</td><td>„Kommst du morgen?“</td><td>Sie fragt, ob ich morgen komme.</td></tr>"
    "<tr><td>W-Frage</td><td>„Wann fährst du ab?“</td><td>Er möchte wissen, wann ich abfahre.</td></tr>"
    "<tr><td>Aufforderung</td><td>„Sei leise!“</td><td>Er bittet, leise zu sein.</td></tr>"
    "<tr><td>Wunsch</td><td>„Ich wünsche mir ein Auto.“</td><td>Sie sagt, sie wünsche sich ein Auto.</td></tr></tbody></table>"
    "<h4>Weitere Beispiele</h4><ul><li>„Ich bin krank.“ → Er sagt, dass er krank sei.</li>"
    "<li>„Wir kommen später.“ → Sie sagt, dass sie später kämen.</li><li>„Hast du Zeit?“ → Er fragt, ob ich Zeit habe.</li>"
    "<li>„Wir fahren nach Berlin.“ → Sie erklärt, dass sie nach Berlin führen.</li><li>„Ich will einen Apfel.“ → Sie sagt, sie wolle einen Apfel.</li></ul>"
    "<h4>Wichtige Hinweise</h4><ul><li>Nach Verben des Sagens, Fragens, Denkens, Erklärens und Berichtens verwendet man den Konjunktiv I.</li>"
    "<li>Die Zeit bleibt meist gleich wie in der direkten Rede.</li>"
    "<li>Pronomen, Zeit- und Ortsangaben können sich ändern (ich → er / sie, heute → an diesem Tag).</li>"
    "<li>Gesprochen wird oft der Konjunktiv II verwendet; schriftlich ist der Konjunktiv I üblicher.</li></ul>"
)


def _fill(n: int, direct: str, indirect: str, answers: list[str]) -> dict:
    return gap(f"{n}. {direct}", indirect.replace("___", "[[1]]", 1), {"1": answers}, explanation=indirect.replace("___", answers[0]))


_A1 = [
    ("Anna sagt: „Ich bin heute krank.“", "Anna sagt, dass sie heute krank ___.", ["sei"]),
    ("Peter sagt: „Ich habe keine Zeit.“", "Peter sagt, dass er keine Zeit ___.", ["habe"]),
    ("Maria sagt: „Ich lerne Deutsch.“", "Maria sagt, dass sie Deutsch ___.", ["lerne"]),
    ("Tom sagt: „Ich wohne in Berlin.“", "Tom sagt, dass er in Berlin ___.", ["wohne"]),
    ("Lisa sagt: „Ich komme morgen.“", "Lisa sagt, dass sie morgen ___.", ["komme"]),
    ("Max sagt: „Ich muss heute arbeiten.“", "Max sagt, dass er heute arbeiten ___.", ["müsse"]),
    ("Sara sagt: „Ich kann gut kochen.“", "Sara sagt, dass sie gut kochen ___.", ["könne"]),
    ("Paul sagt: „Ich werde bald nach Deutschland reisen.“", "Paul sagt, dass er bald nach Deutschland reisen ___.", ["werde"]),
]
_A2 = [
    ("Eva fragt: „Hast du heute Zeit?“", "Eva fragt, ob ich heute Zeit ___.", ["habe", "hätte"]),
    ("Paul fragt: „Wo wohnst du?“", "Paul fragt, wo ich ___.", ["wohne", "wohnte"]),
    ("Der Lehrer fragt: „Habt ihr die Hausaufgaben gemacht?“", "Der Lehrer fragt, ob wir die Hausaufgaben gemacht ___.", ["hätten", "haben"]),
    ("Maria fragt: „Wann kommt der Zug?“", "Maria fragt, wann der Zug ___.", ["komme"]),
    ("Ali fragt: „Kannst du mir helfen?“", "Ali fragt, ob ich ihm helfen ___.", ["könne", "könnte"]),
    ("Die Mutter fragt: „Warum bist du so müde?“", "Die Mutter fragt, warum ich so müde ___.", ["sei"]),
    ("Der Journalist fragt: „Wie heißt der Minister?“", "Der Journalist fragt, wie der Minister ___.", ["heiße"]),
    ("Anna fragt: „Wirst du morgen kommen?“", "Anna fragt, ob ich morgen kommen ___.", ["werde", "würde"]),
    ("Der Student fragt: „Wann beginnt die Vorlesung?“", "Der Student fragt, wann die Vorlesung ___.", ["beginne"]),
    ("Lisa fragt: „Hast du das Buch gelesen?“", "Lisa fragt, ob ich das Buch gelesen ___.", ["habe", "hätte"]),
    ("Der Vater fragt: „Wer hat das Fenster geöffnet?“", "Der Vater fragt, wer das Fenster geöffnet ___.", ["habe"]),
    ("Der Chef fragt: „Warum arbeitet ihr heute nicht?“", "Der Chef fragt, warum wir heute nicht ___.",
     ["arbeiteten", "arbeiten", "arbeiten würden"]),
    ("Sara fragt: „Musst du lange lernen?“", "Sara fragt, ob ich lange lernen ___.", ["müsse", "müsste"]),
    ("Der Reporter fragt: „Wie viele Menschen leben hier?“", "Der Reporter fragt, wie viele Menschen dort ___.",
     ["lebten", "leben", "leben würden"]),
    ("Der Lehrer fragt: „Versteht ihr die Regel?“", "Der Lehrer fragt, ob wir die Regel ___.", ["verstünden", "verständen", "verstehen"]),
    ("Nina fragt: „Wann fährt der Bus ab?“", "Nina fragt, wann der Bus ___.", ["abfahre"]),
]
_A3 = [
    ("Der Politiker sagt: „Wir sind bereit für die Verhandlungen.“", "Der Politiker sagt, dass sie bereit für die Verhandlungen ___.", ["seien"]),
    ("Laura sagt: „Ich habe meine Prüfung bestanden.“", "Laura sagt, dass sie ihre Prüfung bestanden ___.", ["habe"]),
    ("Der Arzt sagt: „Der Patient muss im Bett bleiben.“", "Der Arzt sagt, dass der Patient im Bett bleiben ___.", ["müsse"]),
    ("Der Journalist fragt: „Ist die Information korrekt?“", "Der Journalist fragt, ob die Information korrekt ___.", ["sei"]),
    ("Der Sprecher sagt: „Die Regierung wird neue Maßnahmen einführen.“",
     "Der Sprecher sagt, dass die Regierung neue Maßnahmen einführen ___.", ["werde"]),
    ("Der Professor sagt: „Die Ergebnisse zeigen einen deutlichen Unterschied.“",
     "Der Professor sagt, dass die Ergebnisse einen deutlichen Unterschied ___.", ["zeigten", "zeigen", "zeigen würden"]),
    ("Die Zeugin sagt: „Ich habe den Unfall gesehen.“", "Die Zeugin sagt, dass sie den Unfall gesehen ___.", ["habe"]),
    ("Der Chef sagt: „Alle Mitarbeiter können von zu Hause arbeiten.“",
     "Der Chef sagt, dass alle Mitarbeiter von zu Hause arbeiten ___.", ["könnten", "können"]),
    ("Der Student fragt: „Wann werden die Ergebnisse veröffentlicht?“", "Der Student fragt, wann die Ergebnisse veröffentlicht ___.",
     ["würden", "werden"]),
    ("Die Ministerin sagt: „Wir wollen die Bildung verbessern.“", "Die Ministerin sagt, dass sie die Bildung verbessern ___.",
     ["wollten", "wollen"]),
    ("Der Nachbar sagt: „Ich weiß nichts über den Vorfall.“", "Der Nachbar sagt, dass er nichts über den Vorfall ___.", ["wisse"]),
    ("Die Forscher erklären: „Die Ergebnisse sind noch nicht vollständig.“",
     "Die Forscher erklären, dass die Ergebnisse noch nicht vollständig ___.", ["seien"]),
    ("Der Trainer sagt: „Ihr müsst regelmäßig trainieren.“", "Der Trainer sagt, dass sie regelmäßig trainieren ___.", ["müssten", "müssen"]),
    ("Der Reporter fragt: „Warum hat der Zug Verspätung?“", "Der Reporter fragt, warum der Zug Verspätung ___.", ["habe"]),
    ("Die Studentin sagt: „Ich werde mein Studium nächstes Jahr abschließen.“",
     "Die Studentin sagt, dass sie ihr Studium nächstes Jahr abschließen ___.", ["werde"]),
    ("Der Sprecher sagt: „Die Menschen haben das Recht auf freie Meinungsäußerung.“",
     "Der Sprecher sagt, dass die Menschen das Recht auf freie Meinungsäußerung ___.", ["hätten", "haben"]),
]
GRAMMATIK_SETS = [
    exercise(title, [_fill(n, *row) for n, row in enumerate(rows, start=1)], instruction)
    for title, rows, instruction in (
        ("Aufgabe 1: Direkte → indirekte Rede", _A1, "Formen Sie die direkte Rede in die indirekte Rede um: Konjunktiv I (Buch S. 365)."),
        ("Aufgabe 2: Fragen indirekt wiedergeben", _A2, "ob / W-Fragewort — setzen Sie das Verb in den Konjunktiv I (Buch S. 366)."),
        ("Aufgabe 3: Aussagen, Fragen, Modalverben", _A3,
         "Konjunktiv I; ist er mit dem Indikativ identisch, ggf. Konjunktiv II (Buch S. 367)."),
    )
]

# ---------- Lesen ----------
ALFRED = (
    "Alfreds Blog: Verzicht aufs Auto — Freitag, den 28. April\n"
    "Die autofreie Zeit hat an einem Montag vor vier Monaten begonnen. Ich hatte mich lange mit dem Gedanken getragen, aufs Auto zu verzichten, und an "
    "einem Sonntag, als ich vor Wien wieder im Stau steckte, habe ich den Entschluss gefasst: Ab morgen bleibt das Auto in der Garage!\n"
    "Ausgerechnet am ersten Tag ohne vier Räder gab es ein großes Problem, genauer gesagt etwas, was ich zunächst für problematisch hielt: Es schneite "
    "sehr stark. Mit dem Auto hätte ich früher losfahren müssen und wäre wahrscheinlich mit Verspätung im Büro angekommen. Ohne Auto musste ich nur die "
    "zehn Minuten bis zur nächsten S-Bahn-Station laufen. Dort saß ich im Warmen, stieg dann in die U-Bahn um und fuhr blitzschnell in die Stadt. Meine "
    "Kollegen waren total überrascht, als sie mich am Computer vorfanden. Seitdem benutze ich für längere Fahrten immer die öffentlichen Verkehrsmittel, "
    "am liebsten die Tram, weil man aus dem Fenster sehen kann. Als Autofahrer musste ich mich immer auf den Verkehr konzentrieren, nun sehe ich meine "
    "Stadt mit anderen Augen. Aber auch für Wochenendausflüge nehme ich das Auto nicht, habe ich doch entdeckt, dass man mit dem Zug, dem Bus oder gar "
    "dem Schiff (Donau!) fast jedes Ziel erreichen kann.\n"
    "Zum Einkaufen fahre ich nicht mehr ins riesige Einkaufscenter am Stadtrand, sondern gehe zu Fuß in den kleinen Laden um die Ecke oder fahre mit dem "
    "Rad zum nächsten Supermarkt. Klar, ich bezahle etwas mehr, aber wenn ich überlege, wie viel Benzingeld ich dabei spare, sieht die Rechnung schon "
    "wieder positiv aus. Überhaupt gehe ich in letzter Zeit viel zu Fuß, ich gehe auch einfach mehr spazieren. Dabei war ich nie ein unsportlicher Typ, "
    "aber selbst den Weg ins Fitnesszentrum hatte ich mit dem Auto zurückgelegt.\n"
    "Das Auto steht also seit Jänner in der Garage. Die Batterie habe ich bereits rausgenommen, ich könnte also nicht einsteigen, den Motor starten und "
    "losfahren, wenn ich wollte oder müsste. Ich erwäge es sogar, mich für immer von meinem Auto zu trennen, solange ich noch etwas Geld dafür bekomme.\n"
    "Alfred")
LESEN_1 = [
    tf("1. Wegen Schneefalls konnte Alfred oft nicht mit dem Auto ins Büro fahren.", False, "Er verzichtet freiwillig; es schneite am ersten Tag."),
    tf("2. Fahrten mit der Straßenbahn genießt Alfred ganz besonders.", True, "„am liebsten die Tram“"),
    tf("3. Samstag oder Sonntag fährt Alfred manchmal im Auto von Freunden mit.", False, "„… mit dem Zug, dem Bus oder gar dem Schiff“"),
    tf("4. Alfred zahlt nun mehr für seine Einkäufe, dafür aber nichts für Benzin.", True, "„ich bezahle etwas mehr, aber … Benzingeld … spare“"),
    tf("5. Statt ins Fitnesszentrum zu gehen, macht Alfred nun längere Spaziergänge.", False, "Vom Aufhören im Fitnesszentrum steht nichts."),
    tf("6. Alfred überlegt sein Auto zu verkaufen.", True, "„Ich erwäge es sogar, mich für immer von meinem Auto zu trennen“"),
]
AUTOREN = (
    "Junge Autoren gesucht\n"
    "„Jugendliche sind dann gut, wenn sie die Möglichkeit bekommen, sich über sich selbst zu äußern.“ Artur Nickel hat als Herausgeber der Reihe "
    "„Ruhr-Lesebuch“ schon Tausende Texte von Mädchen und Jungen zwischen 10 und 20 Jahren gelesen – er weiß, wovon er spricht. Noch bis zum 1. August "
    "können sich Kinder und Jugendliche aus dem ganzen Ruhrgebiet mit eigenen Werken für die nächste – neunte – Ausgabe des bekannten Schreibprojektes "
    "bewerben.\n"
    "Jeder Teilnehmer kann maximal drei Seiten Text einreichen. Ein Thema wird zwar vorgegeben – dieses Jahr: „Dann öffnete sich mir die Tür. …“ – doch "
    "haben die Teilnehmer die Freiheit, die Form zu wählen, in der sie sich mit dem Thema beschäftigen wollen. Sie sollen in der Sprache schreiben, in der "
    "sie sich zu Hause fühlen, können eine Erzählung einreichen, ein Gedicht, einen Rap, ein Interview oder was ihnen sonst passend erscheint.\n"
    "Einfließen sollen die Einsendungen dann in ein richtiges Buch, das im November erscheint. Erfahrungsgemäß landen durchschnittlich bis zu 120 Texte "
    "im Buch. Dabei geht es nicht um die formal besten Texte, sondern die interessantesten. Zu gewinnen gibt es nichts und doch eine ganze Menge. Der "
    "Anreiz ist, dass man als junger Autor in einem Buch vertreten ist – eine großartige Erfahrung.\n(aus einer deutschen Zeitung)")
NOT = (
    "Not bringt Probleme mit sich\n"
    "Einst war das Haus in der Weserstraße 5 Treffpunkt der Wohnungslosen einer deutschen Großstadt. Hier konnten sie sich aufwärmen, duschen und ihre "
    "Wäsche waschen.\n"
    "200 Leute im Raum, bis zu 80 Prozent von ihnen sind Rumänen oder Bulgaren. Sie kommen aus der Armut in der Hoffnung, hier ein besseres Leben zu "
    "beginnen, suchen Tagesjobs, machen Straßenmusik oder betteln – und bleiben auch im reichen Deutschland oft auf der Strecke. In der Weserstraße 5 "
    "leben sie dann in ihrer eigenen Welt, von den traditionellen Besuchern des Hauses, den deutschen Wohnungslosen, isoliert.\n"
    "Mit solchen Massen kommt aber das Haus nicht zurecht. Besonders die Duschen und Toiletten stoßen an ihre Grenzen. Früher hat die Stadt täglich 50 "
    "Mittagessen für einen Euro pro Person zur Verfügung gestellt, heute sind es 120 – und reichen immer noch nicht aus. Das Sprachproblem ist enorm, eine "
    "Kommunikation ist zum Teil überhaupt nicht möglich.\n"
    "Viele der deutschen Besucher der Einrichtung sehen das Ganze jedoch kritischer, glauben, dass die „Neuen“ aus dem Balkan gar nicht obdachlos sind, "
    "sondern in der Weserstraße 5 die Stunden, in denen sie nicht arbeiten, zusammen mit Landsleuten so gut wie kostenlos verbringen. In einem Haus, das "
    "in Notsituationen helfen soll, scheint der innere Frieden in Gefahr.\n(aus einer deutschen Regionalzeitung)")
LESEN_2 = [
    mc("7. In diesem Text geht es um …", ["einen neuen Verlag im Ruhrgebiet.", "eine Sammlung von Texten 10- bis 20-Jähriger.",
                                          "einen Wettbewerb unter Kinderbuchautoren."], "B"),
    mc("8. Das „Ruhr-Lesebuch“ …", ["erscheint am 01.08.", "enthält nur die besten der eingereichten Texte.",
                                     "enthält meistens über hundert Texte."], "C", "„durchschnittlich bis zu 120 Texte“"),
    mc("9. Die Texte im Lesebuch …", ["dürfen nicht sehr lang sein.", "müssen in der Muttersprache des Autors geschrieben sein.",
                                      "müssen sich streng ans vorgegebene Thema halten."], "A", "„maximal drei Seiten“"),
]
LESEN_2B = [
    mc("10. In diesem Text geht es um …", ["Hilfsorganisation für ausländische Besucher.", "Einrichtung für Menschen, die auf der Straße leben.",
                                           "Behörde, die Wohnungslosen Arbeit vermittelt."], "B"),
    mc("11. Ein großer Teil der deutschen Gäste im Treffpunkt …", ["sucht keinen Kontakt zu den ausländischen Besuchern.",
                                                                   "kann dort kostenlos zu Mittag essen.", "hat Arbeit und eine Wohnung."], "A"),
    mc("12. Das größte Problem ist zurzeit im Treffpunkt, …", ["dass das Mittagessen zu teuer ist.", "dass es keine Duschen und WCs gibt.",
                                                              "dass man sich mit den Gästen aus dem Balkan nicht verständigen kann."], "C"),
]
FILME = "\n".join([
    "A — Angst essen Seele auf: In einer Ausländerkneipe lernt die 60-jährige Witwe Emmi Ali, einen 20 Jahre jüngeren Marokkaner, kennen. Er zieht zu "
    "Emmi, schließlich heiraten sie – für ihre Umwelt ein Skandal.",
    "B — Nirgendwo in Afrika: 1938 kommt die jüdische Familie Redlich auf der Flucht vor den Nazis nach Kenia. Für die kleine Regina ist das Leben auf "
    "dem Bauernhof ein Abenteuer.",
    "C — (Beispiel) Sophie Scholl – Die letzten Tage: Sophie und ihr Bruder Hans gehören während der Nazi-Diktatur zum Widerstand.",
    "D — Das Leben der Anderen: Stasi-Offizier Gerd Wiesler soll das Leben eines Schriftstellers und einer Schauspielerin ausspionieren – und bekommt "
    "Zweifel an seiner eigenen Linientreue.",
    "E — Lola rennt: Als Manni eine Tüte mit 100.000 Mark verliert, steht er vor einem tödlichen Problem. Seine Freundin Lola rennt los, um das Geld "
    "aufzutreiben.",
    "F — Der Untergang: Kurz vor der deutschen Kapitulation im Zweiten Weltkrieg spielt sich das Leben von Adolf Hitler und seinen Vertrauten nur noch "
    "im unterirdischen Bunker ab.",
    "G — Das Boot: 1941 bekommt das U-Boot 96 den Auftrag, britische Schiffe anzugreifen.",
    "H — Good Bye, Lenin!: 1989, kurz vor dem Fall der Mauer, fällt die Mutter von Alex ins Koma. Als sie erwacht, soll Alex so tun, als würde die DDR "
    "weiter existieren.",
    "I — Das Wunder von Bern: Ein Sportfilm über den unerwarteten Sieg der deutschen Nationalmannschaft bei der Weltmeisterschaft 1954 und ein Film zum "
    "Familienleben im Nachkriegsdeutschland.",
    "J — Das fliegende Klassenzimmer: Bevor er seine neue Schule betritt, ist Jonathan bereits aus acht anderen Schulen geflogen.",
])
LESEN_3 = [anzeigen("Welcher Film passt zu welcher Person? (Jede Anzeige nur einmal; C ist das Beispiel; „0“ = keine passt.)", [
    "Lukas mag Filme mit Kriegsschiffen und U-Booten.", "Franz interessiert sich für den letzten Abschnitt des Zweiten Weltkriegs.",
    "Florian interessiert sich für Filme rund um das Thema „Sport“.", "Rachel mag Filme, die sich in fernen Ländern abspielen.",
    "Gerda mag sentimentale Liebesfilme.",
    "Diana interessiert sich für Filme, die das Verhältnis zwischen Deutschen und Ausländern zum Thema haben.",
    "Oskar interessiert sich für Filme zum Thema „Schule“."], "ABCDEFGHIJ", ["G", "F", "I", "B", "0", "A", "J"])]
MANAGER = "\n".join([
    "In einer schweizerischen Zeitung: Sollte man die Gehälter von Managern privater und staatlicher Unternehmen begrenzen?",
    "Beispiel — Juliane, 52, Lugano: Ich würde das Managergehalt auf das Zehnfache des niedrigsten Gehalts im Unternehmen begrenzen. Das wäre gerecht.",
    "20 — Anton, 58, St. Gallen: Diese Diskussion hat doch ihren Ursprung in niedrigen Gefühlen. Durch die Begrenzung würde nichts besser werden, nur "
    "jene, die im Leben erfolglos geblieben sind, hätten keinen Grund mehr zu protestieren.",
    "21 — Theo, 27, Winterthur: Das wäre ein erster, richtiger Schritt. Als Nächstes würde ich für die Übernahme von Verantwortung bei falschen "
    "Entscheidungen plädieren.",
    "22 — Joseph, 41, Basel: Gehälter müssen insgesamt wieder gerechter werden. Ein Managergehalt ist dann gerecht, wenn sich der Topmanager und eine "
    "Putzfrau der Firma in die Augen schauen können. Leider sind wir davon noch weit entfernt.",
    "23 — Nina, 45, Luzern: Ich bin für eine allgemeine Begrenzung zu hoher Gehälter, nicht nur in staatlichen, sondern auch in privaten Unternehmen.",
    "24 — Marisa, 19, Bern: Bin die Tochter eines „bösen“ Managers, die ihren voll gestressten Vater ganz selten sieht. Wollt ihr in diesem Sinne auch "
    "die Gehälter von Sportprofis, Models und Pop-Stars begrenzen? Von den Politikern ganz zu schweigen. Dann wäre ich mit all dem einverstanden.",
    "25 — Lilian, 25, Genf: Die Schere zwischen Arm und Reich wird immer größer. Manager werden wie Könige belohnt, sogar wenn sie ihr Unternehmen in "
    "die Katastrophe steuern. Das kann doch kein vernünftiger Mensch für richtig halten!",
    "26 — Falk, 37, Zürich: Es ist Sache des jeweiligen Unternehmens, wie viel es seinen Angestellten zahlt. Für eine allgemeine Begrenzung besteht "
    "kein Anlass.",
])
_MANAGER = [(20, "Anton", "B"), (21, "Theo", "A"), (22, "Joseph", "A"), (23, "Nina", "A"), (24, "Marisa", "B"), (25, "Lilian", "A"),
            (26, "Falk", "B")]
LESEN_4 = [mc(f"{n}. {name}: Ist die Person für eine Begrenzung der Managergehälter?", ["Ja", "Nein"], k) for n, name, k in _MANAGER]
VELO = "\n".join([
    "Benutzungsordnung Veloparking (Velo = Fahrrad, Kassa = Kasse, parkieren = parken, campieren = zelten)",
    "Velofahrern stehen in Basel in der Nähe des Bahnhofs zwei Velostationen zur Verfügung: Das Veloparking Bahnhof ist für Inhaber eines Parkingtickets "
    "durchgehend geöffnet. Das Parkingticket (Tageskarte) erhalten Sie direkt am Automaten bei der Einfahrt. Eine Tageskarte kostet 1 CHF, die ersten 30 "
    "Minuten sind jedoch gratis. Beim Verlassen des Parkings müssen Sie zuerst am Kassaautomaten den Betrag bezahlen. Außerdem gibt es Dauertickets "
    "(Wochen-, Monats- und Jahreskarte), die man gegen Angabe des Personals an der Parkingkasse erhält.",
    "Mit beiden Kartentypen haben Sie jederzeit Zutritt in die abgeschlossene Anlage. Das mit dem Veloparking Bahnhof verbundene Veloparking Elisabethen "
    "ist gratis, es bleibt jedoch von 02:00 – 04:30 Uhr geschlossen.",
    "Zugelassen sind ausschließlich fahrtüchtige Velos. Die Velos müssen in die Ständer, Boxen oder eingezeichneten Parkflächen abgestellt und "
    "abgeschlossen werden. Die Verwaltung behält sich vor, falsch parkierte Velos zu entfernen und der Polizei zu übergeben, ebenso Velos, die während "
    "längerer Zeit ungenutzt herumstehen.",
    "Das Veloparking wird elektronisch überwacht. Das Verteilen und Anbringen von Werbemitteln ist nicht erlaubt. Das Konsumieren von Alkohol außerhalb "
    "der gastronomischen Einrichtungen sowie das Campieren innerhalb des Veloparkings sind untersagt.",
])
LESEN_5 = [
    mc("27. Das Veloparking Elisabethen …", ["ist den ganzen Tag geöffnet.", "steht allen kostenlos zur Verfügung.", "liegt direkt im Bahnhof."],
       "B", "„… ist gratis“"),
    mc("28. Es ist verboten, …", ["im Veloparking alkoholische Getränke zu verkaufen.", "im Veloparking zu übernachten.",
                                  "für die Restaurants im Veloparking Werbung zu machen."], "B", "„das Campieren … untersagt“"),
    mc("29. Die geparkten Velos …", ["werden jeden Tag mehrmals kontrolliert.", "können mehrere Wochen nicht benutzt werden.",
                                     "müssen abgeschlossen sein."], "C"),
    mc("30. Um ins Veloparking hineinzukommen, …", ["muss man an der Einfahrt die Parkgebühr bezahlen.",
                                                    "braucht man ein Tages- oder ein Dauerticket.", "muss man seinen Namen angeben."], "B"),
]

# ---------- Hören (no audio in the source) ----------
_H1 = [
    ("Man hört das Theaterprogramm der nächsten drei Tage.", "Keine Tickets mehr gibt es für …", ["heute.", "morgen.", "übermorgen."]),
    ("Der Flughafen muss seinen Betrieb unterbrechen.", "Der Lufthansa-Flug LH 2473 …",
     ["fliegt nach Kopenhagen zurück.", "landet in zwei Minuten.", "kann nicht mehr abfliegen."]),
    ("Manja hat immer wieder Ärger mit der Heizung.", "Erich …",
     ["hat die Heizung installiert.", "hat auch Probleme mit der Heizung.", "weiß über Heizsysteme Bescheid."]),
    ("Die Opernaufführungen finden parallel zur Porsche-Ausstellung statt.", "Die letzte Opernaufführung in diesem Jahr ist …",
     ["„Der Ring des Nibelungen“.", "„Der Rosenkavalier“.", "eine neue Oper von Philip Glass."]),
    ("Marita will mit ihren Kolleginnen essen gehen.", "Das Besondere an diesem Braten …",
     ["ist die Schokoladenfüllung.", "sind die vielen Gewürze.", "sind die frischen Früchte."]),
]
HOEREN_1 = [q for t, (s, frage, opts) in enumerate(_H1, start=1)
            for q in (tf(f"Text {t} — {2 * t - 1}. {s}", None), mc_pending(f"Text {t} — {2 * t}. {frage}", opts))]
HOEREN_2 = [
    mc_pending("11. In der Schweiz …", ["wird an 450 Orten Käse hergestellt.", "wird bei der Käseproduktion auch importierte Milch verwendet.",
                                        "wird die Hälfte der Kuhmilch zu Käse."]),
    mc_pending("12. Auf dem Wochenmarkt kann man …", ["die Käsequalität nicht kontrollieren.", "auch weniger bekannte Käsesorten finden.",
                                                     "Käse gegen Wein umtauschen."]),
    mc_pending("13. Für die Herstellung von Käse …", ["wurde die Milch anfangs nicht erhitzt.",
                                                     "muss man heute nicht mehr mit den Händen arbeiten.",
                                                     "darf man keine pasteurisierte Milch nehmen."]),
    mc_pending("14. Gute Käsequalität erreicht man, …", ["wenn der Käse kein Salz enthält.", "wenn man die Milch schon am ersten Tag verarbeitet.",
                                                        "wenn die Milch einen neutralen Geschmack hat."]),
    mc_pending("15. Das Besondere an Bio-Käse …", ["ist die Verwendung biologischer Farbstoffe.", "sind die ungewöhnlichen Rezepte.",
                                                   "ist die tierfreundlichere Produktion der Milch."]),
]
HOEREN_3 = [tf(f"{n}. {s}", None) for n, s in enumerate([
    "Das Klassentreffen hat vor wenigen Tagen stattgefunden.", "Conny lebt seit 2004 mit ihren Eltern in Dubai.",
    "Connys beide Kinder studieren in Deutschland.", "Insgesamt waren zwölf von den 52 Abiturienten nicht anwesend.",
    "Die frühere Schule von Conny und Johann existiert nicht mehr.", "Von den früheren Lehrern sind nur noch zwei aktiv tätig.",
    "Johann hatte in den Jahren nach dem Abitur häufigen Kontakt zu allen Schulkameraden."], start=16)]
HOEREN_4 = [mc_pending(f"{n}. Wer sagt das? „{s}“", ["Moderatorin", "Armin Fuchs", "Vera Lehmann"]) for n, s in enumerate([
    "Der Mann hat sich früher nicht mit dem Haushalt beschäftigt.",
    "Der Mann erfüllt heute seine Vaterrolle mit besonderem Erfolg bei der Kindererziehung.",
    "Die Stellung der Frau verbessert sich auf der ganzen Welt.", "Der Vater muss jeden Tag und zu jeder Zeit für seine Kinder da sein.",
    "Männer übernehmen am liebsten Aufgaben, die sie mögen.", "Frauen können mit Krisen besser umgehen als Männer.",
    "Besondere Unterstützung brauchen Mütter, wenn die Kinder noch nicht zur Schule gehen.",
    "Man darf nicht mehr zwischen männlichen und weiblichen Pflichten unterscheiden."], start=23)]

# ---------- Wortschatz ----------
_WORTE = [
    ("das", "Fest", "bayram", "Wir feiern am Wochenende ein Fest."),
    ("die", "Tradition", "an'ana", "Diese Tradition wird seit Generationen weitergegeben."),
    ("der", "Feiertag", "bayram (dam olish) kuni", "Am Feiertag bleibt die Schule geschlossen."),
    ("der", "Brauch", "urf-odat", "Viele Bräuche sind regional unterschiedlich."),
    ("das", "Festessen", "bayram ziyofati", "Zum Festessen gibt es oft Geflügel."), ("die", "Feier", "tantana, bazm", "Wir haben eine schöne Feier gehabt."),
    ("der", "Brauchtumstag", "urf-odatlar kuni", "Der Brauchtumstag ist in vielen Ländern sehr beliebt."),
    ("die", "Dekoration", "bezak", "Die Dekoration macht das Fest besonders schön."),
    ("der", "Karneval", "karnaval", "Beim Karneval verkleiden sich viele Menschen."),
    ("das", "Neujahr", "yangi yil", "Wir feiern das Neujahr mit Freunden."),
    ("das", "Osterfest", "Pasxa bayrami", "Das Osterfest ist ein wichtiges Familienfest."),
    ("das", "Weihnachtsfest", "Rojdestvo bayrami", "Das Weihnachtsfest feiern wir im Dezember."),
    ("die", "Feierlichkeit", "tantanali marosim", "Die Feierlichkeit findet im Rathaus statt."),
    ("das", "Festprogramm", "bayram dasturi", "Im Festprogramm gibt es Musik, Essen und Spiele."),
    ("die", "Feierlaune", "bayramona kayfiyat", "Heute ist gute Feierlaune – alle sind fröhlich!"),
]
WORDS = [{"word": w, "article": a, "translation": u, "example": e, "group": "Feste und Traditionen"} for a, w, u, e in _WORTE]

UEBUNGEN = [
    exercise("Sätze in der indirekten Rede bauen", [
        order("Er sagt, dass er keine Zeit habe", tokens=["Er", "sagt,", "dass", "er", "keine Zeit", "habe"]),
        order("Sie fragt, ob er komme", tokens=["Sie", "fragt,", "ob", "er", "komme"]),
        order("Er möchte wissen, wann sie ankomme", tokens=["Er", "möchte", "wissen,", "wann", "sie", "ankomme"]),
        order("Sie sagt, sie wünsche sich ein Auto", tokens=["Sie", "sagt,", "sie", "wünsche", "sich", "ein Auto"]),
    ], "Bringen Sie die Satzteile in die richtige Reihenfolge (Beispiele aus dem Buch, S. 364).", source="vizu"),
]
ABSCHLUSSTEST = [
    mc("Konjunktiv I von „sein“ (er)", ["sei", "wäre", "ist"], "A"), mc("Konjunktiv I von „haben“ (er)", ["habe", "hat", "hatte"], "A"),
    mc("Womit gibt man eine Ja / Nein-Frage indirekt wieder?", ["mit „ob“", "mit „dass“", "mit „wenn“"], "A"),
    mc("Max sagt, dass er heute arbeiten ___.", ["müsse", "muss", "musste"], "A"),
    mc("Was verwendet man, wenn Konjunktiv I und Indikativ gleich sind?", ["den Konjunktiv II", "das Futur", "das Perfekt"], "A"),
    order("Anna sagt, dass sie heute krank sei", tokens=["Anna", "sagt,", "dass", "sie", "heute", "krank", "sei"]),
    mc("Welches Verkehrsmittel benutzt Alfred am liebsten?", ["die Tram", "das Schiff", "das Fahrrad"], "A", "Lesen Teil 1."),
    mc("Wann ist das Veloparking Elisabethen geschlossen?", ["von 02:00 bis 04:30 Uhr", "am Wochenende", "nie"], "A", "Lesen Teil 5."),
    mc("„der Brauch“ bedeutet auf Usbekisch …", ["urf-odat", "bezak", "bayram dasturi"], "A"),
    mc("„der Feiertag“ bedeutet …", ["ein Tag, an dem man wegen eines Festes frei hat", "ein Arbeitstag", "ein Prüfungstag"], "A"),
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
        (1, "Lesen Teil 1: Alfreds Blog", 368, "Lesen Sie den Text. Richtig oder Falsch?", [{"title": "Verzicht aufs Auto", "text": ALFRED}],
         LESEN_1, 6),
        (2, "Lesen Teil 2: Junge Autoren gesucht", 369, "Wählen Sie bei jeder Aufgabe die richtige Lösung a, b oder c.",
         [{"title": "Junge Autoren gesucht", "text": AUTOREN}], LESEN_2, 3),
        (3, "Lesen Teil 2: Not bringt Probleme mit sich", 370, "Wählen Sie bei jeder Aufgabe die richtige Lösung a, b oder c.",
         [{"title": "Not bringt Probleme mit sich", "text": NOT}], LESEN_2B, 3),
        (4, "Lesen Teil 3: Woche des deutschen Films", "371-372", "Welche Anzeige passt? Für eine Situation gibt es keine passende Anzeige (0).",
         [{"title": "Filme A–J", "text": FILME}], LESEN_3, 7),
        (5, "Lesen Teil 4: Managergehälter", 373, "Ist die Person für eine Begrenzung der Managergehälter? Ja oder Nein?",
         [{"title": "Leserbriefe", "text": MANAGER}], LESEN_4, 7),
        (6, "Lesen Teil 5: Veloparking", 374, "Lesen Sie die Benutzungsordnung und wählen Sie die richtige Lösung.",
         [{"title": "Benutzungsordnung Veloparking", "text": VELO}], LESEN_5, 4),
    ]
    notes = {1: "Buch S. 368: eine Zeile ist unleserlich gedruckt (sinngemäß ergänzt).", 5: "Buch S. 373: Nr. 24 (Marisa) ist ironisch — prüfen."}
    return [
        base(L, "kompetenz", 1, "Einführung: B1 19. Unterricht", source="vizu", page=362, competency="EINFUEHRUNG", html=EINFUEHRUNG_HTML),
        base(L, "frage", 1, "Frage des Themas: Welche Feste und Traditionen sind Ihnen wichtig?", page=363,
             prompt="Welche Feste und Traditionen sind Ihnen besonders wichtig und warum?", questions=["Fest", "Tradition", "Familie"],
             min_duration=30, max_duration=150),
        base(L, "grammatik", 1, "Grammatik: Indirekte Rede — Konjunktiv I", page="364-367",
             rules=[{"title": "Indirekte Rede — Konjunktiv I", "html": GRAMMAR_HTML}], exercises=GRAMMATIK_SETS,
             metadata={"note": "Lösungen von VIZU nach den Regeln im Buch; S. 364 „fuhren“ korrigiert: führen."}),
        *[base(L, "lesen", n, title, page=page, instruction=instruction, passages=passages, questions=questions, max_score=score,
               metadata=key_meta("vizu", notes.get(n)))
          for n, title, page, instruction, passages, questions, score in lesen],
        _hoeren(1, "Hören Teil 1: Fünf kurze Texte", 375, "Sie hören fünf kurze Texte zweimal. Zu jedem Text lösen Sie zwei Aufgaben.", HOEREN_1),
        _hoeren(2, "Hören Teil 2: Schaukäserei", 376, "Sie besuchen eine Schaukäserei in der Schweiz (einmal).", HOEREN_2),
        _hoeren(3, "Hören Teil 3: Gespräch über ein Klassentreffen", 377,
                "Zwei frühere Schulkameraden sprechen über ein Klassentreffen. Richtig oder falsch?", HOEREN_3),
        _hoeren(4, "Hören Teil 4: Diskussion — Der Mann als Vater", 378, "Sie hören die Diskussion zweimal. Wer sagt was?", HOEREN_4),
        base(L, "schreiben", 1, "Schreiben Teil 1: E-Mail — Die Nachtwanderung", page=379, task_type="email",
             prompt="Sie studieren an der Uni Freiburg und haben vor ein paar Tagen mit einer Studentengruppe eine Nachtwanderung rund um den Titisee "
                    "gemacht. Ihr bester Freund / Ihre beste Freundin war verreist. Schreiben Sie eine E-Mail (circa 80 Wörter):\n- Beschreiben Sie: Wie "
                    "war die Nachtwanderung?\n- Begründen Sie: Warum eine Nachtwanderung und keine Wanderung bei Tageslicht?\n- Schlagen Sie vor, an "
                    "der nächsten Nachtwanderung durch die Wutachschlucht teilzunehmen.\nAchten Sie auf Anrede, Einleitung, Reihenfolge und Schluss.",
             audience="Freund / Freundin (informell)", min_words=60, max_words=130, time_limit=20),
        base(L, "schreiben", 2, "Schreiben Teil 2: Blog — Macht Geld glücklich?", page=380, task_type="opinion",
             prompt="Cornelia schrieb: „Als praktisch denkender Mensch muss ich sagen, dass Geld sicher nicht unglücklich macht. Zum Glück braucht man "
                    "allerdings auch andere Sachen, beispielsweise eine Arbeit, die Spaß macht, viele gute Freunde, vor allem aber eine intakte "
                    "Familie.“\n\nSchreiben Sie nun Ihre Meinung (circa 80 Wörter).", audience="Blog-Leser", min_words=60, max_words=150,
             time_limit=25),
        base(L, "schreiben", 3, "Schreiben Teil 3: Formelle E-Mail — Einladung zum Konzert", page=381, task_type="email",
             prompt="Frau Töni, Ihre frühere Musiklehrerin, hat Sie zu einem Konzert eingeladen, doch Sie können der Einladung nicht folgen. Schreiben "
                    "Sie an Frau Töni: Entschuldigen Sie sich höflich und berichten Sie, warum Sie nicht kommen können (circa 40 Wörter). Vergessen "
                    "Sie nicht die Anrede und die Grußformel.", audience="Frau Töni (formell)", min_words=30, max_words=80, time_limit=15),
        base(L, "sprechen", 1, "Sprechen Teil 1: Gemeinsam planen — Aktion „Licht aus!“", page=382, topic="Aktion „Licht aus!“",
             prompt="Nächste Woche geht bei der Aktion „Licht aus!“ in Tausenden Städten um 20 Uhr für eine Stunde das Licht aus – ein Zeichen für mehr "
                    "Klimaschutz. Überlegen Sie gemeinsam, wie die Aktion ein Erfolg wird: Wen und wie informieren? Aktivitäten für eine Stunde ohne "
                    "Fernsehen und Computer? Treffen nach der Aktion? Wie oft kann so eine Aktion stattfinden?",
             questions=["Information", "Aktivitäten", "Treffen", "Wie oft?"], response_type="dialog", min_duration=90, max_duration=180,
             speech_goal="Vorschläge machen, reagieren, gemeinsam entscheiden."),
        base(L, "sprechen", 2, "Sprechen Teil 2: Präsentation — Rauchen verbieten?", page=383, topic="„Rauchen wir noch eine?“",
             prompt=_folien("Rauchen wir noch eine?", "Sollte man das Rauchen im Allgemeinen verbieten?", "die Rauchergewohnheiten"),
             questions=["Thema", "Erfahrungen", "Heimatland", "Vor- und Nachteile", "Abschluss"], response_type="monolog", preparation_time=300,
             min_duration=120, max_duration=180, speech_goal="Präsentation mit fünf Folien."),
        base(L, "sprechen", 3, "Sprechen Teil 2: Präsentation — Urlaub und Reisen", page=384, topic="„Nächsten Sommer fahre ich nach …“",
             prompt=_folien("Nächsten Sommer fahre ich nach …", "Urlaub und Reisen", "die Beliebtheit von Urlaubsreisen"),
             questions=["Thema", "Erfahrungen", "Heimatland", "Vor- und Nachteile", "Abschluss"], response_type="monolog", preparation_time=300,
             min_duration=120, max_duration=180, speech_goal="Präsentation mit fünf Folien."),
        base(L, "wortschatz", 1, "Wortschatz: Feste und Traditionen — 15 Wörter", page=385, words=WORDS, exercises=vocab_match_sets(WORDS),
             auto_practice=False, metadata={"note": "„der Brauch“ steht im Buch doppelt. Usbekische Übersetzungen von VIZU."}),
        base(L, "schreiben", 6, "Wortschatz-Aufgabe: 5 Wörter — eigene Sätze", page=385, task_type="other",
             prompt="Wählen Sie 5 Wörter aus der Liste und schreiben Sie je einen eigenen Satz zum Thema „Feste und Traditionen“.\n\n"
                    + "\n".join(f"{i}. {a} {w}" for i, (a, w, _, _) in enumerate(_WORTE, start=1)),
             min_words=30, max_words=200, time_limit=15),
        base(L, "uebungen", 1, "Übungen: B1 19. Unterricht", source="vizu", exercises=UEBUNGEN),
        base(L, "yakuniy", 1, "Abschlusstest: B1 19. Unterricht", source="vizu",
             instruction="Abschlusstest zur indirekten Rede, Lesen und Wortschatz.", questions=ABSCHLUSSTEST),
        base(L, "kompetenz", 2, "Zusammenfassung: B1 19. Unterricht", source="vizu", competency="ZUSAMMENFASSUNG", html=ZUSAMMENFASSUNG_HTML),
    ]
