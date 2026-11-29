"""B1 17. Unterricht — Schule und Studium — Grammatik: Plusquamperfekt (book pp. 315-337).

Book: title p.315, Frage des Themas p.316, Plusquamperfekt p.317, Aufgabe 1 (hatte / war + Partizip II) p.318, Aufgabe 2 (nachdem) p.319,
Lesen Teil 1 (Gregors Blog) p.320-321, Teil 2 (Erfolgsgeschichte des Handys) p.322, Teil 3 (Bücher, Anzeigen A-J, F = example) p.323-324,
Teil 4 (Leserbriefe: Frauen und Familie) p.325, Teil 5 (Schwimmbad-Ordnung) p.326, Hören Teil 1-4 p.327-330 (no audio in the source),
Schreiben Teil 1-3 p.331-333, Sprechen Teil 1 p.334, Teil 2 p.335-336, Wortschatz p.337.

Book defects: p.317 "Vergangenfelt" -> Vergangenheit; p.325 prints the readers' letters only in part ("…"), the box numbered 20 is the
example (Rebekka) and Mayra has no letter -> Mayra is left out, and so are Tim and Samuel, whose printed fragments give no answer."""

from . import anzeigen, base, exercise, gap, intro_html, key_meta, mc, mc_pending, order, summary_html, tf, vocab_match_sets

L = 17
LESSON_TITLE = "Schule und Studium"
LESSON_DESCRIPTION = "Thema: Schule und Studium · Grammatik: Plusquamperfekt"
AUDIO: dict = {}

EINFUEHRUNG_HTML = intro_html(
    17, "Schule und Studium", "Plusquamperfekt",
    ["Plusquamperfekt: hatte / war + Partizip II — boshqa o'tgan voqeadan oldin bo'lgan harakat;",
     "nachdem, als, bevor, ehe bilan voqealar ketma-ketligini aytish;", "maktab va universitet so'zlari."],
    ["maktab yoki o'qish tajribangiz haqida gapirasiz;", "blog, maqola, kitob e'lonlari, o'quvchi xatlari va qoidalarni o'qiysiz;",
     "to'rt qismli Hören topshiriqlarini bajarasiz;", "taklif, fikr va rasmiy uzr xati yozasiz;", "tadbirni birga rejalashtirasiz va taqdimot qilasiz."])

ZUSAMMENFASSUNG_HTML = summary_html(17, [
    "<strong>Plusquamperfekt</strong> = hatte / war + Partizip II: „Ich hatte bereits gegessen, als er kam.“",
    "<strong>sein</strong> bei Verben der Bewegung und Zustandsänderung: Ich war gegangen.",
    "<strong>nachdem</strong>: Nebensatz im Plusquamperfekt, Hauptsatz im Präteritum.",
    "<strong>Schule und Studium:</strong> das Fach, der Stundenplan, das Zeugnis, die Vorlesung, die Bewerbung, das Stipendium.",
])

GRAMMAR_HTML = (
    "<h3>Plusquamperfekt</h3><p>Das Plusquamperfekt beschreibt eine Handlung, die vor einer anderen vergangenen Handlung stattgefunden hat. Es "
    "zeigt also die „Vergangenheit der Vergangenheit“.</p>"
    "<h4>Bildung: hatte / war + Partizip II</h4><table><thead><tr><th>mit haben (die meisten Verben)</th>"
    "<th>mit sein (Verben der Bewegung und Zustandsänderung)</th></tr></thead><tbody><tr><td>ich hatte gemacht</td><td>ich war gegangen</td></tr>"
    "</tbody></table>"
    "<h4>Verwendung</h4><ul><li>Eine Handlung, die vor einer anderen Vergangenheit stattfand.</li>"
    "<li>Oft mit Zeitangaben wie: nachdem, als, bevor, ehe, bis, schon …, als, zu der Zeit, als, vorher.</li>"
    "<li>In Erzählungen, Berichten, Geschichten.</li><li>Bei indirekter Rede in der Vergangenheit.</li></ul>"
    "<h4>Beispiele mit haben</h4><ul><li>Ich hatte den Zug schon verpasst, als du am Bahnhof ankamst.</li>"
    "<li>Sie hatte das Geschenk vorher gekauft.</li><li>Er hatte die Hausaufgaben nicht gemacht.</li></ul>"
    "<h4>Beispiele mit sein</h4><ul><li>Ich war schon gereist, bevor du dort ankamst.</li>"
    "<li>Sie war nach Hause gegangen, als es zu regnen begann.</li><li>Wir waren schon dort gewesen, als sie kamen.</li></ul>"
    "<p><strong>Merke:</strong> hatte / war werden wie im Präteritum konjugiert (hatte, hattest, war, warst …). "
    "Ich hatte bereits gegessen, als er kam.</p>"
)


def _two(n: int, sentence: str, aux: str, participle: str, verb: str) -> dict:
    text = sentence.replace("___", "[[1]]", 1).replace("___", "[[2]]", 1)
    return gap(f"{n}. Setzen Sie „{verb}“ ins Plusquamperfekt.", text, {"1": [aux], "2": [participle]}, explanation=f"{aux} … {participle}")


def _one(n: int, sentence: str, answer: str, verb: str) -> dict:
    return gap(f"{n}. Setzen Sie „{verb}“ ins Plusquamperfekt.", sentence.replace("___", "[[1]]", 1), {"1": [answer]}, explanation=answer)


