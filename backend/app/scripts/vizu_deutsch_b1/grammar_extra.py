"""Auto-graded grammar practice (VIZU, source "vizu") for the lessons whose book grammar pages are written worksheets only
(1, 2, 3, 8, 10, 11, 13). The worksheets stay as written tasks; these sets give the same grammar point an instant check.
The right option is written first (build.mixed shuffles it)."""

from . import exercise, gap, mc, order


def _choose(title: str, rows: list[tuple[str, str, str, str]], instruction: str) -> dict:
    """rows: sentence with ___, right word, two wrong words."""
    return exercise(title, [mc(f"{n}. {s}", [a, b, c], "A") for n, (s, a, b, c) in enumerate(rows, start=1)], instruction, source="vizu")


def _write(title: str, rows: list[tuple[str, list[str]]], instruction: str) -> dict:
    """rows: sentence with ___, accepted answers."""
    return exercise(title, [gap(f"{n}. Ergänzen Sie.", s.replace("___", "[[1]]", 1), {"1": answers}, explanation=answers[0])
                            for n, (s, answers) in enumerate(rows, start=1)], instruction, source="vizu")


def _build(title: str, sentences: list[tuple]) -> dict:
    """sentences: (right sentence, [word groups], further right orders …)."""
    return exercise(title, [order(s, tokens=list(tokens), also=list(also)) for s, tokens, *also in sentences],
                    "Bringen Sie die Satzteile in die richtige Reihenfolge.", source="vizu")


