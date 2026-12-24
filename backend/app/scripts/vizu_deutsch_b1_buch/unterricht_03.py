"""Unterricht 3 — Ernährung und Essgewohnheiten — Grammatik: Infinitiv mit zu · um … zu · statt … zu · ohne … zu (book pages 43-63).

43 cover, 44 Frage des Themas, 45-46 Grammatik (Regeln), 47-50 Aufgaben 1-4 (Lücken mit Schlüssel), 51-53 Lesen (Aufgabe 1 Eine Einladung zuordnen, Aufgabe 2 Leserbriefe Lücken,
Aufgabe 3 Abendessen mit Freunden), 54-56 Hören (Teil 1-3, Guter Rat ist nicht teuer, B1-03.1-2-3), 57-58 Schreiben (E-Mail Mein neues Auto, Meinung Urlaub am Strand),
59-61 Sprechen (Teil 1 Büro einrichten mit 2 Beispielen, Teil 2 Fernsehen), 62-63 Wortschatz.

Keys (kalit): Grammatik 1-4, Lesen 1-3 and Hören 1-3 (11 / 12 / 13 Lücken) have keys; Schreiben / Sprechen free (the book prints a Musterlösung)."""

from . import wiederholung as wdh
from . import RECORDER_CAP_SECONDS, base, bank_line, exercise, gap_bank, match, redewendungen, schreiben, sprechen, text_gap

L = 3
LESSON_TITLE = "Ernährung und Essgewohnheiten"
LESSON_DESCRIPTION = "Thema: Ernährung und Essgewohnheiten · Grammatik: Infinitiv mit zu, um … zu, statt … zu, ohne … zu"
AUDIO = {"vizu-b1buch-l03-hoeren-01": "B1-03.1-2-3.mp3", "vizu-b1buch-l03-hoeren-02": "B1-03.1-2-3.mp3", "vizu-b1buch-l03-hoeren-03": "B1-03.1-2-3.mp3"}
RESOURCE_AUDIO = wdh.audio_resources(1)  # Wiederholung 1 (book pp. 64-71): audio B1-T1

IMAGES = [
    ("s44_salat.webp", "EINFUEHRUNG", "Foto: Salat mit Tomaten, Oliven und Käsewürfeln in einer weißen Schüssel (Buch, S. 44)", "Frage des Themas „Wie sind Ihre Essgewohnheiten?“."),
    ("s44_lachs.webp", "EINFUEHRUNG", "Foto: gebratener Lachs auf einem weißen Teller (Buch, S. 44)", "Frage des Themas „Wie sind Ihre Essgewohnheiten?“."),
    ("s44_haferflocken.webp", "EINFUEHRUNG", "Foto: Haferflocken mit Heidelbeeren und Banane (Buch, S. 44)", "Frage des Themas „Wie sind Ihre Essgewohnheiten?“."),
    ("s52_sora_kim.webp", "LESEN", "Foto: lachende junge Frau vor blauer Wand (Sora Kim, Buch, S. 52)", "Bild zum Leserbrief von Sora Kim."),
    ("s53_salat.webp", "LESEN", "Foto: Salat mit Tomaten und Käsewürfeln (Buch, S. 53)", "Bild zum Text „Abendessen mit Freunden“."),
    ("s53_lachs.webp", "LESEN", "Foto: gebratener Lachs mit grünem Spargel (Buch, S. 53)", "Bild zum Text „Abendessen mit Freunden“."),
    ("s57_auto.webp", "SCHREIBEN", "Foto: weißes Sportcoupé von vorn (Buch, S. 57)", "Bild zur E-Mail „Mein neues Auto“."),
    ("s58_palme.webp", "SCHREIBEN", "Foto: Palmenblätter vor blauem Himmel (Buch, S. 58)", "Bild zum Thema „Urlaub am Strand“."),
    ("s60_buero.webp", "SPRECHEN", "Foto: helles modernes Büro mit Schreibtischen und Drehstühlen (Buch, S. 60)", "Bild zum Sprechen „Büro einrichten“."),
]

# ---------- Frage des Themas (p. 44) ----------

FRAGE_PROMPT = "Wie sind Ihre Essgewohnheiten?"
FRAGE_QUESTIONS = [
    "1. Was essen Sie normalerweise zum Frühstück? Beispielantwort: Zum Frühstück esse ich meistens Haferflocken mit Obst und trinke eine Tasse Tee oder Kaffee.",
    "2. Wie oft essen Sie Obst und Gemüse? Beispielantwort: Ich esse jeden Tag Obst und Gemüse, weil sie wichtig für meine Gesundheit sind.",
    "3. Achten Sie auf eine gesunde Ernährung? Warum (nicht)? Beispielantwort: Ja, ich achte auf eine gesunde Ernährung. Ich vermeide Fast Food und esse lieber frisch gekochtes Essen, weil es mir Energie gibt.",
]

# ---------- Grammatik (pp. 45-50) ----------

