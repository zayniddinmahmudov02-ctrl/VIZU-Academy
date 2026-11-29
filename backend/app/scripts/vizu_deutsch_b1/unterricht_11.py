"""B1 11. Unterricht — Umwelt und Klimaschutz — Grammatik: Konzessivsätze (book pp. 176-202).

Book: title p.176, Frage des Themas p.177, trotzdem / obwohl / obgleich / auch wenn p.178, Aufgaben p.179-180, Lesen Teil 1 (Eddys
Sport-Blog) p.181-182, Teil 2 (Schnellfahrer; „easy“-Projekt) p.183-184, Teil 3 (Anzeigen A-J) p.185-186, Teil 4 (Leserbriefe
Musikunterricht) p.187-188, Teil 5 (Wohnheim) p.189-190, Hören Teil 1-4 p.191-194 (no audio in the source), Schreiben Teil 1-3
p.195-197, Sprechen Teil 1-2 p.198-201, Wortschatz p.202.

Book defects: "Konsessivsätze" (p.178, correct: Konzessivsätze); p.179 tip "obwohl = Grund" (obwohl = Gegengrund); p.190 / Aufgabe 27:
two answers are forbidden by the house rules (pets; posters only on the pinboards) -> Mehrfachauswahl; p.196 repeats the three bullet
points of Teil 1 under the forum task (left out); p.197 "Garter" -> "Garten"."""

from . import (
    anzeigen, base, completion, exercise, intro_html, key_meta, match, mc, mc_pending, meaning_sets, multi, order, summary_html, tf,
)

L = 11
LESSON_TITLE = "Umwelt und Klimaschutz"
LESSON_DESCRIPTION = "Thema: Umwelt und Klimaschutz · Grammatik: Konzessivsätze (trotzdem, obwohl, obgleich, auch wenn)"
AUDIO: dict = {}

EINFUEHRUNG_HTML = intro_html(
    11, "Umwelt und Klimaschutz", "Konzessivsätze (trotzdem, obwohl, obgleich, auch wenn)",
    ["to'siqsizlik ma'nosi: trotzdem, obwohl, obgleich, auch wenn;", "trotzdem dan keyin fe'l darhol keladi, qolganlarida fe'l oxirida;",
     "atrof-muhit va iqlimni asrashga oid iboralar."],
    ["atrof-muhitni qanday asrash mumkinligini aytasiz;", "blog, gazeta maqolalari, e'lonlar, o'quvchi xatlari va yotoqxona qoidalarini o'qiysiz;",
     "to'rt qismli Hören topshiriqlarini bajarasiz;", "shaxsiy va rasmiy e-mail hamda forum uchun fikr yozasiz;",
     "birga reja tuzasiz va taqdimot qilasiz."])

ZUSAMMENFASSUNG_HTML = summary_html(11, [
    "<strong>trotzdem</strong>: Hauptsatz, trotzdem + Verb … (Es regnet, trotzdem gehen wir spazieren.)",
    "<strong>obwohl / obgleich</strong> + Nebensatz, Verb am Ende (obgleich ist formeller).",
    "<strong>auch wenn</strong> = selbst wenn etwas eintritt: Auch wenn ich müde bin, lerne ich weiter.",
    "<strong>Umwelt:</strong> Müll trennen, Energie sparen, Plastik vermeiden, CO2-Emissionen reduzieren, sich für den Umweltschutz engagieren.",
])

GRAMMAR_HTML = (
    "<h3>Konzessivsätze: trotzdem – obwohl – obgleich – auch wenn</h3>"
    "<p>Ein räumlicher oder sachlicher Gegensatz wird ausgedrückt.</p>"
    "<table><thead><tr><th>Konnektor</th><th>Bedeutung</th><th>Struktur</th><th>Beispiele</th></tr></thead><tbody>"
    "<tr><td>trotzdem</td><td>im Gegensatz dazu, aber dennoch</td><td>Hauptsatz + trotzdem + Hauptsatz</td>"
    "<td>Es regnet, trotzdem gehen wir spazieren.<br>Ich bin müde, trotzdem lerne ich weiter.<br>Die Situation ist schwierig, trotzdem bleiben wir positiv.</td></tr>"
    "<tr><td>obwohl</td><td>obwohl etwas dagegen spricht, trotz des Grundes</td><td>Obwohl + Nebensatz, Hauptsatz</td>"
    "<td>Obwohl es regnet, gehen wir spazieren.<br>Obwohl ich müde bin, lerne ich weiter.</td></tr>"
    "<tr><td>obgleich</td><td>gehobene, formellere Variante von obwohl</td><td>Obgleich + Nebensatz, Hauptsatz</td>"
    "<td>Obgleich es regnet, gehen wir spazieren.</td></tr>"
    "<tr><td>auch wenn</td><td>unabhängig davon, selbst wenn etwas eintritt</td><td>Auch wenn + Nebensatz, Hauptsatz</td>"
    "<td>Auch wenn es regnet, gehen wir spazieren.</td></tr>"
    "</tbody></table><p><strong>Merke:</strong> Im Nebensatz steht das finite Verb am Ende.</p>"
)

AUFGABE_1 = ["Ich gehe spazieren,", "Sie ist gut gelaunt,", "Wir fahren in den Urlaub,", "Er hat viel Arbeit,", "Ich lerne weiter,",
             "Das Wetter ist schlecht,", "Sie kommt pünktlich,", "Wir essen im Restaurant,", "Er geht zur Schule,", "Ich kaufe das Fahrrad,",
             "Sie macht Sport,", "Wir bleiben zu Hause,", "Er hilft seinen Freunden,", "Ich trinke keinen Kaffee,", "Sie hat die Prüfung bestanden,",
             "Wir schützen die Umwelt,"]
