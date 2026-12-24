"""Unterricht 2 — Meine Ziele für die Zukunft — Grammatik: Finalsätze: damit · um … zu (book pages 26-42).

26 cover, 27 Frage des Themas (Was planen Sie in der Zukunft?), 28 Grammatik (damit / um … zu), 29-31 Aufgaben 1-3 (Sätze weiterschreiben), 32-34 Lesen (Aufgabe 1 Die Berufswahl: Nomen ergänzen,
Aufgabe 2 Ich werde Architekt R/F, Aufgabe 3 Ich werde Ärztin R/F), 35-37 Hören (Aufgabe 1 + 2 Martha und Max, B1-02.1-2; Aufgabe 3 Der neue Job, B1-02.3), 38-39 Schreiben (Teil 1 informeller Brief,
Teil 2 Beitrag), 40-41 Sprechen (Teil 1 Gemeinsam planen, Teil 2 Präsentation Kinder oder Karriere), 42 Wortschatz.

Keys (kalit p. 1): Lesen 1-3, Hören 1-3 have keys; Grammatik Aufgaben 1-3 are open (written tasks), Schreiben / Sprechen free (the book prints a Muster)."""

from . import RECORDER_CAP_SECONDS, base, bank_line, gap_bank, grammatik_aufgaben, redewendungen, schreiben, sprechen, tf

L = 2
LESSON_TITLE = "Meine Ziele für die Zukunft"
LESSON_DESCRIPTION = "Thema: Meine Ziele für die Zukunft · Grammatik: Finalsätze: damit, um … zu"
AUDIO = {"vizu-b1buch-l02-hoeren-01": "B1-02.1-2.mp3", "vizu-b1buch-l02-hoeren-02": "B1-02.1-2.mp3", "vizu-b1buch-l02-hoeren-03": "B1-02.3.mp3"}
RESOURCE_AUDIO: list = []

IMAGES = [
    ("s27_studieren.webp", "EINFUEHRUNG", "Foto: junger Mann schreibt konzentriert an einem Tisch (Buch, S. 27)", "Frage des Themas „Was planen Sie in der Zukunft?“."),
    ("s27_zeugnis.webp", "EINFUEHRUNG", "Foto: lächelnde junge Frau hält ein Zeugnis mit Bestnote (Buch, S. 27)", "Frage des Themas „Was planen Sie in der Zukunft?“."),
    ("s27_reisen.webp", "EINFUEHRUNG", "Foto: Wanderer mit Rucksack blickt über ein Bergtal bei Sonnenuntergang (Buch, S. 27)", "Frage des Themas „Was planen Sie in der Zukunft?“."),
    ("s33_hochhaeuser.webp", "LESEN", "Foto: Wolkenkratzer einer Großstadt am Wasser (Buch, S. 33)", "Bild zum Text „Ich werde Architekt“."),
    ("s34_aerztin.webp", "LESEN", "Foto: Ärztin mit Stethoskop schreibt in ihrer Praxis (Buch, S. 34)", "Bild zum Text „Ich werde Ärztin“."),
    ("s36_freunde.webp", "HOEREN", "Foto: drei Freunde im Park, einer spielt Gitarre (Buch, S. 36)", "Bild zum Dialog „Martha und Max“."),
]

# ---------- Frage des Themas (p. 27) ----------

FRAGE_PROMPT = "Was planen Sie in der Zukunft?"
FRAGE_QUESTIONS = [
    "1. Ich möchte in Zukunft studieren. Ich plane, an einer guten Universität zu studieren und meinen Traumberuf zu lernen. Einleitung: In der Zukunft habe ich viele Pläne. Schluss: Daran arbeite ich jeden Tag.",
    "2. Ich möchte eine gute Karriere aufbauen. Ich will in meinem Beruf erfolgreich sein, Erfahrung sammeln und Verantwortung übernehmen. Einleitung: Ein weiterer Plan ist meine Karriere. Schluss: Ich gebe mein Bestes, um meine Ziele zu erreichen.",
    "3. Ich möchte viel reisen und die Welt entdecken. Ich plane, verschiedene Länder zu besuchen, neue Kulturen kennenzulernen und schöne Erinnerungen zu sammeln. Einleitung: Außerdem möchte ich die Welt entdecken. Schluss: Das Leben ist eine Reise, und ich möchte sie genießen.",
]

