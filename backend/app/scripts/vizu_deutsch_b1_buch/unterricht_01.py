"""Unterricht 1 — Meine Freizeitaktivitäten — Grammatik: Kausale Angaben (book pages 4-25).

4 cover, 5 Frage des Themas, 6-8 Grammatik (weil · da / denn · deshalb / deswegen · aufgrund), 9-12 Grammatik Aufgaben 1-4 (Sätze zu Ende schreiben),
13-15 Lesen (Aufgabe 1 Alltagszufriedenheit R/F, Aufgabe 2 Lücken, Aufgabe 3 Am Wochenende R/F), 16-18 Hören (Aufgabe 1 Interview R/F, Aufgabe 2 Katrin und Ralf, 12 Lücken),
19-20 Schreiben (E-Mail Mein neuer Laptop, Teil 2 Meinung äußern), 21-24 Sprechen (Teil 1 Gemeinsam etwas planen, Teil 2 Präsentation, je mit Musterlösung), 25 Wortschatz (10 Redewendungen).

Keys (kalit p. 1): Lesen 1-3 and Hören 1-2 have keys; the Grammatik Aufgaben 1-4 are open sentence endings (no key in the kalit: written tasks of the Grammatik competency, checked by the
AI / teacher), Schreiben / Sprechen are free (the book prints a Musterlösung)."""

from . import RECORDER_CAP_SECONDS, base, gap, html_table, tf

L = 1
LESSON_TITLE = "Meine Freizeitaktivitäten"
LESSON_DESCRIPTION = "Thema: Meine Freizeitaktivitäten · Grammatik: Kausale Angaben: weil, da, denn, deshalb, deswegen, aufgrund"
AUDIO = {"vizu-b1buch-l01-hoeren-01": "B1-01.1.mp3", "vizu-b1buch-l01-hoeren-02": "B1-01.2-3.mp3"}
RESOURCE_AUDIO: list = []

IMAGES = [
    ("s05_freizeit_lesen.webp", "EINFUEHRUNG", "Foto: junge Frau stützt den Kopf in die Hand und lächelt in einem Café (Buch, S. 5)", "Frage des Themas „Meine Freizeitaktivitäten“."),
    ("s05_freizeit_wandern.webp", "EINFUEHRUNG", "Foto: Wanderer mit Rucksack blickt über ein Bergtal bei Sonnenuntergang (Buch, S. 5)", "Frage des Themas „Meine Freizeitaktivitäten“."),
    ("s05_freizeit_freunde.webp", "EINFUEHRUNG", "Foto: Freunde sitzen im Park, ein Mann spielt Gitarre (Buch, S. 5)", "Frage des Themas „Meine Freizeitaktivitäten“."),
    ("s13_familie.webp", "LESEN", "Foto: Großvater, Vater, Mutter und Kind lachen zusammen (Buch, S. 13)", "Bild zu „Alltagszufriedenheit in Deutschland“."),
    ("s16_fussball.webp", "HOEREN", "Foto: drei Männer spielen Fußball im Park (Buch, S. 16)", "Bild zum Interview mit einem Fußballspieler."),
    ("s17_freunde_gitarre.webp", "HOEREN", "Foto: vier Freunde mit Gitarre und Kaffeebecher im Park (Buch, S. 17)", "Bild zum Dialog „Katrin und Ralf“."),
    ("s19_laptop.webp", "SCHREIBEN", "Foto: Junge mit Kopfhörern um den Hals sitzt vor einem Laptop (Buch, S. 19)", "Bild zur E-Mail „Mein neuer Laptop“."),
    ("s21_brandenburger_tor.webp", "SPRECHEN", "Foto: das Brandenburger Tor in Berlin bei Sonnenuntergang (Buch, S. 21)", "Bild zu „Gemeinsam etwas planen“."),
    ("s23_bus_und_ice.webp", "SPRECHEN", "Foto: Stadtbus und ICE-Zug (Buch, S. 23)", "Bild zur Präsentation „Auto oder öffentlicher Verkehr?“."),
    ("s23_stau.webp", "SPRECHEN", "Foto: Autos im Stau bei Regen in der Stadt (Buch, S. 23)", "Bild zur Präsentation „Auto oder öffentlicher Verkehr?“."),
]

# ---------- Frage des Themas (p. 5) ----------

FRAGE_PROMPT = (
    "Das Thema: Meine Freizeitaktivitäten\n"
    "Denken Sie nach, diskutieren Sie und sagen Sie Ihre Meinung!"
)
FRAGE_QUESTIONS = [
    "Frage 1: Welche Freizeitaktivitäten machst du am liebsten?",
    "Frage 2: Wie verbringst du deine Freizeit meistens?",
    "Frage 3: Warum ist Freizeit für dich wichtig?",
]

# ---------- Grammatik (pp. 6-12) ----------

