"""B1 10. Unterricht — Reisen und Urlaub — Grammatik: temporale Nebensätze (book pp. 160-175).

Book: title p.160, Frage des Themas p.161, bevor / ehe, nachdem, als p.162, Aufgaben 1-3 (sentences to complete freely) p.163-165,
Lesen 1 (kinds of journeys) p.166, Lesen 2 (summary: insert the nouns) p.167, Lesen 3 (verb riddle) p.168, Hören 1 (Abenteuer Urlaub)
p.169, Hören 2 (three traffic announcements) p.170, Schreiben 1 (E-Mail) p.171, Schreiben 2 (forum) p.172, Sprechen 1 (interview)
p.173, Sprechen 2 (Präsentation Inland / Ausland) p.174, Wortschatz (15 Redewendungen with example sentences) p.175.

Book defects: p.162 prints "wir ess zu Mittag gegessen haben" (shown without "ess"); p.162 lists "als" also for an interrupted action;
the crossword grid of p.168 is not consistent, so each verb is asked on its own (without the solution word)."""

from . import base, completion, exercise, intro_html, key_meta, match, mc, mc_pending, summary_html, text_gap, tf, vocab_match_sets

L = 10
LESSON_TITLE = "Reisen und Urlaub"
LESSON_DESCRIPTION = "Thema: Reisen und Urlaub · Grammatik: temporale Nebensätze (bevor / ehe, nachdem, als)"
AUDIO = {"vizu-b1-l10-hoeren-01": "10.Unterricht Aufgabe 1.mp3", "vizu-b1-l10-hoeren-02": "10.Unterricht Aufgabe 2.mp3"}

EINFUEHRUNG_HTML = intro_html(
    10, "Reisen und Urlaub", "temporale Nebensätze (bevor / ehe, nachdem, als)",
    ["vaqt ergash gaplari: bevor / ehe (oldin), nachdem (keyin), als (o'tmishda bir martalik vaqt);", "ergash gapda fe'l oxirida turadi;",
     "sayohat turlari va „Reise und Urlaub“ iboralari."],
    ["ta'tilga qanday tayyorlanganingizni aytasiz;", "sayohatlar tarixi haqidagi matnni to'ldirasiz;",
     "ta'til haqidagi suhbat va yo'l harakati e'lonlarini tinglaysiz;", "sayohatdan voz kechish haqida xat va forum uchun fikr yozasiz;",
     "„Mamlakat ichida yoki chet elda“ mavzusida taqdimot qilasiz."])

ZUSAMMENFASSUNG_HTML = summary_html(10, [
    "<strong>bevor / ehe</strong> = etwas geschieht <em>vor</em> einer anderen Handlung (ehe ist formeller).",
    "<strong>nachdem</strong> = etwas geschieht <em>nach</em> einer anderen Handlung; im Nebensatz Perfekt / Plusquamperfekt.",
    "<strong>als</strong> = einmal in der Vergangenheit; gleichzeitig oder eine Handlung unterbricht eine andere.",
    "In Temporalsätzen steht das konjugierte Verb am Ende.",
    "<strong>Reise und Urlaub:</strong> die Koffer packen, eine Unterkunft buchen, neue Orte entdecken, Erinnerungen sammeln.",
])

GRAMMAR_HTML = (
    "<h3>Temporale Nebensätze: bevor / ehe – nachdem – als</h3>"
    "<table><thead><tr><th>Konnektor</th><th>Bedeutung</th><th>Struktur</th><th>Beispiele</th></tr></thead><tbody>"
    "<tr><td>bevor / ehe</td><td>etwas geschieht vor einer anderen Handlung</td><td>Hauptsatz, bevor / ehe + Nebensatz (Verb am Ende)</td>"
    "<td>Ich packe meinen Koffer, bevor ich in den Urlaub fahre.<br>Ehe ich das Haus verlasse, frühstücke ich.<br>Bevor wir losfahren, tanken wir noch.</td></tr>"
    "<tr><td>nachdem</td><td>etwas geschieht nach einer anderen Handlung</td><td>Hauptsatz, nachdem + Nebensatz (Verb am Ende)</td>"
    "<td>Nachdem ich angekommen bin, rufe ich meine Familie an.<br>Wir gehen schwimmen, nachdem wir zu Mittag gegessen haben.<br>"
    "Nachdem ich geduscht habe, entspanne ich mich.</td></tr>"
    "<tr><td>als</td><td>zwei Handlungen passieren gleichzeitig oder eine Handlung unterbricht eine andere</td><td>Hauptsatz, als + Nebensatz (Verb am Ende)</td>"
    "<td>Als ich im Urlaub war, habe ich viele Fotos gemacht.<br>Als wir am Strand ankamen, schien die Sonne.<br>Er hat Musik gehört, als er Hausaufgaben machte.</td></tr>"
    "</tbody></table><p>Tipp: „ehe“ ist etwas formeller als „bevor“. „als“ benutzt man auch für eine bestimmte Zeit in der Vergangenheit. "
    "<strong>Merke: In Temporalsätzen steht das Verb immer am Ende.</strong></p>"
)