# ---------- Grammatik (pp. 28-31) ----------

_DAMIT = (
    "<p><b>Ziel oder Zweck ausdrücken</b></p>"
    "<p><b>1. DAMIT</b></p>"
    "<p><b>Regel:</b> „damit“ benutzt man vor allem, wenn die zwei Sätze <b>verschiedene Subjekte</b> haben (bei gleichem Subjekt ist es auch möglich).</p>"
    "<p><b>Struktur:</b> Hauptsatz + , <b>damit</b> + Subjekt + … + Verb. Das <b>Verb</b> steht am Ende.</p>"
    "<p><b>Beispiele:</b></p><ul>"
    "<li>Ich lerne Deutsch, <b>damit ich</b> in Deutschland arbeiten <b>kann</b>.</li>"
    "<li>Meine Eltern sparen Geld, <b>damit ich</b> studieren kann.</li>"
    "<li>Wir trainieren viel, <b>damit wir</b> gesund bleiben.</li>"
    "<li>Er erklärt alles langsam, <b>damit die Schüler ihn verstehen können</b>.</li></ul>"
)
_UM_ZU = (
    "<p><b>2. UM … ZU</b></p>"
    "<p><b>Regel:</b> „um … zu“ benutzt man, wenn beide Sätze <b>dasselbe Subjekt</b> haben.</p>"
    "<p><b>Struktur:</b> Hauptsatz + , <b>um</b> + … + <b>zu</b> + <b>Infinitiv</b>. Nach „zu“ kommt der <b>Infinitiv</b>.</p>"
    "<p><b>Beispiele:</b></p><ul>"
    "<li>Ich lerne Deutsch, <b>um</b> in Deutschland <b>zu</b> arbeiten.</li>"
    "<li>Er spart Geld, <b>um</b> ein Auto <b>zu</b> kaufen.</li>"
    "<li>Wir üben jeden Tag, <b>um</b> die Prüfung <b>zu</b> bestehen.</li>"
    "<li>Sie geht früh schlafen, <b>um</b> fit <b>zu</b> bleiben.</li></ul>"
)

_A1 = ["Der Arzt gibt mir Medikamente, damit", "Meine Schwester ruft mich an, damit", "Die Eltern kaufen ihrem Kind Bücher, damit", "Der Chef erklärt die Aufgabe noch einmal, damit",
       "Wir fahren früher los, damit", "Der Lehrer schreibt neue Wörter an die Tafel, damit"]
_A2 = ["Ich besuche einen Sprachkurs, um", "Er spart seit Monaten Geld, um", "Wir fahren mit dem Fahrrad, um", "Sie liest deutsche Nachrichten, um", "Der Student macht ein Praktikum, um",
       "Ich benutze mein Handy nur kurz, um"]
_A3 = ["Meine Freundin lernt jeden Abend,", "Der Vater arbeitet auch am Wochenende,", "Wir gehen in die Bibliothek,", "Die Lehrerin wiederholt die Frage,", "Ich mache jeden Morgen Sport,",
       "Die Eltern kontrollieren die Internetnutzung ihrer Kinder,", "Er sieht deutsche Filme ohne Untertitel,", "Wir kaufen online Tickets,"]

# ---------- Lesen (pp. 32-34) ----------

