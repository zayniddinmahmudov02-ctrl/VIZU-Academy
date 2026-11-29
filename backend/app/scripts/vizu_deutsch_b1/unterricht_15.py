"""B1 15. Unterricht — Einkaufen und Konsum — Grammatik: indirekte Fragen (book pp. 270-293).

Book: title p.270, Frage des Themas p.271, indirekte Fragen p.272-273, Aufgaben 1-3 p.274-276, Lesen Teil 1 (Wandas Diät-Blog)
p.277-278, Teil 2 (Mehr Radfahrer; Privatschule) p.279-280, Teil 3 (Wohnungsanzeigen, H = example) p.281-282, Teil 4 (Rente mit 67)
p.283, Teil 5 (Hausordnung Zoo Berlin) p.284, Hören Teil 1-4 p.285-288 (no audio in the source), Schreiben Teil 1-3 p.289, Sprechen
Teil 1-2 p.290-292, Redewendungen p.293.

Book defect: p.284 task 30 asks "Im Zoo darf man …" although the right answer is a prohibition ("keinen Abfall liegen lassen")."""

from . import anzeigen, base, completion, exercise, intro_html, key_meta, mc, mc_pending, order, short, summary_html, tf, vocab_match_sets

L = 15
LESSON_TITLE = "Einkaufen und Konsum"
LESSON_DESCRIPTION = "Thema: Einkaufen und Konsum · Grammatik: indirekte Fragen"
AUDIO: dict = {}

EINFUEHRUNG_HTML = intro_html(
    15, "Einkaufen und Konsum", "indirekte Fragen (W-Fragewort / ob)",
    ["bilvosita savol: W-savol so'zi saqlanadi, fe'l oxirida;", "ha / yo'q savollarida „ob“;", "xarid va iste'mol iboralari."],
    ["qanday va qayerda xarid qilishingizni aytasiz;", "blog, maqolalar, uy-joy e'lonlari, o'quvchi xatlari va qoidalarni o'qiysiz;",
     "to'rt qismli Hören topshiriqlarini bajarasiz;", "taklifnoma, fikr va rasmiy uzr xati yozasiz;",
     "uy qidirishda yordamni rejalashtirasiz va taqdimot qilasiz."])

ZUSAMMENFASSUNG_HTML = summary_html(15, [
    "<strong>W-Frage:</strong> Können Sie mir sagen, <em>wo</em> ich das kaufen <em>kann</em>?",
    "<strong>Ja-/Nein-Frage:</strong> Wissen Sie, <em>ob</em> das Geschäft geöffnet <em>ist</em>?",
    "In der indirekten Frage steht das Verb am Ende; trennbare Verben bleiben zusammen (wann das Geschäft aufmacht).",
    "<strong>Einkaufen:</strong> anprobieren, umtauschen, zurückgeben, bestellen, einen Rabatt bekommen, auf die Qualität achten.",
])

GRAMMAR_HTML = (
    "<h3>Indirekte Fragen</h3><p>Indirekte Fragen sind höfliche Fragen, oft in formellen Situationen oder im Alltag.</p>"
    "<p><strong>Direkt:</strong> Wo kann ich das kaufen? → <strong>Indirekt:</strong> Können Sie mir sagen, wo ich das kaufen kann?</p>"
    "<h4>W-Fragen (mit Fragewort)</h4><p>Hauptsatz + W-Fragewort + Subjekt + … + Verb</p>"
    "<ul><li>Wann beginnt der Kurs? → Wissen Sie, wann der Kurs beginnt?</li><li>Wie viel kostet das? → Können Sie mir sagen, wie viel das kostet?</li></ul>"
    "<h4>Ja-/Nein-Fragen (mit „ob“)</h4><p>Hauptsatz + ob + Subjekt + … + Verb</p>"
    "<ul><li>Ist das Geschäft heute geöffnet? → Wissen Sie, ob das Geschäft heute geöffnet ist?</li>"
    "<li>Kann ich mit Karte bezahlen? → Können Sie mir sagen, ob ich mit Karte bezahlen kann?</li>"
    "<li>Gibt es hier einen Supermarkt? → Ich möchte wissen, ob es hier einen Supermarkt gibt.</li></ul>"
    "<h4>Modalverben</h4><p>… + Infinitiv + Modalverb: Ich möchte wissen, wann ich bezahlen muss.</p>"
    "<h4>Trennbare Verben</h4><p>Sie werden nicht getrennt: Wann macht das Geschäft auf? → Können Sie mir sagen, wann das Geschäft aufmacht?</p>"
    "<h4>Redemittel</h4><p>Können / Könnten Sie mir sagen, …? · Wissen Sie, …? · Können Sie mir erklären, …? · Ich möchte / würde gern wissen, … · "
    "Mich würde interessieren, … · Ich frage mich, …</p><p><strong>Merke: In der indirekten Frage steht das Verb immer am Ende!</strong></p>"
)