_ZU = (
    "<p><b>Der Infinitiv mit „zu“ drückt Absichten, Pläne, Wünsche, Hoffnungen oder Ziele aus.</b></p>"
    "<p><b>Regeln</b></p><ol>"
    "<li>Der Infinitiv mit „zu“ wird nach bestimmten Verben, Adjektiven und Nomen verwendet.</li>"
    "<li>„zu“ steht immer direkt vor dem Infinitiv.</li>"
    "<li>Zwischen „zu“ und Infinitiv stehen keine weiteren Wörter.</li></ol>"
    "<p><b>Struktur:</b> Subjekt + Verb/Adjektiv/Nomen + <b>zu</b> + Infinitiv</p>"
    "<p><b>Typische Verben:</b> hoffen · planen · versuchen · vergessen · beginnen · lernen · wünschen · sich entscheiden · versprechen · vorhaben</p>"
    "<p><b>Beispiele:</b></p><ul>"
    "<li>Ich hoffe, Deutsch <b>zu lernen</b>.</li>"
    "<li>Wir planen, im Sommer nach Deutschland <b>zu reisen</b>.</li>"
    "<li>Er versucht, jeden Tag Sport <b>zu machen</b>.</li>"
    "<li>Ich habe vergessen, dich <b>anzurufen</b>.</li>"
    "<li>Sie beginnt, ein neues Buch <b>zu lesen</b>.</li></ul>"
    "<p><b>Merke:</b> Der Infinitiv mit „zu“ steht nach bestimmten Verben, Adjektiven und Nomen und zeigt eine <b>Absicht</b>, einen <b>Plan</b>, einen <b>Wunsch</b> oder ein <b>Ziel</b>.</p>"
)
_GRUPPEN = (
    "<p><b>Der Infinitiv kann mit oder ohne „zu“ stehen. Manchmal wird „zu“ weggelassen oder durch andere Wörter ersetzt.</b></p>"
    "<p><b>1. Infinitiv ohne „zu“</b></p>"
    "<p><b>Regeln:</b> Nach Modalverben und bestimmten Verben steht der Infinitiv <b>ohne „zu“</b>.</p>"
    "<p><b>Struktur:</b> Subjekt + Modalverb/Verb + Infinitiv (ohne zu)</p><p><b>Beispiele:</b></p><ul>"
    "<li>Ich <b>kann</b> Deutsch <b>lernen</b>.</li><li>Wir <b>wollen</b> nach Berlin <b>fahren</b>.</li><li>Er <b>muss</b> früh <b>aufstehen</b>.</li><li>Sie <b>lässt</b> die Kinder <b>spielen</b>.</li></ul>"
    "<p><b>Wichtige Verben:</b> können, wollen, müssen, sollen, dürfen, lassen, sehen, hören, fühlen, helfen, machen …</p>"
)
_STATT = (
    "<p><b>2. Infinitiv mit „statt … zu“</b></p>"
    "<p><b>Regeln:</b> „statt … zu“ bedeutet „anstatt … zu“. Es wird benutzt, um eine Alternative auszudrücken.</p>"
    "<p><b>Struktur:</b> Subjekt + Verb, <b>statt</b> + … + <b>zu</b> + Infinitiv</p><p><b>Beispiele:</b></p><ul>"
    "<li>Ich lerne Deutsch, <b>statt zu schlafen</b>.</li><li>Wir gehen ins Kino, <b>statt zu Hause zu bleiben</b>.</li><li>Er arbeitet hart, <b>statt zu faulenzen</b>.</li></ul>"
    "<p>„statt … zu“ = anstatt … zu. Es zeigt eine bessere Alternative.</p>"
)
_UM_ZU = (
    "<p><b>3. Infinitiv mit „um … zu“</b></p>"
    "<p><b>Regeln:</b> „um … zu“ drückt den Zweck oder das Ziel einer Handlung aus.</p>"
    "<p><b>Struktur:</b> Subjekt + Verb, <b>um</b> + … + <b>zu</b> + Infinitiv</p><p><b>Beispiele:</b></p><ul>"
    "<li>Ich lerne Deutsch, <b>um besser zu kommunizieren</b>.</li><li>Wir sparen Geld, <b>um eine Reise zu machen</b>.</li><li>Sie geht zum Arzt, <b>um gesund zu bleiben</b>.</li></ul>"
    "<p>„um … zu“ = mit dem Ziel, etwas zu erreichen.</p>"
)

_A1_BANK = ["lernen", "reisen", "machen", "lesen", "helfen", "anrufen", "fahren", "kaufen"]
_A1 = [("Ich habe vor, nächstes Jahr nach Italien ___.", "zu reisen"), ("Er versucht, jeden Tag Sport ___.", "zu machen"), ("Wir planen, im Sommer nach Spanien ___.", "zu fahren"),
       ("Es ist wichtig, Deutsch gut ___.", "zu lernen"), ("Ich habe vergessen, dich gestern ___.", "anzurufen"), ("Meine Schwester hat versprochen, mir bei den Hausaufgaben ___.", "zu helfen"),
       ("Ich spare Geld, um ein neues Handy ___.", "zu kaufen"), ("Sie beginnt, ein interessantes Buch ___.", "zu lesen")]
