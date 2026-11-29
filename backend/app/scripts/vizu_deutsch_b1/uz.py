"""Uzbek translations (VIZU) of the B1 lesson words. The book explains its words in German only; these give every lesson a
German <-> Uzbek practice (source "vizu"). Lessons whose words already carry an Uzbek translation need no entry here."""

from app.scripts.vizu_deutsch_a1 import article_set, reverse_vocab_set, vocab_match_sets

UZ: dict[int, dict[str, str]] = {
    1: {"einen Wunsch haben": "biror istagi bo'lmoq", "in Anspruch nehmen": "foydalanmoq (xizmat, huquqdan)",
        "zur Verfügung stehen": "ixtiyorida bo'lmoq", "Rücksicht nehmen auf + Akk.": "e'tiborga olmoq, hisoblashmoq",
        "sich interessieren für + Akk.": "...ga qiziqmoq", "sich kümmern um + Akk.": "...ga g'amxo'rlik qilmoq",
        "Angst haben vor + Dat.": "...dan qo'rqmoq", "sich vorbereiten auf + Akk.": "...ga tayyorlanmoq",
        "verantwortlich sein für + Akk.": "...uchun mas'ul bo'lmoq", "die Möglichkeit haben": "imkoniyatga ega bo'lmoq"},
    2: {"zum Ausdruck bringen": "ifoda etmoq", "eine Entscheidung treffen": "qaror qabul qilmoq", "in Betracht ziehen": "ko'rib chiqmoq",
        "Einfluss nehmen auf": "...ga ta'sir o'tkazmoq", "eine Rolle spielen": "rol o'ynamoq, ahamiyatli bo'lmoq", "Maßnahmen ergreifen": "chora ko'rmoq",
        "Priorität haben": "ustuvor bo'lmoq", "im Voraus planen": "oldindan rejalashtirmoq", "sich engagieren für": "...uchun faollik ko'rsatmoq",
        "eine Herausforderung annehmen": "sinovni qabul qilmoq"},
    3: {"etwas in Betracht ziehen": "biror narsani ko'rib chiqmoq", "zu dem Schluss kommen": "xulosaga kelmoq", "einen Einfluss haben auf": "...ga ta'sir qilmoq",
        "etwas voneinander abhängen": "bir-biriga bog'liq bo'lmoq", "eine Lösung finden": "yechim topmoq", "Prioritäten setzen": "ustuvorliklarni belgilamoq",
        "Verantwortung übernehmen": "mas'uliyatni o'z zimmasiga olmoq", "etwas im Voraus planen": "biror ishni oldindan rejalashtirmoq",
        "sich bemühen um": "...ga intilmoq", "eine Herausforderung meistern": "qiyin vazifani uddalamoq"},
    4: {"mitten im Geschehen sein": "voqealar markazida bo'lmoq", "im Stau stehen": "tirbandlikda qolmoq", "keine Zeit haben": "vaqti bo'lmaslik",
        "Kontakte knüpfen": "aloqalar o'rnatmoq", "einkaufen gehen": "xarid qilishga bormoq", "öffentliche Verkehrsmittel nutzen": "jamoat transportidan foydalanmoq",
        "Kulturangebote nutzen": "madaniy tadbirlardan foydalanmoq", "zur Miete wohnen": "ijarada yashamoq",
        "Hochhäuser prägen das Stadtbild": "osmono'par binolar shahar ko'rinishini belgilaydi", "in der Menge untergehen": "olomon ichida yo'qolib ketmoq"},
    5: {"einen Job finden": "ish topmoq", "sich bewerben": "ishga ariza topshirmoq", "ein Vorstellungsgespräch haben": "ish suhbatiga ega bo'lmoq",
        "eingestellt werden": "ishga qabul qilinmoq", "befördert werden": "lavozimi ko'tarilmoq", "Überstunden machen": "qo'shimcha soat ishlamoq",
        "Erfahrungen sammeln": "tajriba to'plamoq", "Ziele im Beruf haben": "kasbda maqsadlari bo'lmoq",
        "Beruf und Privatleben vereinbaren": "ish va shaxsiy hayotni uyg'unlashtirmoq", "unter Druck arbeiten": "bosim ostida ishlamoq"},
    6: {"sich waschen": "yuvinmoq", "sich duschen": "dush qabul qilmoq", "sich kämmen": "sochini taramoq", "sich anziehen": "kiyinmoq",
        "sich ausziehen": "yechinmoq", "sich die Zähne putzen": "tishini yuvmoq", "sich das Gesicht waschen": "yuzini yuvmoq", "sich hinlegen": "yotmoq",
        "sich hinsetzen": "o'tirmoq", "sich verabschieden": "xayrlashmoq", "sich begrüßen": "salomlashmoq", "sich treffen": "uchrashmoq",
        "sich umarmen": "quchoqlashmoq", "sich bedanken": "minnatdorchilik bildirmoq", "sich freuen": "xursand bo'lmoq", "sich ärgern": "jahli chiqmoq",
        "sich schämen": "uyalmoq", "sich wundern": "hayron qolmoq", "sich entspannen": "dam olmoq, bo'shashmoq", "sich beeilen": "shoshilmoq",
        "sich verlieben": "sevib qolmoq", "sich erinnern": "eslamoq", "sich vorstellen": "o'zini tanishtirmoq", "sich melden": "xabar bermoq, bog'lanmoq",
        "sich helfen": "bir-biriga yordam bermoq", "sich konzentrieren": "diqqatni jamlamoq", "sich sorgen": "xavotirlanmoq",
        "sich verletzen": "jarohatlanmoq", "sich fühlen (krank)": "o'zini (kasal) his qilmoq", "lernen": "o'rganmoq", "studieren": "universitetda o'qimoq",
        "Kurs": "kurs", "Zertifikat": "sertifikat", "Online-Schulung": "onlayn o'quv", "sich weiterbilden": "malaka oshirmoq", "Fähigkeit": "qobiliyat",
        "Ziel": "maqsad", "Fortbildung": "malaka oshirish", "üben": "mashq qilmoq"},
    7: {"Smartphone": "smartfon", "Nachricht": "xabar", "Internet": "internet", "Fernsehen": "televideniye", "Musik streamen": "musiqani onlayn tinglamoq",
        "Zeitung": "gazeta", "die sozialen Medien": "ijtimoiy tarmoqlar", "E-Mail": "elektron xat", "herunterladen": "yuklab olmoq",
        "Privatsphäre": "shaxsiy hayot daxlsizligi"},
    8: {"Schlaf bekommen": "uyquga to'ymoq", "Wasser trinken": "suv ichmoq", "Sport treiben": "sport bilan shug'ullanmoq",
        "sich gesund ernähren": "sog'lom ovqatlanmoq", "Gewicht verlieren": "ozmoq", "sich dehnen": "cho'zilish mashqlarini bajarmoq",
        "zum Arzt gehen": "shifokorga bormoq", "Vitamine nehmen": "vitamin ichmoq", "Stress abbauen": "stressni kamaytirmoq",
        "Fahrrad fahren": "velosiped haydamoq", "tief durchatmen": "chuqur nafas olmoq", "Muskeln aufbauen": "mushaklarni rivojlantirmoq",
        "mit dem Rauchen aufhören": "chekishni tashlamoq", "einen Trainingsplan erstellen": "mashg'ulot rejasini tuzmoq",
        "auf seine Gesundheit achten": "sog'lig'iga e'tibor bermoq"},
    9: {"ein Haus bauen": "uy qurmoq", "eine Wohnung mieten": "kvartira ijaraga olmoq", "die Wohnung renovieren": "kvartirani ta'mirlamoq",
        "die Wohnung einrichten": "kvartirani jihozlamoq", "eine Wohnung kaufen": "kvartira sotib olmoq", "Energie sparen": "energiyani tejamoq",
        "einen Balkon haben": "balkoni bo'lmoq", "in der Stadt leben": "shaharda yashamoq", "aufs Land ziehen": "qishloqqa ko'chmoq",
        "etwas reparieren": "biror narsani tuzatmoq", "eine Mauer bauen": "devor qurmoq", "ein Fenster einbauen": "deraza o'rnatmoq",
        "das Haus isolieren": "uyni issiqlik izolyatsiyasi bilan qoplamoq", "einen Garten anlegen": "bog' barpo qilmoq",
        "eine Baugenehmigung bekommen": "qurilishga ruxsat olmoq"},
    11: {"die Umwelt schützen": "atrof-muhitni asramoq", "Bäume pflanzen": "daraxt ekmoq", "Müll trennen": "chiqindini saralamoq",
         "Energie sparen": "energiyani tejamoq", "mit dem Fahrrad fahren": "velosipedda yurmoq", "Wasser sparen": "suvni tejamoq",
         "erneuerbare Energien nutzen": "qayta tiklanadigan energiyadan foydalanmoq", "Plastik vermeiden": "plastikdan voz kechmoq",
         "ein nachhaltiges Leben führen": "ekologik mas'uliyatli hayot kechirmoq", "öffentliche Verkehrsmittel nutzen": "jamoat transportidan foydalanmoq",
         "CO2-Emissionen reduzieren": "karbonat angidrid chiqindisini kamaytirmoq", "die Natur bewahren": "tabiatni saqlab qolmoq",
         "etwas recyceln": "biror narsani qayta ishlamoq", "gegen den Klimawandel kämpfen": "iqlim o'zgarishiga qarshi kurashmoq",
         "sich für den Umweltschutz engagieren": "atrof-muhitni muhofaza qilishda faol qatnashmoq"},
}