AUFGABE_1 = [
    _two(1, "Als ich am Bahnhof ankam, ___ der Zug schon ___.", "war", "abgefahren", "abfahren"),
    _one(2, "Nachdem sie ihre Hausaufgaben ___, durfte sie fernsehen.", "gemacht hatte", "machen"),
    _one(3, "Er war müde, weil er in der Nacht nicht gut ___.", "geschlafen hatte", "schlafen"),
    _one(4, "Wir konnten nicht ins Kino gehen, weil wir die Eintrittskarten nicht ___.", "gekauft hatten", "kaufen"),
    _one(5, "Nachdem der Lehrer die Regel ___, machten die Schüler eine Übung.", "erklärt hatte", "erklären"),
    _two(6, "Als wir im Restaurant ankamen, ___ unsere Freunde schon ___.", "hatten", "bestellt", "bestellen"),
    _one(7, "Sie konnte die Prüfung nicht bestehen, weil sie nicht genug ___.", "gelernt hatte", "lernen"),
    _one(8, "Nachdem ich das Buch ___, gab ich es meinem Bruder.", "gelesen hatte", "lesen"),
    _two(9, "Als der Unterricht begann, ___ einige Schüler noch nicht ___.", "waren", "gekommen", "kommen"),
    _one(10, "Er fand sein Handy nicht, weil er es zu Hause ___.", "vergessen hatte", "vergessen"),
    _one(11, "Nachdem wir die Stadt ___, fuhren wir zum Hotel.", "besichtigt hatten", "besichtigen"),
    _one(12, "Sie war glücklich, weil sie die Prüfung ___.", "bestanden hatte", "bestehen"),
    _two(13, "Als ich ihn anrief, ___ er bereits ___.", "war", "eingeschlafen", "einschlafen"),
    _one(14, "Wir hatten Hunger, weil wir den ganzen Tag nichts ___.", "gegessen hatten", "essen"),
    _one(15, "Nachdem der Film ___, gingen wir nach Hause.", "geendet hatte", "enden"),
    _two(16, "Als die Polizei eintraf, ___ der Dieb bereits ___.", "war", "geflohen", "fliehen"),
]


def _nachdem(n: int, first: str, then: str, sentence: str, answer: str) -> dict:
    return gap(f"{n}. {first} Danach {then}", sentence.replace("___", "[[1]]", 1), {"1": [answer]}, explanation=sentence.replace("___", answer))


AUFGABE_2 = [
    _nachdem(1, "Anna frühstückte.", "fuhr sie zur Universität.", "Nachdem Anna ___, fuhr sie zur Universität.", "gefrühstückt hatte"),
    _nachdem(2, "Wir kauften Fahrkarten.", "stiegen wir in den Zug.", "Nachdem wir Fahrkarten ___, stiegen wir in den Zug.", "gekauft hatten"),
    _nachdem(3, "Er beendete seine Arbeit.", "ging er nach Hause.", "Nachdem er seine Arbeit ___, ging er nach Hause.", "beendet hatte"),
    _nachdem(4, "Die Schüler wiederholten die Grammatik.", "schrieben sie den Test.",
             "Nachdem die Schüler die Grammatik ___, schrieben sie den Test.", "wiederholt hatten"),
    _nachdem(5, "Ich reservierte einen Tisch.", "rief ich meine Freunde an.", "Nachdem ich einen Tisch ___, rief ich meine Freunde an.",
             "reserviert hatte"),
    _nachdem(6, "Sie packte ihren Koffer.", "fuhr sie zum Flughafen.", "Nachdem sie ihren Koffer ___, fuhr sie zum Flughafen.", "gepackt hatte"),
    _nachdem(7, "Der Arzt untersuchte den Patienten.", "verschrieb er Medikamente.",
             "Nachdem der Arzt den Patienten ___, verschrieb er Medikamente.", "untersucht hatte"),
    _nachdem(8, "Wir besichtigten das Museum.", "gingen wir ins Café.", "Nachdem wir das Museum ___, gingen wir ins Café.", "besichtigt hatten"),
    _nachdem(9, "Peter las den Brief.", "beantwortete er ihn.", "Nachdem Peter den Brief ___, beantwortete er ihn.", "gelesen hatte"),
    _nachdem(10, "Die Gäste kamen an.", "begann die Feier.", "Nachdem die Gäste ___, begann die Feier.", "angekommen waren"),
    _nachdem(11, "Sie sparte genug Geld.", "kaufte sie einen Laptop.", "Nachdem sie genug Geld ___, kaufte sie einen Laptop.", "gespart hatte"),
    _nachdem(12, "Der Mechaniker reparierte das Auto.", "konnten wir weiterfahren.",
             "Nachdem der Mechaniker das Auto ___, konnten wir weiterfahren.", "repariert hatte"),
    _nachdem(13, "Ich lud die Datei herunter.", "öffnete ich sie.", "Nachdem ich die Datei ___, öffnete ich sie.", "heruntergeladen hatte"),
    _nachdem(14, "Die Mannschaft gewann das Spiel.", "feierte sie den Sieg.", "Nachdem die Mannschaft das Spiel ___, feierte sie den Sieg.",
             "gewonnen hatte"),
    _nachdem(15, "Er lernte Deutsch.", "bewarb er sich um einen Studienplatz.",
             "Nachdem er Deutsch ___, bewarb er sich um einen Studienplatz.", "gelernt hatte"),
    _nachdem(16, "Wir buchten das Hotel.", "planten wir die Reise.", "Nachdem wir das Hotel ___, planten wir die Reise.", "gebucht hatten"),
]
GRAMMATIK_SETS = [
    exercise("Aufgabe 1: Plusquamperfekt", AUFGABE_1, "Setzen Sie das Verb ins Plusquamperfekt: hatte / war + Partizip II (Buch S. 318)."),
    exercise("Aufgabe 2: Sätze mit „nachdem“", AUFGABE_2, "Verbinden Sie die Sätze mit „nachdem“ (Buch S. 319)."),
]

