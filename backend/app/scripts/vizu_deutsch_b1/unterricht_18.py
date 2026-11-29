"""B1 18. Unterricht — Kunst und Kultur — Grammatik: Verben mit Präpositionen (book pp. 338-361).

Book: title p.338, Frage des Themas p.339, Verben mit Präpositionen p.340, Aufgaben 1-3 p.341-343, Lesen Teil 1 (E-Mail Bodensee) p.344-345,
Teil 2 (nachbarschaftsauto.de; Prüfungsstress) p.346-347, Teil 3 (Freizeit-Anzeigen A-J, E = example) p.348-349, Teil 4 (Studiengebühren)
p.350, Teil 5 (Brotbackautomat) p.351, Hören Teil 1-4 p.352-355 (no audio in the source), Schreiben Teil 1-3 p.356-358, Sprechen Teil 1
p.359, Teil 2 p.360, Wortschatz p.361.

Book defect: p.347 "Hilfreich sind zunächst ersst vorbereiteet zu sein" -> "Hilfreich ist zunächst, vorbereitet zu sein"."""

from . import anzeigen, base, exercise, gap, intro_html, key_meta, mc, mc_pending, order, summary_html, tf, transform, vocab_match_sets

L = 18
LESSON_TITLE = "Kunst und Kultur"
LESSON_DESCRIPTION = "Thema: Kunst und Kultur · Grammatik: Verben mit Präpositionen"
AUDIO: dict = {}

EINFUEHRUNG_HTML = intro_html(
    18, "Kunst und Kultur", "Verben mit Präpositionen",
    ["fe'llarning doimiy predloglari (warten auf, denken an …);", "predlogdan keyin ot yoki olmosh; darauf / auf ihn kabi javoblar;",
     "san'at va madaniyat so'zlari."],
    ["qaysi san'at turi sizni qiziqtirishini aytasiz;", "xat, maqola, e'lonlar, o'quvchi xatlari va qo'llanmani o'qiysiz;",
     "to'rt qismli Hören topshiriqlarini bajarasiz;", "maslahat, fikr va rasmiy uzr xati yozasiz;", "loyihani birga rejalashtirasiz va taqdimot qilasiz."])

ZUSAMMENFASSUNG_HTML = summary_html(18, [
    "Manche Verben haben eine <strong>feste Präposition</strong>: warten auf, denken an, sich interessieren für, träumen von.",
    "Nach der Präposition steht ein Nomen oder Pronomen: Ich warte auf den Bus. Sie denkt an dich.",
    "Bei Sachen antwortet man mit <strong>da(r)-</strong>: darauf, daran, dafür; bei Personen mit Präposition + Pronomen: auf ihn, bei ihr.",
    "<strong>Kunst und Kultur:</strong> die Ausstellung, das Gemälde, die Oper, die Sehenswürdigkeit, die Tradition.",
])

GRAMMAR_HTML = (
    "<h3>Verben mit Präpositionen</h3><p>Manche Verben brauchen eine feste Präposition. Die Präposition gehört dazu und kann nicht einfach "
    "weggelassen oder verändert werden. Nach der Präposition steht meist ein Nomen oder ein Pronomen.</p>"
    "<h4>Struktur: Verb + Präposition + Nomen / Pronomen</h4><ul><li>Ich warte auf den Bus.</li><li>Sie denkt an dich.</li></ul>"
    "<h4>Wichtige Präpositionen</h4><p>an · auf · über · in · mit · nach · von · zu · bei · für · gegen · unter · seit · vor · während · trotz</p>"
    "<h4>Häufige Verben mit Präpositionen</h4><table><thead><tr><th>Verb + Präposition</th><th>Bedeutung</th></tr></thead><tbody>"
    "<tr><td>sich interessieren für</td><td>an etwas interessiert sein</td></tr><tr><td>sich freuen über</td><td>sich positiv fühlen</td></tr>"
    "<tr><td>sich ärgern über</td><td>sich negativ fühlen</td></tr><tr><td>denken an</td><td>an jemanden / etwas denken</td></tr>"
    "<tr><td>warten auf</td><td>auf jemanden / etwas warten</td></tr><tr><td>sprechen über</td><td>über ein Thema sprechen</td></tr>"
    "<tr><td>sich kümmern um</td><td>sich um jemanden / etwas sorgen</td></tr><tr><td>teilnehmen an</td><td>bei etwas mitmachen</td></tr>"
    "<tr><td>sich erinnern an</td><td>sich an etwas erinnern</td></tr><tr><td>sich bedanken bei</td><td>Dank sagen</td></tr></tbody></table>"
    "<h4>Beispiele im Kontext</h4><ul><li>Ich interessiere mich für Kunst und Kultur.</li><li>Wir freuen uns über die Reise.</li>"
    "<li>Er ärgert sich über die Verspätung.</li><li>Ich warte auf den Bus.</li><li>Wir sprechen über das Projekt.</li></ul>"
    "<h4>Weitere Beispiele</h4><ul><li>Sie denkt an ihre Zukunft.</li><li>Wir kümmern uns um die Kinder.</li>"
    "<li>Er bedankt sich bei seinem Freund.</li><li>Ich nehme an dem Kurs teil.</li><li>Sie kommt trotz des schlechten Wetters.</li>"
    "<li>Wir arbeiten seit zwei Stunden.</li><li>Er träumt von einer Weltreise.</li><li>Ich bin gegen Gewalt.</li></ul>"
)


def _prep(n: int, sentence: str, *answers: str) -> dict:
    return gap(f"{n}. Ergänzen Sie die Präposition.", sentence.replace("___", "[[1]]", 1), {"1": list(answers)}, explanation=" / ".join(answers))


