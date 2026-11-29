"""B1 16. Unterricht — Verkehr und Mobilität — Grammatik: Partizipien als Adjektive (book pp. 294-314, DOCX only).

Book: title p.294, Frage des Themas p.295, Partizip I / II p.296, Aufgaben 1-3 p.297-299, Lesen Teil 1 (E-Mail Feriencamp) p.300, Teil 2
(Pessimismus) p.301, Teil 3 (Vorträge, Anzeigen A-J, F = example) p.302-303, Teil 4 (Kontrolle des Fernsehens) p.304, Teil 5 (elektrische
Zahnbürste) p.305, Hören Teil 1-4 p.306-309 (no audio in the source), Schreiben Teil 1-3 p.310-312, Sprechen Teil 1 p.313, Wortschatz p.314.

Book defects: p.304 asks about "Leo" but prints no text by Leo, and the box numbered 20 is the example (Henning) -> Leo is left out;
p.314 "der Flugzeug" -> das Flugzeug. The book has no second Sprechen task: Sprechen 2 is VIZU's (source "vizu")."""

from . import anzeigen, base, exercise, gap, intro_html, key_meta, mc, mc_pending, order, summary_html, tf, vocab_match_sets

L = 16
LESSON_TITLE = "Verkehr und Mobilität"
LESSON_DESCRIPTION = "Thema: Verkehr und Mobilität · Grammatik: Partizipien als Adjektive"
AUDIO: dict = {}

EINFUEHRUNG_HTML = intro_html(
    16, "Verkehr und Mobilität", "Partizipien als Adjektive (Partizip I va II)",
    ["Partizip I = infinitiv + d (lachend): faol, bir vaqtda sodir bo'layotgan harakat;",
     "Partizip II (gekauft, geschrieben): tugallangan yoki majhul holat;", "ot oldida sifat qo'shimchasi qo'shiladi; transport so'zlari."],
    ["qaysi transport vositasidan nima uchun foydalanishingizni aytasiz;", "xat, maqola, e'lonlar, forum va qo'llanmani o'qiysiz;",
     "to'rt qismli Hören topshiriqlarini bajarasiz;", "taklif, fikr va rasmiy uzr xati yozasiz;", "bayramni birga rejalashtirasiz va taqdimot qilasiz."])

ZUSAMMENFASSUNG_HTML = summary_html(16, [
    "<strong>Partizip I</strong> = Infinitiv + d + Endung: das lachende Kind (das Kind lacht).",
    "<strong>Partizip II</strong> + Endung: die geschlossene Tür (die Tür ist geschlossen).",
    "Die Endung hängt von Artikel, Kasus, Genus und Numerus ab; nach sein / werden / bleiben steht keine Endung.",
    "<strong>Verkehr:</strong> die Bahn, die Haltestelle, die Ampel, der Stau, der Führerschein, die Fahrkarte, tanken.",
])

GRAMMAR_HTML = (
    "<h3>Partizipien als Adjektive</h3><p>Partizipien können wie Adjektive vor einem Nomen stehen. Sie beschreiben Personen oder Dinge und werden "
    "wie Adjektive dekliniert.</p>"
    "<h4>Bildung</h4><table><thead><tr><th>Partizip I = Infinitiv + d</th><th>Partizip II = Verbform</th></tr></thead><tbody>"
    "<tr><td>lachen → lachend: das lachende Kind</td><td>kaufen → gekauft: die gekaufte Jacke</td></tr>"
    "<tr><td>schlafen → schlafend: der schlafende Hund</td><td>reparieren → repariert: das reparierte Fahrrad</td></tr>"
    "<tr><td></td><td>schreiben → geschrieben: der geschriebene Brief</td></tr></tbody></table>"
    "<h4>Bedeutung</h4><ul><li>Partizip I: aktiv / gleichzeitig — das singende Mädchen (= Das Mädchen singt.)</li>"
    "<li>Partizip II: oft passiv oder abgeschlossen — die geschlossene Tür (= Die Tür ist geschlossen.)</li></ul>"
    "<h4>Struktur</h4><p>Artikel + dekliniertes Partizip + Nomen: ein lachendes Kind · der reparierte Computer · mit dem gelesenen Buch</p>"
    "<h4>Beispiele</h4><ul><li>Die wartenden Fahrgäste stehen am Bahnhof.</li><li>Ich lese einen spannenden Roman.</li>"
    "<li>Das frisch gebackene Brot riecht gut.</li><li>Die gestern gekaufte Tasche ist teuer.</li></ul>"
    "<p><strong>Merke:</strong> Partizipien vor dem Nomen bekommen eine Adjektivendung. Nach sein / werden / bleiben steht normalerweise keine: "
    "Die Tür ist geschlossen.</p>"
)


def _p(n: int, sentence: str, verb: str, answer: str) -> dict:
    return gap(f"{n}. Setzen Sie das Verb „{verb}“ als Partizip ein.", sentence.replace("___", "[[1]]", 1), {"1": [answer]}, explanation=answer)