# ---------- Lesen ----------
BLOG = (
    "Gregors Blog — Montag, den 4. Dezember\n"
    "Letzte Woche Donnerstag bekam ich abends einen Anruf von der Sekretärin meiner alten Firma. Es gäbe dort eine interessante Aufgabe für mich und ob "
    "ich nicht Lust hätte, mich beim neuen Chef vorzustellen. Der frühere Chef, mit dem ich immer Ärger gehabt hatte, sei voriges Jahr gegangen, der neue "
    "sei ganz nett.\n"
    "Das hat mich natürlich neugierig gemacht. Bin nun schon fast sechs Jahre bei „Linguarama“ und mit der Zeit wird auch die interessanteste Aufgabe "
    "zur Routine. Ein Wechsel könnte mir gut tun, vielleicht war das die Chance dazu.\n"
    "Freitag nach der Arbeit saß ich dem neuen Chef vom „Sprach-Studio“ gegenüber. Er erklärte mir genau, was meine neue Arbeit wäre: Gruppen von jungen "
    "Leuten auf das Studium an der Uni vorzubereiten, und zwar nicht nur sprachlich, sondern auch kulturell. Ein Angebot, wo man nicht „nein“ sagen kann. "
    "Die Bezahlung wäre auch nicht schlecht, etwas mehr, als ich jetzt verdiene, und ich hätte das Wochenende frei.\n"
    "Heute dann das Gespräch mit meinem jetzigen Arbeitgeber. Wir mögen einander sehr, so hat er mir freundlich zugehört und mir keine Steine in den Weg "
    "gelegt. Sobald meine Sommerkurse zu Ende sind, darf ich gehen. Leicht wird es für mich nicht sein, „Linguarama“ zu verlassen, ich habe dort als "
    "Deutschlehrer viel gelernt und meine Kolleg(inn)en waren teilweise sehr traurig. Das habe ich natürlich als ein ganz liebes Kompliment an mich "
    "empfunden.\n"
    "Das einzige Problem bei diesem Wechsel wird die Entfernung sein. Das „Sprach-Studio“ ist in Erlangen, wenn ich also meine Wohnung im Stadtzentrum von "
    "Nürnberg behalten will, muss ich jeden Tag eine Stunde U-Bahn fahren. Naja, meine jetzige Wohnung ist günstig für die Freizeit und teuer ist sie auch "
    "nicht, da werde ich wohl bis Ende des Jahres in Nürnberg bleiben.\n"
    "Ich verlasse meine Arbeit in Nürnberg mit einem weinenden und einem lachenden Auge, kann nur hoffen, dass ich es nicht bereuen werde. Aber einem "
    "Lehrer bieten sich solche Chancen, nämlich eine Tätigkeit, die das Gewohnte übersteigt, nicht oft. Dieser Wechsel wird meiner Karriere gut tun!\n"
    "Gregor")
LESEN_1 = [
    tf("1. Gregor findet seine jetzige Arbeit nicht mehr so interessant.", True, "„… mit der Zeit wird auch die interessanteste Aufgabe zur Routine.“"),
    tf("2. Im „Sprach-Studio“ wird Gregor Leute unterrichten, die dabei sind, ein Universitätsstudium zu beginnen.", True,
       "„Gruppen von jungen Leuten auf das Studium an der Uni vorzubereiten“"),
    tf("3. Gregor wird mehr verdienen, wenn er auch Samstag und Sonntag arbeitet.", False, "„… und ich hätte das Wochenende frei.“"),
    tf("4. Sein jetziger Chef ist über Gregors Weggang nicht traurig.", False, "„Wir mögen einander sehr …“"),
    tf("5. Gregors neuer Arbeitsort ist von seinem Wohnort relativ weit entfernt.", True, "„… jeden Tag eine Stunde U-Bahn fahren.“"),
    tf("6. Gregor hat starke Zweifel, ob dieser Schritt der richtige ist.", False, "„Dieser Wechsel wird meiner Karriere gut tun!“"),
]
HANDY = (
    "Die Erfolgsgeschichte des Handys\n"
    "Auf der Erde könnte es schon im kommenden Jahr so viele Mobiltelefone wie Menschen geben. Die Zahl der Handys wird dann voraussichtlich die Marke "
    "von sieben Milliarden erreichen, die Weltbevölkerung umfasst nach Schätzungen der UNO zurzeit 7,1 Milliarden Menschen.\n"
    "Das größte Wachstum bei der mobilen Kommunikation vollzieht sich in Asien, bereits jetzt entfällt mehr als die Hälfte der weltweiten "
    "Mobilfunkverträge auf diesen Erdteil. Allerdings zeichnet sich insgesamt eine Verlangsamung des Wachstums als Folge der zunehmenden Sättigung der "
    "Märkte ab: Bis Ende des Jahres wird die Marktabdeckung mit Mobiltelefonen global 96 Prozent ausmachen, in den Industrieländern bereits 128 Prozent "
    "und in den Entwicklungsländern 89 Prozent.\n"
    "Deutlich langsamer als erhofft wächst inzwischen der Zugang zum Internet. Bis Ende des Jahres werden voraussichtlich 39 Prozent der Weltbevölkerung "
    "– 2,7 Milliarden Menschen – im Netz sein. Dabei wird es große Unterschiede geben: In Europa wird mit einer Internetabdeckung von 75 Prozent "
    "gerechnet, in Afrika hingegen mit nur 16 Prozent. Im ersten Abschnitt des neuen Millenniums wurden zwar große Fortschritte gemacht, aber noch haben "
    "wir einen langen Weg vor uns. Denn zwei Drittel der Weltbevölkerung – rund 4,5 Milliarden Menschen – sind immer noch nicht online … und damit "
    "ausgeschlossen von der größten und wertvollsten Bibliothek der Welt.\n(aus dem Internet)")
