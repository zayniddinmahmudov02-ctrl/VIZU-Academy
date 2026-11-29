"""B1 14. Unterricht — Gesellschaft und Politik — Grammatik: Nominalisierung (book pp. 248-269).

Book: title p.248, Frage des Themas p.249, verb -> noun p.250, adjective -> noun p.251, Aufgabe 1 (Kanzlertag: form the nouns) p.252,
Aufgabe 2 (adjectives into the suffix tables) p.253, Lesen Teil 1 (E-Mail Einkaufstipps) p.254, Teil 2 (Lächeln; Fernsehen) p.255-256,
Teil 3 (Anzeigen A-J, H = example) p.257-258, Teil 4 (Schuluniform) p.259, Teil 5 (Kaffeemaschine) p.260, Hören Teil 1-4 p.261-264 (no
audio in the source), Schreiben Teil 1-3 p.265, Sprechen Teil 1-2 p.266-268, Wortschatz p.269.

Book defects: p.251 lists "-tum" and "alt -> das Alter / irren -> der Irrtum" under adjectives (kept as printed); p.252 refers to
"Kapitel 3, Aufgabe Ü2" of another book (left out); p.259 the question line breaks off ("für das Tragen einer …") — completed with
"Uniform"."""

from . import anzeigen, base, exercise, gap, html_table, intro_html, key_meta, match, mc, mc_pending, summary_html, tf, vocab_match_sets

L = 14
LESSON_TITLE = "Gesellschaft und Politik"
LESSON_DESCRIPTION = "Thema: Gesellschaft und Politik · Grammatik: Nominalisierung"
AUDIO: dict = {}

EINFUEHRUNG_HTML = intro_html(
    14, "Gesellschaft und Politik", "Nominalisierung (fe'l va sifatdan ot yasash)",
    ["fe'ldan ot yasash: -ung, -tion, -er, infinitiv, -nis;", "sifatdan ot yasash: -heit, -keit, -igkeit, -tum, qo'shimchasiz;",
     "jamiyat va siyosat so'zlari."],
    ["jamiyatdagi muhim o'zgarishlar haqida fikr bildirasiz;", "xat, maqolalar, e'lonlar, forum va foydalanish qo'llanmasini o'qiysiz;",
     "to'rt qismli Hören topshiriqlarini bajarasiz;", "sayohat haqida xat, kasb haqida fikr va rasmiy uzr xatini yozasiz;",
     "ish qidirishni birga rejalashtirasiz va taqdimot qilasiz."])

ZUSAMMENFASSUNG_HTML = summary_html(14, [
    "<strong>die</strong>: -ung, -tion / -sion, -heit, -keit, -igkeit (die Entscheidung, die Diskussion, die Freiheit).",
    "<strong>der</strong>: -er / -ler für Personen (der Lehrer); oft ohne Suffix (der Flug, der Kauf).",
    "<strong>das</strong>: der Infinitiv als Nomen (das Lesen) und Adjektive wie das Gute, das Neue.",
    "<strong>Gesellschaft und Politik:</strong> die Wahl, die Demokratie, das Gesetz, die Gerechtigkeit, sich engagieren, mitbestimmen.",
])

_VERB = [
    ("Verb + -ung → die", [("entscheiden", "die Entscheidung"), ("entwickeln", "die Entwicklung"), ("verändern", "die Veränderung"),
                           ("verbessern", "die Verbesserung"), ("anmelden", "die Anmeldung"), ("untersuchen", "die Untersuchung")]),
    ("-tion / -sion → die", [("diskutieren", "die Diskussion"), ("informieren", "die Information"), ("organisieren", "die Organisation"),
                             ("produzieren", "die Produktion"), ("präsentieren", "die Präsentation"), ("demonstrieren", "die Demonstration")]),
    ("Verb + -er / -ler → der", [("fahren", "der Fahrer"), ("lehren", "der Lehrer"), ("arbeiten", "der Arbeiter"), ("verkaufen", "der Verkäufer"),
                                 ("kaufen", "der Käufer"), ("forschen", "der Forscher")]),
    ("Infinitiv → das", [("lesen", "das Lesen"), ("schreiben", "das Schreiben"), ("lernen", "das Lernen"), ("sprechen", "das Sprechen"),
                         ("reisen", "das Reisen"), ("schwimmen", "das Schwimmen")]),
    ("Besondere Formen (ohne typisches Suffix)", [("fahren", "die Fahrt"), ("fliegen", "der Flug"), ("laufen", "der Lauf"),
                                                  ("springen", "der Sprung"), ("kaufen", "der Kauf"), ("suchen", "die Suche")]),
    ("-nis → das / die", [("erleben", "das Erlebnis"), ("erkennen", "die Erkenntnis"), ("erlauben", "die Erlaubnis"),
                          ("verstehen", "das Verständnis"), ("sich erinnern", "die Erinnerung"), ("hindern", "das Hindernis")]),
]
_ADJ = [
    ("Adjektiv + -heit → die", [("frei", "die Freiheit"), ("schön", "die Schönheit"), ("krank", "die Krankheit"), ("wahr", "die Wahrheit"),
                                ("sicher", "die Sicherheit"), ("dunkel", "die Dunkelheit")]),
    ("Adjektiv + -keit → die", [("freundlich", "die Freundlichkeit"), ("ehrlich", "die Ehrlichkeit"), ("pünktlich", "die Pünktlichkeit"),
                                ("sauber", "die Sauberkeit"), ("wirklich", "die Wirklichkeit"), ("natürlich", "die Natürlichkeit")]),
    ("-ig + -keit → die", [("müde", "die Müdigkeit"), ("traurig", "die Traurigkeit"), ("wichtig", "die Wichtigkeit"),
                           ("schwierig", "die Schwierigkeit"), ("richtig", "die Richtigkeit"), ("notwendig", "die Notwendigkeit")]),
    ("Adjektiv + -tum → das / der", [("reich", "der Reichtum"), ("eigen", "das Eigentum"), ("alt", "das Alter"), ("wachsend", "das Wachstum"),
                                     ("heilig", "das Heiligtum"), ("irren", "der Irrtum")]),
    ("Adjektiv ohne Suffix → das", [("gut", "das Gute"), ("schlecht", "das Schlechte"), ("neu", "das Neue"), ("wichtig", "das Wichtige"),
                                    ("richtig", "das Richtige"), ("interessant", "das Interessante")]),
    ("Adjektiv als Personenbezeichnung", [("alt", "der Alte / die Alte"), ("krank", "der Kranke / die Kranke"),
                                          ("deutsch", "der Deutsche / die Deutsche"), ("bekannt", "der Bekannte / die Bekannte"),
                                          ("arbeitslos", "der Arbeitslose / die Arbeitslose"), ("fremd", "der Fremde / die Fremde")]),
]