PARTIZIP_I = [
    ("Der ___ Mann sitzt am Schreibtisch.", "arbeiten", "arbeitende"), ("Die ___ Frau wartet vor dem Büro.", "telefonieren", "telefonierende"),
    ("Das ___ Kind läuft durch den Park.", "spielen", "spielende"), ("Die ___ Studenten sitzen in der Bibliothek.", "diskutieren", "diskutierenden"),
    ("Ein ___ Hund steht vor der Tür.", "bellen", "bellender"), ("Die ___ Menschen stehen an der Bushaltestelle.", "warten", "wartenden"),
    ("Der ___ Zug erreicht den Bahnhof.", "fahren", "fahrende"), ("Die ___ Musik hilft mir beim Lernen.", "beruhigen", "beruhigende"),
    ("Wir hörten die ___ Vögel im Garten.", "singen", "singenden"), ("Die Lehrerin erklärte die Aufgabe mit einer ___ Stimme.", "lächeln", "lächelnden"),
    ("Ein ___ Baby liegt im Kinderwagen.", "schlafen", "schlafendes"), ("Die ___ Preise machen vielen Menschen Sorgen.", "steigen", "steigenden"),
    ("Der ___ Mann verließ das Restaurant.", "rauchen", "rauchende"), ("Die ___ Touristen fotografieren die Sehenswürdigkeiten.", "reisen", "reisenden"),
    ("Ich beobachtete die ___ Jugendlichen auf der Bühne.", "tanzen", "tanzenden"), ("Die ___ Sterne waren am Himmel zu sehen.", "leuchten", "leuchtenden"),
]
PARTIZIP_II = [
    ("Das ___ Geschäft öffnet erst morgen.", "schließen", "geschlossene"), ("Die ___ Tasche wurde am Bahnhof gefunden.", "verlieren", "verlorene"),
    ("Der ___ Spieler musste das Feld verlassen.", "verletzen", "verletzte"), ("Die ___ Suppe steht auf dem Tisch.", "kochen", "gekochte"),
    ("Das ___ Fahrrad funktioniert wieder.", "reparieren", "reparierte"), ("Die ___ Gäste kommen um 19 Uhr.", "einladen", "eingeladenen"),
    ("Der ___ Brief liegt auf dem Schreibtisch.", "schreiben", "geschriebene"), ("Die ___ Pakete stehen vor der Tür.", "abholen", "abgeholten"),
    ("Das ___ Glas liegt auf dem Boden.", "zerbrechen", "zerbrochene"), ("Die ___ Prüfung machte mich glücklich.", "bestehen", "bestandene"),
    ("Der ___ Schlüssel liegt im Auto.", "vergessen", "vergessene"),
    ("Die ___ Plätze befinden sich in der ersten Reihe.", "reservieren", "reservierten"), ("Das ___ Brot riecht wunderbar.", "backen", "gebackene"),
    ("Die ___ Texte sind leicht verständlich.", "übersetzen", "übersetzten"), ("Die ___ Wohnung liegt im Stadtzentrum.", "verkaufen", "verkaufte"),
    ("Der ___ Freund bringt einen Kuchen mit.", "einladen", "eingeladene"),
]
GEMISCHT = [
    ("Der ___ Hund liegt unter dem Tisch.", "schlafen", "schlafende"), ("Das ___ Gebäude muss abgerissen werden.", "zerstören", "zerstörte"),
    ("Die ___ Verkäuferin begrüßt die Kunden.", "lächeln", "lächelnde"), ("Die ___ Straße wird repariert.", "beschädigen", "beschädigte"),
    ("Die ___ Kinder stehen auf der Bühne.", "singen", "singenden"), ("Das ___ Passwort kann zurückgesetzt werden.", "vergessen", "vergessene"),
    ("Der ___ Vogel verschwand hinter den Bäumen.", "fliegen", "fliegende"),
    ("Die ___ Dokumente liegen auf dem Tisch.", "unterschreiben", "unterschriebenen"), ("Der ___ Junge sucht seine Mutter.", "weinen", "weinende"),
    ("Die ___ Fenster lassen frische Luft herein.", "öffnen", "geöffneten"), ("Die ___ Bevölkerung benötigt mehr Wohnraum.", "wachsen", "wachsende"),
    ("Das ___ Bein wurde sofort behandelt.", "brechen", "gebrochene"),
    ("Die ___ Teilnehmer äußerten verschiedene Meinungen.", "diskutieren", "diskutierenden"),
    ("Die ___ Gäste sitzen bereits im Restaurant.", "laden", "geladenen"), ("Der ___ Rauch war weithin sichtbar.", "steigen", "steigende"),
    ("Die ___ Gegenstände können am Empfang abgeholt werden.", "verlieren", "verlorenen"),
]
GRAMMATIK_SETS = [
    exercise(title, [_p(n, s, verb, answer) for n, (s, verb, answer) in enumerate(rows, start=1)], instruction)
    for title, rows, instruction in (
        ("Aufgabe 1: Partizip I als Adjektiv", PARTIZIP_I, "Infinitiv + d, dazu die richtige Adjektivendung (Buch S. 297)."),
        ("Aufgabe 2: Partizip II als Adjektiv", PARTIZIP_II, "Partizip II mit der richtigen Adjektivendung (Buch S. 298)."),
        ("Aufgabe 3: Partizip I oder Partizip II?", GEMISCHT, "Entscheiden Sie: aktiv / gerade ablaufend (I) oder abgeschlossen / Zustand (II) (Buch S. 299)."),
    )
]