LESEN_2 = [
    mc("7. In diesem Text geht es um …", ["die Möglichkeiten der neuen Handy-Generation.", "die Verbreitung von Mobilfunk und Internet.",
                                          "Mobiltelefone ohne Internetzugang."], "B"),
    mc("8. Anschluss ans Internet …", ["hat nur 16% der Menschheit.", "werden bald alle Menschen haben.",
                                       "hat drei Viertel der Bevölkerung Europas."], "C", "„In Europa … von 75 Prozent“"),
    mc("9. Die meisten Handys …", ["gibt es in den asiatischen Ländern.", "besitzen die Einwohner der Industrieländer.",
                                   "wird es in Zukunft in den Entwicklungsländern geben."], "A", "„mehr als die Hälfte … auf diesen Erdteil“"),
]
ANZEIGEN = "\n".join([
    "A — Mein Leben, die Liebe und der ganze Rest: Conni ist endlich fünfzehn geworden, aber sie fühlt sich kein bisschen anders. Das kann nicht sein! "
    "Ab heute hat sie genau ein Jahr Zeit, um den Unterschied herauszufinden – falls es einen gibt.",
    "B — Viel Energie mit wenig Kalorien: Kann ich wirklich schlemmen und dabei schlank werden? Wie das geht, zeigt Starkoch Alfons Schuhbeck in seinem "
    "neuen Buch. Beste, kalorienarme Lebensmittel, leichte, köstliche Rezepte, höchster Geschmack – ein neuer Weg zum Wohlfühlen.",
    "C — Ich geh Schulhof: Aushilfslehrer? Leichter Job, denkt Philipp Möller – bis zur ersten Stunde. Möllers Geschichten aus dem deutschen "
    "Bildungschaos sind brisant, berührend und urkomisch.",
    "D — Mein Lern-Spiel-Abenteuer: Erste Zahlen. Zusammen mit Freunden, Eltern und Großeltern erleben Emma und Leo die Welt der Zahlen in ihrem Alltag "
    "und lernen den spielerischen Umgang damit.",
    "E — Wie viel ist genug? Wachstum ist kein Selbstzweck, und die Wirtschaft soll den Menschen dienen. Wir sind viermal reicher als vor 100 Jahren und "
    "doch abhängig von einem System, in dem manche zu viel und viele nicht genug haben.",
    "F — (Beispiel) Das Dorf der Mörder: Ein grausamer Mord ereignet sich im Berliner Tierpark. Kommissar Karl Rubin vermutet, dass der Mord mit der "
    "Kindheit des Opfers in einem kleinen Dorf in Brandenburg zusammenhängt.",
    "G — Heiraten und entspannt bleiben: Wie lädt man ein und vor allem wen? Wer sitzt wo, wie sieht die Dekoration aus? Humorvoller Ratgeber mit vielen "
    "Tipps und Tricks.",
    "H — Er ist wieder da! Sommer 2011: Adolf Hitler erwacht auf einem leeren Grundstück in Berlin-Mitte – 66 Jahre nach seinem vermeintlichen Ende – "
    "und startet eine neue Karriere.",
    "I — Was wir sind und was wir sein könnten: Das Burnout-Syndrom ist die Krankheit unserer Zeit. Man wandert von Krise zu Krise, man funktioniert, "
    "aber man lebt nicht mehr. Schluss damit!",
    "J — Die verlorenen Spuren: England, 1941: Während einer Familienfeier am Flussufer beobachtet der junge Laurel, wie ein Fremder das Grundstück "
    "betritt und seine Mutter aufsucht.",
])
LESEN_3 = [anzeigen("Welche Anzeige passt zu welcher Situation? (Jede Anzeige nur einmal; F ist das Beispiel; „0“ = keine passt.)", [
    "Andreas mag witzige Bücher, wo Unerwartetes passiert.", "Christiane S. möchte ihrer Nichte zu ihrem 15. Geburtstag etwas Passendes schenken.",
    "Nathan fühlt sich lustlos und kraftlos, ist mit seinem Leben unzufrieden.", "Gertrud liest gern Biographien bekannter Persönlichkeiten.",
    "Jörg möchte abnehmen ohne auf Sachen zu verzichten, die gut schmecken.", "Daphne M. möchte die Hochzeit ihrer Tochter perfekt planen.",
    "Gerd sucht ein schönes Buchgeschenk für seinen Vater, der pensionierter Grundschullehrer ist."], "ABCDEFGHIJ",
    ["H", "A", "I", "0", "B", "G", "C"])]