BEVOR = ["Ich packe meine Kleidung ein, bevor / ehe", "Wir gehen zum Arzt, bevor / ehe", "Sie schaltet den Computer aus, bevor / ehe",
         "Ich frühstücke, bevor / ehe", "Er macht Sport, bevor / ehe", "Wir verlassen das Haus, bevor / ehe", "Sie ruft ihre Mutter an, bevor / ehe",
         "Ich lerne Vokabeln, bevor / ehe", "Er duscht, bevor / ehe", "Wir kaufen Lebensmittel ein, bevor / ehe", "Sie liest die Anleitung, bevor / ehe",
         "Ich bezahle die Rechnung, bevor / ehe", "Er checkt seine E-Mails, bevor / ehe", "Wir sehen einen Film, bevor / ehe",
         "Sie gießt die Blumen, bevor / ehe", "Ich gehe schlafen, bevor / ehe"]
NACHDEM = ["Ich checke Nachrichten im Facebook, nachdem", "Wir frühstücken, nachdem", "Er macht Hausaufgaben, nachdem", "Sie geht joggen, nachdem",
           "Ich räume mein Zimmer auf, nachdem", "Wir kommen nach Hause, nachdem", "Er duscht, nachdem", "Ich koche das Abendessen, nachdem",
           "Sie liest ein Buch, nachdem", "Wir treffen unsere Freunde, nachdem", "Er arbeitet im Garten, nachdem", "Ich bezahle meine Rechnungen, nachdem",
           "Wir schauen einen Film, nachdem", "Sie lernt Deutsch, nachdem", "Ich gehe einkaufen, nachdem", "Er schläft ein, nachdem"]
ALS = ["Ich war noch zu Hause, als", "Wir haben gegessen, als", "Er telefonierte, als", "Ich ging spazieren, als", "Sie spielte Klavier, als",
       "Wir sahen fern, als", "Er kam nach Hause, als", "Ich hörte Musik, als", "Wir warteten auf den Bus, als", "Sie schrieb eine E-Mail, als",
       "Ich machte meine Hausaufgaben, als", "Sie lächelte, als"]

# ---------- Lesen ----------
ARTEN = ["Hochzeitsreise", "Städtereise", "Forschungsreise", "Pauschalreise", "Geschäftsreise", "Erholungsreise", "Abenteuerreise", "Schiffsreise",
         "Bildungsreise"]
SAETZE = ["Man verbringt die meiste Zeit der Reise auf dem Wasser.", "Man hat den Auftrag, etwas wissenschaftlich zu untersuchen.",
          "Man möchte etwas Neues / Unbekanntes / Aufregendes erleben.",
          "Ein Reiseveranstalter hat für die Reise alles organisiert (An- und Abreise, Unterkunft, Verpflegung etc.).",
          "Man möchte die Tage / Wochen nach dem „schönsten Tag des Lebens“ an einem wundervollen Ort verbringen.",
          "Die Reise dauert nicht so lange und man besichtigt viele Sehenswürdigkeiten.", "Die Reise ist Teil der Arbeit.",
          "Man möchte etwas lernen und seine Kenntnisse erweitern."]
LESEN_1 = [match("Was passt zusammen? Ordnen Sie zu.", SAETZE, ARTEN,
                 {"1": "H", "2": "C", "3": "G", "4": "D", "5": "A", "6": "B", "7": "E", "8": "I"}, points=8,
                 explanation="1 Schiffsreise · 2 Forschungsreise · 3 Abenteuerreise · 4 Pauschalreise · 5 Hochzeitsreise · 6 Städtereise · "
                             "7 Geschäftsreise · 8 Bildungsreise")]