BANK_L1 = ["Arbeitsplatz", "Berufsentscheidung", "Arbeit", "Verbrechen", "Personal", "Studien", "Dinge", "Ausbildung", "Arbeitsmarkt", "Fächern", "Fähigkeiten", "Suche (Beispiel)"]
TEXT_L1 = (
    "Wenn man auf der Suche nach dem richtigen Beruf ist, muss man zwei [[1]] beachten. Erstens: Welche Interessen und [[2]] bringen die jungen Leute mit? Und zweitens: Welcher Beruf bietet gute Zukunftsaussichten und einen sicheren [[3]]?\n"
    "Grundlage für jede [[4]] sollten natürlich das Interesse und das Können sein. Aber auch über die Berufsperspektiven sollte man nachdenken.\n"
    "[[5]] zum Thema Berufe mit Zukunft haben ergeben, dass Fachkräfte mit einer [[6]] in den Bereichen Technik, Naturwissenschaften oder Mathematik beste Chancen auf dem [[7]] haben. Auch Ärzte oder Krankenschwestern bzw. Krankenpfleger werden benötigt.\n"
    "Im Bereich der Altenpflege gibt es schon jetzt zu wenig [[8]].\n"
    "Polizisten und Anwälte werden ebenfalls immer [[9]] finden, denn das [[10]] stirbt leider nicht aus. Für Lehrer in den [[11]] Deutsch und Geschichte, für Übersetzer und für Verkäufer bestehen nicht so gute Zukunftsaussichten."
)
_KEY_L1 = {"1": "Dinge", "2": "Fähigkeiten", "3": "Arbeitsplatz", "4": "Berufsentscheidung", "5": "Studien", "6": "Ausbildung", "7": "Arbeitsmarkt", "8": "Personal", "9": "Arbeit", "10": "Verbrechen", "11": "Fächern"}
TEXT_L2 = (
    "Mein Traumberuf ist Architekt. Ich interessiere mich schon seit meiner Kindheit für Gebäude und Design. Deshalb möchte ich Architektur studieren, um moderne und schöne Häuser zu entwerfen.\n"
    "Ich lerne jeden Tag Deutsch, damit ich später auch in Deutschland arbeiten kann. Außerdem verbessere ich meine Mathematikkenntnisse, um gute Lösungen für Bauprojekte zu finden.\n"
    "Ich möchte kreativ sein und verantwortungsvoll arbeiten. Deshalb übe ich mit verschiedenen Computerprogrammen, damit ich professionelle Pläne erstellen kann.\n"
    "In der Zukunft möchte ich Häuser bauen, damit sich die Menschen darin sicher und wohl fühlen."
)
_L2 = [("Der Autor möchte Lehrer werden.", False), ("Er möchte Architektur studieren, um moderne Häuser zu entwerfen.", True), ("Er lernt Deutsch, damit er später in Deutschland arbeiten kann.", True),
       ("Mathematik ist für ihn nicht wichtig.", False), ("Er möchte Häuser bauen, damit sich die Menschen wohl fühlen.", True)]
TEXT_L3 = (
    "Mein Traumberuf ist Ärztin. Ich möchte Medizin studieren, um kranken Menschen zu helfen.\n"
    "Ich lerne fleißig Biologie und Chemie, damit ich später eine gute Ärztin werde. Außerdem verbessere ich meine Kommunikationsfähigkeiten, um gut mit den Patienten zu sprechen.\n"
    "Ich arbeite regelmäßig im Krankenhaus als Praktikantin, damit ich mehr Erfahrung sammeln kann. Mein Ziel ist es, Menschen zu behandeln und ihr Leben zu verbessern.\n"
    "In Zukunft möchte ich in einem modernen Krankenhaus arbeiten, damit ich vielen Menschen helfen kann."
)
_L3 = [("Die Autorin möchte Ärztin werden.", True), ("Sie möchte Medizin studieren, um kranken Menschen zu helfen.", True), ("Sie lernt keine Biologie.", False),
       ("Sie macht ein Praktikum im Krankenhaus.", True), ("Sie möchte später vielen Menschen helfen.", True)]

# ---------- Hören (pp. 35-37) ----------

