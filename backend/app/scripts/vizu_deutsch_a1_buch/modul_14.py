"""Modul 14 — Gesundheit und Krankheit — Grammatik: Futur I (book pages 309-322).

309 cover, 310-311 Frage des Themas (Welche Gesundheitsprobleme gibt es in Deutschland? + Statistik 2023), 312-313 Grammatik (Qoida, Misollar), 314 Grammatik Aufgaben (1-10 werden, 11-20 Sätze bilden),
315-316 Lesen (Ich möchte immer gesund bleiben · Ich bin leider krank, je 3 Fragen), 317 Hören (Alisa oder Alex?, A1-14.1 + A1-14.2, 10 Fragen), 318 Schreiben (Ich werde wieder gesund),
319-320 Sprechen (Beim Arzt, Dialog 1 und 2), 321-322 Wortschatz 1-40. Der Abschlusstest (S. 323-332) wird nicht importiert.

Keys (Kalitlar p. 17-18): Grammatik 1-10 werden, 11-20 Sätze (andere Wortstellung möglich), Lesen Fragen je Text, Hören 1-10 Alisa / Alex, Schreiben / Sprechen frei."""

from . import RECORDER_CAP_SECONDS, base, exercise, gap, html_table, mc, short, words

L = 14
LESSON_TITLE = "Gesundheit und Krankheit"
LESSON_DESCRIPTION = "Thema: Gesundheit und Krankheit · Grammatik: Futur I"
AUDIO = {"vizu-a1buch-l14-hoeren-01": ["A1-14.1.mp3", "A1-14.2.mp3"]}
RESOURCE_AUDIO: list = []

IMAGES = [
    ("s310_gesundheit.webp", "EINFUEHRUNG", "Foto: Blutdruckmessung bei einer Patientin im Krankenbett (Buch, S. 310)", "Frage des Themas „Welche Gesundheitsprobleme gibt es in Deutschland?“"),
    ("s315_sport.webp", "LESEN", "Foto: lächelnder Mann macht Dehnübungen auf einer Matte im Wohnzimmer (Buch, S. 315)", "Bild zum Text „Ich möchte immer gesund bleiben“."),
    ("s316_tee.webp", "LESEN", "Foto: kranker Mann in eine Decke gehüllt riecht an einer Tasse Tee (Buch, S. 316)", "Bild zum Text „Ich bin leider krank“."),
    ("s317_alisa_alex.webp", "HOEREN", "Zeichnung: Alisa sitzt im Yoga-Sitz, Alex steht mit Handtuch und Trinkflasche im Fitnessstudio (Buch, S. 317)", "Alisa und Alex."),
    ("s318_gesund.webp", "SCHREIBEN", "Foto: Mann im Bett zeigt den Daumen nach oben und hält eine Tasse (Buch, S. 318)", "Bild zum Text „Ich werde wieder gesund“."),
    ("s319_arzt.webp", "SPRECHEN", "Zeichnung: Arzt untersucht ein Kind mit dem Stethoskop (Buch, S. 319)", "Bild zu „Beim Arzt“."),
]

# ---------- Frage des Themas (pp. 310-311) ----------

FRAGE_PROMPT = (
    "Welche Gesundheitsprobleme gibt es in Deutschland? – Germaniyada qanday sog'liq muammolari bor?\n\n"
    "Gesundheitliche Beschwerden in Deutschland 2023 (Lesen Sie die Statistik. – Statistikani o'qing):\n"
    "Schmerzen (z. B. Rückenschmerzen, Kopfschmerzen, Gelenkschmerzen): 53 %\n"
    "Erkältungssymptome (z. B. laufende Nase, Husten, Halsschmerzen): 38 %\n"
    "Schlafstörungen (z. B. Probleme beim Durchschlafen oder Einschlafen): 27 %\n"
    "Verdauungsbeschwerden (z. B. Durchfall, Blähungen, Sodbrennen …): 24 %\n"
    "Psychische Beschwerden (z. B. Stress, Depressionen, Angstzustände …): 20 %\n"
    "Hautprobleme (z. B. Hautausschlag, Neurodermitis): 12 %\n"
    "Ich habe keine dieser Symptome: 21 %\n"
    "Quelle: Statista Global Consumer Insights Studie, 12.027 Befragte, 18 bis 64 Jahre, eigene Angaben"
)

# ---------- Grammatik (pp. 312-314) ----------