_WEIL_DA = (
    "<p><b>Beide leiten einen Nebensatz ein: Das Verb steht am Ende.</b></p>"
    + html_table(["WEIL", "DA"], [
        ["Der Grund kommt meistens <b>nach</b> dem Hauptsatz.", "Der Grund kommt oft <b>vor</b> dem Hauptsatz."],
        ["<b>Hauptsatz + , weil + … + Verb</b>", "<b>Da + … + Verb, + Verb + Subjekt</b>"],
        ["1. Ich gehe ins Fitnessstudio, <b>weil</b> ich gesund bleiben <b>möchte</b>.", "1. <b>Da</b> ich morgen früh <b>aufstehe</b>, gehe ich heute früher schlafen."],
        ["2. Ich lerne Deutsch, <b>weil</b> ich später in Deutschland studieren <b>möchte</b>.", "2. <b>Da</b> es <b>regnet</b>, bleiben wir heute zu Hause."],
        ["3. Ich bin mit dem Fahrrad zur Arbeit gefahren, <b>weil</b> das Wetter schön <b>war</b>.", "3. <b>Da</b> ich viel zu tun <b>habe</b>, kann ich heute nicht mitkommen."],
    ])
)
_DENN_DESHALB = (
    "<p><b>Achten Sie auf die Position des Verbs!</b></p>"
    + html_table(["DENN", "DESHALB"], [
        ["<b>Denn</b> verbindet zwei Hauptsätze (Position 0). Der Grund kommt <b>nach</b> dem ersten Satz.", "<b>Deshalb</b> nennt die <b>Folge</b>. Das Verb steht direkt danach (Position 2)."],
        ["<b>Hauptsatz, + denn + Subjekt + Verb</b>", "<b>Grund, + deshalb + Verb + Subjekt</b>"],
        ["1. Ich gehe heute früher schlafen, <b>denn</b> ich <b>bin</b> sehr müde.", "1. Ich habe viel gearbeitet, <b>deshalb habe</b> ich gute Noten."],
        ["2. Wir nehmen den Zug, <b>denn</b> es <b>gibt</b> heute Streik.", "2. Es hat stark geregnet, <b>deshalb ist</b> das Spiel ausgefallen."],
        ["3. Er lernt jeden Tag Deutsch, <b>denn</b> er <b>möchte</b> in Deutschland studieren.", "3. Ich habe mein Handy zu Hause vergessen, <b>deshalb bin</b> ich ohne Handy zur Schule gegangen."],
    ])
)
_DESWEGEN_AUFGRUND = (
    html_table(["DESWEGEN", "AUFGRUND + GENITIV"], [
        ["<b>Deswegen</b> bedeutet dasselbe wie <b>deshalb</b>.", "<b>Aufgrund</b> ist eine <b>Präposition</b>. Danach steht ein Nomen im Genitiv, kein Nebensatz."],
        ["<b>Grund, + deswegen + Verb + Subjekt</b>", "<b>aufgrund + Genitiv</b>"],
        ["1. Es hat geregnet, <b>deswegen fällt</b> das Spiel aus.", "1. <b>Aufgrund</b> des schlechten Wetters bleiben wir zu Hause."],
        ["2. Ich habe viel zu tun, <b>deswegen kann</b> ich heute nicht mitkommen.", "2. <b>Aufgrund</b> der hohen Preise kaufen viele Menschen weniger ein."],
        ["3. Die Straßen sind voll, <b>deswegen komme</b> ich später nach Hause.", "3. <b>Aufgrund</b> meines vollen Terminkalenders habe ich wenig Zeit für Hobbys."],
    ])
)


def _aufgabe_prompt(lines: list[str]) -> str:
    return "Schreiben Sie die Sätze zu Ende.\nVervollständigen Sie die Sätze sinnvoll.\n\n" + "\n".join(f"{i}. {t.replace('<b>', '').replace('</b>', '')} …" for i, t in enumerate(lines, start=1))


GRAMMATIK_AUFGABE_KEY = ("Offene Satzergänzung aus dem Buch, die kalit hat keinen Schlüssel: jede Ergänzung ist richtig, die sinnvoll ist und zum Konnektor passt "
                         "(Wortstellung: weil / da = Verb am Ende; denn = Hauptsatz; deshalb / deswegen = Verb direkt danach, dann das Subjekt; aufgrund + Genitiv = Nomen). Korrigiere Grammatikfehler kurz.")


def _aufgaben() -> list[dict]:
    sets = [("Aufgabe 1 · denn / deshalb", 9, _A1), ("Aufgabe 2 · weil / da", 10, _A2), ("Aufgabe 3 · deswegen / aufgrund", 11, _A3), ("Aufgabe 4 · Konnektoren gemischt", 12, _A4)]
    return [base(L, "schreiben", 10 + i, f"Grammatik {t}", page=p, competency="GRAMMATIK", task_type="other", prompt=_aufgabe_prompt(lines), ai_instructions=GRAMMATIK_AUFGABE_KEY,
                 metadata={"key_source": "Buch S. 9-12: offene Satzergänzung, im kalit ohne Schlüssel (von der KI / vom Lehrer geprüft)"}) for i, (t, p, lines) in enumerate(sets, start=1)]