AUFGABE_2 = ["Obgleich es regnet,", "Auch wenn ich müde bin,", "Obgleich sie wenig Zeit hat,", "Auch wenn es kalt ist,", "Obgleich der Preis hoch ist,",
             "Auch wenn er krank ist,", "Obgleich ich wenig Geld habe,", "Auch wenn sie Anfängerin ist,", "Obgleich die Aufgabe schwierig ist,",
             "Auch wenn wir spät ankommen,", "Obgleich viele dagegen sind,", "Auch wenn ich keinen Hunger habe,", "Obgleich das Wetter schön ist,",
             "Auch wenn er viel arbeitet,", "Obgleich sie nervös ist,", "Auch wenn wir wenig Erfahrung haben,"]

# ---------- Lesen ----------
EDDY = (
    "Freitag, den 10. Mai\n"
    "Eigentlich habe ich mit dem Laufen angefangen, weil ich täglich stundenlang am Schreibtisch arbeite. Mein Beruf als Programmierer zwingt mich nämlich, "
    "fast während meiner gesamten Arbeitszeit vor dem Bildschirm zu sitzen – eine sehr passive Tätigkeit, die für die Gesundheit nicht gut sein kann. Ich "
    "hoffte, dass ich mich mit Laufen fit halten, beim Laufen auf andere Gedanken kommen, die Routine meiner Arbeit vergessen würde. Und schließlich wollte "
    "ich eine sinnvolle Beschäftigung für meine Freizeit finden.\n"
    "Zwar bin ich auch früher ab und zu gelaufen. Aber weder regelmäßig, noch mit einem Ziel. Und genau das wollte ich nun ändern. Ein Ziel festzulegen ist "
    "gut, um einen Weg dahin zu suchen. Je höher, desto besser. Also beschloss ich, ohne lange zu überlegen, die unglaubliche Entfernung von 42,195 "
    "Kilometern zu laufen. Einmal bei einem Marathonlauf am Start stehen und Stunden später über die Ziellinie laufen – das muss doch ein super Gefühl sein, "
    "oder? Ein Jahr legte ich als Zeitraum fest, um das zu schaffen.\n"
    "Laufen ist einfach. Schuhe an und los. Das kann fast jeder. Aber ich wusste nicht, ob ich „richtig“ laufen kann. Ich kann schwimmen, ich weiß, was man "
    "da tun muss. Aber bewege ich Arme, Beine und Körper, wie es sein muss, und atme ich dabei auch richtig? Keine Ahnung. Das hat mir nie jemand erklärt. "
    "Mit dem Laufen war es genauso. Aber im Unterschied zum Schwimmen wollte ich beim Laufen nun ein Ziel erreichen. Also brauchte ich eine, sagen wir mal, "
    "besondere Ausbildung. Und einen Plan, einen Trainingsplan. Davon hatte ich schon gelesen. Statt aber Bücher zu studieren, schloss ich mich einer "
    "Laufgruppe an und ließ mir von einem Profi erklären, was man beim Laufen mit den Armen macht und wie man den Oberkörper hält. Ich lernte, dass zum "
    "Laufen auch sportliche Übungen gehören, weil man einfach viel Kraft braucht. Der Trainer beobachtete mich und kontrollierte meine Fehler, um meinen "
    "Laufstil zu verbessern. Ich trainierte nach einem ganz persönlichen Plan, der an meine Leistungen und mein Ziel angepasst war.\n"
    "Neun Monate später lief ich bei meinem ersten Marathon über die Ziellinie.")
LESEN_1 = [
    tf("1. Beim Sport wollte Eddy nicht an seinen Beruf denken.", True, "„… beim Laufen auf andere Gedanken kommen, die Routine meiner Arbeit vergessen …“"),
    tf("2. Als er jünger war, hat Eddy manchmal auch Sport gemacht.", True, "„Zwar bin ich auch früher ab und zu gelaufen.“"),
    tf("3. Eddy hat sich in kurzer Zeit für ein ungewöhnliches Ziel entschieden.", True, "„Also beschloss ich, ohne lange zu überlegen, …“"),
    tf("4. Beim Schwimmen wusste Eddy, wann er alles richtig machte.", False, "„Aber bewege ich Arme, Beine und Körper, wie es sein muss …? Keine Ahnung.“"),
    tf("5. Um seinen Laufstil zu verbessern, las Eddy ganz viele Bücher.", False, "„Statt aber Bücher zu studieren, schloss ich mich einer Laufgruppe an …“"),
    tf("6. Eddy hat sein Ziel in weniger als einem Jahr erreicht.", True, "„Neun Monate später lief ich … über die Ziellinie.“"),
]
SCHNELL = (
    "In Nordrhein-Westfalen und Niedersachsen hat vor wenigen Tagen in Zusammenarbeit mit den Medien eine ungewöhnliche Aktion der Verkehrspolizei "
    "stattgefunden: 24 Stunden lang haben 4000 Polizisten in den beiden Bundesländern zum ersten Mal gleichzeitig die Geschwindigkeit von Autofahrern "
    "gemessen. Die Medien hatten in den Tagen davor die Bevölkerung über die geplante Kontrollaktion informiert, die Autofahrer wussten also genau, was "
    "geschehen würde. Die Bilanz ist positiv: In Nordrhein-Westfalen zum Beispiel waren 24.000 Autofahrer zu schnell, das waren rund drei Prozent der "
    "kontrollierten Fahrzeuge – an anderen Tagen sind es im Durchschnitt acht Prozent.\n"
    "Das starke Interesse der Medien am Kontroll-Marathon hat offenbar zu einer positiven Reaktion der Bevölkerung geführt: Die meisten Autofahrer sind "
    "verantwortungsbewusster gefahren und haben sich an die Geschwindigkeitsregeln gehalten. Viele haben erkannt, dass schnelles Fahren sie nicht viel "
    "früher ans Ziel bringt.\n"
    "In Nordrhein-Westfalen wurde der schlimmste Schnellfahrer auf einer Autobahn im Raum Düsseldorf fotografiert. Statt der erlaubten 60 fuhr er 176 "
    "Stundenkilometer. Nun erwarten ihn eine Geldstrafe von 680 Euro und drei Monate Fahrverbot. Mit einer hohen Strafe muss auch ein 19-jähriger "
    "Fahranfänger rechnen, der bei Braunschweig in einer geschlossenen Ortschaft 66 Stundenkilometer zu schnell war und außerdem Alkohol getrunken hatte.\n"
    "(aus einer deutschen Regionalzeitung)")
