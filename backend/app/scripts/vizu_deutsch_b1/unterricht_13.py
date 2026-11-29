"""B1 13. Unterricht — Familie und Beziehungen — Grammatik: doppelter Komparativ (book pp. 226-247).

Book: title p.226, Frage des Themas p.227, je … desto / je … umso p.228, Aufgaben p.229-230, Lesen Teil 1 (Susannes Alltagsblog) p.231-232,
Teil 2 (Dorf für grüne Energie; Murten) p.233-234, Teil 3 (Anzeigen a-j) p.235-236, Teil 4 (Verbot von Killerspielen) p.237, Teil 5
(Hausordnung BZW) p.238, Hören Teil 1-4 p.239-242 (no audio in the source), Schreiben Aufgaben 1-3 p.243, Sprechen Teil 1 p.244, Teil 2
(two topics) p.245-246, Wortschatz p.247.

Book defect: the "Falsch" boxes of p.232 are printed highlighted on every line — that is the design, not a key (keys from the text)."""

from . import anzeigen, base, completion, exercise, intro_html, key_meta, mc, mc_pending, order, summary_html, tf, vocab_match_sets

L = 13
LESSON_TITLE = "Familie und Beziehungen"
LESSON_DESCRIPTION = "Thema: Familie und Beziehungen · Grammatik: doppelter Komparativ (je … desto / umso)"
AUDIO: dict = {}

EINFUEHRUNG_HTML = intro_html(
    13, "Familie und Beziehungen", "doppelter Komparativ (je … desto, je … umso)",
    ["je + qiyosiy daraja …, desto / umso + qiyosiy daraja …;", "ikki o'sish bir-biriga bog'liqligini ifodalash;", "oila va munosabatlar so'zlari."],
    ["oilangiz va do'stlaringiz bilan qancha vaqt o'tkazishingizni aytasiz;", "blog, gazeta, e'lonlar, o'quvchi xatlari va ichki tartib qoidalarini o'qiysiz;",
     "to'rt qismli Hören topshiriqlarini bajarasiz;", "taklif, fikr va uzr so'rash xatlarini yozasiz;", "kasal do'stga yordam rejalashtirasiz va taqdimot qilasiz."])

ZUSAMMENFASSUNG_HTML = summary_html(13, [
    "<strong>Je + Komparativ + Subjekt + Verb (am Ende), desto / umso + Komparativ + Verb + Subjekt.</strong>",
    "Je mehr Zeit ich habe, desto öfter treffe ich meine Familie.", "desto und umso bedeuten dasselbe.",
    "<strong>Familie:</strong> die Ehe, die Verwandten, das Vertrauen, die Unterstützung, der Streit.",
])

GRAMMAR_HTML = (
    "<h3>Doppelter Komparativ</h3><p>Mit dem doppelten Komparativ drückt man aus, dass sich eine Steigerung in zwei Teilen aufeinander bezieht.</p>"
    "<table><thead><tr><th>Struktur</th><th>Beispiele</th></tr></thead><tbody>"
    "<tr><td><strong>Je</strong> + Komparativ + Subjekt + Verb, <strong>desto</strong> + Komparativ + Verb + Subjekt</td>"
    "<td>Je mehr Zeit ich habe, desto öfter treffe ich meine Familie.<br>Je älter man wird, desto wichtiger wird die Familie.<br>"
    "Je besser man sich versteht, desto stärker ist die Beziehung.<br>Je mehr man miteinander redet, desto weniger gibt es Missverständnisse.</td></tr>"
    "<tr><td><strong>Je</strong> + Komparativ + Subjekt + Verb, <strong>umso</strong> + Komparativ + Verb + Subjekt</td>"
    "<td>Je mehr ich über andere Kulturen lerne, umso offener werde ich.<br>Je früher man Probleme anspricht, umso leichter kann man sie lösen.<br>"
    "Je länger wir uns kennen, umso besser verstehen wir uns.<br>Je weniger Zeit ich habe, umso mehr schätze ich die gemeinsamen Momente.</td></tr>"
    "</tbody></table><p><strong>Achtung:</strong> Im je-Satz steht das Verb am Ende, im desto- / umso-Satz gleich nach dem Komparativ.</p>"
)

AUFGABE_1 = ["Du lernst mehr Deutsch. Du kannst dich besser ausdrücken. →", "Du hast wenig Zeit. Du triffst deine Freunde selten. →",
             "Die Menschen sind offen. Man fühlt sich schneller wohl. →", "Du planst etwas früher. Alles läuft entspannter. →",
             "Du kennst jemanden länger. Das Vertrauen wird größer. →", "Das Wetter ist schöner. Wir unternehmen mehr zusammen. →",
             "Du hast mehr Freizeit. Du verbringst mehr Zeit mit deiner Familie. →", "Du bist gestresst. Du hast weniger Geduld. →",
             "Du telefonierst öfter. Die Freundschaft bleibt stärker. →", "Du verstehst andere besser. Es gibt weniger Missverständnisse. →",
             "Die Kinder werden größer. Sie brauchen mehr Eigenständigkeit. →", "Du interessierst dich für andere. Die Beziehungen werden tiefer. →"]