def _tables(groups: list[tuple[str, list[tuple[str, str]]]], head: str) -> str:
    return "".join(f"<h4>{title}</h4>" + html_table([head, "Nomen"], [list(row) for row in rows]) for title, rows in groups)


GRAMMAR_VERB = "<h3>Nominalisierung — vom Verb zum Nomen</h3><p>Aus Verben (Tätigkeiten, Vorgängen, Handlungen) werden Nomen.</p>" + _tables(_VERB, "Verb")
GRAMMAR_ADJ = "<h3>Nominalisierung — vom Adjektiv zum Nomen</h3><p>Aus Adjektiven (Eigenschaften, Zuständen) werden Nomen.</p>" + _tables(_ADJ, "Adjektiv")


def _text(n: int, text: str, answers: dict[int, tuple[str, list[str]]]) -> dict:
    """One part of the Kanzlertag text: {gap number: (verb from the word list, accepted nouns)}."""
    words_ = " · ".join(f"({g}) {verb}" for g, (verb, _) in answers.items())
    return gap(f"{n}. Bilden Sie aus den Wörtern Nomen und ergänzen Sie: {words_}", text, {str(g): acc for g, (_, acc) in answers.items()},
               points=len(answers))


KANZLER = [
    _text(1, "Der Arbeitstag einer Bundeskanzlerin / eines Bundeskanzlers beginnt mit dem Lesen der Nachrichten. Um 8.30 Uhr findet die erste [[2]] "
             "statt. Daran nehmen nur die engsten [[3]] der Kanzlerin / des Kanzlers teil. Es folgt eine [[4]] über aktuelle [[5]] und den "
             "Tages[[6]].",
          {2: ("besprechen", ["Besprechung"]), 3: ("mitarbeiten", ["Mitarbeiter", "Mitarbeiterinnen", "Mitarbeiterinnen und Mitarbeiter"]),
           4: ("diskutieren", ["Diskussion"]), 5: ("fragen", ["Fragen"]), 6: ("ablaufen", ["ablauf"])}),
    _text(2, "Immer mittwochs um 9.30 Uhr gibt es eine [[7]] des Kabinetts. Hier sprechen die Minister ihre [[8]] ab. Am Vormittag hat die "
             "Bundeskanzlerin / der Bundeskanzler weitere Termine. Das kann zum Beispiel ein [[9]] mit [[10]] sein oder die [[11]] an einer "
             "Veranstaltung.",
          {7: ("sitzen", ["Sitzung"]), 8: ("aktiv", ["Aktivitäten"]), 9: ("treffen", ["Treffen"]),
           10: ("wählen", ["Wählern", "Wählerinnen und Wählern", "Wählerinnen"]), 11: ("teilnehmen", ["Teilnahme"])}),
    _text(3, "Neben den etwa 40 Terminen pro Woche gehören das Studium der Akten und die [[12]] von Dokumenten zu den Aufgaben. Auch der [[13]] von "
             "Staatsgästen steht oft auf dem [[14]]. Man muss mit dem Gast Gespräche über Politik führen und [[15]] für Probleme suchen. Die [[16]] "
             "von Journalistenfragen erfolgt auf der Pressekonferenz.",
          {12: ("unterzeichnen", ["Unterzeichnung"]), 13: ("empfangen", ["Empfang"]), 14: ("planen", ["Plan"]),
           15: ("lösen", ["Lösungen", "eine Lösung"]), 16: ("beantworten", ["Beantwortung"])}),
    _text(4, "Das Kanzleramt hat einen eigenen Koch, der das [[17]] für Staatsgäste zubereitet. Es gibt kaum eine [[18]], Pause zu machen. Der "
             "Arbeitstag geht zwischen 22.00 Uhr und Mitternacht zu [[19]]. Für so viel [[20]] ist das Einkommen nicht hoch: 21 000 Euro Grundgehalt "
             "im Monat — weniger, als zum Beispiel [[21]] in hohen Positionen verdienen.",
          {17: ("essen", ["Essen"]), 18: ("möglich", ["Möglichkeit"]), 19: ("enden", ["Ende"]), 20: ("arbeiten", ["Arbeit"]),
           21: ("managen", ["Manager", "Managerinnen", "Managerinnen und Manager"])}),
]

_ADJEKTIVE = [
    ("zielstrebig", ["die Zielstrebigkeit"]), ("zuverlässig", ["die Zuverlässigkeit"]),
    ("entscheidungsfreudig", ["die Entscheidungsfreude", "die Entscheidungsfreudigkeit"]), ("flexibel", ["die Flexibilität"]),
    ("kreativ", ["die Kreativität"]), ("geduldig", ["die Geduld"]), ("spontan", ["die Spontaneität", "die Spontanität"]),
    ("vernünftig", ["die Vernunft"]), ("ehrlich", ["die Ehrlichkeit"]), ("gutmütig", ["die Gutmütigkeit"]), ("höflich", ["die Höflichkeit"]),
    ("mutig", ["der Mut"]), ("ehrgeizig", ["der Ehrgeiz"]), ("optimistisch", ["der Optimismus"]), ("perfektionistisch", ["der Perfektionismus"]),
    ("bescheiden", ["die Bescheidenheit"]), ("egoistisch", ["der Egoismus"]), ("hilfsbereit", ["die Hilfsbereitschaft"]),
]
ADJEKTIVE = [{"type": "short_answer", "question": f"{n}. {adj} → Nomen (Beispiel: zurückhaltend → die Zurückhaltung)",
              "accepted": [*acc, *[a.split(" ", 1)[1] for a in acc]], "points": 1, "max_length": 60}
             for n, (adj, acc) in enumerate(_ADJEKTIVE, start=1)]
GRAMMATIK_SETS = [
    exercise("Aufgabe 1: Ein Arbeitstag im Kanzleramt", KANZLER, "Bilden Sie aus den Wörtern Nomen und ergänzen Sie den Text (Buch S. 252)."),
    exercise("Aufgabe 2: Vom Adjektiv zum Nomen", ADJEKTIVE,
             "Schreiben Sie das Nomen (am besten mit Artikel). Endungen: -ung, -heit, -keit, -mus, -e, -(i)tät, -schaft oder ohne Suffix (Buch S. 253)."),
]