BRIEFE = "\n".join([
    "In einer deutschen Zeitung: Sollten sich Frauen – bei entsprechender finanzieller Unterstützung durch den Staat – wieder mehr um die Familie und die "
    "Kindererziehung kümmern?",
    "Beispiel — Rebekka, 35, Nürnberg: Da machen es sich Männer mit solchen Vorschlägen zu bequem. … dass die damalige Gesellschaftsstruktur effizienter "
    "war.",
    "22 — Ingo, 58, Halle: Die Arbeit zu Hause ist für die Gesellschaft die wichtigste Arbeit überhaupt … mal zur Rente führen.",
    "23 — Cora, 42, Dresden: Es ist nicht Aufgabe des Staates zu bestimmen … führt zu keinem befriedigenden Ergebnis.",
    "24 — Fiona, 36, Leipzig: Diese Position ist absurd … und mehr Verantwortung auf Seiten der Väter.",
    "25 — Hennes, 50, Magdeburg: Frauen sind von Natur aus dafür geschaffen … zu Hause und bei den Kindern zu bleiben.",
])
LESEN_4 = [mc(f"{n}. {name}: Ist die Person dafür, dass sich Frauen wieder mehr um die Familie kümmern sollten?", ["Ja", "Nein"], k)
           for n, name, k in [(22, "Ingo", "A"), (23, "Cora", "B"), (24, "Fiona", "B"), (25, "Hennes", "A")]]
ORDNUNG = "\n".join([
    "Schwimmbad-Ordnung",
    "• Das Schwimmbad ist werktags von 09:00 bis 20:00 Uhr und an Wochenenden von 10:00 bis 20:30 Uhr geöffnet. Bei Schlechtwetter sowie bei "
    "Reinigungsarbeiten kann der Betrieb eingeschränkt oder ganz eingestellt werden.",
    "• Es gibt Eintritt mit Dauerkarte (gültig für ein Halbjahr) bzw. Einzelkarte (für einen Besuch). Für den Erwerb einer Dauerkarte sind "
    "Personalausweis und zwei Passbilder vorzulegen. Es gibt drei Preiskategorien: Schüler, Erwachsene und Familien.",
    "• Kinder unter 10 Jahren müssen in Begleitung einer Person – Mindestalter 14 Jahre – in Badebekleidung sein. Kinder unter 6 Jahren dürfen nur in "
    "Begleitung schwimmen.",
    "• Schwimmen ist nur in Schwimmbekleidung erlaubt. Es ist Pflicht, vor dem Schwimmen zu duschen sowie durch die Fußwaschanlage zu laufen.",
    "• Das Springen ins Schwimmbecken geschieht auf eigene Verantwortung und Gefahr. Für Unfälle, die durch eigenes oder Verschulden Dritter verursacht "
    "werden, haftet das Schwimmbad nicht.",
    "• Das Schwimmbad trägt keine Verantwortung für gestohlene oder verlorene Gegenstände oder Kleider. Fundsachen sind an der Kasse abzugeben.",
    "• Es ist verboten: a) Hunde oder andere Haustiere in den Schwimmbadbereich mitzubringen, b) der Verzehr von Lebensmitteln jeglicher Art außerhalb "
    "des Kantinenbereichs, c) das Mitbringen von Gläsern und Glasflaschen, d) das Rauchen und e) der Genuss von Alkohol.",
])
LESEN_5 = [
    mc("27. Im Schwimmbad …", ["sind außer Hunden keine Haustiere erlaubt.", "darf man nur in der Kantine rauchen.",
                               "ist der Konsum alkoholischer Getränke verboten."], "C"),
    mc("28. Kinder unter 6 …", ["dürfen nicht allein ins Wasser.", "müssen vor dem Schwimmen die Hände waschen.",
                                "dürfen auch ohne Badeanzug schwimmen."], "A", "„… dürfen nur in Begleitung schwimmen.“"),
    mc("29. Die Schwimmbadbenutzer …", ["müssen ihre Sachen an der Kasse abgeben.", "sind gegen Verletzungen versichert.",
                                        "tragen beim Springen das volle Risiko."], "C", "„auf eigene Verantwortung und Gefahr“"),
    mc("30. Eine Dauerkarte …", ["erhalten nur Familien.", "hat eine Gültigkeit von sechs Monaten.",
                                 "ist erforderlich, wenn man keinen Ausweis hat."], "B", "„gültig für ein Halbjahr“"),
]

# ---------- Hören (no audio in the source) ----------
_H1 = [
    (("Im Herbst sind die Voraussetzungen zum Fotografieren ideal.", None),
     ("Am schönsten ist Wandern …", ["wenn man Gesellschaft hat.", "in der Stadtmitte.", "auf leerem Magen."])),
    (("Frau Schurkel sucht ihren Koffer.", None),
     ("Der Koffer …", ["ist dunkelblau.", "wurde im Zug vergessen.", "bleibt nur zwei Wochen im Fundbüro."])),
    (("Die Produktion von Gemüse geht in der Schweiz zurück.", None),
     ("Am meisten gekauft wurden letztes Jahr …", ["Karotten.", "Tomaten.", "Zwiebeln."])),
    (("Nach Viola ist nun auch Marco arbeitslos geworden.", None),
     ("Marco muss nun …", ["mit seinem Chef sprechen.", "einen Kredit aufnehmen.", "möglichst bald was finden."])),
    (("Man hört Verhaltensregeln für die Konzertbesucher.", None),
     ("Die Konzertbesucher …", ["dürfen nicht rauchen.", "dürfen das Sicherheitspersonal nicht stören.", "müssen einen Abstand zur Bühne halten."])),
]
HOEREN_1 = [q for t, ((s, _), (frage, opts)) in enumerate(_H1, start=1)
            for q in (tf(f"Text {t} — {2 * t - 1}. {s}", None), mc_pending(f"Text {t} — {2 * t}. {frage}", opts))]