AUFGABE_2 = ["Je mehr ich Deutsch lerne,", "Je älter man wird,", "Je mehr Zeit wir miteinander verbringen,", "Je weniger Stress ich habe,",
             "Je früher du aufstehst,", "Je besser man sich kennt,", "Je länger du wartest,", "Je weniger Geld man hat,", "Je intensiver man sich bemüht,",
             "Je mehr Verantwortung du übernimmst,", "Je seltener wir uns sehen,", "Je mehr Unterstützung ich bekomme,"]

# ---------- Lesen ----------
SUSANNE = (
    "Donnerstag, den 23. Juni\nWas mir heute passiert ist, das glaubt mir keiner: Als ich zu Mittag nichts ahnend in der Küche beim Kochen stand, läutete "
    "mein Handy. Eine Frauenstimme erklärte mir, dass meine Brieftasche in der Bankfiliale abgegeben worden war und ich sie dort abholen könnte.\n"
    "Mir wurde ganz heiß – mir war noch gar nicht aufgefallen, dass sie fehlte. Und ich hatte ja auch noch relativ viel Bargeld eingesteckt! Schnell holte "
    "ich meine Handtasche hervor und suchte nach der Brieftasche. Es stimmte! Mein Geld war tatsächlich verschwunden! Ich machte mich also auf den Weg zur "
    "Bank und überlegte, wo ich meine Brieftasche liegen gelassen hatte: Sicherlich im Supermarkt an der Kasse.\n"
    "Die Bankangestellte teilte mir mit, dass ein junger Mann die Brieftasche abgegeben hatte. Er hatte sie auf dem Parkplatz vor dem Supermarkt gefunden "
    "und wollte sie eigentlich ins Fundbüro bringen. Der Weg dorthin war für ihn zu weit und so suchte er nach einer anderen Möglichkeit. Er war so clever, "
    "dass er auf der Bankomatkarte nach meinem Namen und dem Namen meiner Bank suchte … Die Bank würde ja die Kontaktdaten zu meinem Namen haben. Er fuhr in "
    "die nächste Filiale meiner Bank und dank der Computervernetzung konnte meine Telefonnummer schnell herausgefunden werden. Zum Glück war alles noch da!\n"
    "Nun weiß ich leider gar nicht, wie ich dem ehrlichen Finder danken kann. Vielleicht liest er ja diesen Blogeintrag: „Vielen, vielen Dank, lieber "
    "Finder!“\nBis bald\neure Susanne")
LESEN_1 = [
    tf("1. Erst durch den Anruf bemerkte Susanne das Fehlen ihrer Brieftasche.", True, "„… mir war noch gar nicht aufgefallen, dass sie fehlte.“"),
    tf("2. Susanne glaubte, die Brieftasche beim Bezahlen vergessen zu haben.", True, "„Sicherlich im Supermarkt an der Kasse.“"),
    tf("3. Der Finder hatte die Brieftasche ins Fundbüro gebracht.", False, "„… wollte sie eigentlich ins Fundbüro bringen. Der Weg dorthin war für ihn zu weit.“"),
    tf("4. Die Telefonnummer der Bank war in der Brieftasche.", False, "Er suchte auf der Karte nach ihrem Namen und dem Namen der Bank."),
    tf("5. In Susannes Brieftasche fehlte nichts.", True, "„Zum Glück war alles noch da!“"),
    tf("6. Susanne konnte dem Finder persönlich für seine Ehrlichkeit danken.", False, "„Nun weiß ich leider gar nicht, wie ich dem ehrlichen Finder danken kann.“"),
]
FELDHEIM = (
    "Ein Dorf für grüne Energie\nDas Dorf Feldheim in Brandenburg macht sich unabhängig von Öl und Kohle.\nSeit Kurzem deckt das Dorf seinen kompletten "
    "Strombedarf und drei Viertel des Wärmebedarfs durch moderne Energien. „Das funktioniert mithilfe einer modernen Anlage für Bio-Gas“, erklärt der "
    "Diplom-Physiker Eckhard Meier. „Da kommen Abfall von den Tieren, Getreide und Holz rein und werden erwärmt. Ein Motor verbrennt das Gas und erzeugt "
    "dabei Wärme. Der Motor treibt dann einen Generator an, der Strom produziert.“ Entstanden ist die Idee des „Bio-Energiedorfs“ an der Universität "
    "Göttingen. Ziel der Wissenschaftler war es zu zeigen, dass es möglich ist, ein Dorf komplett mit erneuerbaren Energien zu versorgen und damit einen "
    "Beitrag zum Klimaschutz zu leisten.\n"
    "Tatsächlich: Die Bio-Gasanlage erzeugt jährlich doppelt so viel Strom wie die Gemeinde verbraucht. Der Rest wird in das Stromnetz abgegeben. Passt das "
    "Konzept auch für andere Dörfer? „Im Prinzip schon“, meint Eckhard Meier. Die technischen Anlagen könnten an anderen Orten genauso aufgebaut werden – "
    "der Raumbedarf ist gering. Man benötigt allerdings vor allem eines: aktive und begeisterte Einwohner!\n(aus einer deutschen Zeitung)")