EASY = (
    "Ziel des Projektes ist, Jugendlichen in Krisensituationen einen Start in ein geregeltes Leben zu ermöglichen. Für ihre Tätigkeit erhalten die 15- bis "
    "18-Jährigen fünf Euro pro Stunde.\n"
    "Klingt gut. Einfach wird es trotzdem nicht, die Jugendlichen für das Projekt zu interessieren. Denn „easy“ ist für junge Erwachsene gedacht, die "
    "Probleme in ihrem Leben haben, z. B. die Schule nicht abgeschlossen, kein Dach über dem Kopf und keine Arbeit haben. „Wir wollen Jugendlichen in "
    "Krisensituationen eine Chance geben, sich selbst auszuprobieren“, sagt Projektleiterin Beatrix Selih.\n"
    "Niemand zwingt sie, die Teilnehmer können selbst entscheiden, wann und ob sie kommen. „Wir hoffen, dass die fünf Euro pro Arbeitsstunde und das Gefühl "
    "der Zufriedenheit sie dazu bewegen, immer wieder zu kommen.“ Das Gefühl, etwas geleistet zu haben und dafür entlohnt zu werden, sei ein wichtiger "
    "Grund, „easy“ nicht zu verlassen.\n"
    "Acht Jugendliche kann die Gruppe aus Ergotherapeuten und zwei Sozialpädagogen gleichzeitig betreuen. Langsam lernen die Teilnehmer dabei, wie es ist, "
    "einen sinnvoll organisierten Tag mit Aufstehen, Arbeiten und Freizeit zu haben. Damit ist das von dem Land Salzburg finanzierte Projekt ein erster "
    "Schritt in regelmäßige Tätigkeiten – und damit der Anfang eines geregelten Lebens.\n(aus einer österreichischen Zeitung)")
LESEN_2 = [
    mc("7. In diesem Text geht es um …", ["eine große Polizeiaktion gegen zu schnelles Fahren.", "strengere Strafen für zu schnelle Autofahrer.",
                                          "eine bekannte Methode der Verkehrspolizei."], "A", "„… eine ungewöhnliche Aktion der Verkehrspolizei …“"),
    mc("8. Die geplante Kontrollaktion …", ["sollte ursprünglich geheim bleiben.", "war für die Medien kein interessantes Thema.",
                                           "wurde vorher durch die Medien bekannt gemacht."], "C", "„Die Medien hatten … informiert …“"),
    mc("9. Der Fahrer, der am schnellsten gefahren ist, …", ["muss 176 € Strafe zahlen.", "darf ein Vierteljahr lang kein Auto fahren.",
                                                            "war erst 19 Jahre alt."], "B", "„… drei Monate Fahrverbot.“"),
    mc("10. In diesem Text geht es um ein Projekt, das …", ["Jugendlichen ohne Arbeit oder Wohnung helfen soll.",
                                                           "Schulen für Jugendliche ohne Beschäftigung gründen will.",
                                                           "Freizeitangebote für Jugendliche ausprobiert."], "A", passage=2),
    mc("11. Wer bei dem Projekt mitmacht, …", ["muss jeden Tag dort arbeiten.", "muss älter als 18 sein.", "bekommt einen Stundenlohn von 5 Euro."],
       "C", "„… erhalten … fünf Euro pro Stunde.“", passage=2),
    mc("12. Mit der Zeit lernen die Jugendlichen, …", ["dass sie nicht so viel Freizeit brauchen.", "welche Vorteile ein geregeltes Leben hat.",
                                                       "dass auch uninteressante Tätigkeiten Geld bringen."], "B", passage=2),
]
ANZEIGEN = "\n".join([
    "A — Heiße Latin-Rhythmen wie Cha-cha-cha, Salsa, Samba und Merengue kombiniert mit heißen Schritten und Figuren. Keine Vorkenntnisse erforderlich! "
    "Im Vordergrund steht die Lust, sich zu toller Musik zu bewegen. info@tanzfit.ch",
    "B — Trainieren Sie Arme und Beine mit einer Mischung aus Skilanglauf und schnellem Gehen. Nordic Walking schont die Gelenke und ist auch für Menschen "
    "ohne Erfahrung als Ski(lang)läufer geeignet. www.nordwalk.de",
    "C — Bike fit, das perfekte Training auf dem stationären Fahrrad für alle, die in Form bleiben und Spaß haben wollen. Die ideale Alternative zum "
    "Radfahren im Freien. Geschwindigkeit kann individuell geregelt werden. www.bike_fit.at",
    "D — Kombi-Training: spezielle Übungen zur Kräftigung der Rücken- und Bauchmuskulatur, zur Stabilisierung der Wirbelsäule und der Körperhaltung. Sagen "
    "Sie Ihren Rückenbeschwerden ade! Geschultes Personal. info@athleticus.at",
    "E — Baby da, aber keine Zeit für etwas Gymnastik, denn wo soll das Baby in der Zwischenzeit bleiben? Kein Problem! Ich komme zu Ihnen nach Hause und "
    "Sie können problemlos mit mir gemeinsam Ihr persönliches Trainingsprogramm erstellen und durchführen.",
    "F — Rad-Wandertouren auf Mallorca: Jede Woche 5 tolle Touren durch die schönsten Landschaften im Südwesten der Insel. Eigenes Rad erforderlich. "
    "Unterkunft in einer herrlich gelegenen Villa (mit Pool). Maximal 10 Personen!",
    "G — Mit Wing Tsun könnt ihr euch gegen Angreifer verteidigen. Keine sportlichen Voraussetzungen nötig, Körpergröße und Kraft spielen keine Rolle! Wing "
    "Tsun schult Körper und Geist. Neue Kurse wöchentlich in Berlin Mitte.",
    "H — Squash gegen Stress! Ärger im Büro, Probleme in der Familie? Vergessen Sie alles bei einer Partie Squash. Für zwei Spieler kostet der Raum 8 Euro "
    "die Stunde. www.creative-squash.at",
    "I — (Beispiel) Ich habe wieder Lust, regelmäßig laufen zu gehen und würde mich freuen, wenn jemand neben mir her läuft. Noch bin ich nicht ganz fit.",
    "J — Ballettunterricht für Kinder: Wir lernen alle Grundschritte des Balletts an der Stange sowie in der Mitte und üben längere Sequenzen ein. "
    "Regelmäßige Aufführungen für Freunde und Verwandte. info@ballettino.de",
])
LESEN_3 = [anzeigen("Welche Anzeige passt zu welcher Situation? (Jede Anzeige nur einmal; I ist das Beispiel; „0“ = keine passt.)", [
    "Franka hat früher sehr, sehr gern getanzt, dazu hätte sie auch jetzt Lust.",
    "Sonja und ihre Freundinnen möchten in ihrem Urlaub aufs Fahrrad nicht verzichten.",
    "Roberta ist vor einigen Wochen Mutter geworden und hat keine Zeit fürs Fitnesscenter.",
    "Tim und Michelle möchten, dass ihre kleine Tochter einen Tanzkurs besucht.",
    "Geraldine, 24, interessiert sich für Kampfsportarten aus Fernost.",
    "Rolf ist neu in der Stadt und sucht Anschluss an eine Basketball-Gruppe.",
    "Maurice will etwas für seinen Rücken tun."], "ABCDEFGHIJ", ["A", "F", "E", "J", "G", "0", "D"])]