_S, _W, _M, _E = "Können Sie mir sagen,", "Wissen Sie,", "Ich möchte gern wissen,", "Können Sie mir erklären,"
UMFORMEN = [
    ("Wo kann ich dieses Produkt kaufen?", _S, "wo ich dieses Produkt kaufen kann"),
    ("Wie viel kostet dieser Pullover?", _M, "wie viel dieser Pullover kostet"),
    ("Wann beginnt der Schlussverkauf?", _W, "wann der Schlussverkauf beginnt"),
    ("Gibt es dieses Handy auch in Schwarz?", _S, "ob es dieses Handy auch in Schwarz gibt"),
    ("Kann ich das Produkt online bestellen?", "Ich möchte wissen,", "ob ich das Produkt online bestellen kann"),
    ("Wie lange dauert die Lieferung?", _W, "wie lange die Lieferung dauert"),
    ("Wo kann ich die Rechnung bezahlen?", _S, "wo ich die Rechnung bezahlen kann"),
    ("Hat das Geschäft heute geöffnet?", _W, "ob das Geschäft heute geöffnet hat"),
    ("Welche Produkte sind im Angebot?", _M, "welche Produkte im Angebot sind"),
    ("Kann ich die Ware zurückgeben?", _S, "ob ich die Ware zurückgeben kann"),
    ("Wann kommt meine Bestellung an?", _W, "wann meine Bestellung ankommt"),
    ("Warum ist dieses Produkt so teuer?", _M, "warum dieses Produkt so teuer ist"),
    ("Gibt es eine Garantie für dieses Gerät?", _S, "ob es eine Garantie für dieses Gerät gibt"),
    ("Wie kann ich dieses Produkt bezahlen?", _W, "wie ich dieses Produkt bezahlen kann"),
]
SATZTEILE = [
    (_W, "wann / das Geschäft / öffnen", "wann das Geschäft öffnet"),
    (_S, "wo / ich / diese Schuhe / kaufen können", "wo ich diese Schuhe kaufen kann"),
    ("Ich möchte wissen,", "wie viel / das Handy / kosten", "wie viel das Handy kostet"),
    (_W, "ob / man / hier / mit Karte / bezahlen können", "ob man hier mit Karte bezahlen kann"),
    (_E, "wie / ich / die Bestellung / stornieren können", "wie ich die Bestellung stornieren kann"),
    ("Ich würde gern wissen,", "wann / die Lieferung / kommen", "wann die Lieferung kommt"),
    (_W, "ob / dieses Produkt / noch / verfügbar sein", "ob dieses Produkt noch verfügbar ist"),
    (_S, "warum / der Preis / so hoch / sein", "warum der Preis so hoch ist"),
    ("Ich möchte wissen,", "wo / ich / eine Rechnung / bekommen können", "wo ich eine Rechnung bekommen kann"),
    (_W, "ob / das Geschäft / sonntags / geöffnet sein", "ob das Geschäft sonntags geöffnet ist"),
    (_S, "wie lange / die Garantie / dauern", "wie lange die Garantie dauert"),
    ("Ich würde gern wissen,", "ob / ich / das Produkt / zurückgeben können", "ob ich das Produkt zurückgeben kann"),
    (_W, "welche / Produkte / besonders beliebt / sein", "welche Produkte besonders beliebt sind"),
    (_E, "wie / man / online / sicher bezahlen können", "wie man online sicher bezahlen kann"),
]
GRAMMATIK_SETS = [
    exercise("Aufgabe 1: Direkte Fragen indirekt formulieren",
             [short(f"{n}. {frage} → {anfang} …", [antwort, f"{anfang} {antwort}"], explanation=f"{anfang} {antwort}", max_length=160)
              for n, (frage, anfang, antwort) in enumerate(UMFORMEN, start=1)],
             "Schreiben Sie den Nebensatz (Buch S. 274). Achten Sie auf die Wortstellung."),
    exercise("Aufgabe 2: Satzteile verbinden",
             [short(f"{n}. {anfang} {teile} ?", [antwort, f"{anfang} {antwort}"], explanation=f"{anfang} {antwort}?", max_length=160)
              for n, (anfang, teile, antwort) in enumerate(SATZTEILE, start=1)],
             "Bilden Sie die indirekte Frage; das konjugierte Verb steht am Ende (Buch S. 275)."),
]
SITUATIONEN = [f"Sie möchten wissen, {s} →" for s in (
    "wann das Geschäft schließt.", "ob es dieses Produkt in einer anderen Größe gibt.", "wie viel die Lieferung kostet.",
    "ob Sie mit Kreditkarte bezahlen können.", "wo Sie die bestellten Waren abholen können.", "wie lange die Lieferung dauert.",
    "ob das Produkt noch im Angebot ist.", "warum der Preis plötzlich gestiegen ist.", "ob Sie die Ware zurückgeben können.",
    "wann der nächste Schlussverkauf beginnt.", "ob das Geschäft nachhaltige Produkte verkauft.", "wie man ein Kundenkonto online erstellen kann.",
    "welche Zahlungsmöglichkeiten es gibt.", "ob Sie für das Produkt eine Garantie bekommen.")]

# ---------- Lesen ----------
WANDA = (
    "Mittwoch, den 10. Oktober\nDa ich auf dem Land geboren bin und bis zum Ende der Grundschule auf einem Bauernhof mit vielen Tieren gelebt habe, wo ich "
    "viel Bewegung hatte, hatte ich bis zum zehnten Lebensjahr keine Gewichtsprobleme. Auch meine Eltern sind beide heute noch relativ schlank.\n"
    "Der Ärger mit den Kilos begann ein, zwei Jahre, nachdem wir in die Stadt umgezogen waren. Am Anfang habe ich es nicht bemerkt, denn es war die Zeit, "
    "wo ich jeden Monat etwas größer wurde. Zusammen mit meiner Körpergröße wuchs aber auch mein Gewicht. Plötzlich wog ich fast hundert Kilo! Dieses "
    "Problem war für mich nie da gewesen, deswegen zeigte ich zunächst mal keine Reaktion. Vielleicht hat dabei auch eine Rolle gespielt, dass ich schon "
    "immer ein fröhliches Mädchen war, das sehr viele Freundinnen hatte.\n"
    "Aber nun wollte ich allen gefallen, auch den Jungs. Und da verlor ich in der 8. Klasse meinen Platz in der Handball-Mannschaft meiner Schule. Die "
    "Trainerin erklärte es mir mit einem Satz: „Du bist zu langsam, vielleicht solltest du abnehmen.“ Sie war der erste Mensch, der mein Gewichtsproblem "
    "direkt ansprach. Zum Glück gab es dadurch keinen weiteren Streit innerhalb der Familie. Meine Eltern haben mit mir in Ruhe diskutiert und ihre Hilfe "
    "angeboten.\n"
    "Da habe ich folgenden Fehler gemacht: Weil ich eben ein sportlicher Typ bin, habe ich mich in einem Fitness-Studio angemeldet. Jeden Abend war ich "
    "dort und habe mit allen möglichen Geräten trainiert. Aber ich habe meine Muskeln trainiert, habe viel geschwitzt ohne Ergebnis. Mein Gewicht blieb "
    "unverändert. Natürlich habe ich in dieser Zeit auch verschiedene Diäten ausprobiert, die ich im Internet oder in Zeitschriften fand. Am Anfang ging "
    "es meistens gut, ich hatte zwar Hunger, aber ich nahm ab. Jedes Mal aber, wenn ich mit der Diät Schluss machte, nahm ich wieder zu, oft wog ich sogar "
    "mehr als vor der Diät.\n"
    "Im Moment habe ich mit dem Fitness-Studio aufgehört und versuche, nicht viel weniger, sondern regelmäßiger zu essen – und auch gesund. Ich glaube, "
    "ich habe den richtigen Weg gefunden. Wünscht mir Glück!\nWanda")