_F1 = (
    "<p><b>Futur I</b> kelajakdagi ishni bildiradi.</p>"
    "<p><b>werden</b> 2-o'rinda turadi. Asosiy fe'l gap <b>oxirida</b>, o'zgarmaydi (lernen, gehen, machen).</p>"
    + html_table(["ega", "werden", "…", "Infinitiv"], [["Ich", "<b>werde</b>", "morgen", "lernen."], ["Er", "<b>wird</b>", "später", "kommen."]])
    + html_table(["Shaxs", "werden"], [["ich", "<b>werde</b>"], ["du", "<b>wirst</b>"], ["er / sie / es", "<b>wird</b>"], ["wir", "<b>werden</b>"], ["ihr", "<b>werdet</b>"], ["sie / Sie", "<b>werden</b>"]])
    + "<p><i>Faqat werden o'zgaradi!</i></p>"
)
_F2 = html_table(["Nemischa", "O'zbekcha"], [["Ich werde morgen lernen.", "Men ertaga o'qiyman."], ["Du wirst Deutsch sprechen.", "Sen nemis tilida gapirasan."], ["Er wird nach Berlin fahren.", "U Berlinga boradi."],
                                             ["Wir werden zu Hause bleiben.", "Biz uyda qolamiz."], ["Ihr werdet morgen abfahren.", "Sizlar ertaga jo'nab ketasizlar."], ["Sie werden später kommen.", "Ular keyinroq kelishadi."]]) \
    + "<p><i>Savol: <b>Was wirst du morgen machen?</b> – Ertaga nima qilasan?</i></p>"

_WERDEN = [
    ("Ich ___ morgen nach Berlin fahren.", "werde"), ("Du ___ heute Abend lernen.", "wirst"), ("Er ___ später kommen.", "wird"), ("Wir ___ am Wochenende Fußball spielen.", "werden"),
    ("Ihr ___ Deutsch sprechen.", "werdet"), ("Sie (Plural) ___ das Buch lesen.", "werden"), ("Maria ___ ihre Oma besuchen.", "wird"), ("Thomas und Ali ___ im Sommer reisen.", "werden"),
    ("Du ___ mir helfen.", "wirst"), ("Ich ___ das nicht machen.", "werde"),
]
# (Wörter, akzeptierte Sätze) — Kalitlar S. 18: „boshqa so'z tartibi ham mumkin“
_SAETZE = [
    ("morgen / ich / lernen / werde", ["Ich werde morgen lernen.", "Morgen werde ich lernen."]),
    ("wird / er / kommen / später", ["Er wird später kommen.", "Später wird er kommen."]),
    ("wir / bleiben / zu Hause / werden", ["Wir werden zu Hause bleiben.", "Zu Hause werden wir bleiben."]),
    ("du / machen / wirst / was", ["Was wirst du machen?"]),
    ("fahren / sie / nach Deutschland / werden", ["Sie werden nach Deutschland fahren.", "Nach Deutschland werden sie fahren."]),
    ("das Buch / lesen / ich / werde", ["Ich werde das Buch lesen.", "Das Buch werde ich lesen."]),
    ("arbeiten / ihr / morgen / werdet", ["Ihr werdet morgen arbeiten.", "Morgen werdet ihr arbeiten."]),
    ("wird / sie / nicht / kommen", ["Sie wird nicht kommen."]),
    ("am Wochenende / spielen / wir / werden / Tennis", ["Wir werden am Wochenende Tennis spielen.", "Am Wochenende werden wir Tennis spielen."]),
    ("helfen / wirst / du / mir", ["Du wirst mir helfen.", "Wirst du mir helfen?", "Wirst du mir helfen"]),
]

def _grammatik_exercises() -> list[dict]:
    q1 = [gap("Ergänzen Sie: werden. – werden fe'lini to'g'ri shaklda yozing.", s.replace("___", "[[1]]", 1), {"1": [k]}) for s, k in _WERDEN]
    q2 = [short(f"Bilden Sie einen Satz: {w}", acc, max_length=120) for w, acc in _SAETZE]
    return [
        exercise("Aufgaben 1–10: werden", q1, instruction="Ergänzen Sie: werden. – Namuna: Ich werde morgen arbeiten."),
        exercise("Aufgaben 11–20: Sätze bilden", q2, instruction="Bilden Sie Sätze. – Gap tuzing. Namuna: heute / ich / kochen / werde → Ich werde heute kochen. (Boshqa so'z tartibi ham to'g'ri.)"),
    ]