# ---------- Lesen ----------
CAMP = (
    "Betreff: Feriencamp\nLiebe Ellen, lieber Sven,\nich hoffe, es geht euch allen gut. Uns geht es prima, wir machen schon Pläne für den Sommer und das "
    "ist eigentlich der Anlass für diese E-Mail.\nIm Gespräch mit einer Kollegin habe ich vor zwei Wochen von einem Feriencamp gehört, das ihre Tochter "
    "letztes und vorletztes Jahr besucht hat. Meine Kollegin hat sich sehr positiv über dieses Camp geäußert, so dass Erik und ich beschlossen haben, es "
    "uns mal anzusehen. So sind wir am vergangenen Samstag hingefahren.\n"
    "Das Feriencamp liegt in der Nähe von Oberstdorf, also direkt an der Grenze zu Österreich, auf ungefähr 800 m Höhe. Man erreicht das Camp bequem mit "
    "dem Auto, die Straße endet praktisch vor dem Tor. Die Gegend ist total grün, eine grüne Wiese mit hohen Bergen rund herum und einem schmalen Fluss, "
    "der die hintere Grenze des Camps bildet. Die Räume befinden sich in einem zweistöckigen Bauernhaus, das Camp bietet Platz für genau 40 Kinder. In "
    "jedem Zimmer – mit eigener Dusche und Toilette – sind zwei Kinder untergebracht. In einem kleineren Gebäude nebenan sind der Essraum und drei "
    "Aufenthaltsräume, wo man lernen, spielen oder fernsehen kann. Spielen werden sie natürlich meistens im Freien, aber in dieser Region regnet es auch "
    "im Sommer ziemlich oft.\n"
    "Das Freizeitprogramm sieht natürlich viele Aktivitäten vor: schwimmen (in einem nahe gelegenen Schwimmbad, nicht im Fluss!), wandern (es gibt auch "
    "eine Nachtwanderung!), klettern, Baumhäuser bauen und jede Menge Mannschaftsspiele auf der Wiese. Sehr gut finden wir, dass es einen Betreuer pro "
    "zehn Kinder gibt, da kann nichts passieren.\n"
    "Für zwei Wochen zahlt man 399 Euro pro Kind, wenn man sich aber zusammen mit einem Freund anmeldet, zahlt jedes Kind zehn Euro weniger. Und wenn man "
    "bis Ende Mai bucht, bekommt man einen weiteren Rabatt von zehn Euro.\n"
    "Was meint ihr? Wäre das nicht etwas für Elias? Unser Daniel fährt auf jeden Fall hin, aber zusammen hätten die beiden sicher mehr Spaß – und wir "
    "würden wesentlich weniger zahlen. Besprecht das also und schreibt mir bald.\nMit lieben Grüßen\nTina")
LESEN_1 = [
    tf("1. Tina hat von dem Feriencamp von einer Kollegin gehört.", True, "„Im Gespräch mit einer Kollegin habe ich … von einem Feriencamp gehört.“"),
    tf("2. Das Feriencamp liegt in Oberstdorf an der Grenze zu Österreich.", False, "„… in der Nähe von Oberstdorf …“"),
    tf("3. Das Camp bietet Platz für 60 Kinder.", False, "„… Platz für genau 40 Kinder.“"),
    tf("4. Jedes Zimmer hat eine eigene Dusche und Toilette.", True, "„In jedem Zimmer – mit eigener Dusche und Toilette – …“"),
    tf("5. Das Freizeitprogramm umfasst Wandern und Klettern.", True, "„… wandern …, klettern, Baumhäuser bauen …“"),
    tf("6. Wenn zwei Freunde sich gemeinsam anmelden, spart jedes Kind 20 Euro.", False, "„… zahlt jedes Kind zehn Euro weniger.“"),
]
PESSIMISMUS = (
    "Gesunder Pessimismus kann Leben verlängern\nEine neulich veröffentlichte Studie führt zu einem überraschenden Ergebnis: Wer pessimistischer in die "
    "Zukunft sieht, lebt länger! Das widerspricht früheren Studien, wonach positives Denken das Leben verlängert.\n"
    "Die Forscher analysierten Daten, die zehn Jahre lang immer bei denselben Menschen erhoben wurden. Die Befragten mussten jedes Jahr angeben, wie "
    "zufrieden sie aktuell mit ihrem Leben waren und wie zufrieden sie in fünf Jahren zu sein glaubten. Später prüften die Wissenschaftler, ob die "
    "erwartete Zufriedenheit mit der aktuell angegebenen übereinstimmte und stellten Folgendes fest: Schätzten die Teilnehmer ihre künftige "
    "Zufriedenheit überdurchschnittlich hoch ein, erhöhte sich das Risiko, im Studienzeitraum zu erkranken oder zu sterben um etwa zehn Prozent. "
    "Möglicherweise bewegen also pessimistische Zukunftserwartungen die Senioren dazu, noch besser auf die eigene Gesundheit zu achten und sich vor "
    "Gefahren zu schützen.\n"
    "Je älter die Befragten, umso pessimistischer sahen sie die Zukunft. Junge Erwachsene zeichneten meist ein unrealistisch rosiges Bild von ihrer "
    "Zukunft. Menschen im mittleren Erwachsenenalter waren weitgehend realistisch. Überrascht hat die Forscher, dass die Befragten umso pessimistischer in "
    "die Zukunft sahen, je stabiler ihre Gesundheit und je höher ihr Einkommen war. Möglicherweise zeigt dies, dass diese Teilnehmer sensibler waren für "
    "die Begrenztheit ihres Lebens und eher darauf achteten, ihren guten Status zu erhalten als auf künftige Besserung zu hoffen.\n(aus dem Internet)")