MURTEN = (
    "Tour durch Murtens Geschichte\nMit der Rundfahrt „Zeitreise per Velo“ können Touristen das Städtchen Murten und seine Geschichte sportlich neu "
    "entdecken. Die Tour startet am Bahnhof von Murten, wo die sportlichen Teilnehmer auf das eigene oder ein gemietetes Velo steigen. Die weniger "
    "sportlichen und jene, die es schon immer ausprobieren wollten, steigen aufs Elektro-Velo. Dieses kann ebenfalls am Bahnhof gemietet werden.\n"
    "Vom Bahnhof führt der Weg auf den historischen Hügel. Die Sportlichen kommen bei der Fahrt ins Schwitzen, während die E-Biker ganz einfach den "
    "Elektromotor nutzen. Oben angekommen kann man die wunderbare Aussicht auf den Murtensee genießen. Nach einer kurzen Pause geht es weiter nach Merlach, "
    "danach zum Hafen und in die Altstadt.\n"
    "„Mit der Velorundfahrt für Gruppen wollen wir unser Angebot für aktive Radfahrer erweitern“, sagt der Geschäftsführer von Murten Tourismus. Damit soll "
    "sowohl das Gebiet für Velo-Touristen interessant gemacht als auch der Trend zum E-Bike unterstützt werden.\n(aus einer Schweizer Broschüre)")
LESEN_2 = [
    mc("7. In diesem Text geht es um …", ["die neue Technologie von Eckhard Meier.", "die umweltfreundliche Stromproduktion in Feldheim.",
                                          "einen Studiengang an der Universität Göttingen."], "B"),
    mc("8. Die Wissenschaftler wollten zeigen, dass …", ["ein ganzes Dorf von modernen Energien leben kann.",
                                                         "eine Bio-Gasanlage mehr Strom produziert, als ein Dorf braucht.",
                                                         "man größere Mengen Strom sparen kann."], "A"),
    mc("9. Damit die Idee auch in anderen Dörfern funktioniert, …", ["benötigt man viel Geld.", "braucht man genug Platz für die Technik.",
                                                                    "muss die Bevölkerung dafür sein."], "C", "„… aktive und begeisterte Einwohner!“"),
    mc("10. In diesem Text geht es darum, dass …", ["die Geschichte von Murten neu erzählt wird.", "es ein neues Tourismus-Angebot gibt.",
                                                   "man in Murten neue Velo-Wege bauen will."], "B", passage=2),
    mc("11. Für die Rundfahrt …", ["braucht man ein eigenes Velo.", "muss man nicht sportlich sein.", "sollte man mit der Bahn anreisen."], "B",
       "Weniger Sportliche nehmen das Elektro-Velo.", passage=2),
    mc("12. Der Geschäftsführer von Murten Tourismus will, dass …", ["es in Murten mehr Stadtführungen für Gruppen gibt.",
                                                                    "die Leute normale Velos statt Elektro-Velos benutzen.",
                                                                    "mehr Velo-Touristen in die Region kommen."], "C", passage=2),
]
ANZEIGEN = "\n".join([
    "A — Schweizer Autoren, leicht gemacht: Nach 100 Lernstunden schon literarische Kurzgeschichten, Romane und Gedichte lesen? Die Reihe bietet "
    "vereinfachte Originalversionen.",
    "B — Trainingsprogramm Deutsch: Sie wollen Ihre Sprachkenntnisse verbessern, haben aber keine Zeit für Kurse? Lernen Sie Deutsch im Internet! Gratis: "
    "10 Kurslektionen, Erklärungen zur Grammatik, alle Übungen online.",
    "C — Deutsch in der Schweiz: Intensivkurse, Schreibkurse (auch als Fernstudium), Sommerkurse, Kurs „Deutsch im Hotel“. Wir bieten nur Tageskurse an!",
    "D — Job & Sprache-Net: Jobs für Deutschlernende in Deutschland, Österreich und der Schweiz. Erfahrungen in Hotel und Restaurant, Juni – August, "
    "Unterkunft und Verpflegung werden übernommen.",
    "E — Sprachschule ORION sucht engagierte Trainer und Trainerinnen (Vollzeit), Kurszeiten 8:00 – 17:00 h, Niveaus A1 – C1.",
    "F — Deutsch erLesen: Das Magazin erscheint einmal im Monat und enthält aktuelle Originalartikel aus der deutschen Presse.",
    "G — Verlag für deutsche Literatur sucht Lektor/Lektorin für die Auswahl und Korrektur von Werken junger deutscher Autoren.",
    "H — Deutsch in Linz: Intensivkurse Mo–Fr tagsüber. Für Berufstätige und Vielbeschäftigte flexible Kurszeiten (Termine nach Wunsch).",
    "I — Sprache und Kultur in Wien: Deutschkurse ganzjährig! Spezialangebote für den Sommer.",
    "J — Neues Computerprogramm für Büromanagement und Buchhaltung in englischer und deutscher Sprache.",
])
LESEN_3 = [anzeigen("Welche Anzeige passt zu welcher Situation? (Jede Anzeige nur einmal; „0“ = keine passt.)", [
    "Leon möchte im Sommer im Tourismus-Bereich arbeiten, um sein Deutsch zu verbessern.",
    "Giovanna sucht deutsche Hörbücher, damit sie unterwegs Deutsch lernen kann.",
    "Mirjeta hat keine Zeit für einen Kurs, möchte sich aber regelmäßig über Neuigkeiten aus Deutschland informieren.",
    "Maria möchte am Computer Deutsch lernen.", "Susan liest am liebsten Literatur, wenn die Texte nicht zu schwierig sind.",
    "Miroslav will den schriftlichen Ausdruck verbessern, weil er im Studium viel schreiben muss.",
    "Juan kann nur am Abend einen Kurs besuchen."], "ABCDEFGHIJ", ["D", "0", "F", "B", "A", "C", "H"])]