# ---------- Lesen (pp. 315-316) ----------

TEXT_1 = (
    "Ich möchte immer gesund sein und gesund bleiben. Gesundheit ist für mich sehr wichtig, denn ohne Gesundheit ist alles schwer. Jeden Morgen stehe ich um sieben Uhr auf. Zuerst öffne ich das Fenster und atme frische Luft. "
    "Danach mache ich zehn Minuten Sport. Manchmal gehe ich im Park joggen, manchmal mache ich Yoga oder einfache Übungen zu Hause.\n"
    "Zum Frühstück esse ich Obst, Eier und Brot. Ich trinke Tee oder Wasser, aber keine süßen Getränke. In der Schule oder bei der Arbeit esse ich auch gesund. Ich nehme oft einen Apfel oder einen Salat mit. "
    "Am Mittag esse ich nicht zu fett und nicht zu viel. Am Abend gehe ich spazieren oder fahre Fahrrad. Das hilft meinem Körper und meinem Kopf. Ich schlafe jeden Tag acht Stunden, weil Schlaf sehr wichtig ist. "
    "Wenn ich Stress habe, höre ich Musik oder lese ein Buch. Ich denke positiv und lache viel. So fühle ich mich stark und glücklich. Ich hoffe, ich werde immer gesund bleiben und ein langes Leben haben."
)
TEXT_2 = (
    "Ich bin leider krank und fühle mich nicht gut. Seit einer Woche habe ich Husten, Schnupfen und Fieber. Mein Hals tut weh und ich habe Kopfschmerzen. Ich bin sehr müde und habe keine Energie. "
    "Deshalb bleibe ich zu Hause und gehe nicht zur Schule oder zur Arbeit.\n"
    "Ich liege viel im Bett und schlafe. Meine Familie hilft mir. Meine Mutter kocht Suppe und mein Bruder kauft Medikamente in der Apotheke. Ich trinke viel Tee mit Honig und Zitrone. Das hilft meinem Hals. "
    "Ich esse wenig, aber ich versuche, Obst zu essen. Vor zwei Tagen war ich beim Arzt. Der Arzt hat mich untersucht und gesagt: „Sie müssen viel schlafen und viel trinken.“ Er hat mir Tabletten gegeben. "
    "Ich nehme die Medikamente jeden Tag. Ich hoffe, ich werde bald wieder gesund. Ich vermisse meine Freunde und möchte wieder nach draußen gehen. Gesundheit ist wirklich sehr wichtig."
)
_LESEN = [
    (1, "Warum ist Gesundheit für die Person sehr wichtig?", ["Denn ohne Gesundheit ist alles schwer.", "Ohne Gesundheit ist alles schwer.", "Gesundheit ist sehr wichtig, denn ohne Gesundheit ist alles schwer.",
                                                              "Weil ohne Gesundheit alles schwer ist."]),
    (1, "Was macht die Person jeden Morgen nach dem Aufstehen?", ["Sie öffnet das Fenster, atmet frische Luft und macht zehn Minuten Sport.", "Sie öffnet das Fenster, atmet frische Luft und macht danach zehn Minuten Sport.",
                                                                 "Die Person öffnet das Fenster, atmet frische Luft und macht zehn Minuten Sport.", "Sie öffnet das Fenster und atmet frische Luft. Danach macht sie zehn Minuten Sport."]),
    (1, "Was macht die Person am Abend gegen Stress?", ["Sie hört Musik oder liest ein Buch.", "Sie liest ein Buch oder hört Musik.", "Die Person hört Musik oder liest ein Buch."]),
    (2, "Welche Symptome hat die Person?", ["Husten, Schnupfen, Fieber, Halsschmerzen, Kopfschmerzen; sie ist sehr müde und hat keine Energie.",
                                            "Husten, Schnupfen, Fieber, Halsschmerzen und Kopfschmerzen; sie ist sehr müde und hat keine Energie.",
                                            "Sie hat Husten, Schnupfen, Fieber, Halsschmerzen und Kopfschmerzen. Sie ist sehr müde und hat keine Energie.",
                                            "Husten, Schnupfen, Fieber, Halsschmerzen, Kopfschmerzen und sie ist sehr müde und hat keine Energie."]),
    (2, "Was sagt der Arzt?", ["Sie müssen viel schlafen und viel trinken.", "„Sie müssen viel schlafen und viel trinken.“", "Er sagt: Sie müssen viel schlafen und viel trinken.", "Man muss viel schlafen und viel trinken."]),
    (2, "Warum möchte die Person schnell gesund werden?", ["Die Person vermisst ihre Freunde und möchte wieder nach draußen gehen.", "Sie vermisst ihre Freunde und möchte wieder nach draußen gehen.",
                                                          "Sie vermisst ihre Freunde und will wieder nach draußen gehen."]),
]