_A2_BANK = ["besser verstehen", "pünktlich sein", "gesund bleiben", "Geld sparen", "Fehler vermeiden", "erfolgreich sein", "Deutsch verbessern", "abnehmen"]
_A2 = [("Ich lerne jeden Tag Vokabeln, ___.", "um Deutsch zu verbessern"), ("Ich gehe früh ins Bett, ___.", "um pünktlich zu sein"), ("Er macht Sport, ___.", "um gesund zu bleiben"),
       ("Wir fahren mit dem Bus, ___.", "um Geld zu sparen"), ("Sie liest die Anweisungen sorgfältig, ___.", "um Fehler zu vermeiden"), ("Ich übe regelmäßig Grammatik, ___.", "um besser zu verstehen"),
       ("Mein Bruder arbeitet nebenbei, ___.", "um erfolgreich zu sein"), ("Ich esse weniger Süßigkeiten, ___.", "um abzunehmen")]
_A3_BANK = ["fernsehen", "ausgehen", "Süßigkeiten essen", "zu Hause bleiben", "lange schlafen", "Fleisch essen", "Kaffee trinken", "mit dem Auto fahren"]
_A3 = [("Ich lerne heute Abend Deutsch, ___.", "statt auszugehen"), ("Er geht ins Fitnessstudio, ___.", "statt fernzusehen"), ("Wir nehmen den Zug, ___.", "statt mit dem Auto zu fahren"),
       ("Sie isst Salat, ___.", "statt Fleisch zu essen"), ("Kinder sollten Obst essen, ___.", "statt Süßigkeiten zu essen"), ("Ich stehe früh auf, ___.", "statt lange zu schlafen"),
       ("Er trinkt Tee, ___.", "statt Kaffee zu trinken"), ("Wir treffen uns im Café, ___.", "statt zu Hause zu bleiben")]
_A4_BANK = ["übersetzen", "fragen", "gehen", "nachdenken", "stören", "überlegen", "essen", "schauen"]
_A4 = [("Ich ___ den Text, ohne ein Wörterbuch zu benutzen.", "übersetze"), ("Er versteht die Regeln gut, ohne den Lehrer ___.", "zu fragen"),
       ("Wir machen Sport, ohne ins Fitnessstudio ___.", "zu gehen"), ("Sie schreibt E-Mails, ohne lange ___.", "nachzudenken"), ("Ich höre Musik, ohne andere ___.", "zu stören"),
       ("Du entscheidest dich schnell, ohne lange ___.", "zu überlegen"), ("Wir verlassen das Haus, ohne etwas zu ___.", "essen"), ("Er benutzt das Handy, ohne auf die Uhr ___.", "zu schauen")]


def _ex(title: str, instruction: str, bank: list[str], rows: list[tuple]) -> dict:
    return exercise(title, [text_gap(s, [a]) for s, a in rows], instruction=instruction + "\n" + bank_line(bank))


# ---------- Lesen (pp. 51-53) ----------

TEXT_L1 = (
    "Hallo Anita und Klaus,\n"
    "nächstes Wochenende steigt bei uns eine riesige Geburtstagsparty – wie ihr wisst, wird Oliver, der arme alte Mann, 30 Jahre alt! Kommt doch am Samstag so um 20 Uhr bei uns vorbei und bringt gutes Wetter mit, wir würden gern im Garten feiern …!\n"
    "Supernett wäre es, wenn ihr auch etwas zum Essen machen würdet. Meldet euch doch die nächsten Tage mal bei mir, ob ihr kommen könnt und was ihr mitbringt.\n"
    "Ich freu mich!\nLiebe Grüße\nHanna\n"
    "P.S.: Nehmt euch einen warmen Pulli mit, falls es nachts im Garten kalt wird!"
)
_L1_ITEMS = ["Anlass", "Ort", "Zeit", "Art der Veranstaltung", "Termin für Antwort", "Gastgeber", "Kleiderordnung"]
_L1_TARGETS = ["nächster Samstag, 20 Uhr", "Gartenparty", "in den nächsten Tagen", "30. Geburtstag", "keine, warmen Pulli mitnehmen", "Garten von Hanna und Oliver", "Hanna und Oliver"]
_L1_PAIRS = {"1": "D", "2": "F", "3": "A", "4": "B", "5": "C", "6": "G", "7": "E"}
BANK_L2 = ["Kühlschrank", "anderen", "trinken", "Gast", "zu Hause", "Essen"]
TEXT_L2 = (
    "Letzten Samstag war ich auf meiner ersten Party in Deutschland. Ich war ziemlich spät dran. Viele Leute waren schon da. Maria hat die Tür aufgemacht und mich sehr nett begrüßt. Sie hat gesagt: „Fühl dich wie [[1]]! "
    "Wenn du was trinken willst – die Getränke stehen im [[2]] und das Essen ist auf dem Tisch im Wohnzimmer.“ Dann hat sie mir zwei Freundinnen vorgestellt und ist weggegangen. "
    "Maria hat mir kein Getränk angeboten und auch nichts zum [[3]]. Das war nicht besonders höflich, oder? Ich habe mir dann selbst etwas genommen – so wie die [[4]]."
)
PASSAGE_L2 = (
    "Sora Kim, 22, aus Korea\n"
    "Letzten Samstag war ich auf meiner ersten Party in Deutschland. Ich war ziemlich spät dran. Viele Leute waren schon da. Maria hat die Tür aufgemacht und mich sehr nett begrüßt. Sie hat gesagt: „Fühl dich wie ... (1)!\n"
    "Wenn du was trinken willst – die Getränke stehen im ... (2) und das Essen ist auf dem Tisch im Wohnzimmer.“ Dann hat sie mir zwei Freundinnen vorgestellt und ist weggegangen. Maria hat mir kein Getränk angeboten und auch nichts zum ... (3). "
    "Das war nicht besonders höflich, oder? Ich habe mir dann selbst etwas genommen – so wie die ... (4)."
)
BANK_L3 = ["um", "ohne", "Statt", "zu"]
TEXT_L3 = (
    "Am Freitag habe ich meine Freunde zum Abendessen eingeladen. Wir haben uns getroffen, [[1]] zusammen zu kochen und einen schönen Abend zu verbringen. "
    "[[2]] in ein Restaurant [[3]] gehen, haben wir Pizza und Salat selbst gemacht. Niemand hat sein Handy benutzt, [[4]] vorher ein Foto vom Essen [[5]] machen. "
    "Während des Essens haben wir viel gelacht und über unsere Zukunft gesprochen. Am Ende sind alle glücklich nach Hause gegangen, [[6]] sich [[7]] beeilen."
)
_KEY_L3 = {"1": "um", "2": "Statt", "3": "zu", "4": ["um", "ohne"], "5": "zu", "6": "ohne", "7": "zu"}