AUFGABE_1 = [
    _prep(1, "Ich interessiere mich ___ deutsche Kultur.", "für"), _prep(2, "Wir freuen uns ___ die Ferien.", "auf", "über"),
    _prep(3, "Er ärgert sich ___ seinen Kollegen.", "über"), _prep(4, "Sie denkt oft ___ ihre Zukunft.", "an"),
    _prep(5, "Ich warte ___ den Bus.", "auf"), _prep(6, "Wir sprechen ___ unsere Prüfung.", "über", "von"),
    _prep(7, "Meine Mutter kümmert sich ___ die Kinder.", "um"), _prep(8, "Er nimmt ___ einem Sprachkurs teil.", "an"),
    _prep(9, "Ich erinnere mich gern ___ meine Schulzeit.", "an"), _prep(10, "Sie bedankt sich ___ ihrem Lehrer.", "bei"),
    _prep(11, "Wir hoffen ___ gutes Wetter.", "auf"), _prep(12, "Er träumt ___ einer Reise nach Deutschland.", "von"),
    _prep(13, "Ich bitte dich ___ Hilfe.", "um"), _prep(14, "Sie entscheidet sich ___ ein neues Studium.", "für"),
    _prep(15, "Wir beschäftigen uns ___ deutscher Grammatik.", "mit"), _prep(16, "Er gratuliert seinem Freund ___ dem Geburtstag.", "zu"),
]


def _pro(n: int, frage: str, antwort: str, *answers: str) -> dict:
    return gap(f"{n}. {frage}", antwort.replace("___", "[[1]]", 1), {"1": list(answers)}, explanation=" / ".join(answers))


AUFGABE_2 = [
    _pro(1, "Interessierst du dich für deutsche Literatur?", "Ja, ich interessiere mich ___.", "dafür"),
    _pro(2, "Freust du dich auf die Reise?", "Ja, ich freue mich ___.", "darauf"),
    _pro(3, "Ärgerst du dich über den Lärm?", "Ja, ich ärgere mich ___.", "darüber"),
    _pro(4, "Denkst du an deine Familie?", "Ja, ich denke oft ___.", "an sie", "daran"),
    _pro(5, "Wartest du auf deinen Freund?", "Ja, ich warte ___.", "auf ihn"),
    _pro(6, "Sprecht ihr über das neue Projekt?", "Ja, wir sprechen ___.", "darüber"),
    _pro(7, "Kümmert er sich um seine Eltern?", "Ja, er kümmert sich ___.", "um sie"),
    _pro(8, "Nehmt ihr an dem Wettbewerb teil?", "Ja, wir nehmen ___ teil.", "daran"),
    _pro(9, "Erinnerst du dich an den Urlaub?", "Ja, ich erinnere mich ___.", "daran"),
    _pro(10, "Bedankt sie sich bei ihrer Lehrerin?", "Ja, sie bedankt sich ___.", "bei ihr"),
    _pro(11, "Hofft ihr auf eine gute Note?", "Ja, wir hoffen ___.", "darauf"),
    _pro(12, "Träumt er von einem eigenen Haus?", "Ja, er träumt ___.", "davon"),
    _pro(13, "Bittet sie um Unterstützung?", "Ja, sie bittet ___.", "darum"),
    _pro(14, "Entscheiden Sie sich für diesen Kurs?", "Ja, ich entscheide mich ___.", "dafür"),
    _pro(15, "Beschäftigt ihr euch mit der Grammatik?", "Ja, wir beschäftigen uns ___.", "damit"),
    _pro(16, "Gratuliert er seinem Bruder zum Geburtstag?", "Ja, er gratuliert ihm ___.", "dazu"),
]
_SAETZE = [
    ("ich / sich interessieren / für / moderne Kunst", ["Ich interessiere mich für moderne Kunst."]),
    ("wir / sich freuen / auf / die Sommerferien", ["Wir freuen uns auf die Sommerferien."]),
    ("er / sich ärgern / über / die Verspätung", ["Er ärgert sich über die Verspätung."]),
    ("sie / denken / an / ihre Zukunft", ["Sie denkt an ihre Zukunft.", "Sie denken an ihre Zukunft."]),
    ("ich / warten / auf / der Zug", ["Ich warte auf den Zug."]),
    ("wir / sprechen / über / das neue Buch", ["Wir sprechen über das neue Buch."]),
    ("meine Schwester / sich kümmern / um / der Hund", ["Meine Schwester kümmert sich um den Hund."]),
    ("die Studenten / teilnehmen / an / ein Wettbewerb", ["Die Studenten nehmen an einem Wettbewerb teil."]),
    ("ich / sich erinnern / an / mein erster Deutschkurs", ["Ich erinnere mich an meinen ersten Deutschkurs."]),
    ("er / sich bedanken / bei / sein Kollege", ["Er bedankt sich bei seinem Kollegen."]),
    ("wir / hoffen / auf / eine positive Antwort", ["Wir hoffen auf eine positive Antwort."]),
    ("sie / träumen / von / ein Studium in Deutschland",
     ["Sie träumt von einem Studium in Deutschland.", "Sie träumen von einem Studium in Deutschland."]),
    ("der Schüler / bitten / um / eine Erklärung", ["Der Schüler bittet um eine Erklärung."]),
    ("ich / sich entscheiden / für / ein Auslandssemester", ["Ich entscheide mich für ein Auslandssemester."]),
    ("wir / sich beschäftigen / mit / deutsche Literatur", ["Wir beschäftigen uns mit deutscher Literatur."]),
    ("er / sich entschuldigen / bei / seine Lehrerin / für / sein Fehler",
     ["Er entschuldigt sich bei seiner Lehrerin für seinen Fehler.", "Er entschuldigt sich für seinen Fehler bei seiner Lehrerin."]),
]
AUFGABE_3 = [transform(n, source, answers, "Satz") for n, (source, answers) in enumerate(_SAETZE, start=1)]
GRAMMATIK_SETS = [
    exercise("Aufgabe 1: Die passende Präposition", AUFGABE_1, "Ergänzen Sie die Sätze mit der passenden Präposition (Buch S. 341)."),
    exercise("Aufgabe 2: Präposition und Pronomen", AUFGABE_2,
             "Ergänzen Sie die richtige Präposition mit dem passenden Pronomen, z. B. darauf / auf ihn (Buch S. 342)."),
    exercise("Aufgabe 3: Vollständige Sätze", AUFGABE_3, "Bilden Sie vollständige Sätze und achten Sie auf den Kasus (Buch S. 343)."),
]