GRAMMAR: dict[int, list[dict]] = {
    1: [
        _choose("weil, denn oder deshalb?", [
            ("Ich lerne Deutsch, ___ ich in Deutschland studieren möchte.", "weil", "denn", "deshalb"),
            ("Er bleibt zu Hause, ___ er ist krank.", "denn", "weil", "deshalb"),
            ("Sie hat wenig Zeit, ___ treibt sie nur am Wochenende Sport.", "deshalb", "weil", "denn"),
            ("___ es regnet, fahren wir mit dem Bus.", "Da", "Denn", "Deshalb"),
            ("Wir kochen selbst, ___ das ist billiger.", "denn", "da", "deswegen"),
            ("Mein Handy ist kaputt, ___ kann ich dich nicht anrufen.", "deswegen", "weil", "denn"),
            ("___ des schlechten Wetters fällt das Konzert aus.", "Aufgrund", "Weil", "Deshalb"),
            ("Ich bin müde, ___ ich schlecht geschlafen habe.", "weil", "deshalb", "denn"),
        ], "Wählen Sie das richtige Wort. Achten Sie auf die Position des Verbs."),
        _build("Kausale Sätze bauen", [
            ("Ich spare Geld, weil ich eine Reise machen möchte", ["Ich", "spare", "Geld,", "weil", "ich", "eine Reise", "machen", "möchte"]),
            ("Er ist glücklich, denn er hat die Prüfung bestanden", ["Er", "ist", "glücklich,", "denn", "er", "hat", "die Prüfung", "bestanden"],
             "Er ist glücklich, denn die Prüfung hat er bestanden"),
            ("Sie ist krank, deshalb bleibt sie heute zu Hause", ["Sie", "ist", "krank,", "deshalb", "bleibt", "sie", "heute", "zu Hause"]),
        ]),
    ],
    2: [
        _choose("damit oder um … zu?", [
            ("Ich lerne jeden Tag, ___ die Prüfung zu bestehen.", "um", "damit", "weil"),
            ("Ich erkläre es noch einmal, ___ alle es verstehen.", "damit", "um", "ohne"),
            ("Sie spart Geld, ___ sich ein Auto zu kaufen.", "um", "damit", "dass"),
            ("Die Eltern arbeiten viel, ___ ihre Kinder studieren können.", "damit", "um", "statt"),
            ("Er steht früh auf, ___ pünktlich zu sein.", "um", "damit", "denn"),
            ("Sprich bitte lauter, ___ ich dich hören kann.", "damit", "um", "deshalb"),
            ("Wir fahren nach Wien, ___ dort Freunde zu besuchen.", "um", "damit", "weil"),
            ("Ich mache das Fenster zu, ___ das Baby ruhig schläft.", "damit", "um", "trotzdem"),
        ], "Gleiches Subjekt: um … zu. Verschiedene Subjekte: damit."),
        _build("Finalsätze bauen", [
            ("Ich gehe in die Bibliothek, um in Ruhe zu lernen", ["Ich", "gehe", "in die Bibliothek,", "um", "in Ruhe", "zu lernen"]),
            ("Er schreibt alles auf, damit er nichts vergisst", ["Er", "schreibt", "alles", "auf,", "damit", "er", "nichts", "vergisst"]),
            ("Wir rufen an, damit ihr nicht warten müsst", ["Wir", "rufen", "an,", "damit", "ihr", "nicht", "warten", "müsst"]),
        ]),
    ],
    3: [
        _choose("um, ohne oder statt … zu?", [
            ("Er geht aus dem Haus, ___ zu frühstücken. (Er frühstückt nicht.)", "ohne", "um", "statt"),
            ("___ zu kochen, bestellt sie eine Pizza.", "Statt", "Um", "Ohne"),
            ("Ich fahre zum Markt, ___ frisches Gemüse zu kaufen.", "um", "ohne", "statt"),
            ("Sie isst Schokolade, ___ an die Kalorien zu denken.", "ohne", "um", "statt"),
            ("___ mit dem Auto zu fahren, nimmt er das Fahrrad.", "Statt", "Ohne", "Um"),
            ("Man braucht Zeit, ___ gesund zu kochen.", "um", "statt", "ohne"),
        ], "um … zu = Ziel · ohne … zu = etwas passiert nicht · statt … zu = eine Alternative."),
        _write("Infinitiv mit zu", [
            ("Ich versuche, weniger Zucker ___ (essen).", ["zu essen"]),
            ("Er hat vergessen, Brot ___ (einkaufen).", ["einzukaufen"]),
            ("Wir haben beschlossen, öfter selbst ___ (kochen).", ["zu kochen"]),
            ("Es ist wichtig, früh ___ (aufstehen).", ["aufzustehen"]),
            ("Sie hat keine Lust, heute ___ (abwaschen).", ["abzuwaschen"]),
            ("Hast du Zeit, mir ___ (helfen)?", ["zu helfen"]),
        ], "Bei trennbaren Verben steht „zu“ in der Mitte: einzukaufen."),
    ],
    8: [
        _choose("wenn oder falls: das Verb", [
            ("Wenn man regelmäßig Sport ___, bleibt man fit.", "treibt", "treiben", "getrieben"),
            ("Falls du Fieber ___, solltest du zum Arzt gehen.", "hast", "habt", "haben"),
            ("Wenn ich mehr Zeit ___, würde ich öfter joggen.", "hätte", "habe", "hatte"),
            ("Wenn er nicht raucht, ___ er gesünder.", "lebt", "er lebt", "gelebt"),
            ("Falls es morgen regnet, ___ wir ins Fitnessstudio.", "gehen", "wir gehen", "gegangen"),
            ("___ du gesund bleiben willst, musst du genug schlafen.", "Wenn", "Als", "Dass"),
        ], "Im wenn- / falls-Satz steht das Verb am Ende; folgt der Hauptsatz, beginnt er mit dem Verb."),
        _build("Bedingungssätze bauen", [
            ("Wenn du viel Wasser trinkst, fühlst du dich besser", ["Wenn", "du", "viel Wasser", "trinkst,", "fühlst", "du", "dich", "besser"]),
            ("Falls ich krank bin, bleibe ich im Bett", ["Falls", "ich", "krank", "bin,", "bleibe", "ich", "im Bett"]),
            ("Ich gehe zum Arzt, wenn die Schmerzen nicht aufhören",
             ["Ich", "gehe", "zum Arzt,", "wenn", "die Schmerzen", "nicht", "aufhören"]),
        ]),
    ],
    10: [
        _choose("als, wenn, bevor oder nachdem?", [
            ("___ ich zum ersten Mal in Berlin war, war ich zehn Jahre alt.", "Als", "Wenn", "Nachdem"),
            ("Immer ___ wir ans Meer fahren, nehmen wir das Zelt mit.", "wenn", "als", "bevor"),
            ("___ wir losfahren, kontrollieren wir die Reifen.", "Bevor", "Nachdem", "Als"),
            ("___ sie die Tickets gebucht hatte, packte sie den Koffer.", "Nachdem", "Bevor", "Wenn"),
            ("Ruf mich an, ___ du ins Flugzeug steigst.", "ehe", "als", "nachdem"),
            ("___ er angekommen war, suchte er sein Hotel.", "Nachdem", "Ehe", "Wenn"),
        ], "als = einmal in der Vergangenheit · wenn = Gegenwart oder wiederholt · bevor / ehe = vorher · nachdem = danach."),
        _build("Temporale Nebensätze bauen", [
            ("Bevor ich verreise, mache ich eine Liste", ["Bevor", "ich", "verreise,", "mache", "ich", "eine Liste"]),
            ("Als wir ankamen, schien die Sonne", ["Als", "wir", "ankamen,", "schien", "die Sonne"]),
            ("Nachdem er gelandet war, nahm er ein Taxi", ["Nachdem", "er", "gelandet", "war,", "nahm", "er", "ein Taxi"]),
        ]),
    ],
    11: [
        _choose("obwohl, trotzdem oder trotz?", [
            ("___ es kalt ist, fährt er mit dem Fahrrad.", "Obwohl", "Trotzdem", "Trotz"),
            ("Bio-Produkte sind teuer, ___ kaufen viele Leute sie.", "trotzdem", "obwohl", "trotz"),
            ("___ des Verbots werfen manche Müll in den Wald.", "Trotz", "Obwohl", "Trotzdem"),
            ("Sie fährt Auto, ___ sie die Umwelt schützen möchte.", "obwohl", "trotzdem", "trotz"),
            ("Der Bus kommt oft zu spät, ___ nehme ich ihn jeden Tag.", "trotzdem", "obwohl", "trotz"),
            ("___ der hohen Kosten baut die Stadt neue Radwege.", "Trotz", "Trotzdem", "Obwohl"),
        ], "obwohl + Nebensatz · trotzdem + Hauptsatz (Verb direkt danach) · trotz + Genitiv."),
        _build("Konzessivsätze bauen", [
            ("Obwohl er wenig Zeit hat, trennt er den Müll", ["Obwohl", "er", "wenig Zeit", "hat,", "trennt", "er", "den Müll"]),
            ("Es regnet, trotzdem gehen wir spazieren", ["Es", "regnet,", "trotzdem", "gehen", "wir", "spazieren"]),
            ("Sie heizt wenig, obwohl es draußen friert", ["Sie", "heizt", "wenig,", "obwohl", "es", "draußen", "friert"]),
        ]),
    ],
    13: [
        _write("Der Komparativ", [
            ("Je ___ (alt) die Kinder werden, desto selbstständiger sind sie.", ["älter"]),
            ("Je mehr wir reden, desto ___ (gut) verstehen wir uns.", ["besser"]),
            ("Je größer die Familie ist, desto ___ (laut) ist es zu Hause.", ["lauter"]),
            ("Je ___ (viel) Zeit wir zusammen verbringen, desto glücklicher sind wir.", ["mehr"]),
            ("Je früher du anrufst, desto ___ (gern) komme ich.", ["lieber"]),
            ("Je länger ich warte, desto ___ (nervös) werde ich.", ["nervöser"]),
        ], "je + Komparativ …, desto / umso + Komparativ …"),
        _build("je … desto bauen", [
            ("Je mehr ich übe, desto besser spreche ich", ["Je mehr", "ich", "übe,", "desto besser", "spreche", "ich"]),
            ("Je älter mein Opa wird, desto ruhiger ist er", ["Je älter", "mein Opa", "wird,", "desto ruhiger", "ist", "er"]),
            ("Je öfter wir uns sehen, umso besser verstehen wir uns",
             ["Je öfter", "wir", "uns", "sehen,", "umso besser", "verstehen", "wir", "uns"]),
        ]),
    ],
}