# ---------- Hören (pp. 54-56) ----------

TEXT_H1 = (
    "Ulrich hat von seiner Firma ein gutes Angebot bekommen. Er kann Abteilungsleiter werden, muss aber in einer anderen Stadt arbeiten. Seine Frau Gabi möchte nicht [[1]], weil sie gerade ein Haus gekauft haben und Lilli, ihre Tochter, in die Schule gekommen ist. "
    "Außerdem hat Gabi eine gute [[2]] in einer Apotheke. Ulrich weiß nicht, was er tun soll, und trifft sich mit seiner Schwester in einem Café, um vielleicht von ihr einen guten Rat zu [[3]]. "
    "Ulrich: Hallo Schwesterchen! Schön, dass du dir Zeit für mich [[4]] hast. "
    "Ella: Ist doch klar, Uli! Da komme ich doch gleich, wenn mein kleiner Bruder ein Problem hat! Trinkst du auch einen Cappuccino? Ulrich: Ja, einen großen! "
    "Ella: (zur Kellnerin) Zwei große Cappuccini, bitte! (zu Ulrich) So, und jetzt noch mal von vorne, vorhin am Telefon habe ich nicht alles ganz richtig verstanden. [[5]] genau? "
    "Ulrich: Also, mein Chef hat mir letzten Freitag angeboten, die neue Abteilung in Frankfurt als Leiter zu [[6]]. Das wäre genial für meinen [[7]], auch die Aufgabe wäre eine wirklich interessante [[8]]. Und es wird gut bezahlt! "
    "Ella: Super! Gratulation! "
    "Ulrich: (lacht geschmeichelt) Danke! Ich habe mich auch wirklich gefreut. (sorgenvoll) Aber Gabi möchte [[9]] umziehen. Sie liebt ihre Arbeit in der Apotheke und Lilli ist doch auch gerade erst [[10]]. "
    "Ella: Das heißt, dass du dir unter der Woche ein Zimmer in Frankfurt [[11]] müsstest."
)
_KEY_H1 = {"1": "umziehen", "2": "Teilzeitstelle", "3": "bekommen", "4": "genommen", "5": ["Worum geht’s", "Worum geht's", "Worum geht es"], "6": "übernehmen", "7": "Lebenslauf",
           "8": "Herausforderung", "9": "auf keinen Fall", "10": "in die Schule gekommen", "11": "mieten"}
TEXT_H2 = (
    "Ulrich: Genau. Die einfache [[1]] von 200 km jeden Tag zu machen, ist unmöglich, das geht [[2]] zeitlich [[3]] finanziell. "
    "Ella: Könntest du denn nicht auch [[4]] arbeiten? "
    "Ulrich: Das hatte ich auch schon [[5]]. Mein Chef war von der Idee nicht begeistert, aber er meinte, den Freitag müsste ich nicht unbedingt im Büro verbringen, wenn nicht gerade wichtige [[6]] stattfinden. "
    "Ella: Aber das wäre doch eine gute [[7]]! Dann bist du immerhin von Donnerstagabend bis Sonntagabend zu Hause! "
    "Ulrich: (unsicher) Na ja, schon, aber ich bekomme nichts mehr vom [[8]] mit. Und Gabi müsste alles alleine machen. "
    "Ella: Aber [[9]], wenn du [[10]] hast, gehst du morgens um halb acht aus dem Haus und kommst auch nicht vor acht Uhr abends nach Hause. Und Lilli muss um die Zeit ins Bett – mehr als ein [[11]] ist da nicht drin! "
    "(leicht ironisch) Und ich glaube auch nicht, dass du dann noch den Rasen mähst oder den Wasserhahn im Bad reparierst! "
    "Ulrich: (zögernd) Na ja, natürlich nicht. Das macht eigentlich Gabi sowieso alles allein ... "
    "Ella: Siehst du? Und wenn du dich mal länger mit Lilli über Skype [[12]], ist das vielleicht mehr wert als ein müdes „Gute Nacht, mein Schatz!“"
)
_KEY_H2 = {"1": "Strecke", "2": "weder", "3": "noch", "4": "von zu Hause aus", "5": "vorgeschlagen", "6": "Besprechungen", "7": "Lösung", "8": "Familienleben", "9": "schau mal",
           "10": "viel zu tun", "11": "Gute-Nacht-Kuss", "12": "unterhältst"}