LESEN_1 = [
    tf("1. Solange Wanda größer wurde, merkte sie nicht, dass sie zunahm.", True, "„Am Anfang habe ich es nicht bemerkt … wo ich jeden Monat etwas größer wurde.“"),
    tf("2. Wandas Freundinnen haben sie nicht auf ihr Gewicht aufmerksam gemacht.", True, "Die Trainerin war der erste Mensch, der das Problem ansprach."),
    tf("3. Wandas Eltern waren böse auf ihre Trainerin.", False, "„Meine Eltern haben mit mir in Ruhe diskutiert …“"),
    tf("4. Durch den Besuch des Fitness-Studios verlor Wanda nur ein paar Kilo.", False, "„Mein Gewicht blieb unverändert.“"),
    tf("5. Wanda hat ohne Erfolg mal die eine, mal die andere Diät versucht.", True, "„Jedes Mal … nahm ich wieder zu.“"),
    tf("6. Zurzeit probiert sie eine Kombination aus gesunder Ernährung und Training.", False, "„Im Moment habe ich mit dem Fitness-Studio aufgehört …“"),
]
RAD = (
    "Mehr Radfahrer!\n32 Prozent der Wege legen die Berliner heute mit dem Auto zurück, 29 Prozent zu Fuß und 26 Prozent mit öffentlichen Verkehrsmitteln. "
    "Das Fahrrad verwenden heute „nur“ 13 Prozent.\nIn den letzten 20 Jahren haben sich in der deutschen Hauptstadt die Anteile des Fuß- und Autoverkehrs "
    "nur wenig verändert und die öffentlichen Verkehrsmittel mussten sogar einen Rückgang von 31 auf 26 Prozent registrieren, während sich der Anteil des "
    "Radverkehrs in diesem Zeitraum fast verdoppelt hat.\nImmer mehr Berliner erkennen: Radfahren macht Spaß, fördert die Gesundheit und ist "
    "klimafreundlich. So hält man eine erneute Verdoppelung des Radverkehrsanteils auf bis zu 25 Prozent für möglich.\nEntsprechend sehen die Ziele der "
    "Berliner Verkehrsplanung aus: Umweltfreundliche Methoden der Fortbewegung wie Laufen, Radfahren und öffentlicher Nahverkehr sollen häufiger genutzt "
    "werden. Die Anzahl der privaten Kraftfahrzeuge dagegen soll möglichst nicht steigen.\nGleichzeitig soll aber auch die Zahl der bei Verkehrsunfällen "
    "getöteten Radfahrer abnehmen. Rund 400 waren es nämlich im letzten Jahr. Nach Angaben des Statistischen Bundesamtes sind Jungen und junge Männer fast "
    "doppelt so häufig an Unfällen beteiligt wie Mädchen und Frauen der gleichen Altersgruppen. Zudem steigt die Zahl der verunglückten Radfahrer mit dem "
    "Alter. Fast die Hälfte aller getöteten Radfahrer war über 65 Jahre alt.\n(aus einer deutschen Zeitung)")
PRIVAT = (
    "Privatschul-Riese aus Dubai kommt in die Schweiz\nDie Gems World Academy ist eine der größten Privatschulgruppen der Welt mit Sitz in Dubai. Sie hat "
    "bereits in acht Ländern Schulen eröffnet, in denen rund 110.000 Kinder unterrichtet werden. Mit der Eröffnung einer Privatschule in der Gemeinde Etoy "
    "im Kanton Waadt will der Privatschul-Riese nun auch in der Schweiz Fuß fassen.\nDas erste Schulgebäude ist bald fertig, 400 Schüler werden im "
    "kommenden September dort ihre Ausbildung beginnen. Auf lange Sicht sollen in Etoy 1000 Schüler unterrichtet werden, ein zweites Gebäude ist bereits "
    "geplant. Angeboten werden zunächst die Stufen vom Kindergarten bis zur 8. Klasse, später dann bis zur Matur*. Der Unterricht wird zum größten Teil in "
    "englischer Sprache erteilt.\nFür die vielen ausländischen Familien mit Kindern in der Region am Genfer See sind das gute Nachrichten. Profitieren von "
    "der neuen Schule soll aber auch die Gemeinde Etoy: Gems hat einen Vertrag unterschrieben, wonach 50 Prozent aller Schüler mit öffentlichen "
    "Verkehrsmitteln zur Schule gebracht werden sollen.\nWie viel es genau kostet, sein Kind an der neuen Schule unterrichten zu lassen, wollen die "
    "Verantwortlichen nicht verraten. Der Preis sei „sinnvoll“, sagt ein Vertreter der Schule, er bewegt sich zwischen 26.000 und 33.000 Franken im Jahr.\n"
    "* Matur = Schweizerdeutsch für „Abitur“\n(aus einer schweizerischen Zeitung)")