# ---------- Hören (p. 317; audio A1-14.1 + A1-14.2) ----------

HOEREN_INSTRUCTION = "Hören Sie. Alisa oder Alex? – Tinglang va belgilang."
_HOEREN = [
    ("Wer macht am Morgen Gymnastik und atmet frische Luft?", "A"), ("Wer geht dreimal pro Woche ins Fitnessstudio?", "B"), ("Wer isst am Abend Salat oder Suppe?", "A"),
    ("Wer spielt am Wochenende Basketball?", "B"), ("Wer geht oft zu Fuß zur Arbeit?", "A"), ("Wer trainiert eine Stunde im Fitnessstudio?", "B"),
    ("Wer liest vor dem Schlafen ein Buch?", "A"), ("Wer isst viel Gemüse und Fisch?", "B"), ("Wer trifft am Nachmittag eine Freundin im Park?", "A"), ("Wer möchte stark und aktiv bleiben?", "B"),
]
HOEREN_TRANSCRIPT = (
    "Alisa (A1-14.1)\n"
    "Was mache ich für meine Gesundheit? Ich heiße Alisa und ich denke jeden Tag an meine Gesundheit.\n"
    "Am Morgen stehe ich früh auf und öffne das Fenster. Ich mache ein bisschen Gymnastik und atme frische Luft. Danach frühstücke ich gesund. Ich esse Obst, Brot und Eier und trinke Tee.\n"
    "In der Woche gehe ich oft zu Fuß zur Arbeit. Das ist gut für meinen Körper.\n"
    "Am Nachmittag gehe ich manchmal spazieren oder treffe meine Freundin im Park. Wir sprechen viel und lachen. Das macht mich glücklich.\n"
    "Am Abend esse ich leicht, zum Beispiel Salat oder Suppe. Ich esse nicht zu spät. Vor dem Schlafen lese ich ein Buch oder höre ruhige Musik.\n"
    "Ich schlafe acht Stunden. So bleibe ich fit und zufrieden.\n\n"
    "Alex (A1-14.2)\n"
    "Was mache ich für meine Gesundheit? Ich bin Alex. Für meine Gesundheit mache ich regelmäßig Sport.\n"
    "Dreimal pro Woche gehe ich ins Fitnessstudio. Dort trainiere ich eine Stunde. Am Wochenende spiele ich Basketball mit meinen Freunden.\n"
    "Ich trinke jeden Tag viel Wasser und esse viel Gemüse. Ich mag auch Fisch und Reis. Süßigkeiten esse ich nur selten. Ich rauche nicht und ich trinke keinen Alkohol.\n"
    "Wenn ich Stress habe, gehe ich nach draußen oder höre Musik. Ich schlafe genug und gehe nicht sehr spät ins Bett.\n"
    "Gesundheit ist für mich wichtig, weil ich stark und aktiv bleiben möchte."
)

# ---------- Schreiben (p. 318) / Sprechen (pp. 319-320) ----------

SCHREIBEN_PROMPT = (
    "Lesen Sie und schreiben Sie Ihren Text. – O'qing va o'z matningizni yozing.\n\n"
    "Ich werde wieder gesund\n"
    "Ich bin krank, aber ich werde wieder gesund. Ich habe Fieber und Husten. Mein Kopf tut weh. Deshalb bleibe ich zu Hause. Ich liege im Bett und schlafe viel. Ich trinke Tee mit Honig und esse Suppe. "
    "Ich nehme Tabletten am Morgen und am Abend. Ich gehe nicht zur Arbeit und ich treffe keine Freunde. Ich sehe fern oder lese ein Buch. Ich öffne das Fenster und bekomme frische Luft. "
    "Ich denke positiv und ich bin ruhig. Gesundheit ist sehr wichtig für mich.\n\n"
    "Ich werde bald wieder gesund sein. Danach mache ich jeden Tag etwas für meine Gesundheit. Ich gehe am Morgen spazieren und atme frische Luft. Ich mache einfache Gymnastik zu Hause. "
    "Ich esse Obst, Gemüse und Brot. Ich trinke viel Wasser und wenig Cola. Ich schlafe acht Stunden und gehe früh ins Bett. Am Wochenende spiele ich Fußball oder gehe ins Fitnessstudio. "
    "Ich lache viel und verbringe Zeit mit meiner Familie. So bleibe ich stark und gesund."
)
SCHREIBEN_KEY = "Kalitlar S. 18: erkin javob, namuna sahifada. Bewerte einen eigenen Text über Krankheit und Gesundheit (Symptome, was tut man, Futur I mit werden) in einfachen Sätzen."