TEXT_H3 = (
    "Ulrich: Aber die [[1]]! Ich [[2]] eine ganze Menge [[3]] und müsste die Miete für ein Zimmer in Frankfurt zahlen! "
    "Ella: Tja, das müsstest du natürlich genau durchrechnen, ob es [[4]]. Aber denkst du nicht, dass du auch einen [[5]] von der Firma bekommen könntest, wenn du ihnen die Situation erklärst? Sie wollen dich doch gern auf der Position haben! "
    "Ulrich: Hm, ja, das könnte ich versuchen. Aber wirklich glücklich bin ich bei dem Gedanken nicht ... "
    "Ella: Ach, Uli, du solltest es einfach mal [[6]]. Schau dir das Ganze mal ein Jahr lang an. Dann könnt ihr sehen, was es für [[7]] oder [[8]] hat und wie ihr damit zurechtgekommen seid. "
    "Und wer weiß, vielleicht [[9]] ihr euch dann wirklich umzuziehen, oder vielleicht gibt es eine Möglichkeit für dich, wieder hier einen Job zu finden. Aber du bist um eine interessante [[10]] reicher! "
    "Ulrich: Und mein [[11]] auch ... Ach, ich glaube, Ella, du hast recht. Ich muss ja nicht mein ganzes Leben in dieser Situation verbringen. Manchmal hat man einfach [[12]] vor etwas Neuem! "
    "Ella: Das denke ich auch. Zahlen wir? "
    "Ulrich: Ja, aber das übernehme ich! Für so einen guten [[13]] sind zwei Cappuccino wirklich nicht zu viel ... (lacht) "
    "Ella: (lacht auch) Oh, wie großzügig, Bruderherz!"
)
_KEY_H3 = {"1": "Kosten", "2": "bräuchte", "3": "Fahrgeld", "4": "sich lohnt", "5": "Zuschuss", "6": "ausprobieren", "7": "Vorteile", "8": "Nachteile", "9": "entscheidet",
           "10": "Erfahrung", "11": "Lebenslauf", "12": "Angst", "13": "Rat"}

# ---------- Schreiben (pp. 57-58) ----------

SCHREIBEN_1 = (
    "Teil 1 · E-Mail: Mein neues Auto\n"
    "Sie haben ein neues Auto gekauft. Schreiben Sie eine E-Mail an Ihren Freund / Ihre Freundin.\n\n"
    "Aufgabe: Beschreiben Sie, wie das neue Auto ist, warum Sie es gekauft haben, und laden Sie ihn / sie ein, das Auto mit Ihnen auszuprobieren."
)
MUSTER_1 = (
    "Lieber Haytam,\n"
    "wie geht’s dir? Hoffentlich ist alles gut. Mir geht es zurzeit super und ich habe heute einen tollen Grund, dir zu schreiben: Ich habe mir meinen Traum erfüllt und ein neues Auto gekauft!\n"
    "Es ist ein Mercedes C63 in der Farbe Weiß. Das Auto ist einfach fantastisch! Es hat einen starken Motor (250 km pro Stunde), ist sehr bequem und sieht dazu noch richtig elegant aus. "
    "Besonders mag ich die Ledersitze, die großen Sitzplätze und das moderne Display. Außerdem hat es viele Sicherheitsfunktionen und eine Klimaanlage, die bei jedem Wetter perfekt funktioniert.\n"
    "Ich habe das Auto gekauft, weil mein altes Auto kaputt war und ich jeden Tag zur Arbeit fahren muss. Außerdem wollte ich schon lange etwas Modernes und Sicheres, auf das ich mich verlassen kann.\n"
    "Ich würde mich sehr freuen, wenn du Zeit hättest, mit mir mein neues Auto auszuprobieren. Lass uns am Wochenende einen Ausflug machen – zum Beispiel an den See oder in die Berge. "
    "Dann kannst du das Auto selbst fahren und wir verbringen eine schöne Zeit zusammen.\n"
    "Lass von dir hören, wann es dir passt!\nLiebe Grüße\nDein Freund"
)
SCHREIBEN_2 = (
    "Teil 2 · Meinung: Urlaub am Strand\n"
    "Schreiben Sie Ihre Meinung zum Thema „Urlaub am Strand“.\n\n"
    "Aufgabe:\n1. Beschreiben Sie, warum der Urlaub am Strand interessant ist.\n2. Nennen Sie Vor- und Nachteile des Strandurlaubs.\n3. Geben Sie Ihre Meinung und Empfehlung."
)
MUSTER_2 = (
    "Das Thema „Urlaub am Strand“ halte ich für äußerst interessant, daher möchte ich meine Meinung dazu zum Ausdruck bringen.\n"
    "Natürlich kann man am Strand die frische Luft genießen und im Meer schwimmen, aber das ist nicht genug, denn man kann viele neue Dinge verpassen. Außerdem entscheiden sich viele für den Strand als Urlaubsort, was den Strand überfüllt macht. "
    "Man soll nicht vergessen, dass das starke Sonnenlicht der Haut schadet und man sich am Strand anstecken kann.\n"
    "Aus den schon genannten Gründen kann ich sagen, dass man verschiedene Urlaubsorte ausprobieren sollte. So kann man etwas Neues entdecken und neue Erlebnisse genießen."
)