LESEN_2 = [
    mc("7. In diesem Text geht es darum, …", ["dass das Berliner Straßennetz unbedingt verbessert werden soll.",
                                             "welche Änderungen man im Berliner Verkehr plant.",
                                             "die Ursachen von Verkehrsunfällen genauer zu untersuchen."], "B"),
    mc("8. Die Unfallstatistiken zeigen, dass …", ["Radfahrerinnen ebenso oft wie Radfahrer Unfälle verursachen.",
                                                  "jüngere Radfahrer besser als ältere aufpassen.",
                                                  "besonders junge männliche Radfahrer an Unfällen beteiligt sind."], "C"),
    mc("9. Die Zahl der Opfer im Radverkehr …", ["hat im letzten Jahr abgenommen.", "ist unter Senioren besonders groß.",
                                                 "ist größer als im Autoverkehr."], "B", "„Fast die Hälfte aller getöteten Radfahrer war über 65.“"),
    mc("10. In diesem Text geht es um …", ["die Eröffnung einer neuen internationalen Privatschule.",
                                           "eine neue Schulform mit Englisch als Unterrichtssprache.",
                                           "den Bau einer Schule für arabische Kinder in der Schweiz."], "A", passage=2),
    mc("11. Wenn die Gems-Schule ganz fertig ist, …", ["wird sie Unterricht in allen Stufen anbieten.", "wird sie 1.400 Schülern Platz bieten.",
                                                       "wird sie sich über drei Gebäude verteilen."], "A", "„… später dann bis zur Matur.“", passage=2),
    mc("12. Die Hälfte der Schüler wird …", ["mit Bus, Bahn o. Ä. zur Schule kommen.", "aus Familien kommen, die in Etoy wohnen.",
                                             "jährlich ca. 30.000 Franken Schulgeld zahlen."], "A", passage=2),
]
ANZEIGEN = "\n".join([
    "A — Große möblierte 1-Zimmer-Wohnung für Einzelperson oder Paar, 45 qm im 4. Stock (mit Lift), Schlafraum, Mini-Küche mit Esstisch, Wohnraum mit TV "
    "und Bad, Waschmaschine im Keller, monatlich 350 €.",
    "B — Ab sofort in bester Lage im Stadtzentrum: hochwertige Büro-Etage, passend als Arztpraxis oder Anwaltskanzlei, 230 m², 11 Räume, Tiefgarage, "
    "Gesamtmiete (warm) 3.300 €.",
    "C — Einfamilienhaus am Waldrand, absolut ruhig, Kamin, Sauna, Terrasse, drei Etagen, Parkettboden (daher leider keine Haustiere), 315 m², "
    "5 Schlafzimmer, 3 Badezimmer.",
    "D — Moderne 2-Zimmer-Erdgeschoss-Wohnung (77 qm), Fußbodenheizung, Einbauküche, Zugang zu Terrasse und Garten, monatlich 1550 € (kalt).",
    "E — Frisch sanierte romantische Altbauwohnung am Park, 90 qm, 3 Zimmer + große Küche + Bad, schöner Garten, ideal für Familie mit Kind, gerne auch "
    "für Wohngemeinschaft, 700 € plus 250 € Nebenkosten.",
    "F — 1-Zimmer-Appartement, Nähe Ostbahnhof und Uni-Klinik, 30 qm, 2. Etage, Balkon, Einbauküche, renoviert, frei ab sofort, 380 € + 120 € Nebenkosten.",
    "G — Ein Paradies für Kinder und/oder Tiere: 5-Zimmer-Maisonette in einem Zweifamilienhaus mit riesigem Garten und großer Terrasse, drei "
    "Schlafzimmer, großer Keller als Spielzimmer, 1.390 € inkl. Nebenkosten.",
    "H — (Beispiel) Modern wohnen und arbeiten in einem Loft (Atelier), offener Raum 130 qm, ländliche Lage.",
    "I — Appartements für mobiles Firmenpersonal auf Tages-Basis (12,50 € pro Person und Tag), 2–3 möblierte Mehrbettzimmer, Küche, Bad, Waschmaschinen "
    "im Keller.",
    "J — Für junge Leute, die niedrige Preise schätzen: 1-Zi-Wohnung mit Balkon, ruhig am Ortsrand, 33 m², Zentralheizung, Kabel-TV, nur an "
    "Nichtraucher! 190 € + 95 € Nebenkosten.",
])
LESEN_3 = [anzeigen("Welche Anzeige passt zu welcher Situation? (Jede Anzeige nur einmal; H ist das Beispiel; „0“ = keine passt.)", [
    "Christa, Cindy und Alice suchen eine größere Wohnung, die sie sich teilen können.",
    "Familie Suhr sucht ein Haus, das groß genug ist für ihre drei Kinder und fünf Hunde.",
    "Marita, Krankenschwester, möchte in der Nähe eines Krankenhauses wohnen.", "Lothar sucht ein altes Bauernhaus, das er selbst renovieren könnte.",
    "Hanno sucht eine nicht zu teure Wohnung für sich und seine Freundin.", "Birgit sucht ein billiges Zimmer am Stadtrand.",
    "Die Firma Elektra sucht eine günstige Wohnmöglichkeit für Techniker, die sie nur kurz beschäftigt."], "ABCDEFGHIJ",
    ["E", "G", "F", "0", "A", "J", "I"])]