LESEN_2 = [
    mc("7. In diesem Text geht es um den Zusammenhang zwischen …", ["Alter und Einkommen.", "Pessimismus und Lebenserwartung.",
                                                                    "Gesundheitsrisiken und Lebenszufriedenheit."], "B"),
    mc("8. Befragte ohne gesundheitliche Probleme …", ["denken realistisch über die Zukunft nach.",
                                                       "empfinden in Bezug auf die Zukunft keinen Optimismus.", "haben in der Regel ein höheres Einkommen."],
       "B", "„… umso pessimistischer …, je stabiler ihre Gesundheit … war.“"),
    mc("9. Wer optimistisch in die Zukunft schaut, …", ["ist mit seinem heutigen Leben unzufrieden.", "achtet besonders auf seine Gesundheit.",
                                                        "wird möglicherweise eher krank oder stirbt."], "C"),
]
ANZEIGEN = "\n".join([
    "A — Frauen und Humor: Nicht alle Menschen lachen über das Gleiche. Unterscheiden sich männlicher und weiblicher Humor? Vortrag von Prof. Olga Köster. "
    "Freitag, 22. März, 18:00-20:00, Frauentreff, Knochenhauerstr. 20.",
    "B — 18. September, 20:00-21:30: Iris Bauer spricht in der Volkshochschule über Neurolinguistisches Programmieren (NLP): Techniken für "
    "ergebnisorientierte Kommunikation und Methoden zur Entwicklung der Persönlichkeit.",
    "C — Grundwissen Katzenhaltung: Vortrag der Tierheilpraktikerin Melani Barabas (14. März, Pet-Shop am Domplatz) über Verhalten und Lebensweise der "
    "Katzen.",
    "D — Der schwere Abschied von der Kindheit: Wenn Kinder keine Kinder mehr sind, kommt für sie, ihre Eltern und Lehrer eine turbulente Zeit. Heribert "
    "Groß hat nützliche Tipps für alle. 09.04., Stadtbibliothek.",
    "E — Fit im Alter mit gesundem Essen: Ernährungsseminar für Menschen ab 60, die sich selbst versorgen. 13. März, Bürgerzentrum Westend.",
    "F — (Beispiel) Nepal Sitran führt Sie am 23. April in die Grundlagen von Ayurveda ein.",
    "G — Schlafstörungen: Jeder kennt die kreisenden Gedanken, die einem den Schlaf rauben. Können Medikamente helfen? Vortrag mit Diskussion, 15. Mai, "
    "Dr. Silke Sonnenfeld, Psychotherapeutin.",
    "H — Dipl.-Ing. Rudolf Strieger verrät am 18. April, wie Sie Energiekosten sparen können: Heizkosten senken, stromsparende Lampen, moderne Fenster.",
    "I — Balkon mit Grün: Welche Pflanzen eignen sich für sonnige oder schattige Standorte, Blumentöpfe und Balkonkästen? 02. Mai, Pilgerstraße 132.",
    "J — Gemeinschaftliches Wohnen: Wie geht das? Vortrag des Städtebauers Willi Klein, 08. Mai, Bürgerforum am Mozartplatz.",
])
LESEN_3 = [anzeigen("Welche Anzeige passt zu welcher Situation? (Jede Anzeige nur einmal; F ist das Beispiel; „0“ = keine passt.)", [
    "Franca möchte die Terrasse ihres Hauses mit Blumen und Pflanzen schmücken.",
    "Dieter S. ist Lehrer und hat in seiner 9. Klasse Probleme mit vielen Schülern.",
    "Lucas wacht in letzter Zeit immer müde auf und hat keine Kraft mehr.", "Dagmar möchte, dass sich ihr allein lebender Opa richtig ernährt.",
    "Holger A. ist Informatiker und interessiert sich für alte Programmiersprachen.",
    "Roberta ist erschrocken über die Höhe der letzten Stromrechnung.",
    "Lars möchte seine Freundin zu einem Vortrag einladen, der beide Geschlechter interessiert."], "ABCDEFGHIJ",
    ["I", "D", "G", "E", "0", "H", "A"])]