# ---------- Sprechen (pp. 59-61) ----------

SPRECHEN_1 = (
    "Teil 1 · Gemeinsam planen: Büro einrichten\n"
    "Sie arbeiten zusammen in einer Firma und sollen die Büros neu einrichten.\n\n"
    "Aufgabe: Sie haben von Ihrem Chef den Auftrag bekommen, die Büros neu einzurichten. Machen Sie gemeinsam einen Plan und sprechen Sie über die folgenden Punkte.\n\n"
    "Gemeinsamer Plan:\n1. Welche Möbel? Welche Möbel brauchen wir?\n2. Wohin mit den alten Möbeln? Verkaufen, verschenken oder spenden?\n"
    "3. Was brauchen wir noch? Welche Geräte und Dinge fehlen noch?\n4. Termin für die Präsentation: Wann präsentieren wir unseren Plan dem Chef?"
)
MUSTER_S1 = (
    "Beispiel 1\n"
    "Kandidat 1: Also, beginnen wir mit den Möbeln. Ich finde, wir brauchen neue Schreibtische und bequeme Drehstühle.\n"
    "Kandidat 2: Stimmt, die alten Stühle sind nicht mehr bequem. Was hältst du von höhenverstellbaren Tischen?\n"
    "Kandidat 1: Gute Idee! Außerdem brauchen wir Regale und Aktenschränke für mehr Stauraum.\n"
    "Kandidat 2: Einverstanden. Und die Sofas für die Pause-Ecke wären auch schön.\n"
    "Kandidat 1: Wohin mit den alten Möbeln? Sollen wir sie verkaufen?\n"
    "Kandidat 2: Ja, auf dem Flohmarkt oder online. Den Erlös können wir für etwas anderes nutzen. Den Rest können wir spenden.\n"
    "Kandidat 1: Was brauchen wir sonst noch? Eine Kaffeemaschine ist wichtig.\n"
    "Kandidat 2: Ja, und ein neuer Drucker, ein Projektor für Präsentationen und ein paar Pflanzen für ein besseres Raumklima.\n"
    "Kandidat 1: Gute Liste! Wann präsentieren wir den Plan unserem Chef?\n"
    "Kandidat 2: Ich schlage vor, nächsten Montagmorgen. Dann haben wir bis dahin genug Zeit, alles vorzubereiten.\n"
    "Kandidat 1: Perfekt! Dann machen wir uns an die Arbeit.\n\n"
    "Beispiel 2\n"
    "Kandidat 2: Lass uns zuerst überlegen, welche Möbel wir brauchen.\n"
    "Kandidat 1: Wir brauchen auf jeden Fall neue Schreibtische, bequeme Stühle und Regale.\n"
    "Kandidat 2: Ich denke auch, ein großer Besprechungstisch wäre sinnvoll.\n"
    "Kandidat 1: Ja, für Meetings und Teamarbeit. Und vielleicht ein Sofa für die Pause?\n"
    "Kandidat 2: Gute Idee! Wohin mit den alten Möbeln?\n"
    "Kandidat 1: Wir können sie verkaufen oder an eine gemeinnützige Organisation spenden.\n"
    "Kandidat 2: 100 % richtig. Was fehlt uns noch? Oh, eine Kaffeemaschine!\n"
    "Kandidat 1: Und ein neuer Computer für das Büro, ein Drucker und ein Beamer für Präsentationen.\n"
    "Kandidat 2: Vergiss nicht die Bilder und Pflanzen. Sie machen das Büro gemütlicher.\n"
    "Kandidat 1: Stimmt! Wann sollen wir unseren Plan präsentieren?\n"
    "Kandidat 2: Wie wäre es nächsten Montag um 10 Uhr?\n"
    "Kandidat 1: Passt gut. Dann bereiten wir bis dahin alles vor."
)
SPRECHEN_2 = (
    "Teil 2 · Präsentation: Fernsehen\n"
    "Halten Sie eine Präsentation zum Thema „Wie viel Fernsehen ist gesund?“. Sprechen Sie 1,5 bis 2 Minuten.\n\n"
    "Präsentationspunkte:\n1. Erfahrung\n2. Situation\n3. Vorteile\n4. Nachteile\n5. Meinung / Fazit\n\n"
    "Tipps:\n• Sprechen Sie klar und deutlich.\n• Verwenden Sie Beispiele.\n• Nennen Sie Ihre eigene Meinung.\n• Achten Sie auf die Zeit."
)
MUSTER_S2 = (
    "Guten Tag! Heute spreche ich über das Thema „Wie viel Fernsehen ist gesund?“. Ich selbst sehe selten fern, weil es mir zu langweilig ist, und ich mache das mit Telefonen und Computern wett.\n"
    "Hier in Marokko gibt es zwei Kategorien. Die erste Kategorie verbringt stundenlang vor dem Fernseher, besonders Kinder und ältere Frauen, und die zweite Kategorie sieht gar nicht fern.\n"
    "Es gibt viele Vorteile vom Fernsehen. Man kann viele Informationen durch das Fernsehen bekommen. Man kann viel Spaß haben und dem Alltag entkommen. Außerdem kann man durch das Fernsehen Fremdsprachen lernen.\n"
    "Aber es gibt auch Nachteile. Zu viel Fernsehen ist schlecht für unsere Augen. Man kann viel Zeit verlieren. Für Kinder ist Fernsehen eine Ablenkung von den Hausaufgaben.\n"
    "Meiner Meinung nach spielt Fernsehen in unserem Leben eine große Rolle, daher muss es richtig genutzt werden.\n"
    "Danke für Ihre Aufmerksamkeit!"
)