_A1 = ["Ich lerne jeden Tag Deutsch, <b>denn</b>", "Es regnet heute stark, <b>deshalb</b>", "Meine Freundin ist krank, <b>denn</b>", "Ich habe morgen eine wichtige Prüfung, <b>deshalb</b>",
       "Wir fahren mit dem Bus, <b>denn</b>", "Mein Handy funktioniert nicht mehr, <b>deshalb</b>", "Ich gehe heute früh schlafen, <b>denn</b>", "Die Straßen sind sehr voll, <b>deshalb</b>",
       "Sara macht regelmäßig Sport, <b>denn</b>", "Ich habe viel gearbeitet, <b>deshalb</b>"]
_A2 = ["Ich bin heute glücklich, <b>weil</b>", "<b>Da</b> das Wetter schön ist,", "Wir können heute nicht schwimmen gehen, <b>weil</b>", "<b>Da</b> ich morgen früh aufstehen muss,",
       "Viele Menschen lernen Englisch, <b>weil</b>", "Ich bleibe heute zu Hause, <b>weil</b>", "<b>Da</b> meine Eltern Besuch bekommen,", "Er kauft ein neues Fahrrad, <b>weil</b>",
       "<b>Da</b> ich keine Zeit habe,", "Wir trinken heute viel Wasser, <b>weil</b>"]
_A3 = ["Ich habe starke Kopfschmerzen, <b>deswegen</b>", "<b>Aufgrund</b> des schlechten Wetters", "Mein Zug hatte Verspätung, <b>deswegen</b>", "<b>Aufgrund</b> der hohen Preise",
       "Ich habe gestern wenig geschlafen, <b>deswegen</b>", "<b>Aufgrund</b> eines technischen Problems", "Die Prüfung war sehr schwer, <b>deswegen</b>", "<b>Aufgrund</b> des starken Verkehrs",
       "Mein Laptop ist kaputt, <b>deswegen</b>", "<b>Aufgrund</b> meiner wichtigen Termine"]
_A4 = ["Ich lerne intensiv Deutsch, <b>weil</b>", "Es regnet heute stark, <b>deshalb</b>", "<b>Aufgrund</b> des vielen Schnees", "<b>Da</b> meine Freundin Geburtstag hat,",
       "Wir bleiben heute zu Hause, <b>denn</b>", "Ich habe morgen frei, <b>deswegen</b>", "<b>Aufgrund</b> der Prüfung nächste Woche", "Ich trinke viel Wasser, <b>weil</b>",
       "Die Bahn hatte Verspätung, <b>deshalb</b>", "<b>Da</b> ich am Wochenende Zeit habe,"]

# ---------- Lesen (pp. 13-15) ----------

TEXT_L1 = (
    "Eine Umfrage zur Alltagszufriedenheit in Deutschland ergab, dass 76 Prozent der Deutschen mit ihrem Alltag zufrieden sind. Besonders wichtig fanden die Befragten, dass der Alltag abwechslungsreich ist. "
    "Außerdem spielt das Gefühl, sein Leben selbst bestimmen zu können, eine wichtige Rolle. Einen großen Einfluss auf die Zufriedenheit haben auch eine sinnvolle Tätigkeit und die Anerkennung von anderen Menschen. "
    "Überraschenderweise liegen materielle Aspekte wie die finanzielle Situation der Umfrageteilnehmer nicht auf den vorderen Plätzen, sie kamen nur auf Platz neun.\n"
    "Zu den Dingen, die die Deutschen im Alltag nerven, gehören ungeliebte Tätigkeiten im Haushalt, Verspätungen bei öffentlichen Verkehrsmitteln und Staus."
)
_L1 = [("Etwa drei Viertel der Deutschen sind mit ihrem Alltag zufrieden.", True), ("Abwechslung und Selbstbestimmung spielen bei der Zufriedenheit eine große Rolle.", True),
       ("Nur wenn man viel Geld verdient, ist man glücklich.", False), ("Hausarbeit ist für viele Befragte wichtig.", False), ("Über Staus und Verspätungen ärgern sich viele.", True)]

WORDBOX_L2 = "weil · da · denn · deshalb · deswegen · aufgrund (+ Genitiv)"
_OPTIONS_L2 = ["weil", "da", "denn", "deshalb", "deswegen", "aufgrund"]
_L2 = [  # (sentence with ___, accepted) — kalit p. 1; deshalb / deswegen are interchangeable (book p. 8: "Deswegen bedeutet dasselbe wie deshalb")
    ("Ich verbringe meine Freizeit oft draußen. ___ ich nach der Arbeit Entspannung brauche, gehe ich im Park spazieren.", ["da", "weil"]),
    ("Meine Freunde spielen jedes Wochenende Fußball. Ich spiele auch mit, ___ Sport ist gesund und macht viel Spaß.", ["denn"]),
    ("Am Samstag hat es den ganzen Tag geregnet. ___ konnten wir nicht wandern.", ["deshalb", "deswegen"]),
    ("___ des schlechten Wetters blieben wir zu Hause und spielten Brettspiele.", ["aufgrund"]),
    ("Meine Schwester liest jeden Abend Romane, ___ sie spannende Geschichten liebt.", ["weil", "da"]),
    ("Ich wollte gestern schwimmen gehen. Das Schwimmbad war jedoch geschlossen. ___ bin ich ins Fitnessstudio gegangen.", ["deswegen", "deshalb"]),
    ("Viele Menschen verbringen ihre Freizeit aktiv. ___ sie regelmäßig Sport treiben, fühlen sie sich gesünder und haben mehr Energie.", ["da", "weil"]),
    ("Ich lerne jeden Tag Deutsch, ___ ich später in Deutschland studieren möchte.", ["weil", "da"]),
    ("___ meines vollen Terminkalenders finde ich nur am Wochenende Zeit für meine Hobbys.", ["aufgrund"]),
    ("Am Sonntag hatten wir schönes Wetter. ___ machten wir ein Picknick am See.", ["deshalb", "deswegen"]),
]