GESCHICHTE = (
    "Seit Menschen schreiben können, berichten sie über ihre Reiseerlebnisse. In alten Reiseberichten erfahren wir, dass das Reisen früher keine … (1) war. "
    "Auf den Wegen lauerten viele … (2).\n"
    "Es gab zum Beispiel Räuber, die … (3) überfielen und ausraubten. Für die Reisenden war das … (4) über Wege und … (5) im Mittelalter überlebenswichtig.\n"
    "Im 18. Jahrhundert reisten Adlige und wohlhabende … (6) hauptsächlich, um sich zu bilden und die … (7) anderer Länder kennenzulernen. "
    "Das übliche … (8) bestand damals aus Wäsche zum Wechseln und einer kleinen … (9).\n"
    "Im 19. Jahrhundert suchten die Reisenden Spaß und … (10). Ihre Reisen wurden immer exotischer, z. B. fuhren sie mit einem Dampfschiff auf dem Nil. "
    "Daneben gab es viele Forscher, die sich auf den Weg in unbekannte … (11) der Welt machten.\n"
    "Ende der 1950er-Jahre war die Geburtsstunde des … (12). Das sogenannte Wirtschaftswunder sorgte in der Bundesrepublik für allgemeinen … (13) und "
    "schon 1958 reisten 3,5 Millionen Deutsche nach Italien. Heute unternehmen die Menschen mehrere kurze Reisen. Die … (14) erfolgt in der Regel nach "
    "dem Vergleich verschiedener … (15) im Internet.")
NOMEN = ["Handelsreisende", "Wissen", "Reisegepäck", "Übernachtungsmöglichkeiten", "Angebote", "Erholung", "Gefahren", "Buchung", "Bürger",
         "Kunst und Kultur", "Reiseapotheke", "Massentourismus", "Wohlstand", "Gebiete", "Abenteuer"]
_SOL = ["Erholung", "Gefahren", "Handelsreisende", "Wissen", "Übernachtungsmöglichkeiten", "Bürger", "Kunst und Kultur", "Reisegepäck", "Reiseapotheke",
        "Abenteuer", "Gebiete", "Massentourismus", "Wohlstand", "Buchung", "Angebote"]
_LETTERS = "ABCDEFGHIJKLMNO"


def _luecken(first: int, last: int) -> dict:
    items = [f"Lücke ({n})" for n in range(first, last + 1)]
    pairs = {str(i + 1): _LETTERS[NOMEN.index(_SOL[n - 1])] for i, n in enumerate(range(first, last + 1))}
    return match(f"Ergänzen Sie in der Textzusammenfassung die Nomen: Lücken {first}–{last}.", items, NOMEN, pairs, points=len(items),
                 explanation=" · ".join(f"{n} {_SOL[n - 1]}" for n in range(first, last + 1)))


LESEN_2 = [_luecken(1, 8), _luecken(9, 15)]
RAETSEL = [("sich auf den Weg M A C H ___", ["machen"]), ("von Räubern ___ FALLEN werden (ganzes Verb)", ["überfallen"]),
           ("einen Fluss Ü ___ QU ___ (ganzes Verb)", ["überqueren"]), ("andere Länder K E N N ___ (ganzes Verb)", ["kennenlernen", "kennen lernen"]),
           ("von exotischen Ausflugszielen nur ___ können", ["träumen"]), ("den Urlaub an der Küste V ___ (ganzes Verb)", ["verbringen"]),
           ("auf einer Forschungsreise alles D O K ___ (ganzes Verb)", ["dokumentieren"]), ("auf Berge K L ___ (ganzes Verb)", ["klettern"]),
           ("sich im Urlaub E ___ (ganzes Verb)", ["erholen", "entspannen"])]
LESEN_3 = [text_gap(f"{s} → ___", a, question=f"{n}. Welches Verb passt?") for n, (s, a) in enumerate(RAETSEL, start=1)]

# ---------- Hören ----------
ABENTEUER = ["Hanna wollte im Urlaub nach Italien fahren.", "Ihr Auto ist in Österreich kaputtgegangen.", "Die Ferienwohnung lag direkt am Gardasee.",
             "Der Anbieter der Ferienwohnung hat einen Fehler gemacht.", "Hanna ist vorzeitig abgefahren.", "Sie möchte einen Teil des Geldes zurück."]