# ---------- Wortschatz (pp. 62-63) ----------

_REDEWENDUNGEN = [
    ("etwas in Betracht ziehen", "etwas als Möglichkeit ernsthaft überlegen", "Wir ziehen in Betracht, in Zukunft im Ausland zu studieren."),
    ("zu dem Schluss kommen", "nach Überlegung eine Entscheidung treffen", "Nach vielen Gesprächen sind wir zu dem Schluss gekommen, zu reisen."),
    ("einen Einfluss haben auf", "etwas bewirken oder verändern", "Unsere Umgebung hat einen großen Einfluss auf unsere Stimmung."),
    ("voneinander abhängen", "zusammenhängen, sich gegenseitig beeinflussen", "Erfolg und Fleiß hängen voneinander ab."),
    ("eine Lösung finden", "ein Problem erfolgreich bewältigen", "Wir müssen gemeinsam eine Lösung für dieses Problem finden."),
    ("Prioritäten setzen", "wichtige Dinge zuerst behandeln", "Ich setze meine Prioritäten auf Gesundheit und gute Bildung."),
    ("Verantwortung übernehmen", "für etwas die Pflicht akzeptieren", "Jeder sollte Verantwortung für seine Entscheidungen übernehmen."),
    ("etwas im Voraus planen", "vorher vorbereiten und organisieren", "Eine gute Planung im Voraus spart Zeit und Stress."),
    ("sich bemühen um", "sich anstrengen, um etwas zu erreichen", "Ich bemühe mich um bessere Noten an der Universität."),
    ("eine Herausforderung meistern", "eine schwierige Aufgabe erfolgreich bewältigen", "Jede Herausforderung macht uns stärker und selbstbewusster."),
]