RENTE = "\n".join([
    "In einer deutschen Zeitung lesen Sie Leserbriefe zum Thema, ob man erst mit 67 in Rente gehen darf.",
    "20 — Dieter, 43, Mainz: Nur wenn alle ein paar Jahre länger arbeiten und Beiträge zahlen, werden wir alle eine gute Rente bekommen. Es freut mich "
    "nicht, so was zu sagen, aber das ist leider die bittere Wahrheit.",
    "21 — Carmen, 56, Marburg: Wer Rente mit 67 propagiert, der will uns ganz einfach betrügen. Es wird mit Sicherheit keine höhere Rente sein, vielleicht "
    "ist sie niedriger – und man bekommt sie mit zwei Jahren Verspätung.",
    "22 — Julius, 58, Oberammergau: Haben all jene, die von Rente mit 67 reden, darüber nachgedacht, dass es viele Berufe gibt, die man mit 65, geschweige "
    "denn mit 67 nicht mehr machen kann? Ich arbeite trotz meiner 58 Jahre bei jedem Wetter auf der Baustelle.",
    "23 — Gisela, 36, Chemnitz: Die Zahl der jüngeren Arbeitnehmer nimmt ständig ab. Wenn man nichts tut, zum Beispiel das Rentenalter nicht erhöht, wird "
    "man in Zukunft eine viel niedrigere Rente erwarten müssen. Das will doch niemand, oder?",
    "24 — Karoline, 49, Bielefeld: Der normale Bürger weiß nur zu gut, dass die über 50-Jährigen keine Stelle mehr finden, wenn sie arbeitslos werden. Wer "
    "wird sie beschäftigen, bis sie – mit 67 – in Rente gehen können?",
    "25 — Robert, 34, Gera: Man kann früher in Rente gehen, aber dann bekommt man 3,6 % weniger pro fehlendes Jahr. Rente mit 67 würde das Problem nur "
    "noch schlimmer machen.",
    "26 — Maximilian, 32, Göppingen: Ist denn zwei Jahre längeres Arbeiten so schlimm, wenn man im Vergleich zu früher zehn oder mehr Jahre länger lebt? "
    "Ohne Rente mit 67 können wir das Problem nicht lösen.",
])
_RENTE = [("Dieter", "A"), ("Carmen", "B"), ("Julius", "B"), ("Gisela", "A"), ("Karoline", "B"), ("Robert", "B"), ("Maximilian", "A")]
LESEN_4 = [mc(f"{n}. {name}: Ist die Person für Rente mit 67?", ["Ja", "Nein"], k) for n, (name, k) in enumerate(_RENTE, start=20)]
ZOO = "\n".join([
    "Hausordnung des Zoologischen Gartens Berlin",
    "Jeder Besucher erkennt mit dem Kauf der Eintrittskarte die Hausordnung als verbindlich an. Die Besucher müssen die Eintrittskarten während des "
    "gesamten Aufenthalts bei sich behalten und bei Kontrollen vorzeigen. Das Personal ist berechtigt, Besucher, die sich nicht an diese Hausordnung "
    "halten, des Hauses zu verweisen.",
    "Kinder unter 10 Jahren dürfen die Anlage nur in Begleitung Erwachsener besuchen. Schulklassen bzw. Gruppen stehen unter der Aufsicht der sie "
    "begleitenden Lehrer bzw. des Leiters. Die Lehrer und Gruppenleiter sind angewiesen, bei ihren Klassen zu bleiben und die Gruppe zusammenzuhalten. "
    "Lautes Rufen und Schreien ist untersagt. Musikgeräte, Handys etc. müssen ausgeschaltet sein.",
    "Die gärtnerischen Anlagen sollen nicht betreten oder beschädigt werden. Alle Besucher werden gebeten, dafür Sorge zu tragen, dass Abfall in die dafür "
    "vorgesehenen Behälter entsorgt wird. Das Rauchen in den Tierhäusern bitten wir zu unterlassen.",
    "Das Mitführen von Tieren ist nicht gestattet. Fahrräder, Inlineskates und Roller dürfen nicht in den Zoo mitgenommen werden, auch nicht solche "
    "Gegenstände, die geeignet sind, andere Menschen zu verletzen oder die Tiere zu beunruhigen. Mitgeführte Radiogeräte dürfen nicht eingeschaltet "
    "werden. Das Fotografieren und Filmen zu privaten Zwecken ist erlaubt.",
    "Es ist verboten, die Tiere in irgendeiner Form zu beunruhigen, zu reizen oder zu füttern.",
])
LESEN_5 = [
    mc("27. Keinen Eintritt in den Zoo haben …", ["Radfahrer.", "Musiker.", "Fotografen."], "A", "Fahrräder dürfen nicht mitgenommen werden."),
    mc("28. Lehrer, die Schulklassen begleiten, …", ["können nur Kinder über 10 mitnehmen.", "müssen ihr Handy immer dabei haben.",
                                                     "dürfen die Schüler nicht allein lassen."], "C"),
    mc("29. Die Eintrittskarte …", ["wird am Ende des Besuchs zurückgegeben.", "wird während des Aufenthalts im Zoo oft kontrolliert.",
                                    "verpflichtet die Besucher, die Hausordnung einzuhalten."], "C"),
    mc("30. Im Zoo darf man …", ["keinen Abfall liegen lassen.", "Hunde spazieren führen.", "nur in bestimmten Tierhäusern rauchen."], "A",
       "Gemeint ist das Verbot: Abfall gehört in die Behälter."),
]