TEXT_L3 = (
    "Am Wochenende versuche ich, mich von der stressigen Woche zu erholen. Normalerweise stehe ich nicht so früh auf, weil ich etwas länger schlafen möchte. Nach dem Frühstück räume ich mein Zimmer auf und helfe meinen Eltern im Haushalt.\n"
    "Am Samstagnachmittag treffe ich mich oft mit meinen Freunden. Manchmal gehen wir ins Kino oder spielen Fußball im Park. Wenn das Wetter schlecht ist, bleiben wir zu Hause und schauen einen Film oder spielen Gesellschaftsspiele.\n"
    "Der Sonntag ist für mich etwas ruhiger. Ich lese gern Bücher oder lerne Deutsch, weil ich meine Sprachkenntnisse verbessern möchte. Außerdem bereite ich mich auf die neue Woche vor und plane meine wichtigsten Aufgaben. "
    "Am Abend verbringe ich noch etwas Zeit mit meiner Familie, bevor ich früh ins Bett gehe."
)
_L3 = [("Der Autor steht am Wochenende immer sehr früh auf.", False), ("Am Samstag trifft sich der Autor oft mit seinen Freunden.", True), ("Bei schlechtem Wetter spielen sie Fußball im Park.", False),
       ("Am Sonntag lernt der Autor Deutsch, um seine Sprachkenntnisse zu verbessern.", True), ("Der Autor plant am Sonntag die Aufgaben für die neue Woche.", True),
       ("Am Sonntagabend arbeitet der Autor bis spät in die Nacht.", False)]

# ---------- Hören (pp. 16-18; audio B1-01.1 and B1-01.2-3) ----------

_H1 = [("Die Mannschaft von Franz hat heute drei Punkte geholt.", True), ("Franz hat ein kaputtes Bein.", False), ("Franz war mit der Leistung des Schiedsrichters nicht zufrieden.", True),
       ("Franz möchte gern für einen englischen Verein spielen, hat aber noch kein Angebot bekommen.", False), ("Borussia Dortmund wird in diesem Jahr deutscher Meister.", False),
       ("Franz tut etwas für die Jugendarbeit in seiner Heimatstadt.", True)]