KILLER = "\n".join([
    "Kommentare zu einem Artikel über das Verbot von Videospielen, in denen viel Gewalt vorkommt („Killerspiele“).",
    "20 — Stefan, 19, Graz: Ich könnte mir vorstellen, dass ein Verbot die gegenteilige Wirkung hätte, denn ein verbotenes Spiel ist doch noch "
    "interessanter. Außerdem ist es gar nicht möglich, alle Killerspiele abzuschaffen. Warum verbieten, wenn es im Endeffekt sowieso alle spielen?",
    "21 — Dagmar, 23, Leipzig: Wer entscheidet letztlich darüber, welche Spiele man nicht braucht? Viel wichtiger ist es, dass Kinder und Jugendliche "
    "lernen, selbst zwischen virtueller und realer Gewalt zu unterscheiden!",
    "22 — Kathleen, 49, Cuxhaven: „Töten auf Probe“ soll erlaubt sein? Nicht jeder wird zum Monster, aber die Einstellung dahinter ist Ausdruck einer "
    "unglaublichen Gleichgültigkeit. Das muss man stoppen, und zwar schnell.",
    "23 — Marius, 34, St. Gallen: Ich spiele solche Spiele seit bald drei Jahren. Müssen alle ein Verbot hinnehmen, nur weil einer durchdreht? Es wäre "
    "besser, die Altersbeschränkung auf 18 Jahre festzulegen und strikt einzuhalten.",
    "24 — Jonny, 21, Berlin: „Killerspiele“ machen schnell aggressiv und man wird davon abhängig. Außerdem besteht die Gefahr der Nachahmung. Warum man "
    "gegen diese Spiele endlich etwas tun sollte, ist klar.",
    "25 — Robert, 18, Winterthur: Meistens spielt man bei solchen Spielen in einem Team. Das stärkt den Teamgeist und fördert taktisches und logisches Denken!",
    "26 — Marinette, 38, Frankfurt: Gewisse Dinge können Menschen dazu bringen, etwas zu tun, was sie sonst nicht tun würden. Deshalb scheint mir ein "
    "Verbot sinnvoll zu sein.",
])
_KILLER = [("Stefan", "B"), ("Dagmar", "B"), ("Kathleen", "A"), ("Marius", "B"), ("Jonny", "A"), ("Robert", "B"), ("Marinette", "A")]
LESEN_4 = [mc(f"{n}. {name}: Ist die Person für ein Verbot?", ["Ja", "Nein"], k) for n, (name, k) in enumerate(_KILLER, start=20)]
HAUSORDNUNG = "\n".join([
    "Hausordnung des Dresdner Berufsbildungszentrums BZW",
    "Unterrichtszeiten: Die vereinbarten Unterrichtszeiten sind verbindlich. Ist die Lehrperson zehn Minuten nach Unterrichtsbeginn nicht da, informiert "
    "die Klassenvertretung das Sekretariat.",
    "Ordnung: In sämtlichen Räumen ist auf Ordnung und Sauberkeit zu achten. Außerhalb der Unterrichtszeiten dürfen sich Lernende nicht in den "
    "Klassenräumen aufhalten. Es ist untersagt, in den Klassenräumen etwas an die Wände zu kleben oder zu schreiben und Schulmöbel in andere Räume zu bringen.",
    "Alkohol- und Drogenkonsum: Der Konsum von Alkohol und Drogen ist auf dem gesamten Schulareal verboten. In Ausnahmefällen kann die Schulleitung den "
    "Konsum von Alkohol erlauben.",
    "Rauchen: Rauchen ist nur im Freien beziehungsweise in den dafür vorgesehenen Zonen gestattet.",
    "Diebstahl: Die Schule stellt den Lernenden und Mitarbeitenden kostenlos Schließfächer zur Verfügung. Für verlorene Schlüssel wird eine Gebühr von "
    "50 Euro erhoben. Die Schule übernimmt für Diebstähle keine Haftung.",
    "Parkplätze: Fahrräder müssen in den dafür vorgesehenen Fahrradkeller gebracht und abgeschlossen werden. Mopeds und Motorräder sind nicht erlaubt.",
])
LESEN_5 = [
    mc("27. Schüler …", ["dürfen keine Fahrräder mit zur Schule bringen.", "dürfen ihre Fahrräder auf den Schulhof stellen.",
                        "müssen ihre Fahrräder in einen speziellen Raum stellen."], "C"),
    mc("28. Für die Klassenräume des BZW gilt:", ["Schüler dürfen keine Poster aufhängen.", "Schüler müssen dort selber aufräumen.",
                                                  "Schüler können dort nach dem Unterricht lernen."], "A"),
    mc("29. Um die verschließbaren Fächer benutzen zu können, muss man …", ["einen Schlüssel im Sekretariat verlangen.", "einmalig 50 Euro zahlen.",
                                                                           "Schüler sein oder im BZW arbeiten."], "C"),
    mc("30. Das Trinken von Alkohol …", ["kann von der Schulleitung genehmigt werden.", "muss der Lehrperson gemeldet werden.",
                                        "ist ohne Ausnahme verboten."], "A"),
]