HOEREN_2 = [
    mc_pending("11. Viele Deutsche schaffen sich noch kein Erdgasauto an, …", [
        "weil Erdgasautos nicht so sicher wie Benzinautos sind.", "weil Erdgasautos noch relativ teuer sind.",
        "weil in Deutschland keine Erdgasautos produziert werden."]),
    mc_pending("12. Wer heute ein Erdgasauto kauft, …", ["steigt später auf ein Diesel-Auto um.", "spart viel beim Tanken.",
                                                         "zahlt deutlich höhere Steuern."]),
    mc_pending("13. Zurzeit …", ["sind Erdgasautos ebenso umweltfreundlich wie Benzinautos.", "werden monatlich über 3000 Erdgasautos verkauft.",
                                 "gibt es nur wenige Modelle mit Erdgasmotor."]),
    mc_pending("14. Das Positive an Elektroautos ist, …", ["dass sie lautlos fahren.", "dass sie nicht mehr Abgase als Benzinautos produzieren.",
                                                           "dass sie auch sehr lange Strecken fahren können."]),
    mc_pending("15. Hybridautos …", ["brauchen keine Batterie für den Elektromotor.", "können auch mit Erdgas fahren.",
                                     "nutzen die Vorteile des Benzin- und des Elektromotors."]),
]
HOEREN_3 = [tf(f"{n}. {s}", None) for n, s in enumerate([
    "Michaela besucht das Ikebana-Seminar im Rahmen ihres Studiums.", "Allein frische Blumen reichen für die Arbeit beim Ikebana nicht aus.",
    "Beim Ikebana gelten die gleichen Regeln wie beim Dekorieren mit Blumen.",
    "Am Ende des Seminars nimmt man seine Blumen-Figur mit nach Hause.", "Frische Blumen und andere Materialien zahlt man extra.",
    "Mit Ikebana kann man sich nur in bestimmten Jahreszeiten beschäftigen.", "Für den Probe-Unterricht muss Paul zehn Euro zahlen."], start=16)]
HOEREN_4 = [mc_pending(f"{n}. Wer sagt das? „{s}“", ["Moderatorin", "Sascha Rentsch", "Sonja Sturm"]) for n, s in enumerate([
    "Was Flugangst genau ist, lässt sich nur schwer sagen.", "Mit keinem anderen Verkehrsmittel fährt man sicherer als mit dem Flugzeug.",
    "Wer unter Flugangst leidet, soll es schon vor dem Start dem Flugpersonal mitteilen.",
    "Solange der Flug dauert, sollte man versuchen, auf andere Gedanken zu kommen.",
    "Starke Medikamente gegen Flugangst sollte man nicht nehmen.", "Beim Fliegen sollte man am liebsten keinen Alkohol trinken.",
    "Das Training gegen Flugangst muss nicht in der Luft stattfinden.", "Am Ende einer Flugreise fühlt man sich nicht müde."], start=23)]

# ---------- Wortschatz ----------
_WORTE = [
    ("die", "Schule", "maktab", "Ich gehe jeden Tag in die Schule."), ("die", "Klasse", "sinf", "Ich bin in der 10. Klasse."),
    ("der", "Lehrer", "o'qituvchi (ayol: die Lehrerin)", "Unsere Lehrerin ist sehr freundlich."),
    ("das", "Fach", "fan", "Mein Lieblingsfach ist Deutsch."),
    ("der", "Stundenplan", "dars jadvali", "Wir haben heute einen vollen Stundenplan."),
    ("die", "Hausaufgabe", "uy vazifasi", "Ich muss noch meine Hausaufgaben machen."),
    ("die", "Prüfung", "imtihon", "Nächste Woche habe ich eine wichtige Prüfung."),
    ("das", "Zeugnis", "shahodatnoma, tabel", "Ich habe ein gutes Zeugnis bekommen."),
    ("die", "Universität", "universitet (qisqa: die Uni)", "Ich studiere an der Universität in Berlin."),
    ("das", "Studium", "oliy ta'lim, o'qish", "Mein Studium dauert vier Jahre."),
    ("der", "Student", "talaba (ayol: die Studentin)", "Ich bin Student und studiere Informatik."),
    ("die", "Vorlesung", "ma'ruza", "Die Vorlesung beginnt um 10 Uhr."),
    ("das", "Seminar", "seminar", "Im Seminar diskutieren wir über aktuelle Themen."),
    ("die", "Bibliothek", "kutubxona", "Ich lerne oft in der Bibliothek."),
    ("die", "Bewerbung", "ariza (hujjat topshirish)", "Ich schreibe eine Bewerbung für ein Stipendium."),
    ("das", "Stipendium", "stipendiya", "Ich möchte ein Stipendium bekommen."),
]
WORDS = [{"word": w, "article": a, "translation": u, "example": e, "group": "Schule und Studium"} for a, w, u, e in _WORTE]