# ---------- Lesen ----------
BODENSEE = (
    "Betreff: Klassenreise an den Bodensee — Freitag, den 6. Juni\n"
    "Hallo lieber Raphael!\nHier, wie versprochen, mein Bericht von unserer Klassenfahrt an den Bodensee, falls du auch Lust hast, es mit deiner Klasse "
    "zu versuchen:\n"
    "Ich bin mit einer 6. Klasse hingefahren, du hast, glaube ich, eine 7. Klasse, das passt auch, mit viel jüngeren oder älteren Kindern würde ich das "
    "nicht machen. Wir sind also mit einem Reisebus an den Bodensee gefahren, und zwar nach Meersburg. Wir haben in der Jugendherberge gewohnt, die Kinder "
    "in Vierbettzimmern mit Dusche und WC und wir Begleiter(innen) in Einzelzimmern. Von meinem Zimmer hatte ich eine sehr schöne Sicht auf den See und "
    "die Berge dahinter.\n"
    "Zum Glück hat das Wetter mitgespielt, eine Woche lang kein Regen, im Gegenteil, es war so warm, dass wir dreimal im See schwimmen gegangen sind. Das "
    "ist am Bodensee nicht ungewöhnlich, das Klima ist sehr mild, man merkt es auch an den Pflanzen, die dort wachsen. Das gute Wetter hat uns geholfen, "
    "uns ohne Probleme in Meersburg und Umgebung zu bewegen, wir hatten nämlich für die Dauer unseres Aufenthalts Fahrräder gemietet. Zwar sind die Straßen "
    "am Bodensee nicht sehr breit und haben auch viele Kurven, aber die Autofahrer sind Radfahrergruppen gewohnt – vorne zwei Lehrerinnen, hinten zwei "
    "Lehrer, dazwischen 44 Kinder, kein Problem.\n"
    "Ich habe überall Fotos für dich gemacht, die schönsten lege ich dir bei. Das Interessanteste von allen waren die prähistorischen Bauten direkt am See, "
    "über dem Wasser! Die nette Führerin hat den Kindern genau erzählt, wie die Menschen vor 5.000 Jahren dort gelebt haben, es war wirklich lebensnah und "
    "beeindruckend. Aber auch der Besuch in der Burg von Meersburg war für die Kinder ein Erlebnis, denn die Burg ist nicht zu groß und man kann alle Räume "
    "besichtigen – am schönsten fanden sie die Küche!\n"
    "Wir hatten übrigens Vollpension gebucht, was ein kluger Gedanke war, denn wir mussten uns um nichts kümmern. Ein Eis hier, ein Cola dort und das war "
    "dann auch alles. Gekostet hat der Spaß 208 Euro pro Nase, Lehrer(innen) hatten überall freien Eintritt.\nMit herzlichen Grüßen\nRolf")
LESEN_1 = [
    tf("1. Die Kinder haben in vier Zimmern gewohnt, die Lehrer in einem anderen.", False,
       "„… die Kinder in Vierbettzimmern … Begleiter(innen) in Einzelzimmern.“"),
    tf("2. Am Bodensee regnet es sehr oft.", False, "„eine Woche lang kein Regen … das Klima ist sehr mild“"),
    tf("3. Am Bodensee sind ziemlich viele Radfahrer unterwegs.", True, "„… die Autofahrer sind Radfahrergruppen gewohnt“"),
    tf("4. Die Beschreibung des Lebens in der Vorgeschichte fanden die Kinder langweilig.", False, "„… lebensnah und beeindruckend“"),
    tf("5. Besonderen Eindruck auf die Kinder hat in der Burg der Ort gemacht, wo gekocht wurde.", True, "„am schönsten fanden sie die Küche“"),
    tf("6. Zum Essen gab es jeden Tag Eis und Cola.", False, "„Wir hatten übrigens Vollpension gebucht …“"),
]
AUTO = (
    "Mein Auto ist dein Auto ist unser Auto\n"
    "„Der Deutsche verleiht sein Auto nicht“, habe es immer geheißen. „Ich habe mich dann nur gefragt, warum?“, erzählt Christian Piepenbrock. Vor zwei "
    "Jahren hat der 44-Jährige zusammen mit vier Freunden die Internet-Plattform nachbarschaftsauto.de gegründet und bringt seitdem viele Deutsche dazu, "
    "ihr „liebstes Kind“ auch an unbekannte Dritte zu vermieten.\n"
    "Das Teilen über das Internet wird immer populärer. Gründer Piepenbrock kann den Trend für seine Firma nur bestätigen: Die Nutzerzahlen steigen "
    "kontinuierlich. Im Moment zählt seine Plattform rund 15.000 Mitglieder, mehr als 1.000 Autos stehen deutschlandweit ständig zur Verfügung.\n"
    "Die Nutzer sind meist 30 bis 45 Jahre alt und leben in Großstädten. Für viele ist das Auto lediglich ein Transportmittel. Neben ökologischen Aspekten "
    "spielen auch soziale Aspekte eine große Rolle. „Bei uns lernen sich Mieter und Vermieter persönlich kennen.“ Das macht es vielen leichter, ihr Auto "
    "herzugeben.\n"
    "Die größte Hürde für Piepenbrocks Angebot war die Versicherung. Ein Jahr dauerte es, bis sich ein Unternehmen fand, das einen passenden Vertrag "
    "anbot. Viele Versicherer glaubten nicht, dass jemand seinen Wagen an einen Fremden vermieten will. Nach langen Verhandlungen ist Nachbarschaftsauto.de "
    "aber schließlich das erste Unternehmen in Deutschland, das Wagen von privat zu privat mit einer Versicherung vermittelt.\n(aus einer deutschen Zeitung)")