# ---------- Lesen ----------
BERLIN = (
    "Betreff: Einkaufstipps in Berlin\nHallo ihr Lieben!\nIhr fahrt tatsächlich nächsten Monat nach Berlin? Na, dann kann ich euch viele gute Tipps "
    "geben, denn ich war letzten Sommer für zwei Wochen mit meinem Mann in Berlin. Meine Freundin Tonia hatte uns eingeladen, ihr schönes Gästezimmer "
    "stand uns zur Verfügung.\n"
    "Es war zu dumm, dass Tonia leider jeden Tag außer Samstag und Sonntag bis 17:00 Uhr arbeiten musste. Sie hatte zwar ihren Chef um ein paar Tage "
    "Urlaub gebeten, aber da war nichts zu machen, denn in den Sommermonaten hat ein Reisebüro sehr viel Arbeit und kann auf keinen Mitarbeiter "
    "verzichten. So mussten wir die Stadt, die wir beide nicht kannten, allein erkunden. Das war aber kein Problem, denn Boris hatte sich sehr gut auf "
    "seine Rolle als Fremdenführer vorbereitet.\n"
    "Tonias Wohnung ist in der Nähe vom Kurfürstendamm, da sind zahlreiche Geschäfte, wo es viel zu entdecken gibt. Und am Wittenbergplatz befindet sich "
    "das berühmte KaDeWe, das Kaufhaus des Westens, die Adresse für Kunden, die gute Qualität lieben. Nun, billig ist es nicht, aber Luxus hat eben "
    "seinen Preis.\n"
    "Wir haben wirklich sehr viele Stunden in den Geschäften verbracht. Armer Boris! Nur an einem Tag, an dem er absolut keine Lust hatte, mich zu "
    "begleiten, hat er das bekannte Café Kranzler besucht, wo sich Berliner und Touristen zu Kaffee und Kuchen auf der großen Dachterrasse treffen, von "
    "wo aus man eine herrliche Aussicht über den Ku’damm hat. Ich denke, dieser Tipp wird auch Theo interessieren.\n"
    "Für deinen Mann, den Musikfreund, habe ich aber auch einen weiteren, viel interessanteren Tipp: In der Friedrichstraße befindet sich das "
    "KulturKaufhaus Dussmann. Klassik-Freunde erwartet hier die weltweit größte Abteilung für klassische Musik. Während sich Theo im Gespräch mit den "
    "besonders gut informierten Mitarbeitern von Dussmann verlieren wird, kannst du die Chance zum Einkaufen in den nahe gelegenen Boutiquen der "
    "Friedrichstraße nutzen.\n"
    "Für abends (und später) schicke ich dir in den nächsten Tagen eine lange Liste mit den interessantesten Adressen – zum Essen, Tanzen, sich "
    "amüsieren.\nMit lieben Grüßen\nIrina")
LESEN_1 = [
    tf("1. Irina und Boris haben bei Tonia gewohnt.", True, "„… ihr schönes Gästezimmer stand uns zur Verfügung.“"),
    tf("2. Tonia arbeitet als Angestellte in einem Reisebüro.", True, "„… in den Sommermonaten hat ein Reisebüro sehr viel Arbeit …“"),
    tf("3. Tonia musste während des Besuchs arbeiten.", True, "„… jeden Tag außer Samstag und Sonntag bis 17:00 Uhr arbeiten musste.“"),
    tf("4. Die Berliner gehen auch gern ins Café Kranzler – trotz der vielen Touristen.", True, "„… wo sich Berliner und Touristen … treffen.“"),
    tf("5. Theo interessiert sich nicht für Musik.", False, "„Für deinen Mann, den Musikfreund, …“"),
    tf("6. Über das Nachtleben in Berlin ist Irina nicht gut informiert.", False, "„… eine lange Liste mit den interessantesten Adressen …“"),
]
LAECHELN = (
    "„Niemand kann von Geburt an schreiben oder lesen. Auch das Lächeln muss man lernen“, sagt Yoshihiko Kadokawa, Direktor des „Instituts für Lächeln "
    "und Liebenswürdigkeit“. Kadokawa organisiert Seminare über die wahre Kunst des Lächelns. Immer wieder zeigt er seinem japanischen Publikum, wie man "
    "übers ganze Gesicht lächelt, und erklärt genau, wie das entsprechende Gefühl – Charme, Treue, Verständnis, Liebenswürdigkeit oder Mitgefühl – "
    "richtig zum Ausdruck kommt.\n"
    "Kadokawa und seine fünf Angestellten trainieren die Angestellten von Fluglinien und Warenhäusern, selbst Beamte der Stadtverwaltung von Tokio üben "
    "das Lächeln. Wer glaubt, im Land des Lächelns kommt die Freundlichkeit von selbst, der irrt sich. Immer mehr Japaner besuchen Schulen für richtiges "
    "Verhalten, Charme- und Lächelkurse, um in der harten Arbeitswelt mit einem optimistischen Aussehen bessere Chancen auf eine Stelle zu haben. "
    "Kadokawa selbst begann einst bei einer Damenbekleidungskette, wo er die Angestellten zu höheren Verkäufen brachte. Dabei bemerkte er, dass "
    "fröhliche Geschäftsleiter viel mehr verkauften. Er konzentrierte sich auf die Freundlichkeit und eröffnete 1993 sein Institut.\n"
    "Zwei bis drei Tage dauert ein Kurs und kostet umgerechnet knapp 1000 Euro. Ganz neu im Kurs-Angebot: „Freundlich telefonieren“! Der Tipp lautet: "
    "„Whisky“. Nicht trinken, sondern das Wort kurz vor Beginn des Gesprächs noch einmal aussprechen. „Das produziert automatisch ein Lächeln“, sagt "
    "Kadokawa – und lächelt.\n(aus dem Internet)")