FERNSEHEN = "\n".join([
    "In einem Forum: Soll der Staat die Fernsehsender stärker kontrollieren, damit sie kein falsches Bild von der Welt produzieren?",
    "Beispiel — Henning, 33, Bonn: Das Fernsehen kann die öffentliche Meinung stark beeinflussen. Wollen wir eine einheitliche Meinung zu allen wichtigen "
    "Themen? Ich will es nicht, deswegen würde ich eine solche Kontrolle ablehnen.",
    "20 — Veronika, 56, Bielefeld: Lenin hat, glaube ich, gesagt: „Vertrauen ist gut, Kontrolle ist besser.“ Aber wer kontrolliert die Kontrollierenden? "
    "Die bestehenden Kontrollmechanismen reichen aus, mehr brauchen wir wirklich nicht.",
    "22 — Christina, 21, Bochum: Es gibt einen einfachen Weg, jede Art von Kontrolle zu vermeiden: den Verzicht auf Fernsehen! Da ist ein Knopf am "
    "Fernseher, dort steht „Aus“.",
    "23 — Tankred, 64, Wuppertal: Früher bestand die Aufgabe des Fernsehens in Information, Unterhaltung und Bildung. Es wäre eine gute Idee, schlechte "
    "Sendungen zu streichen und durch bildende zu ersetzen.",
    "24 — Ines, 26, Mannheim: Es wird vieles gesendet, was schlecht ist. Man muss ja nicht sehen; es gibt so viele Kanäle. Letztendlich kontrolliert immer "
    "der Zuschauer das Angebot.",
    "25 — Valentin, 30, Karlsruhe: Eine stärkere Kontrolle könnte zur Einschränkung der Meinungsfreiheit führen. Demokratie in der Medienlandschaft ist "
    "wichtig.",
    "26 — Elke, 49, Münster: Das Wort „Kontrolle“ hat einen schlechten Beigeschmack. Aber ich mache mir Sorgen, denn ich weiß, wie groß die Macht des "
    "Fernsehens ist. Dann also lieber vorsorgen?",
])
_TV = [(20, "Veronika", "B"), (22, "Christina", "B"), (23, "Tankred", "A"), (24, "Ines", "B"), (25, "Valentin", "B"), (26, "Elke", "A")]
LESEN_4 = [mc(f"{n}. {name}: Ist die Person für eine stärkere Kontrolle des Fernsehens?", ["Ja", "Nein"], k) for n, name, k in _TV]
ZAHNBUERSTE = "\n".join([
    "Bedienungsanleitung einer elektrischen Zahnbürste",
    "Aufladen: Stecken Sie zuerst das Ladeteil in die Steckdose. Wenn Sie das Handstück mit der Bürste auf das Ladeteil setzen, beginnt die eingebaute "
    "Batterie sich aufzuladen. Dies dauert ungefähr 16 Stunden. Eine voll aufgeladene Batterie garantiert eine Nutzung von bis zu zwei Wochen. Jedes Mal "
    "wenn Sie das Handstück verwenden und wieder auf das Ladeteil setzen, lädt sich die Batterie neu auf. Wenn der Ladezustand zu niedrig ist, bleibt die "
    "Zahnbürste einfach stehen. Wir empfehlen, das Ladeteil mindestens alle sechs Monate aus der Steckdose zu ziehen und das Handstück durch normale "
    "Benutzung zu entladen – das verlängert die Lebensdauer der Batterie.",
    "Benutzung: Tragen Sie etwas Zahncreme auf die Bürste auf und schalten Sie das Gerät ein. Bewegen Sie das Handstück im Kreis, ohne es zu fest an die "
    "Zähne zu drücken, lassen Sie das Gerät einfach das Zähneputzen für Sie übernehmen. Drei Reinigungsstufen: „Clean“, „Soft“ und „Massage“. Alle 30 "
    "Sekunden hören Sie ein Tonsignal – Zeit zum Wechsel. Eine gründliche Gesamtreinigung soll nicht unter zwei Minuten dauern.",
])
LESEN_5 = [
    mc("27. Um die Zähne richtig zu reinigen, …", ["muss man sie mindestens 2 Minuten lang putzen.", "muss man zuerst die Zunge massieren.",
                                                  "muss jedes Mundviertel anders gepflegt werden."], "A"),
    mc("28. Die elektrische Zahnbürste …", ["bewegt sich automatisch im Kreis.", "funktioniert ohne Zahnpasta.",
                                            "putzt die Zähne praktisch von alleine."], "C"),
    mc("29. Die Batterie der Zahnbürste …", ["sollte zweimal im Jahr komplett entladen werden.", "muss immer voll aufgeladen sein.",
                                             "hat eine Lebensdauer von maximal 6 Monaten."], "A"),
    mc("30. Das Handstück …", ["kann direkt in die Steckdose gesteckt werden.", "muss nicht immer auf dem Ladeteil sitzen.",
                               "darf erst dann neu aufgeladen werden, wenn es stehen geblieben ist."], "B"),
]

# ---------- Hören (no audio in the source) ----------
_H1 = [
    ("Melina plant, ihr Studienfach zu wechseln.", "Melina braucht Jans Hilfe …",
     ["bei der Suche nach einer Hochschule.", "beim Schreiben ihres Lebenslaufs.", "beim Ausfüllen des Aufnahmeantrags."]),
    ("Dies ist eine dringende Meldung für das Sicherheitspersonal.", "Flüssigkeiten unter 100 Gramm …",
     ["dürfen ausgeführt werden.", "müssen weggeworfen werden.", "müssen im Koffer transportiert werden."]),
    ("Frank ist plötzlich zu einer größeren Geldsumme gekommen.", "Das Auto …",
     ["wird über 7.000 Franken kosten.", "braucht nicht viel Benzin.", "will Frank für Fahrten in die Natur nutzen."]),
    ("Ein neuer Saal soll dem breiten Publikum bekannt gemacht werden.", "Für „Steine, die vom Himmel fallen“ …",
     ["muss man sich anmelden.", "kostet das Familienticket 2,50 €.", "interessieren sich Schulkinder nicht."]),
    ("Man hört die Wetterprognose für die Nacht vom 30. zum 31.12.", "Den Winter spürt man …",
     ["im Süden Deutschlands.", "in der Mitte Deutschlands.", "in Norddeutschland."]),
]
HOEREN_1 = [q for t, (s, frage, opts) in enumerate(_H1, start=1)
            for q in (tf(f"Text {t} — {2 * t - 1}. {s}", None), mc_pending(f"Text {t} — {2 * t}. {frage}", opts))]