BANK_H1 = ["eingeladen", "Wochenende", "eifersüchtig", "Egoismus", "Freund", "Mountainbike-Touren"]
INTRO_H1 = "Martha und Max sind schon seit zwei Jahren zusammen, aber sie leben nicht zusammen. Nun hat Martha Benjamin, einen guten Freund aus ihrer Studienzeit, wieder getroffen und möchte mit ihm am Wochenende zum Skifahren gehen."
TEXT_H1 = (
    "Martha: Du, ich denke, das wird richtig toll. Seine Eltern sind auf ihrer Hütte in den Bergen, und er fährt übers [[1]] zu ihnen. Ich finde das wahnsinnig nett von ihm, dass er mich dazu [[2]] hat! "
    "Max: ... Martha: Max? Max: Hmm? Martha: Was ist denn? Was hast du denn? "
    "Max: Was ich habe? Du erzählst mir so einfach, dass du das Wochenende mit einem anderen Mann und seinen Eltern in den Bergen verbringst und fragst mich dann ganz unschuldig, was ich habe? "
    "Martha: Max, komm, du bist doch wohl nicht etwa [[3]]? Max: Natürlich nicht! Martha: Aber warum bist du dann so wütend? "
    "Max: Du kommst noch nicht einmal auf die Idee, dass du mich vielleicht fragen könntest, ob es mir recht ist! Du bist einfach das Wochenende nicht da, hast eine schöne Zeit mit einem anderen Mann und ich bin dir ganz egal! So was von [[4]] habe ich ja noch nie erlebt! "
    "Martha: Ach ja, und wenn du deine [[5]] planst, hast du mich da jemals gefragt? Max: Das ist ja was anderes, das mache ich mit meinen Freunden! Martha: Ich fahre auch mit einem [[6]] zum Skifahren! Max: Aber das ist ein Mann!"
)
_KEY_H1 = {"1": "Wochenende", "2": "eingeladen", "3": "eifersüchtig", "4": "Egoismus", "5": "Mountainbike-Touren", "6": "Freund"}
BANK_H2 = ["vertrauen", "enttäuscht", "Ruhe", "liebe", "Problem", "Schwiegereltern"]
TEXT_H2 = (
    "Max: Vielleicht wären sie gern deine zukünftigen [[1]]? ... "
    "Martha: ... Aber ich muss schon zugeben, so ganz toll würde ich das auch nicht finden. Du musst mir halt [[2]]. "
    "Max: Das tue ich ja, Martha. Aber dass du nicht vorher mit mir darüber redest und es mit mir besprichst, ob du die Einladung annehmen sollst oder nicht – das hat mich echt [[3]]. "
    "Max: Vielleicht sollten wir noch eine Nacht darüber schlafen und morgen noch einmal darüber reden, in aller [[4]]. Martha: Ich [[5]] dich doch! Max: Ich dich doch auch. Das ist ja das [[6]]!"
)
_KEY_H2 = {"1": "Schwiegereltern", "2": "vertrauen", "3": "enttäuscht", "4": "Ruhe", "5": "liebe", "6": "Problem"}
BANK_H3 = ["Arbeit", "Messe", "Nachteil", "Stelle", "Englischkurs", "Karrieremöglichkeiten", "Urlaubstage", "Schule", "Dienstreisen (2 ×)", "Fremdsprachenkenntnisse", "Besprechungen", "Meeting", "Präsentation"]
TEXT_H3 = (
    "Conrad: Hallo Ute, wie geht’s? Ute: Danke, gut. Und dir? Conrad: Auch gut. Ich habe viel zu tun. Was macht dein neuer Job? "
    "Ute: Ich bin mit meinem neuen Job sehr zufrieden, er ist sehr interessant. Ich verdiene mehr als bei meiner alten Stelle und habe auch bessere [[1]]. Außerdem ist die [[2]] viel abwechslungsreicher. "
    "Conrad: Ja, ich kann mich noch daran erinnern, dass du deinen alten Job ein bisschen langweilig fandest, oder? "
    "Ute: Ja, das stimmt. Der einzige [[3]] ist, dass ich jetzt weniger [[4]] habe. Aber ich muss viele [[5]] machen und die sind ja auch ein bisschen wie Urlaub. "
    "Conrad: Ich weiß nicht. Wenn ich auf [[6]] bin, renne ich von einem [[7]] zum nächsten und habe keine Zeit, die Stadt zu besichtigen. "
    "Ute: Na ja, mal sehen. Jedenfalls muss ich nächste Woche nach Hannover, um unsere Produkte auf einer [[8]] zu präsentieren. Die [[9]] ist auf Englisch, das ist auch neu für mich. "
    "Conrad: Sprichst du denn so gut Englisch? "
    "Ute: Mein Englisch muss ich noch ein bisschen verbessern, aber die Firma bezahlt einen [[10]] für mich und eine Kollegin. Wie sind deine [[11]]? "
    "Conrad: Gut. Wir haben ja [[12]] auf Deutsch, Englisch oder Französisch. "
    "Ute: Ach, Französisch, das muss ich auch noch lernen. "
    "Conrad: Das schaffst du schon. Du warst ja auch in der [[13]] immer sehr fleißig ..."
)
_KEY_H3 = {"1": "Karrieremöglichkeiten", "2": "Arbeit", "3": "Nachteil", "4": "Urlaubstage", "5": "Dienstreisen", "6": "Dienstreisen", "7": "Meeting", "8": "Messe", "9": "Präsentation",
           "10": "Englischkurs", "11": "Fremdsprachenkenntnisse", "12": "Besprechungen", "13": "Schule"}