MUSIK = "\n".join([
    "In einer deutschen Tageszeitung lesen Sie Leserbriefe zum Thema, ob der Musikunterricht im Schulprogramm bleiben soll oder nicht.",
    "Beispiel — Nora, 34, Freiburg: Musiklehrer kosten den Staat nicht mehr und leisten sicher nicht weniger als Lehrer anderer Schulfächer. Ich bin fest "
    "der Ansicht, dass die Abschaffung des Musikunterrichts eine große Ungerechtigkeit ihnen gegenüber bedeuten würde.",
    "20 — Boris, 56, Würzburg: Ich finde die Reaktionen auf die Kürzungen beim Musikunterricht völlig unbegründet. Dass gespart werden muss, ist seit "
    "langem bekannt. Auch in den Schulen. Dann bieten sich Fächer wie Musik oder Kunst doch geradezu an. Diese Fächer gefallen, wenn ich mich an meine "
    "Schulzeit erinnere, sowieso nur den wenigsten Kindern.",
    "21 — Katharina, 49, Leverkusen: Die Schulen brauchen gutes Lehrpersonal und gute Lehrmaterialien. Es glaubt doch niemand, dass der Unterricht sofort "
    "besser wird, wenn man die Struktur der Schulen verändert, schon gar nicht, wenn diese Änderungen vorerst nur eine Verkürzung des Stundenplans "
    "bedeuten. Weniger Musikunterricht löst das Problem nicht.",
    "22 — Nils, 42, Schwerin: Das Wissen der Menschheit nimmt in einem unglaublich schnellen Tempo zu. Mit dem bisherigen Bildungssystem ist es unmöglich, "
    "diese Vielfalt zu vermitteln. Nichts gegen Musik, aber man muss auf etwas verzichten, damit am Ende alles für die Vorbereitung der Kinder auf das "
    "weitere Leben getan worden ist.",
    "23 — Natascha, 25, Augsburg: Aha! Es ist also nicht schlimm, wenn jetzt eine Stunde Musik gestrichen wird. Dann ist es auch nicht schlimm, wenn es in "
    "zwei Jahren eine Stunde Sport, dann eine Stunde Mathe weniger gibt. Was ist aber, wenn am Ende nichts mehr zu streichen ist? Wollen wir das wirklich?",
    "24 — Matteo, 37, Tübingen: Am Musikunterricht ist neben dem Wissen vor allem auch das gemeinsame Tun wichtig. Musik ist für die "
    "Persönlichkeitsentwicklung, Teamfähigkeit, Toleranz und Verantwortung von größter Wichtigkeit. Dafür sind zwei Stunden in der Woche nicht viel.",
    "25 — Helga, 38, Rostock: Man darf nicht so tun, als gäbe es die schlechten Ergebnisse der PISA-Studien nicht. Die Musikerziehung kann warten, der Zug "
    "der Zukunft nicht. Vielleicht klingt diese Ansicht hart, sie ist aber leider die bittere Wahrheit.",
    "26 — Oskar, 32, Kiel: Die Entscheidung hängt damit zusammen, dass Musikunterricht für das spätere Leben – im Gegensatz etwa zu Deutsch, Mathematik "
    "oder Naturwissenschaften – nicht erforderlich ist. Außerdem ist niemand ein schlechter Mensch, wenn er kein Instrument spielen kann.",
])
_MUSIK = [("Boris", "A"), ("Katharina", "B"), ("Nils", "A"), ("Natascha", "B"), ("Matteo", "B"), ("Helga", "A"), ("Oskar", "A")]
LESEN_4 = [mc(f"{n}. {name}: Ist die Person für weniger Musikunterricht an der Schule?", ["Ja", "Nein"], k) for n, (name, k) in enumerate(_MUSIK, start=20)]
WOHNHEIM = "\n".join([
    "Regeln für alle Bewohner(innen) des Wohnheims",
    "Von 13.00–15.00 und 22.00–07.00 Uhr sollte im Wohnheim Ruhe sein. Partys sind zu keiner Stunde erlaubt. Das Übernachten von Besuchern im Wohnheim ist "
    "verboten. Das Halten von Haustieren ist nicht erlaubt.",
    "Aus Sicherheitsgründen immer Flur-, Haus- und Zimmertür abschließen. Die Heimleitung ist nicht verantwortlich für den Verlust oder die Beschädigung "
    "des Eigentums durch Diebstahl, Feuer, Wasserrohrbruch oder andere Vorkommnisse. Der Abschluss einer Versicherung wird daher dringend empfohlen.",
    "Jede(r) Student/in ist für die Sauberhaltung des eigenen Raumes verantwortlich. Es finden regelmäßige Kontrollen statt, die Bewohner werden zwei Tage "
    "zuvor informiert. Das Anheften von Postern und Bildern ist nur in den Zimmern an den dafür vorgesehenen Pinnwänden erlaubt.",
    "Küche, Dusche und Toiletten müssen sauber gehalten werden. Abfall ist in die Mülleimer zu leeren.",
    "Licht nach Benutzung ausmachen und die Wasserhähne abdrehen; bei Missbrauch (z. B. von Heizung und heißem Wasser) werden die Kosten auf alle "
    "Wohnheimbewohner verteilt.",
    "Im Falle von Zerstörung gemeinsamen Eigentums (Waschmaschine, Trockner, Küche, Bad, Treppenhaus, Eingangshalle etc.) werden die Kosten auf die "
    "Bewohner(innen) des Wohnheims verteilt.",
    "Rauchen ist im Wohnheim nicht erlaubt! Bistro und Innenhof sind als Raucherzone deklariert. Betrunkenheit wird nicht akzeptiert. Es herrscht absolutes "
    "Drogenverbot!",
    "Im Notfall, bei Reparaturen sowie aus hygienischen oder Sicherheitsgründen darf folgendes Personal einen Raum betreten: der Campusdirektor, der "
    "Wohnheimdirektor, der Wohnheimverwalter und der Hausmeister.",
])
LESEN_5 = [
    multi("27. Was darf man im Wohnheim nicht? (Mehrere Antworten sind richtig.)",
          ["Sich nachts etwas kochen.", "Hunde, Katzen usw. in seinem Zimmer halten.", "Plakate an Fenstern aufhängen."], "BC",
          "Haustiere sind verboten; Poster nur an den Pinnwänden in den Zimmern."),
    mc("28. Falls etwas im Haus zerstört wird, …", ["wird der Schuldige nicht gesucht.", "muss der Schuldige das Wohnheim verlassen.",
                                                    "müssen alle Wohnheimbewohner für den Schaden zahlen."], "C"),
    mc("29. Die Zimmer der Wohnheimbewohner …", ["werden alle zwei Tage sauber gemacht.", "werden von den Studenten selber geputzt.",
                                                 "dürfen nie von einer dritten Person betreten werden."], "B"),
    mc("30. Aus Gründen der Sicherheit …", ["darf keine Tür unverschlossen bleiben.", "dürfen keine Besucher ins Heim kommen.",
                                            "darf nirgendwo im Heim geraucht werden."], "A"),
]