FERNSEHEN = (
    "Auch in Zeiten von Multimedia gilt das Fernsehen bei Jugendlichen als zuverlässige Informationsquelle. Das Ergebnis einer vor kurzem durchgeführten "
    "Umfrage war, dass sich fast jeder Zweite zwischen 12 und 19 Jahren regelmäßig Nachrichten im Fernsehen ansieht. Am häufigsten informieren sich "
    "Jugendliche mit Hilfe der „Tagesschau“. Weitere bei Jugendlichen beliebte Nachrichtensendungen sind „RTL Aktuell“ und „ProSieben Newstime“. "
    "Fernsehnachrichten werden meist zusammen mit der Familie über das traditionelle Fernsehgerät – im Wohnzimmer oder in der Küche – gesehen. Das "
    "Online-Angebot der Nachrichtensender ergänzend zur Sendung nutzen zwei Fünftel der Nachrichtenzuschauerinnen und -zuschauer.\n"
    "Jugendliche nutzen das Fernsehen natürlich auch zur Unterhaltung. Zwei Drittel der Mädchen und jeder vierte Junge kann eine Castingshow benennen, "
    "die sie bzw. er gerade besonders gerne anschaut. Das tun sie vor allem gerne gemeinsam mit Freundinnen und Freunden. Am häufigsten wurden zum "
    "Zeitpunkt der Befragung „Deutschland sucht den Superstar“ und „Germany’s Next Topmodel“ genannt.\n"
    "Trotz der großen Auswahl an Medienangeboten und der Vorliebe für elektronische Medien schätzen Jugendliche auch Printmedien, also klassische "
    "gedruckte Informationsquellen wie Zeitschriften, Zeitungen und Bücher: 44 Prozent der Jugendlichen lesen regelmäßig Bücher und 42 Prozent lesen "
    "Tageszeitungen. Auf die Frage, welchem Medium sie bei unklarer oder kontroverser Berichterstattung am ehesten glauben würden, schenken die "
    "Jugendlichen mit 40 Prozent der Tageszeitung das größte Vertrauen.\n(aus einer deutschen Zeitschrift)")
LESEN_2 = [
    mc("7. In diesem Text geht es darum, …", ["dass Freundlichkeit und Alkoholkonsum zusammenhängen.", "dass man Freundlichkeit trainieren kann.",
                                             "welche Fehler japanische Angestellte häufig machen."], "B"),
    mc("8. Yoshihiko Kadokawa zeigt in seinen Seminaren, …", ["wie man lernen kann, gewinnend zu lächeln.",
                                                             "bei welchen Gefühlen man nicht lächeln sollte.", "wie man erfolgreich Kleider verkauft."], "A"),
    mc("9. Die Seminare von Yoshihiko Kadokawa …", ["werden auch telefonisch abgehalten.", "sind sehr günstig.", "dauern weniger als eine Woche."], "C",
       "„Zwei bis drei Tage dauert ein Kurs …“"),
    mc("10. In diesem Text geht es darum, …", ["dass das Fernsehen für die meisten Jugendlichen keine Unterhaltungsmöglichkeit mehr darstellt.",
                                              "dass sich viele Jugendliche immer noch über Fernsehen und Druckmedien informieren.",
                                              "dass elektronische Medien unter Jugendlichen nicht so beliebt sind."], "B", passage=2),
    mc("11. Die Fernsehnachrichten verfolgen die meisten Jugendlichen …", ["über einen gewöhnlichen Fernsehapparat.", "online.",
                                                                          "zusammen mit Freunden."], "A",
       "„… über das traditionelle Fernsehgerät …“", passage=2),
    mc("12. Nach Ansicht vieler Jugendlicher …", ["hat es keinen Sinn mehr, Bücher zu lesen.",
                                                 "sind Tageszeitungen das zuverlässigste Informationsmittel.",
                                                 "sind Informationen aus dem Internet am aktuellsten."], "B", passage=2),
]
ANZEIGEN = "\n".join([
    "A — English Coach Lernsoftware: ein Angebot für erwachsene Lerner, die keine Zeit für regelmäßigen Unterricht haben. Alle Niveaus in "
    "Unterrichtseinheiten von je 30 Minuten, die man beliebig wiederholen kann. Kostenloser Einstufungstest vor Beginn.",
    "B — Kompetenter, abwechslungsreicher und effektiver Sprachunterricht (Grammatik, Konversation, Prüfungsvorbereitung) in Tschechisch, Slowakisch und "
    "Italienisch im Raum Nürnberg. Preis: 20 Euro.",
    "C — Aussprache und Konversation für Anfänger und Fortgeschrittene, videounterstützter Unterricht, individuell angepasstes Aussprachetraining. Kleine "
    "Gruppen, günstige Preise!",
    "D — Ich bin Muttersprachlerin und qualifizierte Lehrerin für Russisch als Fremdsprache. Unterricht persönlich in München oder online. Wenn Sie "
    "Geschäftsmann sind und sprachliche Begleitung in Russland brauchen, helfe ich Ihnen gern.",
    "E — Bedarfsorientierte Spanisch-Sprachkurse in verschiedenen Niveaus: Einzel-, Paar- und Gruppenunterricht, Konversationskurse für den Urlaub, "
    "Firmenkurse und Business Spanisch. Das Sprechen steht im Vordergrund. Doppelstunde im Einzelunterricht 30 Euro.",
    "F — Lernen Sie die Sprache unserer Nachbarn im Westen dort, wo sie gesprochen wird: „Parlez-vous Français?“ ist eine Sprachschulkarte mit Schulen in "
    "ganz Frankreich.",
    "G — Lehrer hilft bei der Nachprüfung in Mathe, Physik, Bio und Chemie. Andere Nebenfächer (außer Fremdsprachen) bitte nachfragen. Ich besuche Sie zu "
    "Hause.",
    "H — (Beispiel) Kinder zwischen 6 und 10 lernen spielend Englisch, Spanisch oder Chinesisch. Kurse von 12 Wochen, nachmittags.",
    "I — Freiberufliche Englischlehrerin unterrichtet Kleinkinder (ab 5 Jahren), Schüler und Abiturienten, aber auch Erwachsene. Langjährige "
    "Berufserfahrung.",
    "J — Sprachtrainerin erteilt maßgeschneiderten Unterricht in Deutsch für den Beruf, für alle Sprachniveaus und Branchen, in Ihrer Firma oder privat.",
])
LESEN_3 = [anzeigen("Welche Anzeige passt zu welcher Situation? (Jede Anzeige nur einmal; H ist das Beispiel; „0“ = keine passt.)", [
    "Samara will privat ihre Kenntnisse in Geschäftsdeutsch verbessern.", "Felippe hat wenig Geld, möchte aber besser Deutsch sprechen lernen.",
    "Christopher möchte einen Intensivkurs in Neugriechisch besuchen.", "Steffen R. braucht jemand, der ihm bei geschäftlichen Kontakten in Russland hilft.",
    "Viktoria möchte vor dem kommenden Urlaub ihre Italienischkenntnisse auffrischen.",
    "Boris V. sucht für seinen Sohn einen Englischlehrer oder eine Englischlehrerin.",
    "Rosalie möchte gern Spanisch lernen, mit viel Konversation und wenig Grammatik."], "ABCDEFGHIJ", ["J", "C", "0", "D", "B", "I", "E"])]