# ---------- Schreiben (pp. 38-39) ----------

SCHREIBEN_1 = (
    "Teil 1 · Informeller Brief: Ein Film\n"
    "Schreiben Sie einen informellen Brief (ca. 120 Wörter) an Ihren Freund / Ihre Freundin.\n\n"
    "Schreiben Sie etwas über:\n1. einen Film, den Sie vor Kurzem gesehen haben: Titel, Art des Films, Ihre Meinung dazu.\n"
    "2. die Hauptfigur und die Geschichte: Was passiert im Film?\n3. Ihre Empfehlung: Warum soll Ihr Freund / Ihre Freundin diesen Film auch sehen?\n\n"
    "Schreiben Sie etwa 100–120 Wörter."
)
MUSTER_1 = (
    "Lieber Haytam,\n"
    "wie geht’s dir? Hoffentlich ist alles gut. Mir geht es zurzeit super.\n"
    "Gestern habe ich einen guten Film im Kino gesehen. Der Film heißt „Lupin“.\n"
    "Er ist ein französischer Film. Der Film war sehr interessant und fantastisch. Besonders die Musik war wunderbar und harmonierte perfekt mit dem Film.\n"
    "Im Film geht es um Assane Diop, der als Teenager eine schreckliche Erfahrung machen muss: Sein geliebter Vater wird eines Verbrechens bezichtigt, das dieser Assanes Ansicht nach nie begangen hat. Kurz nach seiner Verhaftung stirbt sein Vater im Gefängnis.\n"
    "Was mir am besten gefallen hat, war, dass Assane sein Leben der Unschuld seines Vaters widmet. Das war so emotional.\n"
    "Wie wäre es, wenn wir am Freitagabend zusammen ins Kino gehen und diesen Film sehen? Ich bin sicher, er wird dir gefallen.\n"
    "Lass schnell von dir hören!\nLiebe Grüße"
)
SCHREIBEN_2 = (
    "Teil 2 · Einen kleinen Beitrag schreiben\n"
    "Schreiben Sie einen kurzen Beitrag (ca. 80–100 Wörter) für ein Online-Magazin / ein Forum.\n\n"
    "Aufgabe: Schreiben Sie einen Beitrag zum Thema „Arbeit am Feiertag und Sonntag verbieten“. Gehen Sie dabei auf die folgenden Punkte ein:\n"
    "1. Ihre Meinung zum Thema: Sind Sie dafür oder dagegen? Warum?\n"
    "2. Vorteile und Nachteile: Welche Vor- und Nachteile hat es für Arbeitnehmer und Gesellschaft?\n"
    "3. Ihre Lösung / Empfehlung: Was schlagen Sie vor? Wie kann man eine gute Balance finden?"
)
MUSTER_2 = (
    "Das Thema „Arbeit an Feiertagen und Sonntagen verbieten“ finde ich sehr interessant, daher möchte ich meine Meinung dazu äußern. Ich bin der Meinung, dass man Arbeit an Feiertagen und Sonntagen grundsätzlich verbieten sollte.\n"
    "Heutzutage leiden viele Mitarbeiter unter Stress, insbesondere wenn sie unter Zeitdruck arbeiten und viele Überstunden machen. Wenn man an Feiertagen und Sonntagen nicht arbeiten muss, kann man viele Aktivitäten wie Sport, Reisen, Lesen usw. machen. "
    "Außerdem kann man sich nicht nur um seine Familie kümmern, sondern auch viele schöne Stunden mit seinen Freunden verbringen. Das hilft dabei, Stress abzubauen und Energie zu tanken, um eine neue Woche zu beginnen.\n"
    "Aus den schon genannten Gründen kann ich sagen, dass die Arbeit an Feiertagen und Sonntagen verboten werden sollte."
)