# ---------- Hören (no audio in the source: the keys are set after uploading it) ----------
_H1 = [
    ("Dies ist eine Information für die Kollegen von Dr. Steffens.", "Im Notfall kann man …",
     ["eine Kollegin von Dr. Steffens anrufen.", "in den Pulverhäuserweg 7 gehen.", "am Montag in die Praxis kommen."]),
    ("In den nächsten Tagen ist keine Wetterbesserung zu erwarten.", "Besonders viel Schnee gab es …",
     ["im Westen Deutschlands.", "auf allen Autobahnen.", "im Süden Deutschlands."]),
    ("Die Ansage ist für die Fahrgäste aller U-Bahn-Linien.", "Am kommenden Wochenende fährt die U4 …",
     ["bis Schwedenplatz.", "bis Heiligenstadt.", "bis Stephansplatz."]),
    ("Kerstin war noch nicht in der neuen Disko.", "Wo befindet sich die Disko?", ["Magdalenastraße 5.", "Burgstraße 23.", "Reuterplatz 18."]),
    ("Im Mittelpunkt der Aktion stehen Produkte für Jugendliche und junge Erwachsene.", "Die teuerste Jeans kostet …",
     ["15 Franken.", "25 Franken.", "30 Franken."]),
]
HOEREN_1 = [q for t, (s, frage, opts) in enumerate(_H1, start=1)
            for q in (tf(f"Text {t} — {2 * t - 1}. {s}", None), mc_pending(f"Text {t} — {2 * t}. {frage}", opts))]
HOEREN_2 = [
    mc_pending("11. Wann findet keine Führung statt?", ["An Festtagen.", "An Wochentagen nachmittags.", "Am Sonntagvormittag."]),
    mc_pending("12. Den Audio-Guide braucht man besonders, …", ["wenn sehr viele Leute in der Kirche sind.", "wenn man sich im Dunkel befindet.",
                                                                 "wenn man nur Deutsch spricht."]),
    mc_pending("13. Der Nordturm …", ["hat eine sehr große Glocke.", "ist nur an bestimmten Tagen geöffnet.", "ist nur von außen zu Fuß zu erreichen."]),
    mc_pending("14. Der Südturm ist …", ["173 m hoch.", "343 m hoch.", "137 m hoch."]),
    mc_pending("15. Wann findet im Dom ein Konzert statt?", ["Jeden Tag um 20:30 Uhr.", "An Feiertagen.", "Freitags und samstags."]),
]
HOEREN_3 = [tf(f"{n}. {s}", None) for n, s in enumerate([
    "Axel findet das Essen in der Mensa nicht so gut.", "Ulrike hat auch früher selten in der Mensa gegessen.",
    "Ulrike kocht sich jeden Tag ihr Abendessen selbst.", "Ulrike hat eine eigene Wohnung mit kompletter Küche.",
    "Von ihrer Mutter und Großmutter hat Ulrike kochen gelernt.", "Axel kann sehr gut Spaghetti kochen.",
    "Ulrike gibt Axel den Tipp, leichte Rezepte aus dem Internet auszuprobieren."], start=16)]