# ---------- Hören (no audio in the source) ----------
HOEREN_1 = [
    tf("1. Der Termin von Frau Stein wird verschoben.", None),
    mc_pending("2. Frau Stein soll …", ["die Chipkarte mitbringen.", "zehn Euro bezahlen.", "zurückrufen."]),
    tf("3. Herr Thomas informiert Frau Brahms über neue Versicherungstarife.", None),
    mc_pending("4. Herr Thomas …", ["möchte, dass Frau Brahms einen neuen Vertrag abschließt.", "braucht Zeugnisse von Frau Brahms.",
                                   "ruft später noch einmal an."]),
    tf("5. Sie hören Veranstaltungstipps für München.", None),
    mc_pending("6. Auf der Autobahn gibt es Stau wegen …", ["einer Baustelle.", "des Berufsverkehrs.", "eines Unfalls."]),
    tf("7. Sie hören eine Information für eine Reisegruppe.", None),
    mc_pending("8. Welcher Zug fällt aus? Der Zug nach …", ["Bern.", "Genf.", "Lausanne."]),
    tf("9. Das Wetter wird im Osten Deutschlands besser.", None),
    mc_pending("10. Vorausgesagt werden …", ["Gewitter an der Elbe.", "Temperaturen unter 10 Grad.", "starke Regenfälle im Westen."]),
]
HOEREN_2 = [
    mc_pending("11. Das Museum ist …", ["sehr voll.", "teilweise geschlossen.", "ziemlich leer."]),
    mc_pending("12. Was zeigt der Museumsführer den Touristen?", ["alle Ausstellungen", "die Hauptausstellung", "die Sonderausstellungen"]),
    mc_pending("13. Wo ist der Treffpunkt am Nachmittag?", ["am Eingang", "an der Garderobe", "im Café"]),
    mc_pending("14. Die Ausstellung beschäftigt sich mit …", ["dem Oktoberfest.", "der bayerischen Küche.", "der Geschichte Münchens."]),
    mc_pending("15. Der Museumsführer empfiehlt den Teilnehmern einen …", ["Restaurantbesuch.", "Cafébesuch.", "Biergartenbesuch."]),
]
HOEREN_3 = [tf(f"{n}. {s}", None) for n, s in enumerate([
    "Bei dem Fest wurde der Geburtstag von Annas Mann gefeiert.", "Nadia ist vom Haus der Gastgeber begeistert.", "Nadia arbeitet beim Fernsehen.",
    "Das Essen war ausgezeichnet.", "Nadia hat zusammen mit dem Musiker gespielt.", "Nadia hat auch Jazz gespielt.",
    "Das Fest dauerte bis nach 12 Uhr nachts."], start=16)]