# ---------- Sprechen (pp. 40-41) ----------

SPRECHEN_1 = (
    "Teil 1 · Gemeinsam planen\n"
    "Sie möchten für 3 deutsche Kollegen, die zum ersten Mal in Ihrer Stadt sind, ein touristisches Programm organisieren.\n\n"
    "Ihre Aufgabe:\n• Machen Sie Vorschläge.\n• Fragen Sie nach Meinungen.\n• Treffen Sie gemeinsam eine Entscheidung.\n\n"
    "Planen Sie zusammen:\n1. Was besichtigen?\n2. Wie hinfahren? (Fahrrad, Auto …)\n3. Wer kommt mit?\n4. Abendessen"
)
MUSTER_S1 = (
    "Kandidat 1: Hallo! Nächste Woche kommen drei deutsche Kollegen.\n"
    "Kandidat 2: Hallo! Schön! Was möchten wir mit ihnen machen?\n"
    "Kandidat 1: Wir können ihnen die Altstadt zeigen. Dort gibt es viele schöne Gebäude.\n"
    "Kandidat 2: Gute Idee! Und was noch? Vielleicht das Waffenmuseum?\n"
    "Kandidat 1: Ja, das ist interessant. Wie fahren wir?\n"
    "Kandidat 2: Ich habe ein Auto. Ich kann fahren.\n"
    "Kandidat 1: Super! Wer kommt mit?\n"
    "Kandidat 2: Unser Chef fährt mit. Und du und ich.\n"
    "Kandidat 1: Wann machen wir das?\n"
    "Kandidat 2: Am Samstag. Vormittags Altstadt und Museum, nachmittags Kaffee trinken.\n"
    "Kandidat 1: Klingt gut! Und zum Abendessen?\n"
    "Kandidat 2: Ich kenne ein marokkanisches Restaurant. Sehr lecker!\n"
    "Kandidat 1: Perfekt! Dann machen wir das so.\n"
    "Kandidat 2: Einverstanden! Ich freue mich.\n"
    "Kandidat 1: Ich auch! Bis nächste Woche!\n"
    "Kandidat 2: Bis dann! Tschüss!"
)
SPRECHEN_2 = (
    "Teil 2 · Präsentation: Kinder oder Karriere\n"
    "Bereiten Sie eine kurze Präsentation vor und sprechen Sie dazu (ca. 2 Minuten).\n\n"
    "Ihre Aufgabe: Halten Sie eine kurze Präsentation zum Thema „Kinder oder Karriere“. Gehen Sie auf die folgenden Punkte ein:\n"
    "1. Ihre Erfahrung mit diesem Thema\n2. Die Situation in Ihrem Land / in Ihrer Umgebung\n3. Vorteile von Kindern und von Karriere\n4. Nachteile von Kindern und von Karriere\n5. Ihre Meinung: Was ist für Sie wichtiger? Warum?\n\n"
    "Tipps:\n• Sprechen Sie deutlich und in ganzen Sätzen.\n• Begründen Sie Ihre Meinung.\n• Sie können Beispiele geben."
)
MUSTER_S2 = (
    "Heute spreche ich über das Thema „Kinder oder Karriere“. Ich habe keine persönliche Erfahrung damit, aber meine Schwester ist verheiratet und hat zwei Kinder. Sie hat mir erzählt, dass sie in der Babypause eine Fortbildung gemacht hat. So hat sie bessere Chancen für den Wiedereinstieg ins Berufsleben bekommen.\n"
    "In meinem Umfeld ist die Situation ähnlich. In Marokko bleiben viele Frauen zu Hause, um sich um ihre Kinder zu kümmern. Es ist nicht immer leicht, Familie und Arbeit zu verbinden.\n"
    "Kinder haben viele Vorteile. Wenn man ein Kind hat, fühlt man sich nie allein. Die Kinder bringen Freude und Wärme in die Familie. Karriere hat auch Vorteile. Man kann viel Geld verdienen und hat mehr Möglichkeiten im Leben.\n"
    "Es gibt aber auch Nachteile. Ein Kind braucht viel Zeit und Aufmerksamkeit, und es kostet viel Geld. Für eine Karriere hat man oft wenig Zeit für die Familie und man muss viel arbeiten. Das kann anstrengend sein.\n"
    "Meiner Meinung nach ist es wichtig, zuerst eine gute Karriere aufzubauen. Wenn man einen sicheren Job hat, kann man später ein Kind bekommen und ihm ein gutes Leben ermöglichen."
)