# ---------- Hören (no audio in the source) ----------
_H1 = [
    ("Das Wetter bleibt an beiden Tagen trocken.", "Übermorgen …", ["bleibt es den ganzen Tag neblig.", "fällt kein Regen.", "fällt neuer Schnee."]),
    ("Die fünf Freunde wollen ein Wochenende in Nürnberg verbringen.", "Im Hostel zahlt man …",
     ["für Bett und Frühstück 40 Euro.", "für das Frühstück acht Euro.", "23 Euro pro Person."]),
    ("Susi und ihre Freundin fahren zusammen nach Salzburg.", "Das Abendessen …",
     ["ist nach einem Mozart-Konzert.", "findet in romantischer Umgebung statt.", "ist in einem neu eröffneten Lokal."]),
    ("Es werden neue Mitarbeiter für die Straßenbahn gesucht.", "Für die Beantwortung der Fragen …",
     ["braucht man nur wenig Zeit.", "braucht man einen Kugelschreiber.", "bekommt man einen Dankesbrief."]),
    ("Im Angebot sind Produkte aus ein und demselben Land.", "Die Weine …", ["sind alles Rotweine.", "kosten die Flasche zwei Euro.", "stammen aus Südtirol."]),
]
HOEREN_1 = [q for t, (s, frage, opts) in enumerate(_H1, start=1)
            for q in (tf(f"Text {t} — {2 * t - 1}. {s}", None), mc_pending(f"Text {t} — {2 * t}. {frage}", opts))]
HOEREN_2 = [
    mc_pending("11. Der Stadtlauf findet dieses Jahr …", ["nach zweijähriger Pause statt.", "auf dem Sandstrand statt.", "in engen Straßen statt."]),
    mc_pending("12. Der Hobbylauf ist …", ["10 km lang.", "5 km lang.", "1609 m lang."]),
    mc_pending("13. Als Souvenir erhalten die Läufer …", ["ein T-Shirt.", "eine Uhr.", "eine Kaffeetasse."]),
    mc_pending("14. Die Teilnehmer laufen …", ["praktisch an den Kaffeetischen vorbei.", "auf Straßen ohne Spaziergänger.", "bei großer Hitze."]),
    mc_pending("15. Im Park der Stadt …", ["können die Läufer bis zum Start warten.", "können die Kinder spielen.", "gibt es gleichzeitig Musik und Tanz."]),
]
HOEREN_3 = [tf(f"{n}. {s}", None) for n, s in enumerate([
    "Carsten war zuerst in Argentinien und dann in Brasilien.", "In Brasilien war es nur etwas wärmer als in der Schweiz.",
    "Solange er Portugiesisch lernte, hat Carsten in einem Hotel gewohnt.", "Jeden Tag bekam Carsten frisches vegetarisches Essen.",
    "Carsten hat im Heim für die Kinder geputzt und gekocht.", "Carsten konnte manche älteren Kinder nicht gut verstehen.",
    "Carsten traf sich oft mit den anderen Freiwilligen in der Region."], start=16)]
HOEREN_4 = [mc_pending(f"{n}. Wer sagt das? „{s}“", ["Moderator", "Jan Dietrich", "Michaela May"]) for n, s in enumerate([
    "Im internationalen Vergleich liegt Deutschland im Mittelfeld.", "Computer verwendet man viel im Sprachunterricht.",
    "Eltern sind mit der Situation an Schulen unzufrieden.", "Kinder mit einem Computer zu Hause sind nicht besser in der Schule.",
    "In den USA gibt es Stimmen gegen Computer an Schulen.", "Firmen, die Computer produzieren, sind die großen Gewinner.",
    "Unter Lehrern sind soziale Netzwerke weniger beliebt.", "Die Rechner werden nie aus den Schulen verschwinden."], start=23)]

# ---------- Wortschatz ----------
_WORTE = [
    ("Kleidung anprobieren", "kiyimni kiyib ko'rmoq", "Ich möchte diese Jacke gerne anprobieren."),
    ("etwas kaufen", "biror narsa sotib olmoq", "Ich kaufe heute ein neues T-Shirt."),
    ("nach dem Preis fragen", "narxini so'ramoq", "Ich möchte nach dem Preis fragen."),
    ("einen Rabatt bekommen", "chegirma olmoq", "Wir bekommen heute 10 % Rabatt."),
    ("an der Kasse bezahlen", "kassada to'lamoq", "Ich bezahle an der Kasse mit Karte."),
    ("etwas umtauschen", "biror narsani almashtirmoq", "Ich möchte diese Schuhe umtauschen."),
    ("eine Rechnung bekommen", "chek, hisob-faktura olmoq", "Kann ich bitte eine Rechnung bekommen?"),
    ("etwas zurückgeben", "biror narsani qaytarmoq", "Ich möchte das Produkt zurückgeben."),
    ("etwas bestellen", "biror narsaga buyurtma bermoq", "Ich bestelle die Schuhe online."),
    ("etwas reservieren", "biror narsani band qilmoq", "Ich möchte den Artikel gerne reservieren."),
    ("etwas vergleichen", "biror narsani solishtirmoq", "Ich vergleiche die Preise, bevor ich kaufe."),
    ("auf die Qualität achten", "sifatiga e'tibor bermoq", "Ich achte beim Kauf auf die Qualität."),
    ("nach der Größe fragen", "o'lchamini so'ramoq", "Haben Sie das auch in einer anderen Größe?"),
    ("sich beraten lassen", "maslahat olmoq", "Ich lasse mich gerne von einer Verkäuferin beraten."),
    ("ein Angebot nutzen", "aksiyadan foydalanmoq", "Ich nutze das Angebot und kaufe zwei zum Preis von einem."),
]
WORDS = [{"word": w, "translation": u, "example": e, "group": "Einkaufen und Konsum"} for w, u, e in _WORTE]