_DIALOG_TEIL1 = (
    "Katrin und Ralf haben sich auf einer Geburtstagsparty bei gemeinsamen Freunden kennengelernt. Sie waren sich sehr sympathisch und haben sich für Samstagabend in einer Kneipe verabredet. "
    "Ralf sitzt schon an einem Tisch, als Katrin mit kleiner [[1]] eintrifft.\n"
    "Ralf: Katrin, hier! Hey, da bist du ja! Schön, dich zu sehen!\n"
    "Katrin: Oh, tut mir so leid, Ralf! Ich habe ganz knapp meine Trambahn verpasst! Und die nächste kam erst zehn Minuten später.\n"
    "Ralf: Ach, kein Problem, ich war auch nicht ganz [[2]]. Jetzt entspann dich erst einmal. Möchtest du auch ein Glas Rotwein?\n"
    "Katrin: Ja, gerne. Ist deiner gut? Schön trocken?\n"
    "Ralf: Ja, mir schmeckt er. Da, probier doch mal!\n"
    "Katrin: Wenn ich darf? Mmh, lecker. Den nehme ich auch.\n"
    "Ralf: Noch einen [[3]] von dem Rotwein, bitte! Super, dass es heute Abend geklappt hat! Letztes Mal hatten wir ja nicht viel Zeit zum Reden.\n"
    "Katrin: Klar, das war ja auch [[4]]. Aber jetzt erzähl mir doch noch mal, was du beruflich machst. Das habe ich auf der Party nicht so richtig verstanden.\n"
    "Ralf: Ach, das ist nicht so schwierig. Ich bin selbstständig und arbeite als Übersetzer für verschiedene [[5]]. Gerade übersetze ich ein Jugendbuch aus dem Englischen.\n"
    "Katrin: Du sprichst dann sicher fließend Englisch, oder?\n"
    "Ralf: Ja, sonst wär's schwierig! Aber Sprachen waren schon immer mein [[6]]. Ich kann auch Französisch, Spanisch und Italienisch. Und du?"
)
_DIALOG_TEIL2 = (
    "Katrin: Oh nein, da bin ich nicht gut. Englisch geht gerade so, aber mein Schulfranzösisch versteht in Frankreich keiner. Meine Leidenschaft ist mehr der Sport!\n"
    "Ralf: Stimmt, du hast ja erzählt, dass du [[7]] bist. Was machst du denn am liebsten?\n"
    "Katrin: Reiten ist mein [[8]]. Wenn das nur nicht so teuer wäre! Aber ich fahre auch gern Rad, schwimme und [[9]] gern und gehe oft zum Joggen. Und im Winter natürlich Skifahren und Langlaufen!\n"
    "Ralf: Wann hast du denn noch Zeit zum Arbeiten?\n"
    "Katrin: Tja, da habe ich wirklich Glück. Ich arbeite in der Praxis meiner Mutter und bin deshalb ein wenig [[10]] in meinen Arbeitszeiten. Aber das ist bei dir doch sicher auch so? Du bist doch selbstständig!\n"
    "Ralf: Na ja, schon, aber ich muss rechtzeitig fertig sein, damit ich wieder neue [[11]] bekomme.\n"
    "Katrin: Klar, das verstehe ich. Man muss sicherlich sehr diszipliniert sein, wenn man allein zu Hause arbeitet. Du lebst doch allein, oder?\n"
    "Ralf: Nicht ganz, ich wohne mit meiner kleinen Schwester in einer WG. Sie ist gerade bei meinen Eltern ausgezogen und wollte nicht allein in einer fremden Stadt leben. Ich mag sie sehr. Du wirst sie ja bald kennenlernen!\n"
    "Katrin: Ach ja?\n"
    "Ralf: Äh, ja, ich meine, wenn du willst! Du könntest mich ja mal besuchen. Ich kann wirklich gut [[12]]!\n"
    "Katrin: Na, das ist doch ein Angebot! Wie wär's mit Samstag in acht Tagen?\n"
    "Ralf: (etwas überrascht) Okay! Das müsste passen! Was isst du denn gerne? ..."
)
_H2_KEY = {"1": ["Verspätung"], "2": ["pünktlich"], "3": ["Viertelliter"], "4": ["Werners Geburtstag"], "5": ["Verlage"], "6": ["Hobby"],
           "7": ["Physiotherapeutin"], "8": ["Lieblingssport"], "9": ["segle"], "10": ["flexibel"], "11": ["Aufträge"], "12": ["kochen"]}

# ---------- Schreiben (pp. 19-20) ----------

SCHREIBEN_1 = (
    "Sie haben einen neuen Laptop gekauft. Schreiben Sie eine E-Mail an Ihre Freundin Anna.\n\n"
    "Ihr Auftrag:\n1. Warum haben Sie einen neuen Laptop gekauft?\n2. Beschreiben Sie den Laptop.\n3. Laden Sie Anna ein, den Laptop gemeinsam anzuschauen.\n\n"
    "Schreiben Sie ca. 80–100 Wörter. Vergessen Sie Anrede und Gruß nicht!"
)
MUSTER_SCHREIBEN_1 = (
    "Betreff: Mein neuer Laptop\nLiebe Anna,\n"
    "wie geht es dir? Ich hoffe, dir geht es gut. Mir geht es sehr gut. Ich möchte dir eine schöne Nachricht erzählen. Ich habe mir einen neuen Laptop gekauft, weil ich ihn für mein Studium und meine Arbeit brauche.\n"
    "Mein Laptop ist von der Marke HP. Er ist silberfarben, hat einen 15-Zoll-Bildschirm und 500 GB Speicherplatz. Ich finde ihn sehr modern und praktisch. Er wird mir bei meiner Arbeit wirklich helfen und meine Aufgaben schneller und professioneller machen.\n"
    "Hast du am Freitagabend Zeit? Wir können uns treffen und den neuen Laptop gemeinsam ausprobieren. Ich freue mich schon sehr auf unser Treffen.\n"
    "Liebe Grüße\nDein Freund"
)
SCHREIBEN_2 = (
    "Teil 2 · Meinung äußern (25 Minuten)\n"
    "Diskussionssendung im Fernsehen: „Fremdsprachen im Kindergarten“. Schreiben Sie Ihre Meinung (ca. 80 Wörter).\n\n"
    "Gästebuch · Laura (12.10., 18:30)\n"
    "Ich finde es sehr sinnvoll, dass Kinder schon im Kindergarten Fremdsprachen lernen. In diesem Alter lernen sie besonders schnell und haben keine Angst davor, Fehler zu machen. "
    "So können sie später leichter weitere Sprachen lernen und bessere Chancen im Beruf haben. Natürlich sollte aber auch genügend Zeit für die Muttersprache bleiben."
)
MUSTER_SCHREIBEN_2 = (
    "Ich stimme Laura größtenteils zu. Fremdsprachen im Kindergarten können Kindern viele Vorteile bringen. In jungen Jahren sind Kinder sehr offen und lernen neue Wörter und Ausdrücke fast spielerisch. "
    "Besonders durch Lieder, Spiele und Geschichten macht das Lernen Spaß und bleibt lange im Gedächtnis. Außerdem haben die Kinder später in der Schule weniger Schwierigkeiten und bessere Chancen im Beruf, weil sie mehrsprachig sind.\n"
    "Trotzdem sollten wir nicht vergessen, wie wichtig die Muttersprache ist. Kinder müssen ihre eigene Sprache gut beherrschen, um richtig denken, fühlen und sich ausdrücken zu können. "
    "Deshalb sollte im Kindergarten ein gutes Gleichgewicht zwischen der Fremdsprache und der Muttersprache gefunden werden.\n"
    "Zusammenfassend finde ich, dass Fremdsprachen im Kindergarten eine sehr gute Idee sind, wenn sie kindgerecht und in Maßen vermittelt werden."
)
SCHREIBEN_KEY = "Kalit S. 1: erkin yozma ish, Musterlösung steht im Buch. Bewerte einen eigenen Text zur Aufgabe (Inhaltspunkte, Anrede / Gruß bzw. Meinung mit Begründung, kausale Konnektoren) in B1-Niveau."