_DIALOG1 = [
    ("Arzt", "Guten Tag. Wie heißen Sie?"), ("Patient", "Guten Tag. Ich heiße …."), ("Arzt", "Was fehlt Ihnen?"), ("Patient", "Ich fühle mich nicht gut. Ich habe Fieber und Husten."),
    ("Arzt", "Seit wann sind Sie krank?"), ("Patient", "Seit … Tagen."), ("Arzt", "Haben Sie auch Kopfschmerzen?"), ("Patient", "Ja, mein Kopf tut weh und ich bin sehr müde."),
    ("Arzt", "Haben Sie Halsschmerzen?"), ("Patient", "Ja, mein Hals tut auch weh."), ("Arzt", "Gut. Ich untersuche Sie jetzt. Bitte öffnen Sie den Mund."), ("Patient", "Ja, natürlich."),
]
_DIALOG2 = [
    ("Arzt", "Atmen Sie tief ein und aus."), ("Patient", "In Ordnung."), ("Arzt", "Sie haben eine Erkältung. Es ist nicht schlimm."), ("Patient", "Muss ich Medikamente nehmen?"),
    ("Arzt", "Ja. Hier ist ein Rezept. Nehmen Sie diese Tabletten zweimal am Tag."), ("Patient", "Soll ich zu Hause bleiben?"),
    ("Arzt", "Ja, bleiben Sie zu Hause und schlafen Sie viel. Trinken Sie viel Tee oder Wasser."), ("Patient", "Wann kann ich wieder arbeiten?"), ("Arzt", "In drei oder vier Tagen."),
    ("Patient", "Danke, Herr Doktor."), ("Arzt", "Gern geschehen. Gute Besserung!"),
]


def _dialog(rows: list[tuple[str, str]]) -> str:
    return "\n".join(f"{who}: {text}" for who, text in rows)


SPRECHEN_PROMPT = ("Lesen Sie die Dialoge zu zweit. – Dialoglarni juftlikda o'qing. (… = o'z ismingiz / kunlar soni)\n\nBeim Arzt – Dialog 1\n" + _dialog(_DIALOG1)
                   + "\n\nBeim Arzt – Dialog 2\n" + _dialog(_DIALOG2))
SPRECHEN_SAMPLE = _dialog(_DIALOG1[:2]) + "\n" + _dialog(_DIALOG1[4:6])
SPRECHEN_QUESTIONS = ["Wie heißen Sie?", "Was fehlt Ihnen?", "Seit wann sind Sie krank?", "Haben Sie auch Kopfschmerzen?", "Haben Sie Halsschmerzen?", "Muss ich Medikamente nehmen?", "Soll ich zu Hause bleiben?",
                      "Wann kann ich wieder arbeiten?"]

# ---------- Wortschatz (pp. 321-322) ----------