_PERSONEN = ["Moderatorin", "Paul Gärtner", "Nicole Siebert"]
HOEREN_4 = [mc_pending(f"{n}. Wer sagt das? „{s}“", _PERSONEN) for n, s in enumerate([
    "Am schönsten sind die Tage zwischen dem 24.12. und dem 01.01.", "Gutes Essen ist Teil des Festes.",
    "Heute nutzen viele Leute Weihnachten für eine Urlaubsreise.", "Kinder werden an Weihnachten zunehmend mit Computerspielen beschenkt.",
    "Nach Weihnachten tauschen immer mehr Menschen Geschenke um.", "Für die Auswahl eines passenden Geschenks braucht man Zeit zum Überlegen.",
    "Persönliche Geschenke sind nicht unbedingt teuer.", "Das Weihnachtsfest wird immer mehr zu einem Gewinn bringenden Geschäft."], start=23)]

# ---------- Wortschatz ----------
REDEWENDUNGEN = [
    ("die Umwelt schützen", "die Natur und die Umwelt bewahren"), ("Bäume pflanzen", "neue Bäume setzen"), ("Müll trennen", "Abfälle richtig sortieren"),
    ("Energie sparen", "weniger Energie verbrauchen"), ("mit dem Fahrrad fahren", "das Fahrrad als Verkehrsmittel nutzen"),
    ("Wasser sparen", "weniger Wasser verbrauchen"), ("erneuerbare Energien nutzen", "z. B. Solarenergie oder Windkraft verwenden"),
    ("Plastik vermeiden", "auf Plastikprodukte verzichten"), ("ein nachhaltiges Leben führen", "umweltbewusst und langfristig handeln"),
    ("öffentliche Verkehrsmittel nutzen", "Bus und Bahn statt Auto fahren"), ("CO2-Emissionen reduzieren", "weniger klimaschädliche Gase ausstoßen"),
    ("die Natur bewahren", "Landschaften und Lebensräume schützen"), ("etwas recyceln", "gebrauchte Materialien wiederverwerten"),
    ("gegen den Klimawandel kämpfen", "sich für den Schutz des Klimas einsetzen"), ("sich für den Umweltschutz engagieren", "aktiv etwas für die Umwelt tun"),
]
WORDS = [{"word": w, "translation": m, "group": "Umwelt und Klimaschutz"} for w, m in REDEWENDUNGEN]

UEBUNGEN = [
    exercise("Konzessivsätze bilden", [
        order("Es regnet, trotzdem gehen wir spazieren"),
        order("Obwohl ich müde bin, lerne ich weiter"),
        order("Obgleich es regnet, gehen wir spazieren"),
        order("Auch wenn die Situation schwierig ist, bleiben wir positiv"),
        order("Ich bin müde, trotzdem lerne ich weiter"),
    ], "Bringen Sie die Wörter in die richtige Reihenfolge (Beispiele aus dem Buch, S. 178).", source="vizu"),
    exercise("trotzdem oder obwohl?", [
        mc("Es regnet, ___ gehen wir spazieren.", ["trotzdem", "obwohl"], "A"),
        mc("___ es regnet, gehen wir spazieren.", ["Trotzdem", "Obwohl"], "B"),
        mc("Die Situation ist schwierig, ___ bleiben wir positiv.", ["trotzdem", "obwohl"], "A"),
        mc("___ ich müde bin, lerne ich weiter.", ["Trotzdem", "Obwohl"], "B"),
    ], "Wählen Sie den richtigen Konnektor.", source="vizu"),
]
ABSCHLUSSTEST = [
    mc("Wo steht das Verb nach „trotzdem“?", ["direkt nach „trotzdem“", "am Satzende", "vor „trotzdem“"], "A"),
    mc("Wo steht das finite Verb im obwohl-Satz?", ["am Ende", "an zweiter Stelle", "am Anfang"], "A"),
    mc("„obgleich“ ist …", ["eine formellere Variante von obwohl", "ein anderes Wort für weil", "eine Zeitangabe"], "A"),
    mc("___ ich müde bin, lerne ich weiter.", ["Auch wenn", "Trotzdem", "Deshalb"], "A"),
    order("Obwohl die Situation schwierig ist, bleiben wir positiv"),
    mc("Wie lange hat Eddy bis zu seinem ersten Marathon trainiert?", ["neun Monate", "zwei Jahre", "drei Wochen"], "A", "Lesen Teil 1."),
    mc("Wie viel verdienen die Jugendlichen im Projekt „easy“ pro Stunde?", ["5 Euro", "8 Euro", "2 Euro"], "A", "Lesen Teil 2."),
    mc("„Müll trennen“ bedeutet …", ["Abfälle richtig sortieren", "weniger Wasser verbrauchen", "neue Bäume setzen"], "A"),
    mc("„Plastik vermeiden“ bedeutet …", ["auf Plastikprodukte verzichten", "Plastik sammeln", "Plastik kaufen"], "A"),
    mc("„CO2-Emissionen reduzieren“ bedeutet …", ["weniger klimaschädliche Gase ausstoßen", "mehr Auto fahren", "Energie verschwenden"], "A"),
]

_MITTEL_1 = ("Sprachliche Mittel: Lieber Georg – Liebe Paula · Ich hoffe, es geht dir gut. · Ich schreibe dir, weil … · Als Erstes möchte ich … · "
             "Außerdem will ich … · Der Grund dafür ist, dass … · Ich schlage vor, dass … · Schreib mir bitte so bald wie möglich. · Mit lieben Grüßen")
_MITTEL_2 = ("Sprachliche Mittel: … ist ein sehr interessantes Thema. · Meiner Meinung nach … · Ich bin der Ansicht, dass … · Auf der einen Seite …, auf der "
             "anderen Seite … · Außerdem muss man … · Abschließend möchte ich hinzufügen, dass … · Wie denken die anderen darüber?")