UEBUNGEN = [
    exercise("Sätze im Plusquamperfekt bauen", [
        order("Sie hatte das Geschenk vorher gekauft", also=["Das Geschenk hatte sie vorher gekauft"],
              tokens=["Sie", "hatte", "das Geschenk", "vorher", "gekauft"]),
        order("Er hatte die Hausaufgaben nicht gemacht", tokens=["Er", "hatte", "die Hausaufgaben", "nicht", "gemacht"]),
        order("Sie war nach Hause gegangen, als es zu regnen begann",
              tokens=["Sie", "war", "nach Hause", "gegangen,", "als", "es", "zu regnen", "begann"]),
        order("Wir waren schon dort gewesen, als sie kamen", tokens=["Wir", "waren", "schon", "dort", "gewesen,", "als", "sie", "kamen"]),
    ], "Bringen Sie die Satzteile in die richtige Reihenfolge (Beispiele aus dem Buch, S. 317).", source="vizu"),
]
ABSCHLUSSTEST = [
    mc("Wie bildet man das Plusquamperfekt?", ["hatte / war + Partizip II", "habe / bin + Partizip II", "werde + Infinitiv"], "A"),
    mc("Welche Verben bilden das Plusquamperfekt mit „sein“?", ["Verben der Bewegung und Zustandsänderung", "alle Verben", "nur Modalverben"], "A"),
    mc("Als ich ankam, ___ der Zug schon abgefahren.", ["war", "hatte", "ist"], "A"),
    mc("Nachdem er die Prüfung bestanden ___, feierte er.", ["hatte", "war", "hat"], "A"),
    mc("Nachdem die Gäste angekommen ___, begann die Feier.", ["waren", "hatten", "sind"], "A"),
    order("Ich hatte bereits gegessen, als er kam", tokens=["Ich", "hatte", "bereits", "gegessen,", "als", "er", "kam"]),
    mc("Wie heißt Gregors neuer Arbeitgeber?", ["Sprach-Studio", "Linguarama", "Werkstatt Deutsch"], "A", "Lesen Teil 1."),
    mc("Wie lange gilt eine Dauerkarte im Schwimmbad?", ["ein halbes Jahr", "ein Jahr", "einen Monat"], "A", "Lesen Teil 5."),
    mc("„das Zeugnis“ bedeutet auf Usbekisch …", ["shahodatnoma, tabel", "dars jadvali", "ariza"], "A"),
    mc("„die Vorlesung“ bedeutet …", ["ma'ruza", "kutubxona", "uy vazifasi"], "A"),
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
        (1, "Lesen Teil 1: Gregors Blog", "320-321", "Lesen Sie den Text. Richtig oder Falsch?", [{"title": "Gregors Blog", "text": BLOG}],
         LESEN_1, 6),
        (2, "Lesen Teil 2: Die Erfolgsgeschichte des Handys", 322, "Wählen Sie bei jeder Aufgabe die richtige Lösung a, b oder c.",
         [{"title": "Die Erfolgsgeschichte des Handys", "text": HANDY}], LESEN_2, 3),
        (3, "Lesen Teil 3: Bücher", "323-324", "Welche Anzeige passt? Für eine Situation gibt es keine passende Anzeige (0).",
         [{"title": "Anzeigen A–J", "text": ANZEIGEN}], LESEN_3, 7),
        (4, "Lesen Teil 4: Frauen und Familie", 325, "Ist die Person dafür, dass sich Frauen wieder mehr um die Familie kümmern sollten?",
         [{"title": "Leserbriefe", "text": BRIEFE}], LESEN_4, 4),
        (5, "Lesen Teil 5: Schwimmbad-Ordnung", 326, "Lesen Sie die Besucherordnung und wählen Sie die richtige Lösung.",
         [{"title": "Schwimmbad-Ordnung", "text": ORDNUNG}], LESEN_5, 4),
    ]
    notes = {4: "Buch S. 325: Leserbriefe nur gekürzt gedruckt („…“); Mayra ohne Text, Tim und Samuel nicht eindeutig lösbar (weggelassen)."}
    return [
        base(L, "kompetenz", 1, "Einführung: B1 17. Unterricht", source="vizu", page=315, competency="EINFUEHRUNG", html=EINFUEHRUNG_HTML),
        base(L, "frage", 1, "Frage des Themas: Ihre Erfahrungen mit Schule oder Studium", page=316,
             prompt="Welche Erfahrungen haben Sie mit Schule oder Studium gemacht?", questions=["Schule", "Studium", "Ausbildung / Beruf"],
             min_duration=30, max_duration=150),
        base(L, "grammatik", 1, "Grammatik: Plusquamperfekt", page="317-319", rules=[{"title": "Plusquamperfekt", "html": GRAMMAR_HTML}],
             exercises=GRAMMATIK_SETS, metadata={"note": "Lösungen von VIZU nach den Regeln im Buch."}),
        *[base(L, "lesen", n, title, page=page, instruction=instruction, passages=passages, questions=questions, max_score=score,
               metadata=key_meta("vizu", notes.get(n)))
          for n, title, page, instruction, passages, questions, score in lesen],
        _hoeren(1, "Hören Teil 1: Fünf kurze Texte", 327, "Sie hören fünf kurze Texte zweimal. Zu jedem Text lösen Sie zwei Aufgaben.", HOEREN_1),
        _hoeren(2, "Hören Teil 2: Alternative Energieformen", 328,
                "Auf einer Ausstellung über alternative Energieformen hören Sie eine Präsentation (einmal).", HOEREN_2),
        _hoeren(3, "Hören Teil 3: Gespräch über Ikebana", 329,
                "Eine junge Frau spricht mit einem Freund über die japanische Blumenkunst Ikebana. Richtig oder falsch?", HOEREN_3),
        _hoeren(4, "Hören Teil 4: Diskussion — Angst vorm Fliegen", 330, "Sie hören die Diskussion zweimal. Wer sagt was?", HOEREN_4),
        base(L, "schreiben", 1, "Schreiben Teil 1: E-Mail — Der gemeinsame Kinobesuch", page=331, task_type="email",
             prompt="Zusammen mit Bekannten aus Ihrem Deutschkurs wollen Sie am kommenden Samstag in einer Sondervorstellung den Film „Das Leben der "
                    "Anderen“ sehen. Ein Kursteilnehmer / Eine Kursteilnehmerin hat jedoch nicht viel Lust zu kommen. Schreiben Sie eine E-Mail (circa 80 "
                    "Wörter):\n- Beschreiben Sie: Wie stellen Sie sich den gemeinsamen Kinobesuch vor?\n- Begründen Sie: Warum sollte Ihr Kurskamerad / "
                    "Ihre Kurskameradin unbedingt mitkommen?\n- Machen Sie einen Vorschlag, wann und wo Sie sich treffen könnten.\nAchten Sie auf Anrede, "
                    "Einleitung, Reihenfolge und Schluss.", audience="Kursteilnehmer / Kursteilnehmerin (informell)", min_words=60, max_words=130,
             time_limit=20),
        base(L, "schreiben", 2, "Schreiben Teil 2: Gästebuch — Freier Eintritt in Museen", page=332, task_type="opinion",
             prompt="Melanie schrieb: „Alle sollten freien Eintritt in Museen haben – in allen Ländern auf dieser Welt. Denn wenn zum Beispiel für den "
                    "Besuch einer Pinakothek zehn Euro oder mehr bezahlt werden müssen, werden es sich viele anders überlegen und nicht in den Genuss "
                    "von Kunst kommen.“\n\nSchreiben Sie nun Ihre Meinung (circa 80 Wörter).", audience="Online-Gästebuch", min_words=60,
             max_words=150, time_limit=25),
        base(L, "schreiben", 3, "Schreiben Teil 3: Formelle E-Mail — Lehrerkonferenz absagen", page=333, task_type="email",
             prompt="Sie sind Mathe-Lehrer und können, weil etwas Unerwartetes passiert ist, an der für übermorgen geplanten Lehrerkonferenz an Ihrer "
                    "Schule nicht teilnehmen. Schreiben Sie an die Schulleiterin, Frau Franke. Entschuldigen Sie sich höflich und berichten Sie, warum "
                    "(circa 40 Wörter). Vergessen Sie nicht die Anrede und die Grußformel.", audience="Frau Franke (formell)", min_words=30,
             max_words=80, time_limit=15),
        base(L, "sprechen", 1, "Sprechen Teil 1: Gemeinsam planen — Neue Mitglieder für einen Sportverein", page=334,
             topic="Neue Mitglieder für einen Sportverein",
             prompt="Ihr Sportverein will eine Informationsveranstaltung organisieren, um neue Mitglieder zu gewinnen. Das Geld ist knapp: Überlegen "
                    "Sie gemeinsam, wie die Veranstaltung ohne hohe Kosten mit großem Erfolg durchgeführt werden kann. Wann und wo (Vereinshaus, "
                    "Jugendzentrum)? Wie darauf aufmerksam machen (Facebook, Stadtteilzeitung)? Wie die Gäste informieren? Unterhaltung (Musik, Tanz)?",
             questions=["Wann und wo?", "Werbung", "Information", "Unterhaltung"], response_type="dialog", min_duration=90, max_duration=180,
             speech_goal="Vorschläge machen, reagieren, gemeinsam entscheiden."),
        base(L, "sprechen", 2, "Sprechen Teil 2: Präsentation — Lieber keinen Alkohol trinken?", page=335, topic="„Noch ein Bierchen?“",
             prompt=_folien("Noch ein Bierchen?", "Lieber keinen Alkohol trinken?", "das Alkohol-Problem"),
             questions=["Thema", "Erfahrungen", "Heimatland", "Vor- und Nachteile", "Abschluss"], response_type="monolog", preparation_time=300,
             min_duration=120, max_duration=180, speech_goal="Präsentation mit fünf Folien."),
        base(L, "sprechen", 3, "Sprechen Teil 2: Präsentation — Gemüse und Obst", page=336, topic="„Obst ist gesund!“",
             prompt=_folien("Obst ist gesund!", "Gemüse und Obst: nicht bloß gesund", "die Beliebtheit von Gemüse und Obst"),
             questions=["Thema", "Erfahrungen", "Heimatland", "Vor- und Nachteile", "Abschluss"], response_type="monolog", preparation_time=300,
             min_duration=120, max_duration=180, speech_goal="Präsentation mit fünf Folien."),
        base(L, "wortschatz", 1, "Wortschatz: Schule und Studium — 16 Wörter", page=337, words=WORDS, exercises=vocab_match_sets(WORDS),
             auto_practice=False, metadata={"note": "Usbekische Übersetzungen von VIZU."}),
        base(L, "schreiben", 6, "Wortschatz-Aufgabe: 5 Wörter — eigene Sätze", page=337, task_type="other",
             prompt="Wählen Sie 5 Wörter aus der Liste und schreiben Sie je einen eigenen Satz zum Thema „Schule und Studium“.\n\n"
                    + "\n".join(f"{i}. {a} {w}" for i, (a, w, _, _) in enumerate(_WORTE, start=1)),
             min_words=30, max_words=200, time_limit=15),
        base(L, "uebungen", 1, "Übungen: B1 17. Unterricht", source="vizu", exercises=UEBUNGEN),
        base(L, "yakuniy", 1, "Abschlusstest: B1 17. Unterricht", source="vizu",
             instruction="Abschlusstest zu Plusquamperfekt, Lesen und Wortschatz.", questions=ABSCHLUSSTEST),
        base(L, "kompetenz", 2, "Zusammenfassung: B1 17. Unterricht", source="vizu", competency="ZUSAMMENFASSUNG", html=ZUSAMMENFASSUNG_HTML),
    ]