PRUEFUNG = (
    "Prüfungsstress\n"
    "Prüfungssituationen sind gefürchtet. Wer in einer Prüfung einen Moment lang keinen klaren Gedanken fassen kann, sollte jedoch nicht in Panik geraten. "
    "Innere Ruhe zu finden, ist oberstes Gebot, um die eigene Aufregung unter Kontrolle zu bringen. Hilfreich ist zunächst, vorbereitet zu sein, und die "
    "Einstellung, dass dies nicht eine Angelegenheit auf Leben und Tod ist. Besser ist, sich Mut zu machen, kontraproduktiv ist es dagegen, wenn der "
    "Geprüfte sich selbst und sein „dämliches Gehirn“ beschimpft, weil es nicht funktioniert.\n"
    "Wer bei einer Antwort plötzlich ein Brett vor dem Kopf hat, sollte dies offen vor den Prüfenden ansprechen, etwa: „Ich habe im Augenblick den Faden "
    "verloren. Bitte wiederholen Sie die Frage noch mal.“ Damit gewinnt der Betroffene Zeit und die Chance, sich beim Zuhören schon mögliche Antworten zu "
    "überlegen.\n"
    "Eine einfache Atemübung kann beim Warten vor dem Prüfungszimmer oder während einer schriftlichen Prüfung die Anspannung nehmen. Nach wenigen Minuten "
    "konzentrierten Atmens stellt sich innere Ruhe ein. Auch eine Körperhaltung, die Selbstvertrauen verleiht, zum Beispiel ein aufgerichteter, gerader "
    "Rücken, kann die Angst vor der Prüfung mindern. Ausreichend Flüssigkeitszufuhr in Form von Wasser, Kräutertees und Säften ist ebenfalls hilfreich. Auf "
    "aufputschende Getränke wie Cola und Kaffee sollten Aufgeregte hingegen lieber verzichten.\n(aus dem Internet)")
LESEN_2 = [
    mc("7. In diesem Text geht es darum, …", ["dass man ein Auto gemeinsam mit anderen Personen kaufen kann.",
                                              "dass mehr als eine Person gleichzeitig im selben Auto mitfahren können.",
                                              "dass man sein Auto an andere Personen vermieten kann."], "C"),
    mc("8. Das größte Problem für Piepenbrocks Firma war, …", ["eine passende Autoversicherung abzuschließen.",
                                                               "dass die Autos ohne Versicherung gefahren sind.",
                                                               "dass jeder Nutzer eine Jahresversicherung abschließen musste."], "A",
       "„Die größte Hürde … war die Versicherung.“"),
    mc("9. Positiv ist, dass viele Mitglieder der Plattform …", ["nicht mehr in Großstädten leben möchten.", "einander persönlich kennen lernen.",
                                                                 "auch andere Transportmittel benutzen."], "B"),
]
LESEN_2B = [
    mc("10. In diesem Text geht es darum, …", ["was man vor einer Prüfung vermeiden sollte.", "wie man sich nach einer Prüfung entspannen kann.",
                                               "wie man sich in schwierigen Prüfungssituationen verhalten muss."], "C", passage=1),
    mc("11. Vor einer Prüfung sollte man es vermeiden, …", ["Kaffee oder Cola-Getränke zu sich zu nehmen.", "Wasser oder Saft zu trinken.",
                                                            "sich körperlich zu entspannen."], "A", "„… lieber verzichten“", passage=1),
    mc("12. Wenn man plötzlich eine Antwort nicht weiß, …", ["sollte man an die Wichtigkeit der Prüfung denken.",
                                                             "sollte man die Prüfer um eine andere Frage bitten.",
                                                             "sollte man das den Prüfern offen sagen."], "C", passage=1),
]
ANZEIGEN = "\n".join([
    "A — Hobby-Kicker suchen noch Mitspieler. Ca. 12 Mann, keine Profis, haben einfach nur Spaß am Kicken. Training samstags 10–12 Uhr, im Winter in der "
    "Halle.",
    "B — Für unsere Hausmusik-Gruppe suchen wir Verstärkung in den Instrumenten Klavier, Gitarre, Akkordeon und auch Keyboard.",
    "C — 40 Plus und alleinstehend: Wir sind ein lustiger, gemischter Single-Stammtisch und treffen uns regelmäßig für diverse Unternehmungen am "
    "Wochenende (Musik, Kultur, Bewegung in der freien Natur).",
    "D — Ich würde gern eine lustige Mädchen-Runde in Heilbronn gründen: essen oder trinken gehen, Straßenfeste, plaudern, wandern, shoppen gehen.",
    "E — (Beispiel) Wasserfreund gesucht: Bin Mitte 40 und suche jemanden oder eine nette Gruppe für das Hallenbad Luzern.",
    "F — Ich (weiblich, 40) suche eine Freundin zum Walking oder Jogging, die auch Lust hat, die frische Luft zu genießen.",
    "G — Diskussionsgruppe: Jeden Mittwochabend reden wir über Gott und die Welt. Alter und Geschlecht spielen keine, Intelligenz und Offenheit dagegen "
    "eine große Rolle. Café Dombusch am Markt, mittwochs ab 19 Uhr.",
    "H — Wir (beide 59) suchen ein Paar zwischen 57 und 63, welches so wie wir Kunst und das Leben zu genießen weiß, durch Museum- und Theaterbesuche "
    "und ein schönes Glas Wein.",
    "I — Gemischter Studententreff sucht neue Mitglieder aus allen Fachbereichen für gemeinsames Lernen vor den Prüfungen in entspannter Atmosphäre.",
    "J — Freizeitclub Miramar lädt Damen und Herren in jedem Alter, die endlich einmal richtig tanzen lernen möchten, zum neuen Anfängerkurs ein. Die "
    "Teilnahme ist kostenlos.",
])
LESEN_3 = [anzeigen("Welche Anzeige passt zu welcher Situation? (Jede Anzeige nur einmal; E ist das Beispiel; „0“ = keine passt.)", [
    "Emma möchte sich einer Yoga-Gruppe anschließen.", "Tobias K. ist 50, ledig, und sucht Gesellschaft fürs Wochenende.",
    "Hannah sucht einen Tanzkurs, den sie gratis besuchen kann.", "Lori R. und ihr Mann, beide 62 Jahre alt, gehen gern und oft ins Theater.",
    "Alexander sucht Anschluss an eine Fußballergruppe.", "Lenia, Medizinstudentin, lernt immer besser in einer Gruppe als allein.",
    "Thomas spielt Klavier und würde gern in einer Gruppe musizieren."], "ABCDEFGHIJ", ["0", "C", "J", "H", "A", "I", "B"])]