# ---------- Wortschatz (p. 42) ----------

_REDEWENDUNGEN = [
    ("zum Ausdruck bringen", "seine Gefühle oder Meinung sagen", "Ich möchte meine Dankbarkeit zum Ausdruck bringen."),
    ("eine Entscheidung treffen", "sich für eine Möglichkeit entscheiden", "Wir müssen heute eine wichtige Entscheidung treffen."),
    ("in Betracht ziehen", "etwas als Möglichkeit denken", "Ich ziehe in Betracht, im Ausland zu studieren."),
    ("Einfluss nehmen auf", "etwas verändern oder beeinflussen", "Eltern nehmen großen Einfluss auf ihre Kinder."),
    ("eine Rolle spielen", "wichtig sein oder eine Bedeutung haben", "Kommunikation spielt eine große Rolle im Berufsleben."),
    ("Maßnahmen ergreifen", "etwas tun, um ein Ziel zu erreichen", "Wir müssen schnell Maßnahmen ergreifen, um das Problem zu lösen."),
    ("Priorität haben", "wichtiger sein als andere Dinge", "Gesundheit hat für mich oberste Priorität."),
    ("im Voraus planen", "frühzeitig Pläne machen und vorbereiten", "Wir sollten unsere Reise im Voraus planen."),
    ("sich engagieren für", "sich für etwas einsetzen und aktiv sein", "Viele junge Leute engagieren sich für Umweltschutz."),
    ("eine Herausforderung annehmen", "eine schwierige Aufgabe mit Motivation akzeptieren", "Ich nehme jede neue Herausforderung gern an."),
]