HOEREN_1 = [tf(f"{n}. {s}", None) for n, s in enumerate(ABENTEUER, start=1)]
HOEREN_2 = [
    tf("Durchsage 1: Man kann heute nicht mit dem Zug fahren.", None),
    mc_pending("Durchsage 1: Auf dem Bahnhof gibt es …", ["ein Computerproblem.", "Probleme mit den Zügen.", "Probleme mit dem Personal."]),
    tf("Durchsage 2: Auf der A2 gibt es an der Ausfahrt Lehrte-Ost Staus in beiden Richtungen.", None),
    mc_pending("Durchsage 2: Die Autofahrer sollen …", ["langsam fahren.", "eine Umleitung fahren.", "überhaupt nicht auf die A2 fahren."]),
    tf("Durchsage 3: Der Flug nach Madrid startet nicht pünktlich.", None),
    mc_pending("Durchsage 3: Es muss noch …", ["ein Passagier kommen.", "eine Sicherheitskontrolle durchgeführt werden.",
                                             "ein Koffer im Gepäckraum des Flugzeuges gesucht und ausgeladen werden."]),
]

# ---------- Wortschatz ----------
REDEWENDUNGEN = [
    ("die Koffer packen", "chamadonlarni yig'moq", "Morgen packe ich die Koffer, denn ich fahre in den Urlaub."),
    ("ab in den Urlaub", "ta'tilga marsh!", "Endlich, ab in den Urlaub! Ich freue mich schon sehr."),
    ("neue Orte entdecken", "yangi joylarni kashf qilmoq", "Im Urlaub liebe ich es, neue Orte zu entdecken."),
    ("die Natur genießen", "tabiatdan zavqlanmoq", "Wir wandern viel und genießen die Natur in den Bergen."),
    ("am Strand entspannen", "plyajda dam olmoq", "Nach einer anstrengenden Woche entspanne ich am Strand."),
    ("Erinnerungen sammeln", "xotiralar to'plamoq", "Auf jeder Reise sammle ich viele schöne Erinnerungen."),
    ("Geld sparen für den Urlaub", "ta'til uchun pul yig'moq", "Ich spare das ganze Jahr Geld für den Urlaub."),
    ("sich verlaufen", "adashib qolmoq", "Wir haben uns in der Stadt verlaufen und nach dem Weg gefragt."),
    ("eine Unterkunft buchen", "turar joy band qilmoq", "Ich habe online eine Unterkunft in Rom gebucht."),
    ("lokale Spezialitäten probieren", "mahalliy taomlarni tatib ko'rmoq", "Im Urlaub probiere ich immer lokale Spezialitäten."),
    ("Fotos machen", "suratga olmoq", "Ich mache überall Fotos, um die schönen Momente festzuhalten."),
    ("eine Reise planen", "sayohatni rejalashtirmoq", "Wir planen unsere Reise schon seit zwei Monaten."),
    ("mit dem Zug reisen", "poyezdda sayohat qilmoq", "Ich reise lieber mit dem Zug, das ist entspannter."),
    ("leicht packen", "yengil yuk bilan yo'lga chiqmoq", "Ich packe immer leicht, damit ich flexibler bin."),
    ("eine gute Zeit haben", "vaqtni yaxshi o'tkazmoq", "Wir hatten eine tolle Zeit und haben viel gelacht."),
]
WORDS = [{"word": w, "translation": u, "example": e, "group": "Reise und Urlaub"} for w, u, e in REDEWENDUNGEN]


def _wahl(satz: str, loesung: str, optionen: list[str], note: str) -> dict:
    return mc(satz, optionen, optionen.index(loesung) + 1, note)