UNIFORM = "\n".join([
    "In einem deutschsprachigen Forum lesen Sie Antworten auf die Frage, ob die Kinder in der Schule eine Uniform tragen sollten.",
    "20 — Laura, 16, Salzburg: Ich verstehe nicht, welchen Sinn so eine Diskussion hat. Schüler sind freie Menschen, und freien Menschen kann niemand "
    "etwas diktieren. Kein Lehrer kann mir vorschreiben, Sachen zu tragen, die ich nicht mag.",
    "21 — Emil, 43, Karlsruhe: Meine erste Reaktion als Vater wäre wahrscheinlich negativ. Wenn aber Schüler, Lehrer und Eltern das Ganze gemeinsam "
    "besprechen und sich auf eine Schul-Kollektion einigen, die allen gefällt und Freiheiten lässt, dann würde ich auch ja zur Schuluniform sagen.",
    "22 — Annika, 37, Kreuzlingen: Was hat man davon, dass jedes Schulkind „seine“ Kleidung trägt? Man sieht an der Kleidung, ob das Kind aus einer "
    "reichen oder armen Familie kommt. Das dürfte gerade in der Schule kein Thema sein. Gleiche Chancen für alle!",
    "23 — Hans, 26, Klagenfurt: Die Schule soll allen Kindern das Gefühl vermitteln, zu einer Gruppe zu gehören. Das Tragen einer gemeinsamen Uniform "
    "wäre ein Schritt in die richtige Richtung. Wer hier glaubt, tolerant handeln zu müssen, macht einen großen Fehler.",
    "24 — Denice, 40, Dresden: Man soll auch an die Eltern denken. Eine Schuluniform mag praktisch sein, aber sie kostet Geld. Bin zurzeit arbeitslos und "
    "freue mich über jeden Cent weniger, den ich ausgeben muss.",
    "25 — Dennis, 15, Lustenau: Schüler, die Schuluniformen tragen, lernen, dass Klamotten nichts darüber sagen, wie ein Mensch ist. Sie haben Freunde, "
    "die einen mögen, so wie man ist, und nicht nur, weil man die teuersten Schuhe hat.",
    "26 — Mariam, 16, Krefeld: Wenn ich an meiner Schule eine Uniform tragen müsste, würde ich die Schule wechseln. Uniformen sind langweilig und ich "
    "möchte zeigen dürfen, wer ich bin.",
])
_UNIFORM = [("Laura", "B"), ("Emil", "A"), ("Annika", "A"), ("Hans", "A"), ("Denice", "B"), ("Dennis", "A"), ("Mariam", "B")]
LESEN_4 = [mc(f"{n}. {name}: Ist die Person für das Tragen einer Uniform?", ["Ja", "Nein"], k) for n, (name, k) in enumerate(_UNIFORM, start=20)]
KAFFEE = "\n".join([
    "Bedienungsanleitung Kaffeemaschine",
    "Funktion: Durch das neue Design muss der Kaffee-Automat nicht mehr bewegt werden. Sie nehmen mit der einen Hand die obere 2-in-1-Kanne bequem ab "
    "und füllen sie gleichzeitig mit Wasser und Kaffee. Mithilfe der Kontroll-Lampe können Sie sehen, wie viele Tassen Sie in den Wasserbehälter "
    "gegossen haben. Der Kaffee fließt in maximal zehn Minuten in die untere Thermo-Kaffeekanne, die Maschine wird dann automatisch ausgeschaltet. Die "
    "Maschine ist 35 cm hoch und 25 cm breit. Der 2-in-1-Behälter und die Kaffeekanne können in der Spülmaschine gereinigt werden.",
    "Garantie und Reparatur: Wir garantieren für zwei Jahre ab Einkaufsdatum, dass Ihr Gerät keine Mängel aufweisen wird. Als Garantiebestätigung gilt "
    "der Original-Kaufbeleg. Sollte ein Mangel auftreten, reparieren wir das Gerät, ersetzen es durch ein neues oder zahlen den Einkaufspreis zurück. "
    "Während der Garantiezeit wird das Gerät kostenlos bei der von Ihnen gewünschten Adresse abgeholt und dorthin zurückgeschickt.",
    "Voraussetzung für optimalen Kaffee-Genuss: Verwenden Sie lieber statt eines Dauerfilters einen Papierfilter in der passenden Größe und filterfein "
    "gemahlenen Kaffee. Gießen Sie auf keinen Fall heißes Wasser in die obere Kanne! Erst in einer richtigen Kaffeetasse entwickelt Kaffee seinen vollen "
    "Geschmack!",
])
LESEN_5 = [
    mc("27. Solange die Garantie gültig ist, …", ["kann der Käufer für das kaputte Gerät Geld zurückbekommen.",
                                                 "wird das kaputte Gerät in der Wohnung des Käufers repariert.",
                                                 "werden die Geräte regelmäßig kostenlos kontrolliert."], "A"),
    mc("28. Besonders praktisch ist, …", ["dass das ganze Gerät in der Spülmaschine gereinigt wird.",
                                          "dass Wasser und Kaffee in dieselbe Kanne gefüllt werden.", "dass die Maschine alle 10 Minuten ausgeschaltet wird."], "B"),
    mc("29. Für richtig guten Kaffee …", ["wird die Verwendung eines Papierfilters empfohlen.", "verwendet man Kaffeetassen aus Plastik.",
                                         "nimmt man kein heißes Wasser."], "A", "„Verwenden Sie lieber … einen Papierfilter …“"),
    mc("30. Das Gerät zeigt automatisch an, …", ["in wie viel Zeit der Kaffee fertig sein wird.", "wie voll die obere Kanne ist.",
                                                "ob noch Kaffee in der unteren Kanne ist."], "B"),
]

# ---------- Hören (no audio in the source) ----------
_H1 = [
    ("Gerd soll Maria eine CD mitbringen.", "Maria trifft Gerd …", ["bei Alexandra.", "im Klavierunterricht.", "in der Schule."]),
    ("Frau Stark soll bei der Volkshochschule anrufen.", "Der Beginn des Seminars …",
     ["war für den 10.05. geplant.", "verschiebt sich um 15 Tage.", "ist am kommenden Freitag."]),
    ("Das Programm des Filmfestivals bietet keine große Auswahl.", "Von den gezeigten Filmen …",
     ["ist keiner aus Deutschland.", "kommen viele aus Westeuropa.", "behandeln viele soziale Themen."]),
    ("Die Polizei sucht die Person, die diese Brieftasche gefunden hat.", "Die gefundene Brieftasche enthält …",
     ["viele Fotos.", "viel Geld.", "einen Reisepass."]),
    ("Susanne lässt über ihre Freundin eine Wohnung suchen.", "Das Zimmer in der Frauen-Wohngemeinschaft …",
     ["befindet sich in der Altstadt Kleinbasel.", "hat einen Balkon.", "kostet 425 Franken plus Nebenkosten."]),
]
HOEREN_1 = [q for t, (s, frage, opts) in enumerate(_H1, start=1)
            for q in (tf(f"Text {t} — {2 * t - 1}. {s}", None), mc_pending(f"Text {t} — {2 * t}. {frage}", opts))]