HOEREN_4 = [mc_pending(f"{n}. Wer sagt das? „{s}“", ["Moderator", "Dana Schneider", "Florian Bader"]) for n, s in enumerate([
    "Kinder lernen soziales Verhalten erst ab einem bestimmten Alter.", "Für den Erfolg im Beruf ist es wichtig, immer zu arbeiten.",
    "Es ist möglich, Kinder zu haben und auch zu arbeiten.", "In der Krippe lernen Kinder andere Dinge als zu Hause.",
    "In Krippen müssen Erzieherinnen viele Kinder gleichzeitig betreuen.", "Kinder sollen lernen, sich auch mal alleine zu beschäftigen.",
    "Manche Kindertagesstätten haben zu wenig Geld.", "Auch Familien mit wenig Geld sollen Kinder haben können."], start=23)]

# ---------- Wortschatz ----------
_WORTE = [
    ("die", "Familie", "oila", "Meine Familie ist mir sehr wichtig."), ("der", "Vater", "ota", "Mein Vater arbeitet als Ingenieur."),
    ("die", "Mutter", "ona", "Meine Mutter ist sehr fürsorglich."), ("der", "Bruder", "aka, uka", "Ich habe einen Bruder und eine Schwester."),
    ("die", "Schwester", "opa, singil", "Ich habe einen Bruder und eine Schwester."), (None, "die Großeltern", "buva-buvilar", "Meine Großeltern wohnen auf dem Land."),
    (None, "die Verwandten", "qarindoshlar", "Wir treffen uns oft mit unseren Verwandten."), ("der", "Partner", "juft, sherik (erkak)", "Ich bin seit zwei Jahren in einer festen Beziehung."),
    ("die", "Partnerin", "juft, sherik (ayol)", "Meine Partnerin kommt aus Wien."), ("die", "Ehe", "nikoh", "Sie haben letztes Jahr geheiratet."),
    ("das", "Kind", "bola", "Sie haben ein kleines Kind."), ("der", "Freund", "do'st", "Meine Freunde unterstützen mich immer."),
    ("die", "Freundin", "dugona", "Meine Freundin wohnt in der Nähe."), ("die", "Liebe", "muhabbat", "Liebe ist die Basis für eine gute Beziehung."),
    ("der", "Haushalt", "ro'zg'or", "Wir teilen uns die Aufgaben im Haushalt."), ("der", "Streit", "janjal", "In jeder Familie gibt es manchmal Streit."),
    ("das", "Vertrauen", "ishonch", "Vertrauen ist in einer Beziehung sehr wichtig."), ("die", "Unterstützung", "qo'llab-quvvatlash", "Meine Familie gibt mir immer Unterstützung."),
]
WORDS = [{"word": w, **({"article": a} if a else {}), "translation": u, "example": e, "group": "Familie und Beziehungen"} for a, w, u, e in _WORTE]