HOEREN_2 = [
    mc_pending("11. Gegründet wurde die „Wetterwarte Süd“ …", ["1968.", "1988.", "2004."]),
    mc_pending("12. Die Mitarbeiter der „Wetterwarte Süd“ …", ["betreiben Wetterbeobachtung als Hobby.", "sehen die Wetterbeobachtung als Sport an.",
                                                              "haben ihr Interesse an Wetterbeobachtung erst spät entdeckt."]),
    mc_pending("13. Die Berichte der „Wetterwarte Süd“ …", ["beziehen sich auf ganz Deutschland.", "kann man auch übers Telefon hören.",
                                                           "gibt es auch in englischer Sprache."]),
    mc_pending("14. Die „Wetterwarte Süd“ hat den Vorteil, …", ["dass das Klima in diesem Gebiet warm ist.",
                                                               "dass sie auf einem 1700 Meter hohen Berg liegt.",
                                                               "dass sie in einem Gebiet mit sauberer Luft liegt."]),
    mc_pending("15. Die Instrumente der „Wetterwarte Süd“ …", ["stehen alle im Freien.", "messen unter anderem Wind, Regen und Temperatur.",
                                                              "müssen oft erneuert werden."]),
]
HOEREN_3 = [tf(f"{n}. {s}", None) for n, s in enumerate([
    "Kirsten hat noch keinen eigenen Wagen.", "Kirsten hat den Führerschein vor ein paar Wochen gemacht.",
    "Kirstens Partner hätte nichts dagegen, wenn Kirsten mit seinem Wagen fahren würde.", "Für Fahrten in der Stadt wird Kirsten das Auto selten nutzen.",
    "Zum Fahren längerer Strecken findet Holger Kleinwagen nicht schnell genug.",
    "Holger schätzt, dass Kirstens Benzinkosten nicht sehr hoch sein werden.", "Kirsten will den Autokauf mit ihrem gesparten Geld finanzieren."], start=16)]
HOEREN_4 = [mc_pending(f"{n}. Wer sagt das? „{s}“", ["Moderatorin", "Richard Berg", "Gabriele Ritter"]) for n, s in enumerate([
    "Der Jahreswechsel ist mit positiven Absichten verbunden.", "Das Ergebnis mancher Diät ist ein höheres Gewicht.",
    "Schön bedeutet heutzutage in erster Linie schlank sein.", "Pro Tag sind drei größere und zwei kleinere Mahlzeiten erlaubt.",
    "Der moderne Mensch möchte körperlich fit bleiben.", "Früher haben sich die Menschen kaum mit ihrem Gewicht beschäftigt.",
    "Eine Diät ohne ärztliche Kontrolle kann sehr gefährlich sein.", "Regelmäßige Gespräche über Gewicht und Ernährung können helfen."], start=23)]

# ---------- Wortschatz ----------
_WORTE = [
    ("das", "Auto", "avtomobil", "Ich fahre mit dem Auto zur Arbeit."), ("der", "Bus", "avtobus", "Ich nehme den Bus, weil es schneller ist."),
    ("die", "Bahn", "poyezd, temir yo'l", "Ich fahre oft mit der Bahn."), ("die", "U-Bahn", "metro", "Die U-Bahn ist in der Stadt sehr praktisch."),
    ("das", "Fahrrad", "velosiped", "Ich fahre mit dem Fahrrad zur Schule."),
    (None, "zu Fuß gehen", "piyoda yurmoq", "Ich gehe oft zu Fuß, wenn es nicht weit ist."),
    ("das", "Flugzeug", "samolyot", "Ich fliege mit dem Flugzeug nach Berlin."), ("der", "Bahnhof", "vokzal", "Wir treffen uns am Bahnhof."),
    ("die", "Haltestelle", "bekat", "Ich warte an der Haltestelle auf den Bus."), ("die", "Ampel", "svetofor", "Bei Rot muss man stehen bleiben."),
    ("der", "Verkehr", "yo'l harakati", "Der Verkehr ist heute sehr stark."), ("der", "Stau", "tirbandlik", "Wegen des Staus komme ich zu spät."),
    ("der", "Führerschein", "haydovchilik guvohnomasi", "Ich habe seit einem Jahr einen Führerschein."),
    (None, "tanken", "yoqilg'i quymoq", "Ich muss noch tanken, bevor ich fahre."),
    ("die", "Fahrkarte", "yo'l chiptasi", "Ich kaufe eine Fahrkarte am Automaten."),
    ("der", "Flughafen", "aeroport", "Wir fahren zum Flughafen, um unseren Freund abzuholen."),
]
WORDS = [{"word": w, **({"article": a} if a else {}), "translation": u, "example": e, "group": "Verkehr und Mobilität"} for a, w, u, e in _WORTE]