HOEREN_2 = [
    mc_pending("11. Der moderne Mensch hat zu wenig Bewegung, …", ["weil er Angst vor Krankheiten hat.", "während er sich auch falsch ernährt.",
                                                                  "weil er zu faul geworden ist."]),
    mc_pending("12. In früheren Jahren …", ["waren die Menschen auch ohne Sport fit.", "waren die Menschen viel schneller in ihren Bewegungen.",
                                            "haben sich die Menschen nach der Arbeit nicht ausgeruht."]),
    mc_pending("13. Wem Bewegung keinen Spaß macht, …", ["der soll sich im Leben neue Ziele setzen.", "der nimmt früher oder später zu.",
                                                        "der findet Spazierengehen auch langweilig."]),
    mc_pending("14. Nach einem Spaziergang …", ["kann man ein interessantes Gespräch führen.", "schmeckt das Abendessen viel besser.",
                                               "soll man sich zuerst ein bisschen hinlegen."]),
    mc_pending("15. Für ältere Stadtmenschen …", ["eignen sich Parks zum Spazierengehen.", "ist der Verkehr beim Spazierengehen kein Problem.",
                                                 "sind natürliche Wanderwege die beste Lösung."]),
]
HOEREN_3 = [tf(f"{n}. {s}", None) for n, s in enumerate([
    "Erasmus-Studenten können bis zu einem Jahr im Ausland verbringen.", "In jedem Land nimmt nur eine Universität Erasmus-Studenten auf.",
    "Bevor man zwei Semester mit Erfolg abgeschlossen hat, kann man nicht ins Ausland.",
    "Philine wird die finanzielle Hilfe ihres Vaters nicht brauchen.", "Philine wird als Erasmus-Studentin keine Studiengebühren zahlen müssen.",
    "Fehlende Sprachkenntnisse machen ein Studium in Italien unmöglich.", "Die Gastuniversität garantiert Philine ein Zimmer in einem Heim."], start=16)]
HOEREN_4 = [mc_pending(f"{n}. Wer sagt das? „{s}“", ["Moderatorin", "Egon Danner", "Iris Bartsch"]) for n, s in enumerate([
    "Kleinere Familien erhöhten den Bedarf an Wohnungen.", "Hoher Verdienst erlaubt eine größere Wohnung.",
    "Der Freizeitwert moderner Wohnungen ist unbefriedigend.", "Moderne Wohnungen haben keinen guten Lärmschutz.",
    "Es fehlt oft ein Platz, wo man ungestört arbeiten kann.", "Die heutigen Wohnungen sind für Menschen mit Gehproblemen vielleicht ungeeignet.",
    "Ein Seniorenpaar wird nur einen Teil des Hauses nutzen können.", "Die Wohnsituation verschlechtert sich, wenn man nicht Auto fahren kann."], start=23)]

# ---------- Wortschatz ----------
_WORTE = [
    ("die", "Gesellschaft", "jamiyat", "Unsere Gesellschaft ist vielfältig."), ("die", "Politik", "siyosat", "Politik betrifft uns alle."),
    ("das", "Gesetz", "qonun", "Das Gesetz gilt für alle Bürgerinnen und Bürger."), ("die", "Wahl", "saylov", "Bei der Wahl kann jeder seine Meinung zeigen."),
    ("die", "Demokratie", "demokratiya", "Die Demokratie lebt vom Mitmachen."), ("die", "Umwelt", "atrof-muhit", "Der Schutz der Umwelt ist eine wichtige Aufgabe."),
    ("die", "Meinungsfreiheit", "so'z erkinligi", "In Deutschland gibt es Meinungsfreiheit."),
    ("das", "Engagement", "faol ishtirok", "Viele Menschen zeigen ehrenamtliches Engagement."),
    ("die", "Bevölkerung", "aholi", "Die Bevölkerung wächst ständig."), ("die", "Wirtschaft", "iqtisodiyot", "Eine starke Wirtschaft schafft Arbeitsplätze."),
    (None, "der soziale Zusammenhalt", "ijtimoiy birdamlik", "Der soziale Zusammenhalt macht unsere Gesellschaft stark."),
    ("die", "Gerechtigkeit", "adolat", "Gerechtigkeit ist die Grundlage eines friedlichen Zusammenlebens."),
    ("die", "Protestaktion", "norozilik aksiyasi", "Mit einer Protestaktion wollen die Menschen etwas verändern."),
    ("die", "Integration", "jamiyatga qo'shilish", "Integration ermöglicht Chancengleichheit."),
    ("der", "Frieden", "tinchlik", "Frieden ist die wichtigste Voraussetzung für eine gute Zukunft."),
    (None, "sich engagieren", "faol qatnashmoq", "Ich engagiere mich in einem Verein."),
    (None, "mitbestimmen", "qaror qabul qilishda qatnashmoq", "Bürger können bei Wahlen mitbestimmen."),
    (None, "sich einsetzen für", "...uchun kurashmoq", "Wir setzen uns für mehr Klimaschutz ein."),
    (None, "diskutieren", "muhokama qilmoq", "Wir diskutieren über aktuelle politische Themen."),
    (None, "eine Meinung vertreten", "fikrni himoya qilmoq", "Ich vertrete die Meinung, dass Bildung wichtig ist."),
    (None, "sich informieren", "ma'lumot olmoq", "Ich informiere mich über die Politik."),
    (None, "Verantwortung übernehmen", "mas'uliyatni o'z zimmasiga olmoq", "Jeder muss Verantwortung übernehmen."),
    (None, "teilnehmen an", "...da qatnashmoq", "Viele junge Menschen nehmen an Demonstrationen teil."),
    (None, "sich für etwas stark machen", "biror narsani qattiq qo'llab-quvvatlamoq", "Wir machen uns für Gerechtigkeit stark."),
    (None, "Veränderungen bewirken", "o'zgarishlarga erishmoq", "Gemeinsam können wir Veränderungen bewirken."),
]
WORDS = [{"word": w, **({"article": a} if a else {}), "translation": u, "example": e, "group": "Gesellschaft und Politik"} for a, w, u, e in _WORTE]