def items() -> list[dict]:
    return [
        base(L, "frage", 1, "Frage des Themas: Was planen Sie in der Zukunft?", page=27, prompt=FRAGE_PROMPT, questions=FRAGE_QUESTIONS, min_duration=0, max_duration=RECORDER_CAP_SECONDS,
             metadata={"key_source": "Buch S. 27 (Fragen ohne Schlüssel: freie Antwort)"}),
        base(L, "grammatik", 1, "Grammatik: Finalsätze: damit · um … zu", page="28-31", rules=[{"title": "Finalsätze: damit", "html": _DAMIT}, {"title": "Finalsätze: um … zu", "html": _UM_ZU}],
             exercises=[], metadata={"key_source": "Buch S. 28: Regeln"}),
        *grammatik_aufgaben(L, [("Aufgabe 1 · damit", 29, "Machen Sie die Sätze mit „damit“ weiter.", _A1), ("Aufgabe 2 · um … zu", 30, "Machen Sie die Sätze mit „um … zu“ weiter.", _A2),
                                ("Aufgabe 3 · damit / um … zu", 31, "Machen Sie die Sätze weiter. Benutzen Sie „damit“ oder „um … zu“.", _A3)],
                            "damit + Nebensatz mit Verb am Ende bei verschiedenen Subjekten; um … zu + Infinitiv bei gleichem Subjekt. Kalit-Beispiele: „…, damit ich schnell gesund werde“, „…, um Deutsch zu lernen“; "
                            "bei Aufgabe 3 gilt: gleiches Subjekt → um … zu, verschiedene Subjekte → damit"),
        base(L, "lesen", 1, "Lesen · Aufgabe 1: Die Berufswahl", page=32, instruction="Ergänzen Sie in der Zusammenfassung die Nomen. Arbeiten Sie zu zweit.",
             metadata={"key_source": "kalit S. 1 (Lesen 1: 11 Lücken; „Suche“ ist das Beispiel im Text)"}, passages=[{"title": "Die Berufswahl", "text": bank_line(BANK_L1)}],
             questions=[gap_bank("Ergänzen Sie die Nomen (1–11).", TEXT_L1.replace("\n", " "), _KEY_L1, BANK_L1)]),
        base(L, "lesen", 2, "Lesen · Aufgabe 2: Lesetext 1: Ich werde Architekt", page=33, instruction="Lesen Sie den Text. Richtig oder falsch?", metadata={"key_source": "kalit S. 1 (Lesen 2: 1F 2R 3R 4F 5R)"},
             passages=[{"title": "Ich werde Architekt", "text": TEXT_L2}], questions=[tf(s, v) for s, v in _L2]),
        base(L, "lesen", 3, "Lesen · Aufgabe 3: Lesetext 2: Ich werde Ärztin", page=34, instruction="Lesen Sie den Text. Richtig oder falsch?", metadata={"key_source": "kalit S. 1 (Lesen 3: 1R 2R 3F 4R 5R)"},
             passages=[{"title": "Ich werde Ärztin", "text": TEXT_L3}], questions=[tf(s, v) for s, v in _L3]),
        base(L, "hoeren", 1, "Hören · Aufgabe 1: Martha und Max", page=35, instruction="Hören Sie den Dialog und ergänzen Sie die Lücken (1–6). " + bank_line(BANK_H1) + "\n" + INTRO_H1,
             metadata={"audio_label": "B1-02.1-2", "key_source": "kalit S. 1 (Hören 1)"}, audio_file="B1-02.1-2.mp3", questions=[gap_bank("Ergänzen Sie die Lücken (1–6).", TEXT_H1, _KEY_H1, BANK_H1)]),
        base(L, "hoeren", 2, "Hören · Aufgabe 2: Martha und Max (Fortsetzung)", page=36, instruction="Hören Sie den Dialog und ergänzen Sie die Lücken (1–6). " + bank_line(BANK_H2),
             metadata={"audio_label": "B1-02.1-2", "key_source": "kalit S. 1 (Hören 2)"}, audio_file="B1-02.1-2.mp3", questions=[gap_bank("Ergänzen Sie die Lücken (1–6).", TEXT_H2, _KEY_H2, BANK_H2)]),
        base(L, "hoeren", 3, "Hören · Aufgabe 3: Der neue Job", page=37, instruction="Hören Sie den Text und ergänzen Sie die Lücken (1–13). " + bank_line(BANK_H3),
             metadata={"audio_label": "B1-02.3", "key_source": "kalit S. 1 (Hören 3: 13 Lücken; „Stelle“ ist ein überzähliges Wort)"}, audio_file="B1-02.3.mp3",
             questions=[gap_bank("Ergänzen Sie die Lücken (1–13).", TEXT_H3, _KEY_H3, [w.replace(" (2 ×)", "") for w in BANK_H3])]),
        schreiben(L, 1, "Schreiben · Teil 1: Informeller Brief: Ein Film", 38, SCHREIBEN_1, "letter", "Brief an Ihren Freund / Ihre Freundin.", MUSTER_1),
        schreiben(L, 2, "Schreiben · Teil 2: Einen kleinen Beitrag schreiben", 39, SCHREIBEN_2, "opinion", "Beitrag für ein Online-Magazin / ein Forum.", MUSTER_2),
        sprechen(L, 1, "Sprechen · Teil 1: Gemeinsam planen", "40", "Gemeinsam planen", SPRECHEN_1, ["Was besichtigen?", "Wie hinfahren?", "Wer kommt mit?", "Abendessen"], MUSTER_S1, "dialog"),
        sprechen(L, 2, "Sprechen · Teil 2: Präsentation: Kinder oder Karriere", "41", "Kinder oder Karriere", SPRECHEN_2,
                 ["Ihre Erfahrung", "Die Situation in Ihrem Land", "Vorteile", "Nachteile", "Ihre Meinung"], MUSTER_S2),
        redewendungen(L, _REDEWENDUNGEN, page=42),
    ]