BRIEFE = "\n".join([
    "In einer österreichischen Zeitung: Sollte man für das Studium an einer Hochschule Gebühren zahlen?",
    "Beispiel — Kai, 24, Klagenfurt: Studiengebühren würden junge Menschen aus sozial benachteiligten Schichten vom Studium abschrecken. Das wäre eine "
    "große soziale Ungerechtigkeit.",
    "20 — Imke, 36, Graz: Unser Land braucht viele akademisch gut ausgebildete Fachleute. Würde man die Studieninteressierten zur Kasse bitten, dann "
    "würden wohl einige aufs Studium verzichten. Den Schaden hätten wir dann aber alle und wir müssten die fehlenden Fachleute teuer importieren.",
    "21 — Viktor, 43, Linz: Studiengebühren würden mit ziemlicher Sicherheit zu einer wesentlichen Verkürzung des Studiums führen. Dadurch würden etliche "
    "Studienplätze frei werden und mehr junge Menschen könnten studieren.",
    "22 — Laura, 22, Innsbruck: Bildung muss frei bleiben, damit Kinder unabhängig vom Einkommen der Eltern die gleichen Chancen erhalten. Warum sollte "
    "nun plötzlich das Studium an der Uni nicht mehr kostenlos sein?",
    "23 — Dominik, 51, Kitzbühel: Ich bin fest davon überzeugt, dass Studiengebühren zu einer deutlichen Verbesserung der Qualität des Studiums führen "
    "würden, denn die Hochschulen hätten endlich das Geld für notwendige Modernisierungen.",
    "24 — Alina, 40, Wien: Studiengebühren ja, aber die Studierenden müssen nicht gleich zahlen, sondern bekommen vom Staat einen Kredit, den sie erst "
    "nach dem Studium zurückzahlen müssen. Das würde alle zufrieden stellen.",
    "25 — Emil, 32, Salzburg: Studiengebühren würden wahrscheinlich die finanziellen Probleme der Unis lösen, doch was käme dann? Müsste man auch den "
    "überschuldeten Krankenhäusern dadurch helfen, dass man für Behandlung etwas zahlt?",
    "26 — Elsa, 19, Villach: Ein Studium darf nicht am Geld scheitern! Es muss allen Schichten offen stehen. Junge Menschen mit finanziell schwachem "
    "Elternhaus haben es jetzt schon erheblich schwerer.",
])
_STUDIUM = [(20, "Imke", "B"), (21, "Viktor", "A"), (22, "Laura", "B"), (23, "Dominik", "A"), (24, "Alina", "A"), (25, "Emil", "B"),
            (26, "Elsa", "B")]
LESEN_4 = [mc(f"{n}. {name}: Ist die Person für die Einführung von Studiengebühren?", ["Ja", "Nein"], k) for n, name, k in _STUDIUM]
BROT = "\n".join([
    "Bedienungsanleitung Brotbackautomat",
    "Mit dem Brotbackautomaten BBA 25 kann neben drei Bräunungsgraden („hell“, „mittel“ und „dunkel“) auch zwischen drei Brotgrößen ausgewählt werden "
    "(750 g, 1000 g und 1250 g). Mit den wählbaren 14 Programmen und dem zusätzlichen Rosinen-Nuss-Verteiler, der Zutaten gegen Ende des Knetvorgangs "
    "dazugibt, finden Sie für jedes Brot das richtige Programm.",
    "Wenn das Brot zu einem späteren Zeitpunkt fertig gebacken sein soll, können Sie über die Zeitvorwahltaste die Zeitverzögerung erhöhen oder "
    "verringern. Die maximal einstellbare Verzögerung beträgt 15 Stunden. Verwenden Sie diese Funktion nicht bei Rezepten, für die frische Zutaten "
    "benötigt werden, wie Eier, frische Milch oder Käse!",
    "Stellen Sie das Gerät auf eine stabile, ebene und waagerechte Unterlage. Nehmen Sie die Backform aus dem Gerät, bevor Sie Zutaten einfüllen. So "
    "vermeiden Sie, dass Zutaten in das Gerät gelangen. Setzen Sie immer die Backform in das Gerät ein, bevor Sie das Gerät einschalten. Bewegen Sie das "
    "Gerät nicht, während es in Betrieb ist!",
    "Während des Backvorgangs darf das Gerät auf keinen Fall geöffnet werden. Nach Abschluss des Backvorgangs kann das fertige Brot eine Stunde im Gerät "
    "bleiben, spätestens dann muss es aus der Backform entfernt werden. Verwenden Sie immer Ofenhandschuhe!",
    "Das Gerät speichert seinen Status vor einem Stromausfall, sofern der Stromausfall nicht länger als 7 Minuten dauert.",
])
LESEN_5 = [
    mc("27. Die Zeitvorwahl …", ["erlaubt, dass man die Zutaten bis zu 15 Stunden früher in die Backform gibt.",
                                 "funktioniert nur, wenn frische Zutaten verwendet werden.", "verkürzt die Zeit des Backvorgangs."], "A"),
    mc("28. Wenn das Brot fertig gebacken ist, …", ["muss es innerhalb von 7 Minuten aus der Backform entfernt werden.",
                                                    "darf das Gerät nicht sofort geöffnet werden.",
                                                    "kann es noch eine Stunde im Gerät bleiben."], "C"),
    mc("29. Dieser Brotbackautomat erlaubt …", ["über zehn verschiedene Bräunungsgrade und Brotgrößen.",
                                                "das gleichzeitige Backen verschiedener Brotsorten.",
                                                "die Zugabe einiger Zutaten erst zum Schluss."], "C", "„… gegen Ende des Knetvorgangs“"),
    mc("30. Für gutes Backresultat …", ["soll man die Zutaten nicht direkt ins Gerät eingeben.",
                                        "muss das Gerät während des Backens kurz ausgeschaltet werden.",
                                        "sollte man immer dasselbe Rezept befolgen."], "A"),
]