def items() -> list[dict]:
    return [
        base(L, "frage", 1, "Frage des Themas: Wie sind Ihre Essgewohnheiten?", page=44, prompt=FRAGE_PROMPT, questions=FRAGE_QUESTIONS, min_duration=0, max_duration=RECORDER_CAP_SECONDS,
             metadata={"key_source": "Buch S. 44 (Fragen ohne Schlüssel: freie Antwort)"}),
        base(L, "grammatik", 1, "Grammatik: Infinitiv mit zu · um … zu · statt … zu · ohne … zu", page="45-50",
             rules=[{"title": "Infinitiv mit zu", "html": _ZU}, {"title": "Infinitivgruppen: ohne „zu“", "html": _GRUPPEN}, {"title": "Infinitivgruppen: statt … zu", "html": _STATT},
                    {"title": "Infinitivgruppen: um … zu", "html": _UM_ZU}],
             exercises=[_ex("Aufgabe 1 · Infinitiv mit zu", "Setze die Verben in der richtigen Form mit „zu“ in die Lücken ein.", _A1_BANK, _A1),
                        _ex("Aufgabe 2 · Infinitiv mit um … zu", "Setze die Verben in der richtigen Form mit „um … zu“ in die Lücken ein. („um … zu“ drückt den Zweck oder das Ziel einer Handlung aus.)", _A2_BANK, _A2),
                        _ex("Aufgabe 3 · Infinitiv mit statt … zu", "Setze die Verben in der richtigen Form mit „statt … zu“ in die Lücken ein. („statt … zu“ bedeutet „anstatt … zu“.)", _A3_BANK, _A3),
                        _ex("Aufgabe 4 · ohne … zu", "Setze die Verben in der richtigen Form in die Lücken ein. (Mit „ohne … zu“ sagt man, dass etwas nicht passiert.)", _A4_BANK, _A4)],
             metadata={"key_source": "kalit S. 1 (Grammatik 1-4); Buch S. 45-46: Regeln"}),
        base(L, "lesen", 1, "Lesen · Aufgabe 1: Eine Einladung", page=51, instruction="Lesen Sie diesen sehr locker formulierten Einladungstext und ordnen Sie zu.", metadata={"key_source": "kalit S. 1 (Lesen 1: 1d 2f 3a 4b 5c 6g 7e)"},
             passages=[{"title": "Eine Einladung", "text": TEXT_L1}],
             questions=[match("Ordnen Sie zu: Was steht in der Einladung?", _L1_ITEMS, _L1_TARGETS, _L1_PAIRS, points=7)]),
        base(L, "lesen", 2, "Lesen · Aufgabe 2: Leserbriefe", page=52, instruction="Lesen Sie den Text und ergänzen Sie die Lücken (1–4) mit den passenden Wörtern. " + bank_line(BANK_L2),
             metadata={"key_source": "kalit S. 1 (Lesen 2: 4 Lücken; „trinken“ und „Gast“ sind überzählig)"}, passages=[{"title": "Leserbriefe", "text": PASSAGE_L2}],
             questions=[gap_bank("Ergänzen Sie die Lücken (1–4).", TEXT_L2, {"1": "zu Hause", "2": "Kühlschrank", "3": "Essen", "4": "anderen"}, BANK_L2)]),
        base(L, "lesen", 3, "Lesen · Aufgabe 3: Abendessen mit Freunden", page=53, instruction="Lesen Sie den Text und ergänzen Sie die Lücken mit: um … zu, ohne … zu oder statt … zu.",
             metadata={"key_source": "kalit S. 1 (Lesen 3: um / Statt … zu / um … zu / ohne … zu; bei der dritten Lücke sind „um“ und „ohne“ möglich)"},
             passages=[{"title": "Abendessen mit Freunden", "text": "Wörter: um … zu · ohne … zu · statt … zu"}],
             questions=[gap_bank("Ergänzen Sie die Lücken.", TEXT_L3, _KEY_L3, BANK_L3)]),
        base(L, "hoeren", 1, "Hören · Teil 1: Guter Rat ist nicht teuer", page=54, instruction="Hören Sie und ergänzen Sie die Lücken im Text. (B1-03.1-2-3.mp3)",
             metadata={"audio_label": "B1-03.1-2-3", "key_source": "kalit S. 2 (Hören 1: 11 Lücken)"}, audio_file="B1-03.1-2-3.mp3", questions=[gap_bank("Ergänzen Sie die Lücken (1–11).", TEXT_H1, _KEY_H1)]),
        base(L, "hoeren", 2, "Hören · Teil 2", page=55, instruction="Hören Sie weiter und ergänzen Sie die Lücken. (B1-03.1-2-3.mp3)",
             metadata={"audio_label": "B1-03.1-2-3", "key_source": "kalit S. 2 (Hören 2: 12 Lücken); laut Buch fehlt in der Audiodatei der Teil mit den Lücken 9–11"},
             audio_file="B1-03.1-2-3.mp3", questions=[gap_bank("Ergänzen Sie die Lücken (1–12).", TEXT_H2, _KEY_H2)]),
        base(L, "hoeren", 3, "Hören · Teil 3", page=56, instruction="Hören Sie weiter und ergänzen Sie die Lücken. (B1-03.1-2-3.mp3)",
             metadata={"audio_label": "B1-03.1-2-3", "key_source": "kalit S. 2 (Hören 3: 13 Lücken)"}, audio_file="B1-03.1-2-3.mp3", questions=[gap_bank("Ergänzen Sie die Lücken (1–13).", TEXT_H3, _KEY_H3)]),
        schreiben(L, 1, "Schreiben · Teil 1: E-Mail: Mein neues Auto", 57, SCHREIBEN_1, "email", "E-Mail an Ihren Freund / Ihre Freundin.", MUSTER_1),
        schreiben(L, 2, "Schreiben · Teil 2: Meinung: Urlaub am Strand", 58, SCHREIBEN_2, "opinion", "Meinungstext zum Thema „Urlaub am Strand“.", MUSTER_2),
        sprechen(L, 1, "Sprechen · Teil 1: Gemeinsam planen: Büro einrichten", "59-60", "Büro einrichten", SPRECHEN_1,
                 ["Welche Möbel?", "Wohin mit den alten Möbeln?", "Was brauchen wir noch?", "Termin für die Präsentation"], MUSTER_S1, "dialog"),
        sprechen(L, 2, "Sprechen · Teil 2: Präsentation: Fernsehen", 61, "Wie viel Fernsehen ist gesund?", SPRECHEN_2, ["Erfahrung", "Situation", "Vorteile", "Nachteile", "Meinung / Fazit"], MUSTER_S2),
        redewendungen(L, _REDEWENDUNGEN, page="62-63"),
    ] + wdh.items(1)