_MITTEL_3 = ("Sprachliche Mittel: Sehr geehrter Herr … · Es tut mir leid, aber … · Ich muss Ihnen leider mitteilen, dass … · Der Grund dafür ist "
             "folgender: … · Leider muss ich kurzfristig … · Mit freundlichen Grüßen")


def _folien(titel: str, frage: str, heimat: str) -> str:
    return (f"Sie sollen Ihren Zuhörern ein aktuelles Thema präsentieren: {titel}\nFolie 1: Stellen Sie das Thema vor („{frage}“) und erklären Sie "
            "Inhalt und Struktur.\nFolie 2: Berichten Sie von Ihrer Situation oder einem Erlebnis (Meine persönlichen Erfahrungen).\n"
            f"Folie 3: Berichten Sie von der Situation in Ihrem Heimatland ({heimat}) und geben Sie Beispiele.\nFolie 4: Nennen Sie Vor- und Nachteile "
            "und Ihre Meinung, mit Beispielen.\nFolie 5: Beenden Sie die Präsentation und bedanken Sie sich bei den Zuhörern.")


def _hoeren(n: int, title: str, page: int, instruction: str, questions: list[dict]) -> dict:
    return base(L, "hoeren", n, title, page=page, key_pending=True, instruction=instruction, questions=questions, max_score=len(questions),
                metadata=key_meta("pending", "Audio und Lösung fehlen im Quellmaterial — Audio hochladen und Lösung festlegen."))