# ---------- Hören (no audio in the source) ----------
_H1 = [
    ("Der verspätete Zug fährt von Hamburg nach Frankfurt.", "Der Zug …",
     ["fährt auf Gleis 5.", "hält in Köln für drei Minuten.", "kommt kurz vor 7 Uhr an."]),
    ("Es handelt sich um eine Einladung zu einer Geburtstagsparty.", "Die Party findet …",
     ["in Jochens Wohnung statt.", "sehr spät abends statt.", "noch in diesem Monat statt."]),
    ("Eva plant einen Urlaub auf Kreta.", "Der Kurs …", ["ist gratis.", "ist zweimal in der Woche.", "dauert gut drei Monate."]),
    ("Man sucht Interessenten für eine Abenteuer-Show.", "Was spielt bei der Bewerbung keine Rolle?",
     ["Ob man Mann oder Frau ist.", "Ob man gern reist.", "Ob man sportlich ist."]),
    ("Man hört, wie das Wetter heute und morgen sein wird.", "In diesem Zeitraum …",
     ["wird es überhaupt nicht regnen.", "sieht man keine Wolke am Himmel.", "fällt kein Schnee."]),
]
HOEREN_1 = [q for t, (s, frage, opts) in enumerate(_H1, start=1)
            for q in (tf(f"Text {t} — {2 * t - 1}. {s}", None), mc_pending(f"Text {t} — {2 * t}. {frage}", opts))]
HOEREN_2 = [
    mc_pending("11. Gebaut wurde das Schloss Sanssouci …", ["in einer fast menschenleeren Gegend.", "in einem Zeitraum von über 20 Jahren.",
                                                            "vom Vater des Königs Friedrich des Großen."]),
    mc_pending("12. Im Schloss Sanssouci …", ["genoss der König die Gesellschaft seiner Hunde.", "wurde nur Französisch gesprochen.",
                                              "hat Friedrich der Große in seiner Jugend gewohnt."]),
    mc_pending("13. Friedrich ist heute noch beliebt, …", ["weil er in Preußen schöne Schlösser bauen ließ.",
                                                           "weil er das einfache Volk unterstützte.",
                                                           "weil er den Deutschen die Kartoffel geschenkt hat."]),
    mc_pending("14. Die Räume des Schlosses …", ["sind nicht luxuriös eingerichtet.", "haben keinen Zugang zum Garten.",
                                                 "tragen Namen bekannter Persönlichkeiten."]),
    mc_pending("15. Der Park Sanssouci …", ["ist 2 km vom Schloss entfernt.", "kann kostenlos besichtigt werden.", "ist nur vormittags geöffnet."]),
]
HOEREN_3 = [tf(f"{n}. {s}", None) for n, s in enumerate([
    "Janna hatte Angst, dass es in England oft regnen würde.", "Das Essen musste Janna aus eigener Tasche zahlen.",
    "Janna hatte für drei Wochen gebucht, konnte aber die letzte Woche nicht bleiben.", "Janna ist nicht jeden Tag schwimmen gegangen.",
    "Jannas Schwester hat im Zimmer neben Janna geschlafen.", "Die Fischgerichte haben Janna besonders gut geschmeckt.",
    "Janna und ihre Schwester sind nicht sehr spät schlafen gegangen."], start=16)]
HOEREN_4 = [mc_pending(f"{n}. Wer sagt das? „{s}“", ["Moderator", "Oskar Engel", "Dora Stein"]) for n, s in enumerate([
    "Hilfe für die anderen ist im Beruf wichtig.", "Der Beruf muss ein hohes Einkommen versprechen.",
    "Das Allerwichtigste ist ein sicherer Arbeitsplatz.", "Es ist schön, wenn man auch im Ausland Arbeit finden kann.",
    "Die Gesellschaft sieht jeden Beruf mit anderen Augen.", "Der Beruf muss es einem ermöglichen, vorwärts zu kommen.",
    "Entscheidungen über den Beruf werden auch von der Familienplanung beeinflusst.",
    "Die Frauen stellen heute die gleichen Erwartungen an den Beruf wie die Männer."], start=23)]

# ---------- Wortschatz ----------
_WORTE = [
    ("das", "Museum", "muzey", "Ich besuche am Sonntag das Museum."),
    ("die", "Ausstellung", "ko'rgazma", "In der Ausstellung gibt es viele interessante Bilder."),
    ("das", "Gemälde", "rasm, tasviriy asar", "Dieses Gemälde ist sehr bekannt."),
    ("der", "Künstler", "ijodkor, rassom (ayol: die Künstlerin)", "Der Künstler hat viele berühmte Werke geschaffen."),
    ("die", "Kultur", "madaniyat", "Die Kultur eines Landes ist sehr vielfältig."), ("das", "Theater", "teatr", "Wir gehen heute Abend ins Theater."),
    ("der", "Film", "film", "Ich schaue mir gerne einen guten Film an."), ("die", "Musik", "musiqa", "Musik macht mich glücklich."),
    ("das", "Konzert", "konsert", "Ich gehe nächste Woche auf ein Konzert."), ("die", "Oper", "opera", "Die Oper in Wien ist weltberühmt."),
    ("das", "Buch", "kitob", "Ich lese gerade ein interessantes Buch."),
    ("die", "Bibliothek", "kutubxona", "In der Bibliothek kann ich in Ruhe lernen."),
    ("die", "Sehenswürdigkeit", "diqqatga sazovor joy", "Der Brandenburger Tor ist eine wichtige Sehenswürdigkeit."),
    ("das", "Festival", "festival", "Im Sommer besuche ich ein Musikfestival."), ("das", "Kino", "kinoteatr", "Wir gehen am Wochenende ins Kino."),
    ("die", "Tradition", "an'ana", "Diese Tradition gibt es seit vielen Jahren."),
]
# the book prints "Der Brandenburger Tor"
_WORTE = [(a, w, u, e.replace("Der Brandenburger Tor", "Das Brandenburger Tor")) for a, w, u, e in _WORTE]
WORDS = [{"word": w, "article": a, "translation": u, "example": e, "group": "Kunst und Kultur"} for a, w, u, e in _WORTE]