UEBUNGEN = [
    exercise("Sätze mit Partizipien bauen", [
        order("Die wartenden Fahrgäste stehen am Bahnhof"),
        order("Ich lese einen spannenden Roman", also=["Einen spannenden Roman lese ich"]),
        order("Das frisch gebackene Brot riecht gut"),
        order("Die gestern gekaufte Tasche ist teuer"),
    ], "Bringen Sie die Wörter in die richtige Reihenfolge (Beispiele aus dem Buch, S. 296).", source="vizu"),
]
ABSCHLUSSTEST = [
    mc("Wie bildet man das Partizip I?", ["Infinitiv + d", "ge + Stamm + t", "Infinitiv + te"], "A"),
    mc("Was beschreibt das Partizip II meistens?", ["etwas Abgeschlossenes oder einen Zustand", "eine gerade laufende Handlung", "eine Frage"], "A"),
    mc("Das ___ Kind spielt im Garten.", ["lachende", "gelachte", "lachen"], "A"),
    mc("Die ___ Tür bleibt zu.", ["geschlossene", "schließende", "schloss"], "A"),
    mc("Ein ___ Hund steht vor der Tür.", ["bellender", "gebellte", "bellend"], "A"),
    mc("Die Tür ist ___ .", ["geschlossen", "geschlossene", "geschlossener"], "A"),
    mc("Für wie viele Kinder hat das Feriencamp Platz?", ["40", "60", "10"], "A", "Lesen Teil 1."),
    mc("Wie lange soll man laut Anleitung mindestens die Zähne putzen?", ["zwei Minuten", "30 Sekunden", "zehn Minuten"], "A", "Lesen Teil 5."),
    mc("„die Haltestelle“ bedeutet auf Usbekisch …", ["bekat", "vokzal", "svetofor"], "A"),
    mc("„der Stau“ bedeutet …", ["viele Autos, die nicht weiterkommen", "eine freie Straße", "eine Fahrkarte"], "A"),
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
        (1, "Lesen Teil 1: E-Mail Feriencamp", 300, "Lesen Sie den Text. Richtig oder Falsch?", [{"title": "Feriencamp", "text": CAMP}], LESEN_1, 6),
        (2, "Lesen Teil 2: Gesunder Pessimismus", 301, "Wählen Sie bei jeder Aufgabe die richtige Lösung a, b oder c.",
         [{"title": "Gesunder Pessimismus kann Leben verlängern", "text": PESSIMISMUS}], LESEN_2, 3),
        (3, "Lesen Teil 3: Vorträge", "302-303", "Welche Anzeige passt? Für eine Situation gibt es keine passende Anzeige (0).",
         [{"title": "Anzeigen A–J", "text": ANZEIGEN}], LESEN_3, 7),
        (4, "Lesen Teil 4: Kontrolle des Fernsehens", 304, "Ist die Person für eine stärkere Kontrolle des Fernsehens? Ja oder Nein?",
         [{"title": "Aus einem Internetforum", "text": FERNSEHEN}], LESEN_4, 6),
        (5, "Lesen Teil 5: Elektrische Zahnbürste", 305, "Lesen Sie die Anleitung und wählen Sie die richtige Lösung.",
         [{"title": "Bedienungsanleitung", "text": ZAHNBUERSTE}], LESEN_5, 4),
    ]
    return [
        base(L, "kompetenz", 1, "Einführung: B1 16. Unterricht", source="vizu", page=294, competency="EINFUEHRUNG", html=EINFUEHRUNG_HTML),
        base(L, "frage", 1, "Frage des Themas: Welche Verkehrsmittel nutzen Sie oft?", page=295,
             prompt="Welche Verkehrsmittel nutzen Sie oft und warum?", questions=["Bus / Bahn", "Auto", "Fahrrad / zu Fuß"], min_duration=30,
             max_duration=150),
        base(L, "grammatik", 1, "Grammatik: Partizipien als Adjektive", page="296-299",
             rules=[{"title": "Partizipien als Adjektive", "html": GRAMMAR_HTML}], exercises=GRAMMATIK_SETS,
             metadata={"note": "Lösungen von VIZU nach den Regeln im Buch."}),
        *[base(L, "lesen", n, title, page=page, instruction=instruction, passages=passages, questions=questions, max_score=score,
               metadata=key_meta("vizu", "Buch S. 304: zu „Leo“ fehlt der Text (weggelassen)." if n == 4 else None))
          for n, title, page, instruction, passages, questions, score in lesen],
        _hoeren(1, "Hören Teil 1: Fünf kurze Texte", 306, "Sie hören fünf kurze Texte zweimal. Zu jedem Text lösen Sie zwei Aufgaben.", HOEREN_1),
        _hoeren(2, "Hören Teil 2: Die Wetterwarte Süd", 307, "Der Leiter einer privaten Wetterstation begrüßt eine Besuchergruppe. Sie hören einmal.",
                HOEREN_2),
        _hoeren(3, "Hören Teil 3: Gespräch über Autokauf", 308, "Zwei gute Bekannte sprechen über Autokauf. Richtig oder falsch?", HOEREN_3),
        _hoeren(4, "Hören Teil 4: Diskussion — Diätformen", 309, "Sie hören die Diskussion zweimal. Wer sagt was?", HOEREN_4),
        base(L, "schreiben", 1, "Schreiben Teil 1: E-Mail — Der Yoga-Kurs", page=310, task_type="email",
             prompt="Sie haben im vergangenen Monat an der Volkshochschule einen Yoga-Kurs besucht. Ein befreundeter Kommilitone / eine befreundete "
                    "Kommilitonin konnte nicht mitmachen. Schreiben Sie eine E-Mail (circa 80 Wörter):\n- Beschreiben Sie: Wie war der Kurs?\n- Begründen "
                    "Sie: Warum hat Ihnen der Kurs besonders gut getan?\n- Schlagen Sie den gemeinsamen Besuch eines Aerobic-Kurses im kommenden Monat vor.\n"
                    "Achten Sie auf Anrede, Einleitung, Reihenfolge und Schluss.", audience="Kommilitone / Kommilitonin (informell)", min_words=60,
             max_words=130, time_limit=20),
        base(L, "schreiben", 2, "Schreiben Teil 2: Blog — Bekanntschaften im Internet", page=311, task_type="opinion",
             prompt="Norbert schrieb: „Man muss bei jeder neuen Bekanntschaft vorsichtig sein, nicht nur im Internet. Das Internet bietet da sogar einen "
                    "Schutz, weil man seinen Online-Partner meistens nicht sieht. Und wenn man ein unangenehmes Gefühl hat, bricht man den Kontakt einfach "
                    "ab.“\n\nSchreiben Sie nun Ihre Meinung (circa 80 Wörter).", audience="Blog-Leser", min_words=60, max_words=150, time_limit=25),
        base(L, "schreiben", 3, "Schreiben Teil 3: Formelle E-Mail — Vertragstermin absagen", page=312, task_type="email",
             prompt="Am kommenden Montag wollten Sie den Arbeitsvertrag in Ihrer neuen Firma unterschreiben. An dem Tag sind Sie aber nicht in der Stadt. "
                    "Schreiben Sie an Herrn Seidel, den Personalchef. Entschuldigen Sie sich höflich und erklären Sie, warum (circa 40 Wörter). Vergessen "
                    "Sie nicht die Anrede und die Grußformel.", audience="Herr Seidel (formell)", min_words=30, max_words=80, time_limit=15),
        base(L, "sprechen", 1, "Sprechen Teil 1: Gemeinsam planen — Opas Geburtstagsfeier", page=313, topic="Opas Geburtstagsfeier",
             prompt="Ihr Großvater wird in ein paar Wochen 80. Planen Sie mit Ihrem Bruder / Ihrer Schwester eine unvergessliche Feier: Wann genau und "
                    "wo? Essen und Trinken? Geschenk? Womit könnten Sie ihn überraschen (alte Familienfotos, Leute, die er lange nicht gesehen hat)?",
             questions=["Wann und wo?", "Essen und Trinken", "Geschenk", "Überraschung"], response_type="dialog", min_duration=90, max_duration=180,
             speech_goal="Vorschläge machen, reagieren, gemeinsam entscheiden."),
        base(L, "sprechen", 2, "Sprechen Teil 2: Präsentation — Mit dem Fahrrad durch die Stadt", source="vizu", topic="„Ich fahre Rad!“",
             prompt=_folien("Ich fahre Rad!", "Soll man in der Stadt mehr Fahrrad fahren?", "das Radfahren in den Städten"),
             questions=["Thema", "Erfahrungen", "Heimatland", "Vor- und Nachteile", "Abschluss"], response_type="monolog", preparation_time=300,
             min_duration=120, max_duration=180, speech_goal="Präsentation mit fünf Folien."),
        base(L, "wortschatz", 1, "Wortschatz: Verkehr und Mobilität — 16 Wörter", page=314, words=WORDS, exercises=vocab_match_sets(WORDS),
             auto_practice=False, metadata={"note": "„der Flugzeug“ im Buch korrigiert: das Flugzeug. Usbekische Übersetzungen von VIZU."}),
        base(L, "schreiben", 6, "Wortschatz-Aufgabe: 5 Wörter — eigene Sätze", page=314, task_type="other",
             prompt="Wählen Sie 5 Wörter aus der Liste und schreiben Sie je einen eigenen Satz zum Thema „Verkehr und Mobilität“.\n\n"
                    + "\n".join(f"{i}. {(a + ' ') if a else ''}{w}" for i, (a, w, _, _) in enumerate(_WORTE, start=1)),
             min_words=30, max_words=200, time_limit=15),
        base(L, "uebungen", 1, "Übungen: B1 16. Unterricht", source="vizu", exercises=UEBUNGEN),
        base(L, "yakuniy", 1, "Abschlusstest: B1 16. Unterricht", source="vizu",
             instruction="Abschlusstest zu Partizipien als Adjektiven, Lesen und Wortschatz.", questions=ABSCHLUSSTEST),
        base(L, "kompetenz", 2, "Zusammenfassung: B1 16. Unterricht", source="vizu", competency="ZUSAMMENFASSUNG", html=ZUSAMMENFASSUNG_HTML),
    ]