UEBUNGEN = [
    exercise("bevor, nachdem oder als?", [
        _wahl("Ich packe meinen Koffer, ___ ich in den Urlaub fahre.", "bevor", ["bevor", "nachdem", "als"], "Das Packen kommt vor der Fahrt."),
        _wahl("___ ich angekommen bin, rufe ich meine Familie an.", "Nachdem", ["Bevor", "Nachdem", "Als"], "Erst ankommen, dann anrufen."),
        _wahl("___ ich im Urlaub war, habe ich viele Fotos gemacht.", "Als", ["Als", "Ehe", "Nachdem"], "Einmal in der Vergangenheit."),
        _wahl("Wir gehen schwimmen, ___ wir zu Mittag gegessen haben.", "nachdem", ["nachdem", "bevor", "als"], "Erst essen, dann schwimmen."),
        _wahl("___ wir losfahren, tanken wir noch.", "Bevor", ["Bevor", "Nachdem", "Als"], "Tanken vor der Abfahrt."),
        _wahl("___ wir am Strand ankamen, schien die Sonne.", "Als", ["Als", "Bevor", "Nachdem"], "Einmal in der Vergangenheit."),
        _wahl("___ ich das Haus verlasse, frühstücke ich.", "Ehe", ["Ehe", "Nachdem", "Als"], "ehe = bevor."),
        _wahl("Er hat Musik gehört, ___ er Hausaufgaben machte.", "als", ["als", "nachdem", "ehe"], "Gleichzeitig in der Vergangenheit."),
    ], "Wählen Sie den passenden Konnektor (Beispiele aus dem Buch, S. 162).", source="vizu"),
]
ABSCHLUSSTEST = [
    mc("Wo steht das konjugierte Verb im Temporalsatz?", ["am Ende", "an zweiter Stelle", "am Anfang"], "A", "Buch S. 162."),
    mc("„ehe“ bedeutet …", ["bevor", "nachdem", "während"], "A"),
    mc("Welcher Konnektor steht für ein einmaliges Ereignis in der Vergangenheit?", ["als", "wenn", "bevor"], "A"),
    _wahl("___ ich geduscht habe, entspanne ich mich.", "Nachdem", ["Nachdem", "Ehe", "Als"], "Erst duschen, dann entspannen."),
    _wahl("Ich bezahle, ___ ich das Geschäft verlasse.", "bevor", ["bevor", "nachdem", "als"], "Bezahlen kommt zuerst."),
    mc("Bei welcher Reise organisiert ein Veranstalter alles?", ["Pauschalreise", "Abenteuerreise", "Geschäftsreise"], "A", "Lesen 1."),
    mc("Wie nennt man die Reise nach der Hochzeit?", ["Hochzeitsreise", "Bildungsreise", "Städtereise"], "A"),
    mc("Warum reisten Adlige im 18. Jahrhundert hauptsächlich?", ["um sich zu bilden", "um Handel zu treiben", "um sich zu erholen"], "A", "Lesen 2."),
    mc("„sich verlaufen“ bedeutet …", ["den Weg nicht mehr finden", "lange laufen", "früh abreisen"], "A", "Wortschatz S. 175."),
    mc("„eine Unterkunft buchen“ bedeutet …", ["ein Zimmer reservieren", "ein Ticket verlieren", "die Koffer packen"], "A"),
]