UEBUNGEN = [
    exercise("Sätze mit Verben und Präpositionen bauen", [
        order("Ich interessiere mich für Kunst und Kultur", also=["Für Kunst und Kultur interessiere ich mich"],
              tokens=["Ich", "interessiere", "mich", "für Kunst und Kultur"]),
        order("Er ärgert sich über die Verspätung", also=["Über die Verspätung ärgert er sich"],
              tokens=["Er", "ärgert", "sich", "über die Verspätung"]),
        order("Wir kümmern uns um die Kinder", also=["Um die Kinder kümmern wir uns"], tokens=["Wir", "kümmern", "uns", "um die Kinder"]),
        order("Er träumt von einer Weltreise", also=["Von einer Weltreise träumt er"], tokens=["Er", "träumt", "von einer Weltreise"]),
    ], "Bringen Sie die Satzteile in die richtige Reihenfolge (Beispiele aus dem Buch, S. 340).", source="vizu"),
]
ABSCHLUSSTEST = [
    mc("sich interessieren ___", ["für", "an", "auf"], "A"), mc("warten ___ + Akkusativ", ["auf", "für", "zu"], "A"),
    mc("teilnehmen ___ + Dativ", ["an", "mit", "um"], "A"), mc("träumen ___ + Dativ", ["von", "über", "zu"], "A"),
    mc("sich kümmern ___ + Akkusativ", ["um", "bei", "gegen"], "A"), mc("Wartest du auf deinen Freund? — Ja, ich warte ___.", ["auf ihn", "darauf", "bei ihm"], "A"),
    mc("Wo haben die Kinder in Meersburg gewohnt?", ["in der Jugendherberge", "in einem Hotel", "auf dem Campingplatz"], "A", "Lesen Teil 1."),
    mc("Wie lange kann das fertige Brot im Gerät bleiben?", ["eine Stunde", "15 Stunden", "7 Minuten"], "A", "Lesen Teil 5."),
    mc("„die Ausstellung“ bedeutet auf Usbekisch …", ["ko'rgazma", "kutubxona", "an'ana"], "A"),
    mc("„die Sehenswürdigkeit“ bedeutet …", ["diqqatga sazovor joy", "konsert", "kinoteatr"], "A"),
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
        (1, "Lesen Teil 1: Klassenreise an den Bodensee", "344-345", "Lesen Sie den Text. Richtig oder Falsch?",
         [{"title": "Klassenreise an den Bodensee", "text": BODENSEE}], LESEN_1, 6),
        (2, "Lesen Teil 2: Mein Auto ist dein Auto", 346, "Wählen Sie bei jeder Aufgabe die richtige Lösung a, b oder c.",
         [{"title": "Mein Auto ist dein Auto ist unser Auto", "text": AUTO}], LESEN_2, 3),
        (3, "Lesen Teil 2: Prüfungsstress", 347, "Wählen Sie bei jeder Aufgabe die richtige Lösung a, b oder c.",
         [{"title": "Prüfungsstress", "text": PRUEFUNG}], LESEN_2B, 3),
        (4, "Lesen Teil 3: Freizeit-Anzeigen", "348-349", "Welche Anzeige passt? Für eine Situation gibt es keine passende Anzeige (0).",
         [{"title": "Anzeigen A–J", "text": ANZEIGEN}], LESEN_3, 7),
        (5, "Lesen Teil 4: Studiengebühren", 350, "Ist die Person für die Einführung von Studiengebühren? Ja oder Nein?",
         [{"title": "Leserbriefe", "text": BRIEFE}], LESEN_4, 7),
        (6, "Lesen Teil 5: Brotbackautomat", 351, "Lesen Sie die Anleitung und wählen Sie die richtige Lösung.",
         [{"title": "Bedienungsanleitung", "text": BROT}], LESEN_5, 4),
    ]
    return [
        base(L, "kompetenz", 1, "Einführung: B1 18. Unterricht", source="vizu", page=338, competency="EINFUEHRUNG", html=EINFUEHRUNG_HTML),
        base(L, "frage", 1, "Frage des Themas: Welche Kunst und Kultur interessiert Sie?", page=339,
             prompt="Welche Art von Kunst und Kultur interessiert Sie am meisten und warum?", questions=["Malerei / Literatur", "Musik / Theater", "Film"],
             min_duration=30, max_duration=150),
        base(L, "grammatik", 1, "Grammatik: Verben mit Präpositionen", page="340-343",
             rules=[{"title": "Verben mit Präpositionen", "html": GRAMMAR_HTML}], exercises=GRAMMATIK_SETS,
             metadata={"note": "Lösungen von VIZU nach den Regeln im Buch."}),
        *[base(L, "lesen", n, title, page=page, instruction=instruction, passages=passages, questions=questions, max_score=score,
               metadata=key_meta("vizu", "Buch S. 347: Druckfehler im ersten Absatz korrigiert." if n == 3 else None))
          for n, title, page, instruction, passages, questions, score in lesen],
        _hoeren(1, "Hören Teil 1: Fünf kurze Texte", 352, "Sie hören fünf kurze Texte zweimal. Zu jedem Text lösen Sie zwei Aufgaben.", HOEREN_1),
        _hoeren(2, "Hören Teil 2: Führung durch Schloss Sanssouci", 353,
                "Sie nehmen an einer Führung durch das Schloss Sanssouci in der Nähe von Berlin teil (einmal).", HOEREN_2),
        _hoeren(3, "Hören Teil 3: Gespräch über Sommersprachreisen", 354, "Freunde sprechen über Sommersprachreisen. Richtig oder falsch?", HOEREN_3),
        _hoeren(4, "Hören Teil 4: Diskussion — Erwartungen an den Beruf", 355, "Sie hören die Diskussion zweimal. Wer sagt was?", HOEREN_4),
        base(L, "schreiben", 1, "Schreiben Teil 1: E-Mail — Auswandern in die USA", page=356, task_type="email",
             prompt="Ein guter Freund / Eine gute Freundin, seit einem Jahr arbeitslos, überlegt in die USA auszuwandern und bittet Sie um Rat, weil Sie "
                    "ein paar Jahre dort gelebt haben. Schreiben Sie eine E-Mail (circa 80 Wörter):\n- Beschreiben Sie: Wie war Ihr Leben in den USA?\n"
                    "- Begründen Sie: Warum muss Ihr Freund / Ihre Freundin gut Englisch sprechen können?\n- Machen Sie einen Vorschlag, wie er / sie "
                    "die Englischkenntnisse verbessern könnte.\nAchten Sie auf Anrede, Einleitung, Reihenfolge und Schluss.",
             audience="Freund / Freundin (informell)", min_words=60, max_words=130, time_limit=20),
        base(L, "schreiben", 2, "Schreiben Teil 2: Gästebuch — Ohne Computerkenntnisse", page=357, task_type="opinion",
             prompt="Heinrich schrieb: „Nun gut, diese Menschen werden zum Beispiel nicht so einen Beitrag schreiben können, den jeder andere im Netz "
                    "lesen kann, aber das ist nicht das Ende. Es gibt sicher – noch – viele Berufe und Lebensbereiche, wo man auch ohne Computer ein "
                    "voller Mensch ist.“\n\nSchreiben Sie Ihre Meinung (circa 80 Wörter) zu der Frage: Haben Menschen ohne Computerkenntnisse überhaupt "
                    "noch eine Chance im Leben?", audience="Online-Gästebuch", min_words=60, max_words=150, time_limit=25),
        base(L, "schreiben", 3, "Schreiben Teil 3: Formelle E-Mail — Semesterarbeit", page=358, task_type="email",
             prompt="In der nächsten Woche sollten Sie eine Semesterarbeit zum Thema „Globalisierung und Multikulturalität“ bei Prof. Miller abgeben, "
                    "aber Sie schaffen es nicht. Schreiben Sie an Prof. Miller: Entschuldigen Sie sich höflich und erklären Sie, warum Sie nicht "
                    "rechtzeitig fertig werden können (circa 40 Wörter). Vergessen Sie nicht die Anrede und die Grußformel.",
             audience="Prof. Miller (formell)", min_words=30, max_words=80, time_limit=15),
        base(L, "sprechen", 1, "Sprechen Teil 1: Gemeinsam planen — Eine Mediothek", page=359, topic="Eine Mediothek für die Schule",
             prompt="An Ihrer Schule ist eine Mediothek geplant: ein Raum, in dem die Schüler mithilfe moderner Medien allein lernen können. Besprechen "
                    "Sie gemeinsam: Eigener Raum oder Teil der Schulbibliothek? Platz für wie viele Schüler? Einrichtung und technische Ausstattung "
                    "(Rechner, Internetanschluss, Möbel)? Öffnungszeiten?", questions=["Raum", "Plätze", "Ausstattung", "Öffnungszeiten"],
             response_type="dialog", min_duration=90, max_duration=180, speech_goal="Vorschläge machen, reagieren, gemeinsam entscheiden."),
        base(L, "sprechen", 2, "Sprechen Teil 2: Präsentation — Die Familien werden immer kleiner", page=360, topic="„Haben Sie Kinder?“",
             prompt=_folien("Haben Sie Kinder?", "Die Familien werden immer kleiner.", "die Entwicklung der Familie"),
             questions=["Thema", "Erfahrungen", "Heimatland", "Vor- und Nachteile", "Abschluss"], response_type="monolog", preparation_time=300,
             min_duration=120, max_duration=180, speech_goal="Präsentation mit fünf Folien."),
        base(L, "wortschatz", 1, "Wortschatz: Kunst und Kultur — 16 Wörter", page=361, words=WORDS, exercises=vocab_match_sets(WORDS),
             auto_practice=False, metadata={"note": "„Der Brandenburger Tor“ im Buch korrigiert: das Brandenburger Tor. Usbekisch von VIZU."}),
        base(L, "schreiben", 6, "Wortschatz-Aufgabe: 5 Wörter — eigene Sätze", page=361, task_type="other",
             prompt="Wählen Sie 5 Wörter aus der Liste und schreiben Sie je einen eigenen Satz zum Thema „Kunst und Kultur“.\n\n"
                    + "\n".join(f"{i}. {a} {w}" for i, (a, w, _, _) in enumerate(_WORTE, start=1)),
             min_words=30, max_words=200, time_limit=15),
        base(L, "uebungen", 1, "Übungen: B1 18. Unterricht", source="vizu", exercises=UEBUNGEN),
        base(L, "yakuniy", 1, "Abschlusstest: B1 18. Unterricht", source="vizu",
             instruction="Abschlusstest zu Verben mit Präpositionen, Lesen und Wortschatz.", questions=ABSCHLUSSTEST),
        base(L, "kompetenz", 2, "Zusammenfassung: B1 18. Unterricht", source="vizu", competency="ZUSAMMENFASSUNG", html=ZUSAMMENFASSUNG_HTML),
    ]