def items() -> list[dict]:
    lesen = [
        (1, "Lesen Teil 1: Eddys Sport-Blog", "181-182", "Lesen Sie den Text. Sind die Aussagen richtig oder falsch?",
         [{"title": "Eddys Sport-Blog", "text": EDDY}], LESEN_1, 6),
        (2, "Lesen Teil 2: Schnellfahrer und das Projekt „easy“", "183-184", "Wählen Sie bei jeder Aufgabe die richtige Lösung a, b oder c.",
         [{"title": "Gemeinsame Aktion gegen Schnellfahrer", "text": SCHNELL}, {"title": "„easy“-Beschäftigungsprojekt startet in Salzburg", "text": EASY}],
         LESEN_2, 6),
        (3, "Lesen Teil 3: Sport-Anzeigen", "185-186", "Welche Anzeige passt? Für eine Situation gibt es keine passende Anzeige (0).",
         [{"title": "Anzeigen A–J", "text": ANZEIGEN}], LESEN_3, 7),
        (4, "Lesen Teil 4: Leserbriefe zum Musikunterricht", "187-188", "Ist die Person für weniger Musikunterricht an der Schule? Ja oder Nein?",
         [{"title": "Leserbriefe", "text": MUSIK}], LESEN_4, 7),
        (5, "Lesen Teil 5: Hausordnung im Wohnheim", "189-190", "Lesen Sie die Hausordnung und wählen Sie die richtige Lösung.",
         [{"title": "Regeln für alle Bewohner(innen) des Wohnheims", "text": WOHNHEIM}], LESEN_5, 4),
    ]
    return [
        base(L, "kompetenz", 1, "Einführung: B1 11. Unterricht", source="vizu", page=176, competency="EINFUEHRUNG", html=EINFUEHRUNG_HTML),
        base(L, "frage", 1, "Frage des Themas: Wie können wir die Umwelt schützen?", page=177,
             prompt="Wie können wir die Umwelt schützen und warum?", questions=["Im Alltag", "Durch Mobilität", "Durch bewussten Konsum"],
             min_duration=30, max_duration=150, metadata={"book_samples": {
                 "Im Alltag": "Wir können die Umwelt schützen, indem wir Müll trennen, weniger Plastik benutzen und Energie sparen. Das ist wichtig, weil wir "
                              "natürliche Ressourcen erhalten müssen.",
                 "Durch Mobilität": "Wir können die Umwelt schützen, indem wir öffentliche Verkehrsmittel nutzen, Fahrrad fahren oder zu Fuß gehen. So "
                                    "stoßen wir weniger CO2 aus und die Luft wird sauberer.",
                 "Durch bewussten Konsum": "Wir können regionale und saisonale Produkte kaufen, weniger Fleisch essen und bewusst konsumieren."}}),
        base(L, "grammatik", 1, "Grammatik: Konzessivsätze", page=178, rules=[{"title": "Konzessivsätze", "html": GRAMMAR_HTML}]),
        completion(L, 4, "Grammatik Aufgabe 1: trotzdem / obwohl", 179, "Ergänzen Sie die Sätze mit „trotzdem“ oder „obwohl“.", AUFGABE_1),
        completion(L, 5, "Grammatik Aufgabe 2: obgleich / auch wenn", 180, "Ergänzen Sie die Sätze mit einem passenden Satzteil.", AUFGABE_2),
        *[base(L, "lesen", n, title, page=page, instruction=instruction, passages=passages, questions=questions, max_score=score,
               metadata=key_meta("vizu")) for n, title, page, instruction, passages, questions, score in lesen],
        _hoeren(1, "Hören Teil 1: Fünf kurze Texte", 191, "Sie hören fünf kurze Texte zweimal. Zu jedem Text lösen Sie zwei Aufgaben.", HOEREN_1),
        _hoeren(2, "Hören Teil 2: Führung durch den Stephansdom", 192, "Sie hören einen Text einmal: eine Führung durch den Stephansdom in Wien.",
                HOEREN_2),
        _hoeren(3, "Hören Teil 3: Gespräch in der Mensa", 193, "Sie hören ein Gespräch einmal. Richtig oder falsch?", HOEREN_3),
        _hoeren(4, "Hören Teil 4: Diskussion — Weihnachten steht vor der Tür", 194,
                "Sie hören die Diskussion zweimal: Moderatorin, Paul Gärtner und Nicole Siebert. Wer sagt was?", HOEREN_4),
        base(L, "schreiben", 1, "Schreiben Teil 1: E-Mail — Hilfe bei der Wohnungssuche", page=195, task_type="email",
             prompt="Sie fangen im kommenden Semester mit Ihrem Studium an und brauchen Hilfe bei der Wohnungssuche. Ein Bekannter / eine Bekannte studiert "
                    "bereits an Ihrem Studienort. Schreiben Sie eine E-Mail (circa 80 Wörter):\n- Beschreiben Sie: Was und wo wollen Sie studieren?\n"
                    "- Begründen Sie: Warum suchen Sie eine Wohnung in der Nähe der Uni?\n- Machen Sie einen Vorschlag: Wie kann Ihnen die Person bei der "
                    f"Wohnungssuche helfen?\nAchten Sie auf den Textaufbau (Anrede, Einleitung, Inhaltspunkte, Schluss).\n\n{_MITTEL_1}",
             audience="Bekannte (informell)", min_words=60, max_words=130, time_limit=20),
        base(L, "schreiben", 2, "Schreiben Teil 2: Meinung — Kinder und Karriere", page=196, task_type="opinion",
             prompt="Beim Surfen finden Sie den Blog „Kinder und Karriere – leichter als man denkt?“. Stefan schrieb: „Kinder und Karriere, das ist meiner "
                    "Ansicht nach leider nicht mehr möglich. Wer heute im Beruf erfolgreich sein will, kann nicht gleichzeitig Kinder großziehen. In unserer "
                    f"Gesellschaft zählt nur noch Leistung!“\n\nSchreiben Sie nun Ihre Meinung (circa 80 Wörter).\n\n{_MITTEL_2}",
             audience="Blog-Leser", min_words=60, max_words=150, time_limit=25),
        base(L, "schreiben", 3, "Schreiben Teil 3: Formelle E-Mail — Absage der Wahlparty", page=197, task_type="email",
             prompt="Am Sonntag finden Parlamentswahlen statt und Ihr Nachbar, Herr Engenbach, hat Sie zu einer Wahlparty in seinem Garten eingeladen. An dem "
                    "Tag können Sie nicht kommen. Entschuldigen Sie sich höflich und berichten Sie, warum (circa 40 Wörter). Vergessen Sie nicht Anrede "
                    f"und Grußformel.\n\n{_MITTEL_3}",
             audience="Herr Engenbach (formell)", min_words=30, max_words=80, time_limit=15),
        base(L, "sprechen", 1, "Sprechen Teil 1: Gemeinsam planen — Abschiedsparty", page=198, topic="Abschiedsparty zur Überraschung",
             prompt="Ein deutscher Student, mit dem Sie zwei Semester oft zusammen waren, fliegt in zwei Wochen zurück. Sie wollen ihn mit einer "
                    "Abschiedsparty überraschen. Planen Sie gemeinsam: Wann? (Tag, Uhrzeit) Wo? Wen noch einladen? Abschiedsgeschenk besorgen …",
             questions=["Wann?", "Wo?", "Wen noch einladen?", "Abschiedsgeschenk"], response_type="dialog", min_duration=90, max_duration=180,
             speech_goal="Vorschläge machen, auf Vorschläge reagieren, sich einigen."),
        base(L, "sprechen", 2, "Sprechen Teil 2: Präsentation — Kino oder Theater?", page=200, topic="„Ich will ins Kino!“",
             prompt=_folien("Mögen Kinder Kino lieber als Theater?", "Ich will ins Kino!", "die Beliebtheit des Kinos unter Kindern"),
             questions=["Thema", "Erfahrungen", "Heimatland", "Vor- und Nachteile", "Abschluss"], response_type="monolog", preparation_time=300,
             min_duration=120, max_duration=180, speech_goal="Präsentation mit fünf Folien."),
        base(L, "sprechen", 3, "Sprechen Teil 2: Präsentation — Ausgehen oder einladen?", page=201, topic="„Wollen wir ausgehen?“",
             prompt=_folien("Mit Freunden ausgehen oder Freunde einladen?", "Wollen wir ausgehen?", "was die Leute lieber tun"),
             questions=["Thema", "Erfahrungen", "Heimatland", "Vor- und Nachteile", "Abschluss"], response_type="monolog", preparation_time=300,
             min_duration=120, max_duration=180, speech_goal="Präsentation mit fünf Folien."),
        base(L, "wortschatz", 1, "Wortschatz: Umwelt und Klimaschutz — 15 Redewendungen", page=202, words=WORDS, exercises=meaning_sets(WORDS),
             auto_practice=False, metadata={"note": "Das Buch erklärt die Redewendungen auf Deutsch („Bedeutung“)."}),
        base(L, "schreiben", 6, "Wortschatz-Aufgabe: 5 Redewendungen — eigene Sätze", page=202, task_type="other",
             prompt="Wählen Sie 5 Redewendungen aus der Liste und schreiben Sie je einen passenden Satz zum Thema „Umwelt und Klimaschutz“. "
                    "Beispielstrukturen: Ich möchte … · Wir sollten … · Es ist wichtig, dass … · Meiner Meinung nach …\n\n"
                    + "\n".join(f"{i}. {w} — {m}" for i, (w, m) in enumerate(REDEWENDUNGEN, start=1)),
             min_words=30, max_words=200, time_limit=15),
        base(L, "uebungen", 1, "Übungen: B1 11. Unterricht", source="vizu", exercises=UEBUNGEN),
        base(L, "yakuniy", 1, "Abschlusstest: B1 11. Unterricht", source="vizu",
             instruction="Abschlusstest zu Konzessivsätzen, Lesen und Wortschatz.", questions=ABSCHLUSSTEST),
        base(L, "kompetenz", 2, "Zusammenfassung: B1 11. Unterricht", source="vizu", competency="ZUSAMMENFASSUNG", html=ZUSAMMENFASSUNG_HTML),
    ]