UEBUNGEN = [
    exercise("Verb → Nomen", [
        match("Ordnen Sie jedem Verb das passende Nomen zu.", ["entscheiden", "diskutieren", "fliegen", "erlauben", "forschen", "suchen"],
              ["die Entscheidung", "die Diskussion", "der Flug", "die Erlaubnis", "der Forscher", "die Suche"],
              {"1": "A", "2": "B", "3": "C", "4": "D", "5": "E", "6": "F"}, points=6),
        match("Ordnen Sie jedem Adjektiv das passende Nomen zu.", ["frei", "freundlich", "wichtig", "reich", "sicher", "traurig"],
              ["die Freiheit", "die Freundlichkeit", "die Wichtigkeit", "der Reichtum", "die Sicherheit", "die Traurigkeit"],
              {"1": "A", "2": "B", "3": "C", "4": "D", "5": "E", "6": "F"}, points=6),
    ], "Nach den Tabellen im Buch (S. 250-251).", source="vizu"),
]
ABSCHLUSSTEST = [
    mc("Welchen Artikel haben Nomen auf -ung, -heit und -keit?", ["die", "der", "das"], "A"),
    mc("Welchen Artikel hat der Infinitiv als Nomen (… Lesen)?", ["das", "der", "die"], "A"),
    mc("verändern → …", ["die Veränderung", "das Veränderheit", "der Verändertum"], "A"),
    mc("organisieren → …", ["die Organisation", "die Organisierheit", "das Organisatum"], "A"),
    mc("krank → …", ["die Krankheit", "die Krankkeit", "der Krankung"], "A"),
    mc("höflich → …", ["die Höflichkeit", "die Höflichheit", "der Höflichmus"], "A"),
    mc("Bei wem haben Irina und ihr Mann gewohnt?", ["bei Tonia", "im Hotel", "bei Theo"], "A", "Lesen Teil 1."),
    mc("Wie lange gilt die Garantie der Kaffeemaschine?", ["zwei Jahre", "ein Jahr", "fünf Jahre"], "A", "Lesen Teil 5."),
    mc("„die Wahl“ bedeutet auf Usbekisch …", ["saylov", "qonun", "adolat"], "A"),
    mc("„mitbestimmen“ bedeutet …", ["an Entscheidungen teilnehmen", "gegen etwas protestieren", "etwas verbieten"], "A"),
]


def _folien(frage: str, titel: str, heimat: str) -> str:
    return (f"Sie sollen Ihren Zuhörern ein aktuelles Thema präsentieren: {titel}\nFolie 1: Stellen Sie das Thema vor („{frage}“) und erklären Sie "
            "Inhalt und Struktur.\nFolie 2: Berichten Sie von Ihrer Situation oder einem Erlebnis (Meine persönlichen Erfahrungen).\n"
            f"Folie 3: Berichten Sie von der Situation in Ihrem Heimatland ({heimat}) und geben Sie Beispiele.\nFolie 4: Nennen Sie Vor- und Nachteile "
            "und Ihre Meinung, mit Beispielen.\nFolie 5: Beenden Sie die Präsentation und bedanken Sie sich bei den Zuhörern.")


def _hoeren(n: int, title: str, page: int, instruction: str, questions: list[dict]) -> dict:
    return base(L, "hoeren", n, title, page=page, key_pending=True, instruction=instruction, questions=questions, max_score=len(questions),
                metadata=key_meta("pending", "Audio und Lösung fehlen im Quellmaterial — Audio hochladen und Lösung festlegen."))


_SATZANFAENGE = ["Ich finde, eine der wichtigsten Veränderungen ist der Umweltschutz, weil …",
                 "Ich denke, es ist wichtig, dass mehr in Bildung investiert wird, weil …",
                 "Meiner Meinung nach sollte die Gesellschaft offener und toleranter werden, denn …",
                 "In Zukunft sollte die Politik mehr für soziale Gerechtigkeit tun, denn …",
                 "Ich glaube, die Digitalisierung bringt viele Chancen, aber auch neue Herausforderungen, weil …",
                 "Für mich ist es auch wichtig, dass junge Menschen mehr mitentscheiden können, weil …"]