def uzbek_sets(lesson: int, words: list[dict]) -> list[dict]:
    """Matching German -> Uzbek and a choice Uzbek -> German for the lesson's words listed in UZ."""
    table = UZ.get(lesson)
    if not table:
        # the lesson's words carry their Uzbek translation themselves (its matching sets are in the lesson file)
        back = reverse_vocab_set(words, limit=15, title="O'zbekcha → nemischa")
        if back:
            back["instruction"] = "O'zbekcha tarjimaga mos nemischa so'z yoki iborani tanlang."
        articles = article_set(words, limit=15)
        if articles:
            articles["instruction"] = "Har bir so'zning artiklini tanlang."
        return [s for s in (back, articles) if s]
    paired = [{**w, "translation": table[w["word"]]} for w in words if w["word"] in table]
    if len(paired) < 3:
        return []
    sets = vocab_match_sets(paired)
    for number, item in enumerate(sets, start=1):
        item["title"] = f"Nemischa → o'zbekcha ({number})"
        item["instruction"] = "Har bir nemischa so'z yoki iboraga mos o'zbekcha tarjimani tanlang."
        item["source"] = "vizu"
    back = reverse_vocab_set(paired, limit=10, title="O'zbekcha → nemischa")
    if back:
        back["instruction"] = "O'zbekcha tarjimaga mos nemischa so'z yoki iborani tanlang."
        back["source"] = "vizu"
        sets.append(back)
    return sets