UEBUNGEN = [
    exercise("Indirekte Fragen bauen", [
        order("Können Sie mir sagen, wo ich das kaufen kann"),
        order("Wissen Sie, wann der Kurs beginnt"),
        order("Wissen Sie, ob das Geschäft heute geöffnet ist"),
        order("Ich möchte wissen, ob es hier einen Supermarkt gibt"),
        order("Können Sie mir sagen, wann das Geschäft aufmacht"),
        order("Ich möchte wissen, wann ich bezahlen muss"),
    ], "Bringen Sie die Wörter in die richtige Reihenfolge (Beispiele aus dem Buch, S. 272-273).", source="vizu"),
]
ABSCHLUSSTEST = [
    mc("Wo steht das Verb in der indirekten Frage?", ["am Ende", "an zweiter Stelle", "am Anfang"], "A"),
    mc("Womit beginnt die indirekte Ja-/Nein-Frage?", ["mit „ob“", "mit „dass“", "mit „wenn“"], "A"),
    mc("Wissen Sie, ___ der Kurs beginnt?", ["wann", "ob", "dass"], "A"),
    mc("Können Sie mir sagen, ___ ich mit Karte bezahlen kann?", ["ob", "dass", "wenn"], "A"),
    mc("Welcher Satz ist richtig?", ["Wissen Sie, wann das Geschäft aufmacht?", "Wissen Sie, wann macht das Geschäft auf?",
                                     "Wissen Sie, wann das Geschäft macht auf?"], "A"),
    order("Mich würde interessieren, wie lange die Lieferung dauert"),
    mc("Warum verlor Wanda ihren Platz in der Handball-Mannschaft?", ["Sie war zu langsam.", "Sie kam zu spät.", "Sie hatte keine Lust."], "A", "Lesen Teil 1."),
    mc("Welches Verkehrsmittel nutzen die Berliner laut Text am seltensten?", ["das Fahrrad", "das Auto", "die Bahn"], "A", "Lesen Teil 2."),
    mc("„etwas umtauschen“ bedeutet auf Usbekisch …", ["almashtirmoq", "band qilmoq", "solishtirmoq"], "A"),
    mc("„einen Rabatt bekommen“ bedeutet …", ["weniger bezahlen", "mehr bezahlen", "gar nichts kaufen"], "A"),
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
        (1, "Lesen Teil 1: Wandas Diät-Blog", "277-278", "Lesen Sie den Text. Sind die Aussagen richtig oder falsch?",
         [{"title": "Wandas Diät-Blog", "text": WANDA}], LESEN_1, 6),
        (2, "Lesen Teil 2: Mehr Radfahrer und eine neue Privatschule", "279-280", "Wählen Sie bei jeder Aufgabe die richtige Lösung a, b oder c.",
         [{"title": "Mehr Radfahrer!", "text": RAD}, {"title": "Privatschul-Riese kommt in die Schweiz", "text": PRIVAT}], LESEN_2, 6),
        (3, "Lesen Teil 3: Wohnungsanzeigen", "281-282", "Welche Anzeige passt? Für eine Situation gibt es keine passende Anzeige (0).",
         [{"title": "Anzeigen A–J", "text": ANZEIGEN}], LESEN_3, 7),
        (4, "Lesen Teil 4: Rente mit 67", 283, "Ist die Person für Rente mit 67? Ja oder Nein?", [{"title": "Leserbriefe", "text": RENTE}], LESEN_4, 7),
        (5, "Lesen Teil 5: Hausordnung des Zoos", 284, "Lesen Sie die Hausordnung und wählen Sie die richtige Lösung.",
         [{"title": "Hausordnung des Zoologischen Gartens Berlin", "text": ZOO}], LESEN_5, 4),
    ]
    return [
        base(L, "kompetenz", 1, "Einführung: B1 15. Unterricht", source="vizu", page=270, competency="EINFUEHRUNG", html=EINFUEHRUNG_HTML),
        base(L, "frage", 1, "Frage des Themas: Wie und wo kaufen Sie ein?", page=271,
             prompt="Wie und wo kaufen Sie ein? Sprechen Sie über Ihre Gewohnheiten, Orte und Gründe.",
             questions=["Ich kaufe meistens …", "Ich kaufe gerne …, weil …", "Ich kaufe … am liebsten …", "Ich achte beim Einkauf auf …",
                        "Manchmal kaufe ich auch …", "In Zukunft möchte ich …"], min_duration=45, max_duration=180),
        base(L, "grammatik", 1, "Grammatik: Indirekte Fragen", page="272-275", rules=[{"title": "Indirekte Fragen", "html": GRAMMAR_HTML}],
             exercises=GRAMMATIK_SETS, metadata={"note": "Lösungen von VIZU nach den Regeln im Buch."}),
        completion(L, 5, "Grammatik Aufgabe 3: Höflich fragen", 276,
                   "Formulieren Sie zu den Situationen eine höfliche indirekte Frage. Verwenden Sie verschiedene Redemittel.", SITUATIONEN),
        *[base(L, "lesen", n, title, page=page, instruction=instruction, passages=passages, questions=questions, max_score=score,
               metadata=key_meta("vizu")) for n, title, page, instruction, passages, questions, score in lesen],
        _hoeren(1, "Hören Teil 1: Fünf kurze Texte", 285, "Sie hören fünf kurze Texte zweimal. Zu jedem Text lösen Sie zwei Aufgaben.", HOEREN_1),
        _hoeren(2, "Hören Teil 2: Stadtlauf in Travemünde", 286, "Sie hören einen Text einmal.", HOEREN_2),
        _hoeren(3, "Hören Teil 3: Freiwillige Arbeit im Ausland", 287,
                "Gespräch zwischen einem jungen Schweizer und einer Bekannten. Richtig oder falsch?", HOEREN_3),
        _hoeren(4, "Hören Teil 4: Diskussion — Kinder und Computer", 288, "Sie hören die Diskussion zweimal. Wer sagt was?", HOEREN_4),
        base(L, "schreiben", 1, "Schreiben Teil 1: E-Mail — Einladung zum Sommerfest", page=289, task_type="email",
             prompt="Am kommenden Wochenende findet in Ihrer Stadt das traditionelle Sommerfest statt. Laden Sie einen Freund / eine Freundin aus einer "
                    "nahe gelegenen Stadt ein (E-Mail, circa 80 Wörter):\n- Beschreiben Sie: Wie ist das Sommerfest?\n- Begründen Sie: Warum sollte Ihr "
                    "Freund / Ihre Freundin kommen?\n- Machen Sie einen Vorschlag, wo er / sie übernachten könnte.\nAchten Sie auf Anrede, Einleitung, "
                    "Reihenfolge und Schluss.", audience="Freund / Freundin (informell)", min_words=60, max_words=130, time_limit=20),
        base(L, "schreiben", 2, "Schreiben Teil 2: Gästebuch — Wie viel Mode braucht der Mensch?", page=289, task_type="opinion",
             prompt="Cornelius schrieb: „In der Sendung wurde behauptet, dass Mode einer der wichtigsten Bereiche unserer Wirtschaft ist. Dass ich nicht "
                    "lache! Der Mensch braucht die Mode nicht, sondern die Mode braucht den Menschen, denn sie hängt von ihren zahlenden Kunden ab.“\n\n"
                    "Schreiben Sie nun Ihre Meinung (circa 80 Wörter).", audience="Online-Gästebuch", min_words=60, max_words=150, time_limit=25),
        base(L, "schreiben", 3, "Schreiben Teil 3: Formelle E-Mail — Treffen absagen", page=289, task_type="email",
             prompt="Aus einem wichtigen Grund müssen Sie ein geplantes Treffen mit Herrn Hansen, Vertreter einer Versicherungsfirma, absagen. "
                    "Entschuldigen Sie sich höflich und berichten Sie, warum (circa 40 Wörter). Vergessen Sie nicht die Anrede und die Grußformel.",
             audience="Herr Hansen (formell)", min_words=30, max_words=80, time_limit=15),
        base(L, "sprechen", 1, "Sprechen Teil 1: Gemeinsam planen — Hilfe bei der Wohnungssuche", page=290, topic="Hilfe bei der Wohnungssuche",
             prompt="Ihr jüngerer Bruder / Ihre jüngere Schwester beginnt in einem Monat das Studium in Frankfurt und braucht eine Wohnung. Planen Sie "
                    "gemeinsam: Wo wohnen? Größe und Lage? Wie teuer? Was braucht man noch (Möbel, Wäsche, Geschirr)?",
             questions=["Wo wohnen?", "Größe und Lage", "Preis", "Was noch?"], response_type="dialog", min_duration=90, max_duration=180,
             speech_goal="Vorschläge machen, reagieren, gemeinsam entscheiden."),
        base(L, "sprechen", 2, "Sprechen Teil 2: Präsentation — Umweltschutz", page=291, topic="„Was tun Sie denn für die Umwelt?“",
             prompt=_folien("Was tun Sie denn für die Umwelt?", "Umweltschutz ist eine Aufgabe für alle!", "wichtige Umweltprobleme"),
             questions=["Thema", "Erfahrungen", "Heimatland", "Vor- und Nachteile", "Abschluss"], response_type="monolog", preparation_time=300,
             min_duration=120, max_duration=180, speech_goal="Präsentation mit fünf Folien."),
        base(L, "sprechen", 3, "Sprechen Teil 2: Präsentation — E-Bücher", page=292, topic="„E-Bücher lesen macht Spaß“",
             prompt=_folien("E-Bücher lesen macht Spaß.", "Gibt es in Zukunft nur noch elektronische Bücher?", "die Beliebtheit von E-Büchern"),
             questions=["Thema", "Erfahrungen", "Heimatland", "Vor- und Nachteile", "Abschluss"], response_type="monolog", preparation_time=300,
             min_duration=120, max_duration=180, speech_goal="Präsentation mit fünf Folien."),
        base(L, "wortschatz", 1, "Wortschatz: Einkaufen und Konsum — 15 Redewendungen", page=293, words=WORDS, exercises=vocab_match_sets(WORDS),
             auto_practice=False, metadata={"note": "Das Buch gibt Beispielsätze; die usbekischen Übersetzungen stammen von VIZU."}),
        base(L, "schreiben", 6, "Wortschatz-Aufgabe: 5 Redewendungen — eigene Sätze", page=293, task_type="other",
             prompt="Wählen Sie 5 Redewendungen aus der Liste und schreiben Sie je einen eigenen Satz zum Thema „Einkaufen und Konsum“.\n\n"
                    + "\n".join(f"{i}. {w}" for i, (w, _, _) in enumerate(_WORTE, start=1)), min_words=30, max_words=200, time_limit=15),
        base(L, "uebungen", 1, "Übungen: B1 15. Unterricht", source="vizu", exercises=UEBUNGEN),
        base(L, "yakuniy", 1, "Abschlusstest: B1 15. Unterricht", source="vizu",
             instruction="Abschlusstest zu indirekten Fragen, Lesen und Wortschatz.", questions=ABSCHLUSSTEST),
        base(L, "kompetenz", 2, "Zusammenfassung: B1 15. Unterricht", source="vizu", competency="ZUSAMMENFASSUNG", html=ZUSAMMENFASSUNG_HTML),
    ]