def items() -> list[dict]:
    lesen = [
        (1, "Lesen Teil 1: Einkaufstipps in Berlin", 254, "Lesen Sie den Text. Sind die Aussagen richtig oder falsch?",
         [{"title": "Einkaufstipps in Berlin", "text": BERLIN}], LESEN_1, 6),
        (2, "Lesen Teil 2: Richtiges Lächeln und Fernsehen", "255-256", "Wählen Sie bei jeder Aufgabe die richtige Lösung a, b oder c.",
         [{"title": "Richtiges Lächeln will gelernt sein", "text": LAECHELN}, {"title": "Fernsehen weiterhin beliebt", "text": FERNSEHEN}], LESEN_2, 6),
        (3, "Lesen Teil 3: Sprachkurse", "257-258", "Welche Anzeige passt? Für eine Situation gibt es keine passende Anzeige (0).",
         [{"title": "Anzeigen A–J", "text": ANZEIGEN}], LESEN_3, 7),
        (4, "Lesen Teil 4: Schuluniform", 259, "Ist die Person für das Tragen einer Uniform? Ja oder Nein?",
         [{"title": "Forum: Schuluniform", "text": UNIFORM}], LESEN_4, 7),
        (5, "Lesen Teil 5: Bedienungsanleitung Kaffeemaschine", 260, "Lesen Sie die Anleitung und wählen Sie die richtige Lösung.",
         [{"title": "Bedienungsanleitung", "text": KAFFEE}], LESEN_5, 4),
    ]
    return [
        base(L, "kompetenz", 1, "Einführung: B1 14. Unterricht", source="vizu", page=248, competency="EINFUEHRUNG", html=EINFUEHRUNG_HTML),
        base(L, "frage", 1, "Frage des Themas: Gesellschaftliche Veränderungen", page=249,
             prompt="Welche gesellschaftlichen Veränderungen sind Ihrer Meinung nach am wichtigsten für die Zukunft? Nutzen Sie die Satzanfänge.",
             questions=_SATZANFAENGE, min_duration=45, max_duration=180),
        base(L, "grammatik", 1, "Grammatik: Nominalisierung", page="250-253",
             rules=[{"title": "Vom Verb zum Nomen", "html": GRAMMAR_VERB}, {"title": "Vom Adjektiv zum Nomen", "html": GRAMMAR_ADJ}],
             exercises=GRAMMATIK_SETS, metadata={"note": "Lösungen von VIZU nach den Tabellen im Buch."}),
        *[base(L, "lesen", n, title, page=page, instruction=instruction, passages=passages, questions=questions, max_score=score,
               metadata=key_meta("vizu")) for n, title, page, instruction, passages, questions, score in lesen],
        _hoeren(1, "Hören Teil 1: Fünf kurze Texte", 261, "Sie hören fünf kurze Texte zweimal. Zu jedem Text lösen Sie zwei Aufgaben.", HOEREN_1),
        _hoeren(2, "Hören Teil 2: Vortrag über Bewegungsmangel", 262, "Sie hören einen Vortrag einmal.", HOEREN_2),
        _hoeren(3, "Hören Teil 3: Gespräch über Erasmus", 263,
                "Gespräch zwischen Philine Lenz, Studentin in Wien, und ihrem Vater. Richtig oder falsch?", HOEREN_3),
        _hoeren(4, "Hören Teil 4: Diskussion — Wohnen früher, heute und in der Zukunft", 264, "Sie hören die Diskussion zweimal. Wer sagt was?",
                HOEREN_4),
        base(L, "schreiben", 1, "Schreiben Teil 1: E-Mail — Eine unvergessliche Reise", page=265, task_type="email",
             prompt="Sie haben mit Freunden eine unvergessliche Auslandsreise gemacht. Ein guter Freund / Eine gute Freundin war krank und konnte nicht "
                    "mitfahren. Schreiben Sie eine E-Mail (circa 80 Wörter):\n- Beschreiben Sie: Wie war die Reise?\n- Begründen Sie: Warum würden Sie "
                    "gern wieder ins Ausland fahren?\n- Machen Sie einen Vorschlag für eine gemeinsame Auslandsreise im kommenden Sommer.\nAchten Sie auf "
                    "Anrede, Einleitung, Reihenfolge und Schluss.", audience="Freund / Freundin (informell)", min_words=60, max_words=130, time_limit=20),
        base(L, "schreiben", 2, "Schreiben Teil 2: Meinung — Erfolg im Beruf und Aussehen", page=265, task_type="opinion",
             prompt="Blog „Erfolg im Beruf – nur vom Aussehen abhängig?“. Agnes schrieb: „Es gibt sicher Berufe, wo ein gutes Aussehen Voraussetzung für "
                    "den Erfolg ist, z. B. Fotomodel. In allen anderen Berufen spielt das Aussehen meiner Ansicht nach keine wichtige Rolle. Ein "
                    "Automechaniker muss Erfahrung haben, genau arbeiten und zuverlässig sein.“\n\nSchreiben Sie nun Ihre Meinung (circa 80 Wörter).",
             audience="Blog-Leser", min_words=60, max_words=150, time_limit=25),
        base(L, "schreiben", 3, "Schreiben Teil 3: Formelle E-Mail — Hochzeitseinladung absagen", page=265, task_type="email",
             prompt="Übermorgen sind Sie zur Hochzeit Ihrer Kollegin Frau Möller eingeladen. Etwas Unerwartetes ist passiert und Sie können nicht kommen. "
                    "Entschuldigen Sie sich höflich und berichten Sie, warum (circa 40 Wörter). Vergessen Sie nicht die Anrede und die Grußformel.",
             audience="Frau Möller (formell)", min_words=30, max_words=80, time_limit=15),
        base(L, "sprechen", 1, "Sprechen Teil 1: Gemeinsam planen — Job-Suche", page=266, topic="Job-Suche",
             prompt="Sie planen mit einem Freund / einer Freundin eine längere Reise durch Südamerika und suchen einen Job, um sie zu finanzieren. Planen "
                    "Sie gemeinsam: Als was arbeiten? Arbeitszeit? Wie suchen? Wie viel verdienen?",
             questions=["Als was arbeiten?", "Arbeitszeit", "Wie suchen?", "Wie viel verdienen?"], response_type="dialog", min_duration=90,
             max_duration=180, speech_goal="Vorschläge machen, reagieren, gemeinsam entscheiden."),
        base(L, "sprechen", 2, "Sprechen Teil 2: Präsentation — Wo kauft man am liebsten ein?", page=267, topic="„Im Supermarkt ist alles billiger“",
             prompt=_folien("Im Supermarkt ist alles billiger", "Wo kauft man am liebsten ein?", "wo die Leute am liebsten einkaufen"),
             questions=["Thema", "Erfahrungen", "Heimatland", "Vor- und Nachteile", "Abschluss"], response_type="monolog", preparation_time=300,
             min_duration=120, max_duration=180, speech_goal="Präsentation mit fünf Folien."),
        base(L, "sprechen", 3, "Sprechen Teil 2: Präsentation — Wetter und Alltag", page=268, topic="„Keine Lust, es regnet doch!“",
             prompt=_folien("Keine Lust, es regnet doch!", "Welchen Einfluss hat das Wetter auf unseren Alltag?", "das Wetter"),
             questions=["Thema", "Erfahrungen", "Heimatland", "Vor- und Nachteile", "Abschluss"], response_type="monolog", preparation_time=300,
             min_duration=120, max_duration=180, speech_goal="Präsentation mit fünf Folien."),
        base(L, "wortschatz", 1, "Wortschatz: Gesellschaft und Politik", page=269, words=WORDS, exercises=vocab_match_sets(WORDS),
             auto_practice=False, metadata={"note": "Das Buch gibt Beispielsätze; die usbekischen Übersetzungen stammen von VIZU."}),
        base(L, "schreiben", 6, "Wortschatz-Aufgabe: 5 Wörter — eigene Sätze", page=269, task_type="other",
             prompt="Wählen Sie 5 Wörter oder Redewendungen aus der Liste und schreiben Sie je einen eigenen Satz zum Thema „Gesellschaft und Politik“.\n\n"
                    + "\n".join(f"{i}. {(a + ' ') if a else ''}{w}" for i, (a, w, _, _) in enumerate(_WORTE, start=1)),
             min_words=30, max_words=200, time_limit=15),
        base(L, "uebungen", 1, "Übungen: B1 14. Unterricht", source="vizu", exercises=UEBUNGEN),
        base(L, "yakuniy", 1, "Abschlusstest: B1 14. Unterricht", source="vizu",
             instruction="Abschlusstest zur Nominalisierung, Lesen und Wortschatz.", questions=ABSCHLUSSTEST),
        base(L, "kompetenz", 2, "Zusammenfassung: B1 14. Unterricht", source="vizu", competency="ZUSAMMENFASSUNG", html=ZUSAMMENFASSUNG_HTML),
    ]