# ---------- Sprechen (pp. 21-24) ----------

SPRECHEN_1 = (
    "Teil 1 · Gemeinsam etwas planen\n"
    "Stellen Sie im Sprachkurs eine Stadt in Deutschland oder Österreich vor. Planen Sie gemeinsam.\n\n"
    "Besprechen Sie folgende Punkte.\n"
    "1. Welche Stadt? Entscheiden Sie sich für eine Stadt und nennen Sie ihren Namen.\n"
    "2. Welche Informationen? Einwohnerzahl, Wirtschaft, Arbeitsplätze, Industrie, Tourismus usw.\n"
    "3. Wer macht was? Verteilen Sie die Aufgaben für die Präsentation.\n"
    "4. Materialien? Bilder, Karten, Diagramme, Texte usw."
)
MUSTER_SPRECHEN_1 = (
    "Welche Stadt?\n"
    "Kandidat 1: Ich würde gern Berlin präsentieren. Berlin ist die Hauptstadt Deutschlands und eine sehr große und interessante Stadt. Dort gibt es viele Sehenswürdigkeiten, Parks, Museen und kulturelle Veranstaltungen.\n"
    "Kandidat 2: Ich finde Berlin auch eine gute Wahl. Über Berlin haben wir viel zu berichten. Die Stadt hat eine spannende Geschichte und ist heute ein wichtiges Zentrum für Politik, Kultur, Wissenschaft und Wirtschaft.\n\n"
    "Welche Informationen?\n"
    "Kandidat 1: Ich kenne einen Bekannten, der in Berlin lebt. Er kann uns bestimmt viele Tipps und Informationen geben. Wir können ihn über das Leben in Berlin, die Arbeitsmöglichkeiten und die Freizeitangebote fragen.\n"
    "Kandidat 2: Außerdem können wir im Internet recherchieren. Dort finden wir viele Informationen über die Bevölkerung, die Wirtschaft, die Geschichte, das Wetter, das Verkehrssystem und vieles mehr.\n\n"
    "Wer macht was?\n"
    "Kandidat 1: Ich glaube, ich kann die Hauptinformationen sammeln und den Text schreiben. Ich kümmere mich um die Fakten über Bevölkerung, Wirtschaft und Sehenswürdigkeiten.\n"
    "Kandidat 2: Ich kümmere mich um die Bilder. Ich suche schöne Fotos von Berlin, lade sie herunter, bearbeite sie und füge sie in die Präsentation ein. Außerdem kann ich die Informationen über Geschichte und Kultur vorbereiten.\n\n"
    "Materialien?\n"
    "Kandidat 1: Für unsere Präsentation brauchen wir einen Beamer, einen Lautsprecher, einen Laptop und natürlich eine stabile Internetverbindung.\n"
    "Kandidat 2: Ja, und wir sollten auch Stifte, Papier und eventuell Karten oder Diagramme vorbereiten. So wird unsere Präsentation anschaulich und interessant."
)
SPRECHEN_2 = (
    "Teil 2 · Präsentation: Auto oder öffentlicher Verkehr?\n"
    "Vorbereitung: 5 Minuten · Sprechzeit: 2–3 Minuten. Strukturieren Sie Ihre Präsentation klar.\n\n"
    "Besprechen Sie folgende Punkte.\n"
    "1. Erfahrung: Erzählen Sie von Ihren Erfahrungen mit dem Auto und mit öffentlichen Verkehrsmitteln.\n"
    "2. Situation: Beschreiben Sie die Situation in Ihrer Stadt.\n"
    "3. Vorteile: Nennen Sie die Vorteile vom Auto und vom öffentlichen Verkehr.\n"
    "4. Nachteile: Nennen Sie die Nachteile vom Auto und vom öffentlichen Verkehr.\n"
    "5. Meinung: Sagen Sie Ihre Meinung und geben Sie eine Empfehlung."
)
MUSTER_SPRECHEN_2 = (
    "1. Erfahrung: Ich fahre jeden Tag mit öffentlichen Verkehrsmitteln zur Schule, aber manchmal fährt mich mein Vater mit dem Auto. Mit dem Bus oder der Straßenbahn bin ich meistens schneller im Stadtzentrum, besonders wenn viel Verkehr ist.\n"
    "2. Situation: In meiner Stadt nutzen die meisten Menschen öffentliche Verkehrsmittel wie Bus, Straßenbahn und U-Bahn. Sie sind günstig und praktisch. Trotzdem gibt es auch viele Autos auf den Straßen, besonders zu den Stoßzeiten. Dann gibt es oft Staus und die Luft ist nicht mehr so sauber.\n"
    "3. Vorteile: Mit dem Auto kann man die Überfüllung im öffentlichen Verkehr vermeiden. Man ist flexibler und kann sein Ziel schnell erreichen. Im Auto fühlt man sich auch ungestört, man kann Musik hören oder telefonieren. Öffentliche Verkehrsmittel sind dagegen günstiger und umweltfreundlicher, und man muss sich keine Sorgen um Parkplätze machen.\n"
    "4. Nachteile: Mit dem Auto muss man für Benzin, Reparaturen und Versicherung viel Geld ausgeben. Außerdem stoßen Autos Abgase aus und verursachen Staus. Öffentliche Verkehrsmittel sind manchmal überfüllt, besonders zu den Stoßzeiten, und wenn es Verspätungen gibt, kommt man nicht pünktlich an.\n"
    "5. Meinung: Meiner Meinung nach sind öffentliche Verkehrsmittel in einer Stadt die bessere Wahl, weil sie bequem, sicher und umweltfreundlich sind. Natürlich braucht man manchmal ein Auto, aber man sollte es nur dann benutzen, wenn es wirklich nötig ist."
)