UEBUNGEN = [
    exercise("Sätze mit je … desto / umso bauen", [
        order("Je mehr Zeit ich habe, desto öfter treffe ich meine Familie"),
        order("Je älter man wird, desto wichtiger wird die Familie"),
        order("Je länger wir uns kennen, umso besser verstehen wir uns"),
        order("Je früher man Probleme anspricht, umso leichter kann man sie lösen"),
        order("Je besser man sich versteht, desto stärker ist die Beziehung"),
    ], "Bringen Sie die Wörter in die richtige Reihenfolge (Beispiele aus dem Buch, S. 228).", source="vizu"),
]
ABSCHLUSSTEST = [
    mc("Wo steht das Verb im je-Satz?", ["am Ende", "an zweiter Stelle", "nach „je“"], "A"),
    mc("„umso“ kann man ersetzen durch …", ["desto", "als", "trotzdem"], "A"),
    mc("Je mehr man miteinander redet, ___ weniger gibt es Missverständnisse.", ["desto", "dass", "als"], "A"),
    mc("Je älter man wird, desto ___ wird die Familie.", ["wichtiger", "wichtig", "am wichtigsten"], "A"),
    order("Je weniger Zeit ich habe, umso mehr schätze ich die gemeinsamen Momente"),
    mc("Wer brachte Susannes Brieftasche zur Bank?", ["ein junger Mann", "eine Verkäuferin", "die Polizei"], "A", "Lesen Teil 1."),
    mc("Wie viel Strom erzeugt die Anlage in Feldheim?", ["doppelt so viel wie verbraucht", "genau so viel wie verbraucht", "die Hälfte"], "A", "Lesen Teil 2."),
    mc("„die Verwandten“ bedeutet auf Usbekisch …", ["qarindoshlar", "qo'shnilar", "hamkasblar"], "A"),
    mc("„das Vertrauen“ bedeutet …", ["ishonch", "janjal", "nikoh"], "A"),
    mc("„die Ehe“ bedeutet …", ["nikoh", "bolalik", "do'stlik"], "A"),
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
        (1, "Lesen Teil 1: Susannes Alltagsblog", "231-232", "Lesen Sie den Text. Sind die Aussagen richtig oder falsch?",
         [{"title": "SusannesAlltagsBlog.at", "text": SUSANNE}], LESEN_1, 6),
        (2, "Lesen Teil 2: Feldheim und Murten", "233-234", "Wählen Sie bei jeder Aufgabe die richtige Lösung a, b oder c.",
         [{"title": "Ein Dorf für grüne Energie", "text": FELDHEIM}, {"title": "Tour durch Murtens Geschichte", "text": MURTEN}], LESEN_2, 6),
        (3, "Lesen Teil 3: Deutsch lernen und arbeiten", "235-236", "Welche Anzeige passt? Für eine Situation gibt es keine passende Anzeige (0).",
         [{"title": "Anzeigen A–J", "text": ANZEIGEN}], LESEN_3, 7),
        (4, "Lesen Teil 4: Verbot von „Killerspielen“", 237, "Ist die Person für ein Verbot? Ja oder Nein?",
         [{"title": "Leserbriefe", "text": KILLER}], LESEN_4, 7),
        (5, "Lesen Teil 5: Hausordnung des BZW", 238, "Lesen Sie die Hausordnung und wählen Sie die richtige Lösung.",
         [{"title": "Hausordnung", "text": HAUSORDNUNG}], LESEN_5, 4),
    ]
    return [
        base(L, "kompetenz", 1, "Einführung: B1 13. Unterricht", source="vizu", page=226, competency="EINFUEHRUNG", html=EINFUEHRUNG_HTML),
        base(L, "frage", 1, "Frage des Themas: Zeit mit Familie und Freunden", page=227,
             prompt="Wie oft verbringen Sie Zeit mit Ihrer Familie und Ihren Freunden?",
             questions=["Ich verbringe oft / manchmal / selten Zeit mit …", "Wir machen oft …", "Es ist mir wichtig, …"], min_duration=30, max_duration=150),
        base(L, "grammatik", 1, "Grammatik: Doppelter Komparativ", page=228, rules=[{"title": "Doppelter Komparativ", "html": GRAMMAR_HTML}]),
        completion(L, 4, "Grammatik Aufgabe 1: Sätze mit je … desto / umso verbinden", 229,
                   "Verbinden Sie die beiden Sätze mit „je … desto …“ oder „je … umso …“.", AUFGABE_1),
        completion(L, 5, "Grammatik Aufgabe 2: je … desto / umso ergänzen", 230, "Ergänzen Sie die Sätze mit „desto“ oder „umso“.", AUFGABE_2),
        *[base(L, "lesen", n, title, page=page, instruction=instruction, passages=passages, questions=questions, max_score=score,
               metadata=key_meta("vizu")) for n, title, page, instruction, passages, questions, score in lesen],
        _hoeren(1, "Hören Teil 1: Fünf kurze Texte", 239, "Sie hören fünf kurze Texte zweimal. Zu jedem Text lösen Sie zwei Aufgaben.", HOEREN_1),
        _hoeren(2, "Hören Teil 2: Führung durch das Münchner Stadtmuseum", 240, "Sie hören einen Text einmal.", HOEREN_2),
        _hoeren(3, "Hören Teil 3: Gespräch über ein Fest", 241, "An einer Bushaltestelle unterhalten sich ein Mann und eine Frau über ein Fest. "
                "Richtig oder falsch?", HOEREN_3),
        _hoeren(4, "Hören Teil 4: Diskussion — Kinderkrippe", 242, "„Sollen kleine Kinder in die Kinderkrippe gehen?“ Sie hören zweimal. Wer sagt was?",
                HOEREN_4),
        base(L, "schreiben", 1, "Schreiben Aufgabe 1: E-Mail — Meine Geburtstagsfeier", page=243, task_type="email",
             prompt="Sie haben vor einer Woche Ihren Geburtstag gefeiert. Ein Freund / Eine Freundin konnte nicht kommen, weil er / sie krank war. "
                    "Schreiben Sie eine E-Mail (circa 80 Wörter):\n- Beschreiben Sie: Wie war die Feier?\n- Begründen Sie: Welches Geschenk finden Sie "
                    "besonders toll und warum?\n- Machen Sie einen Vorschlag für ein Treffen.\nAchten Sie auf den Textaufbau (Anrede, Einleitung, "
                    "Reihenfolge, Schluss).", audience="Freund / Freundin (informell)", min_words=60, max_words=130, time_limit=20),
        base(L, "schreiben", 2, "Schreiben Aufgabe 2: Gästebuch — Persönliche Kontakte und Internet", page=243, task_type="opinion",
             prompt="Zur Fernsehsendung „Persönliche Kontakte und Internet“ lesen Sie im Gästebuch: Tanja: „Ich finde es schlimm, dass persönliche Treffen "
                    "immer seltener werden. Freunde wohnen oft sehr weit auseinander, und da ist man froh über das Internet. Aber Kontakte im Internet "
                    "können doch persönliche Treffen nicht ersetzen!“\n\nSchreiben Sie nun Ihre Meinung zum Thema (circa 80 Wörter).",
             audience="Online-Gästebuch", min_words=60, max_words=150, time_limit=25),
        base(L, "schreiben", 3, "Schreiben Aufgabe 3: Formelle E-Mail — Termin absagen", page=243, task_type="email",
             prompt="Ihre Kursleiterin, Frau Müller, hat Sie zu einem Gespräch über Ihre persönlichen Lernziele eingeladen. Zu dem Termin können Sie nicht "
                    "kommen. Entschuldigen Sie sich höflich und berichten Sie, warum (circa 40 Wörter). Vergessen Sie nicht die Anrede und den Gruß.",
             audience="Frau Müller (formell)", min_words=30, max_words=80, time_limit=15),
        base(L, "sprechen", 1, "Sprechen Teil 1: Gemeinsam planen — Besuch im Krankenhaus", page=244, topic="Besuch im Krankenhaus und Hilfe planen",
             prompt="Ein Teilnehmer aus dem Deutschkurs hatte einen Unfall und liegt im Krankenhaus. Sie möchten ihn besuchen und ein Geschenk mitbringen. "
                    "Nächste Woche wird er entlassen und braucht Hilfe. Planen Sie gemeinsam: Wann besuchen? Wie hinkommen? Was mitnehmen? Wie kann man "
                    "helfen?", questions=["Wann besuchen?", "Wie hinkommen?", "Was mitnehmen?", "Wie helfen?"], response_type="dialog", min_duration=90,
             max_duration=180, speech_goal="Vorschläge machen, reagieren, gemeinsam entscheiden."),
        base(L, "sprechen", 2, "Sprechen Teil 2: Präsentation — Brauchen Kinder Handys?", page=245, topic="„Papa, ich will ein Handy!“",
             prompt=_folien("Papa, ich will ein Handy!", "Brauchen Kinder Mobiltelefone?", "die Rolle von Handys"),
             questions=["Thema", "Erfahrungen", "Heimatland", "Vor- und Nachteile", "Abschluss"], response_type="monolog", preparation_time=300,
             min_duration=120, max_duration=180, speech_goal="Präsentation mit fünf Folien."),
        base(L, "sprechen", 3, "Sprechen Teil 2: Präsentation — Sehen Kinder zu viel fern?", page=246, topic="„Nur noch 5 Minuten!“",
             prompt=_folien("Mama, es ist gerade so lustig … nur noch 5 Minuten!", "Sehen Kinder zu viel fern?", "die Situation"),
             questions=["Thema", "Erfahrungen", "Heimatland", "Vor- und Nachteile", "Abschluss"], response_type="monolog", preparation_time=300,
             min_duration=120, max_duration=180, speech_goal="Präsentation mit fünf Folien."),
        base(L, "wortschatz", 1, "Wortschatz: Familie und Beziehungen", page=247, words=WORDS, exercises=vocab_match_sets(WORDS),
             auto_practice=False, metadata={"note": "Das Buch gibt Beispielsätze; die usbekischen Übersetzungen stammen von VIZU."}),
        base(L, "schreiben", 6, "Wortschatz-Aufgabe: 5 Wörter — eigene Sätze", page=247, task_type="other",
             prompt="Wählen Sie 5 Wörter aus der Liste und schreiben Sie je einen eigenen Satz zum Thema „Familie und Beziehungen“. Redemittel: In meiner "
                    "Familie … · Für mich ist … wichtig, weil … · Ich verstehe mich gut / schlecht mit … · In Zukunft möchte ich …\n\n"
                    + "\n".join(f"{i}. {(a + ' ') if a else ''}{w}" for i, (a, w, _, _) in enumerate(_WORTE, start=1)),
             min_words=30, max_words=200, time_limit=15),
        base(L, "uebungen", 1, "Übungen: B1 13. Unterricht", source="vizu", exercises=UEBUNGEN),
        base(L, "yakuniy", 1, "Abschlusstest: B1 13. Unterricht", source="vizu",
             instruction="Abschlusstest zum doppelten Komparativ, Lesen und Wortschatz.", questions=ABSCHLUSSTEST),
        base(L, "kompetenz", 2, "Zusammenfassung: B1 13. Unterricht", source="vizu", competency="ZUSAMMENFASSUNG", html=ZUSAMMENFASSUNG_HTML),
    ]