def items() -> list[dict]:
    return [
        base(L, "kompetenz", 1, "Einführung: B1 10. Unterricht", source="vizu", page=160, competency="EINFUEHRUNG", html=EINFUEHRUNG_HTML),
        base(L, "frage", 1, "Frage des Themas: Was hatten Sie vor dem Urlaub vorbereitet?", page=161,
             prompt="Was hatten Sie vorbereitet, bevor Sie in den Urlaub gefahren sind?", questions=["Einfach", "Normal", "Luxuriös"],
             min_duration=30, max_duration=150, metadata={"book_samples": {
                 "Einfach": "Ich habe eine kleine Packliste gemacht. Ich habe meine Kleidung und wichtige Sachen gepackt. Ich habe den Reisepass und die "
                            "Tickets überprüft. Dann war ich bereit für die Reise.",
                 "Normal": "Ich habe den Flug und die Unterkunft frühzeitig gebucht. Ich habe eine Liste mit Dingen gemacht, die ich mitnehmen muss. Ich habe "
                           "Informationen über das Reiseziel gesammelt. Ich habe auch etwas Geld gewechselt. So konnte ich entspannt in den Urlaub fahren.",
                 "Luxuriös": "Ich habe eine detaillierte Reiseplanung gemacht. Ich habe Business-Class-Flüge und ein 5-Sterne-Hotel gebucht. Ich habe "
                             "Transfers und Ausflüge organisiert. Ich habe auch Restaurant-Reservierungen und besondere Aktivitäten geplant. Ich wollte, dass "
                             "alles perfekt ist."}}),
        base(L, "grammatik", 1, "Grammatik: Temporale Nebensätze — bevor / ehe, nachdem, als", page=162,
             rules=[{"title": "Temporale Nebensätze", "html": GRAMMAR_HTML}]),
        completion(L, 3, "Grammatik Aufgabe 1: bevor / ehe", 163,
                   "Ergänzen Sie jeden Satz sinnvoll mit „bevor“ oder „ehe“ und bilden Sie den zweiten Teil des Satzes frei.", BEVOR),
        completion(L, 4, "Grammatik Aufgabe 2: nachdem", 164, "Ergänzen Sie jeden Satz sinnvoll mit „nachdem“.", NACHDEM),
        completion(L, 5, "Grammatik Aufgabe 3: als", 165, "Ergänzen Sie jeden Satz sinnvoll mit „als“.", ALS),
        base(L, "lesen", 1, "Lesen Aufgabe 1: Reisearten", page=166, instruction="Was passt zusammen? Ordnen Sie zu.",
             passages=[{"title": "Reisearten", "text": " · ".join(ARTEN)}], questions=LESEN_1, max_score=8, metadata=key_meta("vizu")),
        base(L, "lesen", 2, "Lesen Aufgabe 2: Reisen früher und heute", page=167,
             instruction="Ergänzen Sie in der Textzusammenfassung die Nomen.",
             passages=[{"title": "Reisen früher und heute", "text": GESCHICHTE}], questions=LESEN_2, max_score=15, metadata=key_meta("vizu")),
        base(L, "lesen", 3, "Lesen Aufgabe 3: Rätsel Reisen", page=168, instruction="Welches Verb passt? Schreiben Sie das ganze Verb.",
             passages=[{"title": "Rätsel: Reisen", "text": "Ergänzen Sie die Verben rund ums Reisen."}], questions=LESEN_3, max_score=9,
             metadata=key_meta("vizu", "Das Kreuzworträtsel im Buch ist nicht stimmig — jedes Verb wird einzeln gefragt. Bitte prüfen.")),
        base(L, "hoeren", 1, "Hören Aufgabe 1: Abenteuer Urlaub", page=169, audio_file=AUDIO["vizu-b1-l10-hoeren-01"], key_pending=True,
             instruction="Sie hören ein Gespräch zwischen Rainer und Hanna. Stimmen die Aussagen mit dem Gespräch überein? Richtig oder falsch?",
             questions=HOEREN_1, max_score=6, metadata=key_meta("pending", "Keine Lösung im Buch — nach dem Anhören in Lösung festlegen.")),
        base(L, "hoeren", 2, "Hören Aufgabe 2: Verkehrsdurchsagen", page=170, audio_file=AUDIO["vizu-b1-l10-hoeren-02"], key_pending=True,
             instruction="Sie hören drei kurze Verkehrsdurchsagen. Zu jeder Durchsage gibt es zwei Aufgaben.",
             questions=HOEREN_2, max_score=6, metadata=key_meta("pending", "Keine Lösung im Buch — nach dem Anhören in Lösung festlegen.")),
        base(L, "schreiben", 1, "Schreiben Aufgabe 1: E-Mail — Ich kann nicht mitfahren", page=171, task_type="email",
             prompt="Sie haben mit Ihrer Freundin / Ihrem Freund eine Reise geplant. Leider können Sie nicht mitfahren. Schreiben Sie eine E-Mail "
                    "(ca. 80 Wörter).\n\n1. Warum können Sie nicht mitfahren?\n2. Entschuldigen Sie sich.\n3. Schlagen Sie einen neuen Termin für eine "
                    "gemeinsame Reise vor.\n4. Fragen Sie nach den Reiseplänen Ihres Freundes / Ihrer Freundin.\n\nBeginnen Sie so: Liebe / Lieber …, "
                    "leider kann ich bei unserer geplanten Reise nicht …",
             audience="Ein Freund / eine Freundin (informell)", min_words=60, max_words=130, time_limit=20),
        base(L, "schreiben", 2, "Schreiben Aufgabe 2: Forum — Reise im Inland oder Urlaub im Ausland?", page=172, task_type="opinion",
             prompt="Sie schreiben einen kurzen Beitrag für ein Online-Forum zum Thema: „Reise im Inland oder Urlaub im Ausland?“ (ca. 80–100 Wörter)\n\n"
                    "1. Wohin reisen Sie am liebsten?\n2. Welche Erfahrungen haben Sie mit Reisen gemacht?\n3. Welche Vorteile und Nachteile hat eine Reise "
                    "im Inland?\n4. Welche Vorteile und Nachteile hat eine Reise ins Ausland?\n5. Was ist Ihre persönliche Meinung? Warum?\n\nBegründen Sie "
                    "Ihre Meinung und geben Sie mindestens ein Beispiel aus Ihrem eigenen Leben.",
             audience="Online-Forum", min_words=70, max_words=150, time_limit=25),
        base(L, "sprechen", 1, "Sprechen Aufgabe 1: Interview — Urlaubsreisen", page=173, topic="Urlaubsreisen",
             prompt="Interviewen Sie zwei Kursteilnehmer und berichten Sie anschließend. Beantworten Sie selbst die Fragen:\n- Wie oft fahren Sie im Jahr "
                    "in den Urlaub?\n- Wohin reisen Sie im Urlaub am liebsten? Welche Reiseziele stehen auf Ihrer Wunschliste?\n- Was machen Sie im Urlaub "
                    "gern?\n- Was stört Sie im Urlaub?",
             questions=["Wie oft?", "Wohin?", "Was machen Sie gern?", "Was stört Sie?"], response_type="dialog", min_duration=60, max_duration=180,
             speech_goal="Fragen stellen und beantworten, über Urlaub berichten."),
        base(L, "sprechen", 2, "Sprechen Aufgabe 2: Präsentation — Reise Inland oder Ausland", page=174, topic="Reise im Inland oder Ausland",
             prompt="Bereiten Sie eine kurze Präsentation vor.\n1. Erfahrung: Wo waren Sie schon? In Deutschland oder im Ausland? Was haben Sie dort erlebt? "
                    "Was hat Ihnen besonders gut gefallen?\n2. Vor- und Nachteile: Was sind die Vorteile einer Reise im Inland / ins Ausland? Gibt es auch "
                    "Nachteile?\n3. Eigene Meinung: Bevorzugen Sie Reisen im Inland oder ins Ausland? Warum? Was ist Ihnen am wichtigsten? Wohin möchten "
                    "Sie in Zukunft reisen?\n4. Schluss: Fassen Sie Ihre wichtigsten Punkte zusammen. Was würden Sie anderen empfehlen?",
             questions=["Erfahrung", "Vor- und Nachteile", "Eigene Meinung", "Schluss"], response_type="monolog", preparation_time=300,
             min_duration=120, max_duration=180, speech_goal="Strukturierte Präsentation in 4 Punkten (Buch S. 174)."),
        base(L, "wortschatz", 1, "Wortschatz: Reise und Urlaub — 15 Redewendungen", page=175, words=WORDS, exercises=vocab_match_sets(WORDS),
             auto_practice=False, metadata={"note": "Das Buch gibt Beispielsätze; die usbekischen Übersetzungen stammen von VIZU."}),
        base(L, "schreiben", 6, "Wortschatz-Aufgabe: eigene Sätze zu den Redewendungen", page=175, task_type="other",
             prompt="Bilden Sie mit jeder Redewendung einen eigenen Satz zum Thema „Reise und Urlaub“ (mindestens 15 Sätze).\nBeispiel: die Koffer packen – "
                    "Morgen packe ich die Koffer, denn ich fliege nach Spanien.\n\n" + "\n".join(f"{i}. {w}" for i, (w, _, _) in enumerate(REDEWENDUNGEN, 1)),
             min_words=75, max_words=300, time_limit=20),
        base(L, "uebungen", 1, "Übungen: B1 10. Unterricht", source="vizu", exercises=UEBUNGEN),
        base(L, "yakuniy", 1, "Abschlusstest: B1 10. Unterricht", source="vizu",
             instruction="Abschlusstest zu temporalen Nebensätzen, Lesen und Wortschatz.", questions=ABSCHLUSSTEST),
        base(L, "kompetenz", 2, "Zusammenfassung: B1 10. Unterricht", source="vizu", competency="ZUSAMMENFASSUNG", html=ZUSAMMENFASSUNG_HTML),
    ]