# ---------- Wortschatz (p. 25) ----------

_REDEWENDUNGEN = [
    ("einen Wunsch haben", "eine Sehnsucht oder einen Herzenswunsch haben", "Ich habe den Wunsch, einmal die Welt zu bereisen."),
    ("in Anspruch nehmen", "etwas nutzen oder verwenden", "Viele Menschen nehmen diese Möglichkeit in Anspruch."),
    ("zur Verfügung stehen", "bereit sein, genutzt zu werden", "Mein Bruder steht mir immer mit Rat und Tat zur Verfügung."),
    ("Rücksicht nehmen auf + Akk.", "jemanden oder etwas berücksichtigen", "Wir sollten mehr Rücksicht auf ältere Menschen nehmen."),
    ("sich interessieren für + Akk.", "Interesse an etwas haben", "Ich interessiere mich sehr für andere Kulturen."),
    ("sich kümmern um + Akk.", "sich um jemanden oder etwas sorgen", "Meine Mutter kümmert sich immer um unsere Familie."),
    ("Angst haben vor + Dat.", "Furcht oder Besorgnis haben", "Ich habe Angst vor Prüfungen."),
    ("sich vorbereiten auf + Akk.", "sich im Voraus auf etwas einstellen", "Ich bereite mich auf die Prüfung gut vor."),
    ("verantwortlich sein für + Akk.", "die Verantwortung für etwas haben", "Er ist verantwortlich für das Projekt."),
    ("die Möglichkeit haben", "eine Gelegenheit oder Chance besitzen", "Wir haben die Möglichkeit, an einem Austauschprogramm teilzunehmen."),
]
WORDS = [{"word": w, "translation": expl, "example": ex, "group": "Wichtige Redewendungen für Unterricht 1"} for w, expl, ex in _REDEWENDUNGEN]