WORDS = (
    words([("die", "Gesundheit", "sog'liq"), ("gesund", "sog'lom"), ("krank", "kasal"), ("die", "Krankheit", "kasallik"), ("das", "Fieber", "isitma"), ("der", "Husten", "yo'tal"), ("der", "Schnupfen", "tumov"),
           ("die", "Kopfschmerzen", "bosh og'rig'i"), ("die", "Halsschmerzen", "tomoq og'rig'i"), ("müde", "charchagan"), ("der", "Arzt", "shifokor"), ("die", "Ärztin", "ayol shifokor"),
           ("die", "Praxis", "shifokor qabulxonasi"), ("das", "Krankenhaus", "shifoxona"), ("die", "Tablette", "tabletka"), ("das", "Medikament", "dori"), ("die", "Apotheke", "dorixona"),
           ("der", "Patient", "bemor"), ("die", "Patientin", "ayol bemor"), ("der", "Termin", "uchrashuv, qabul vaqti")], "Wörter 1–20 (S. 321)")
    + words([("das", "Rezept", "retsept"), ("untersuchen", "tekshirmoq"), ("helfen", "yordam bermoq"), ("bleiben", "qolmoq"), ("schlafen", "uxlamoq"), ("trinken", "ichmoq"), ("essen", "yemoq"),
             ("spazieren gehen", "sayr qilmoq"), ("Sport machen", "sport bilan shug'ullanmoq"), ("das", "Fitnessstudio", "sport zali"), ("stark", "kuchli"), ("schwach", "kuchsiz"),
             ("sich fühlen", "o'zini his qilmoq"), ("die", "Erkältung", "shamollash"), ("zu Hause bleiben", "uyda qolmoq"), ("gesund bleiben", "sog'lom qolmoq"), ("das", "Leben", "hayot"),
             ("lange leben", "uzoq yashamoq"), ("die", "frische Luft", "toza havo"), ("die", "Suppe", "sho'rva")], "Wörter 21–40 (S. 322)")
)


def items() -> list[dict]:
    return [
        base(L, "frage", 1, "Frage des Themas: Welche Gesundheitsprobleme gibt es in Deutschland?", page="310-311", prompt=FRAGE_PROMPT,
             questions=["Ein wichtiges Thema: Gesundheitsprobleme sind ein wichtiges Thema in Deutschland.", "Schmerzen: Über die Hälfte leidet unter Schmerzen wie Rücken- oder Kopfschmerzen.",
                        "Erkältung und Schlaf: Erkältungen und Schlafstörungen sind ebenfalls häufig.", "Psyche: Psychische Beschwerden betreffen viele Menschen.",
                        "Gesundheit schützen: Gesundheit bewusst zu schützen, ist sehr wichtig!"],
             min_duration=0, max_duration=RECORDER_CAP_SECONDS, metadata={"key_source": "Buch S. 310-311 (Fragen ohne Kalitlar-Schlüssel: freie Antwort)"}),
        base(L, "grammatik", 1, "Grammatik: Futur I", page="312-314",
             rules=[{"title": "Futur I (kelasi zamon): Qoida", "html": _F1}, {"title": "Futur I: Misollar", "html": _F2}],
             exercises=_grammatik_exercises()),
        base(L, "lesen", 1, "Lesen: Ich möchte immer gesund bleiben · Ich bin leider krank", page="315-316", instruction="Lesen Sie und antworten Sie. – O'qing va javob bering.",
             metadata={"key_source": "Kalitlar S. 18 (je Text 3 Fragen; Antworten aus dem Text, Varianten von Hand ergänzt)"},
             passages=[{"title": "Text 1: Ich möchte immer gesund bleiben", "text": TEXT_1}, {"title": "Text 2: Ich bin leider krank", "text": TEXT_2}],
             questions=[short(q, a, max_length=250, passage=p) for p, q, a in _LESEN]),
        base(L, "hoeren", 1, "Hören: Alisa oder Alex?", page=317, instruction=HOEREN_INSTRUCTION, metadata={"audio_label": "A1-14.1 + A1-14.2"}, audio_file="A1-14.1.mp3", transcript=HOEREN_TRANSCRIPT,
             questions=[mc(f"{i}. {q}", ["Alisa", "Alex"], k) for i, (q, k) in enumerate(_HOEREN, start=1)]),
        base(L, "schreiben", 1, "Schreiben: Ich werde wieder gesund", page=318, prompt=SCHREIBEN_PROMPT, task_type="description", audience="Text über Krankheit und Gesundheit. – Kasallik va sog'liq haqida matn.",
             ai_instructions=SCHREIBEN_KEY, metadata={"key_source": "Kalitlar S. 18 (erkin yozma ish)"}),
        base(L, "sprechen", 1, "Beim Arzt: Dialog 1 und 2", page="319-320", topic="Beim Arzt", prompt=SPRECHEN_PROMPT, questions=SPRECHEN_QUESTIONS, sample_answer=SPRECHEN_SAMPLE,
             response_type="dialog", min_duration=0, max_duration=RECORDER_CAP_SECONDS, metadata={"key_source": "Kalitlar S. 18 (Dialoge werden zu zweit gelesen; keine Einzelantwort)"}),
        base(L, "wortschatz", 1, "Wortschatz Modul 14", page="321-322", words=WORDS, exercises=[], auto_practice=False),
    ]