def items() -> list[dict]:
    return [
        base(L, "frage", 1, "Frage des Themas: Meine Freizeitaktivitäten", page=5, prompt=FRAGE_PROMPT, questions=FRAGE_QUESTIONS,
             min_duration=0, max_duration=RECORDER_CAP_SECONDS, metadata={"key_source": "Buch S. 5 (Fragen ohne Schlüssel: freie Antwort)"}),
        base(L, "grammatik", 1, "Grammatik: Kausale Angaben", page="6-12",
             rules=[
                 {"title": "Kausale Angaben: weil · da", "html": _WEIL_DA},
                 {"title": "Kausale Angaben: denn · deshalb", "html": _DENN_DESHALB},
                 {"title": "Kausale Angaben: deswegen · aufgrund", "html": _DESWEGEN_AUFGRUND},
             ],
             exercises=[], metadata={"key_source": "Buch S. 6-8: Regeln"}),
        *_aufgaben(),
        base(L, "lesen", 1, "Lesen · Aufgabe 1: Alltagszufriedenheit in Deutschland", page=13, instruction="a) Lesen Sie den Text. b) Richtig oder falsch? Kreuzen Sie an.",
             metadata={"key_source": "kalit S. 1 (Lesen 1: 1R 2R 3F 4F 5R)"},
             passages=[{"title": "Alltagszufriedenheit in Deutschland", "text": TEXT_L1}],
             questions=[tf(s, v) for s, v in _L1]),
        base(L, "lesen", 2, "Lesen · Aufgabe 2: Kausale Angaben", page=14, instruction="Ergänzen Sie die Lücken.",
             metadata={"key_source": "kalit S. 1 (Lesen 2; deshalb / deswegen austauschbar laut Buch S. 8)"},
             passages=[{"title": "Ergänzen Sie die Lücken", "text": "Wörter: " + WORDBOX_L2}],
             questions=[gap("Ergänzen Sie.", s.replace("___", "[[1]]", 1), {"1": {"accepted": a, "options": _OPTIONS_L2}}) for s, a in _L2]),
        base(L, "lesen", 3, "Lesen · Aufgabe 3: Am Wochenende", page=15, instruction="Lesen Sie den Text. Richtig oder falsch?",
             metadata={"key_source": "kalit S. 1 (Lesen 3: 1F 2R 3F 4R 5R 6F)"},
             passages=[{"title": "Am Wochenende", "text": TEXT_L3}],
             questions=[tf(s, v) for s, v in _L3]),
        base(L, "hoeren", 1, "Hören · Aufgabe 1: Ein Interview mit einem Fußballspieler", page=16, instruction="Hören Sie das Interview mit Franz Bauer. Richtig oder falsch?",
             metadata={"audio_label": "B1-01.1", "key_source": "kalit S. 1 (Hören 1: 1R 2F 3R 4F 5F 6R)"}, audio_file="B1-01.1.mp3",
             questions=[tf(s, v) for s, v in _H1]),
        base(L, "hoeren", 2, "Hören · Aufgabe 2: Katrin und Ralf", page="17-18", instruction="Hören Sie den Dialog und ergänzen Sie die Lücken. (Teil 1: 1–6, Teil 2: 7–12)",
             metadata={"audio_label": "B1-01.2-3", "key_source": "kalit S. 1 (Hören 2: 12 Lücken)"}, audio_file="B1-01.2-3.mp3",
             questions=[gap("Teil 1 · Hören Sie den Dialog und ergänzen Sie die Lücken (1–6).", _DIALOG_TEIL1.replace("\n", " "), {k: v for k, v in _H2_KEY.items() if int(k) <= 6}, points=6),
                        gap("Teil 2 · Hören Sie weiter und ergänzen Sie die Lücken (7–12).", _DIALOG_TEIL2.replace("\n", " "), {k: v for k, v in _H2_KEY.items() if int(k) > 6}, points=6)]),
        base(L, "schreiben", 1, "Schreiben · Aufgabe 1: E-Mail „Mein neuer Laptop“", page=19, prompt=SCHREIBEN_1, task_type="email", audience="E-Mail an Ihre Freundin Anna.",
             ai_instructions=SCHREIBEN_KEY + "\n\nMusterlösung des Buchs:\n" + MUSTER_SCHREIBEN_1, metadata={"key_source": "kalit S. 1 (erkin yozma ish); Musterlösung des Buchs nur serverseitig"}),
        base(L, "schreiben", 2, "Schreiben · Teil 2: Meinung äußern", page=20, prompt=SCHREIBEN_2, task_type="opinion", audience="Gästebuch einer Diskussionssendung im Fernsehen.",
             ai_instructions=SCHREIBEN_KEY + "\n\nMusterlösung des Buchs:\n" + MUSTER_SCHREIBEN_2, metadata={"key_source": "kalit S. 1 (erkin yozma ish); Musterlösung des Buchs nur serverseitig"}),
        base(L, "sprechen", 1, "Sprechen · Teil 1: Gemeinsam etwas planen", page="21-22", topic="Gemeinsam etwas planen", prompt=SPRECHEN_1,
             questions=["Welche Stadt?", "Welche Informationen?", "Wer macht was?", "Materialien?"], sample_answer=MUSTER_SPRECHEN_1, response_type="dialog",
             min_duration=0, max_duration=RECORDER_CAP_SECONDS, metadata={"key_source": "Buch S. 22: Musterlösung (Dialog), keine Einzelantwort"}),
        base(L, "sprechen", 2, "Sprechen · Teil 2: Präsentation „Auto oder öffentlicher Verkehr?“", page="23-24", topic="Auto oder öffentlicher Verkehr?", prompt=SPRECHEN_2,
             questions=["Erfahrung", "Situation", "Vorteile", "Nachteile", "Meinung"], sample_answer=MUSTER_SPRECHEN_2, response_type="monolog",
             preparation_time=300, min_duration=0, max_duration=RECORDER_CAP_SECONDS, metadata={"key_source": "Buch S. 24: Musterlösung (Beispiel), keine Einzelantwort"}),
        base(L, "wortschatz", 1, "Wortschatz: Wichtige Redewendungen für Unterricht 1", page=25, words=WORDS, exercises=[], auto_practice=False,
             metadata={"key_source": "Buch S. 25: Erklärung und Beispiel stehen deutsch im Buch (keine Übersetzung im Buch)"}),
    ]
