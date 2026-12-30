/** Account deletion (/delete-account, Settings card) and the general part of the privacy policy (/privacy) — namespace "account". uz is Uzbek (the
 * language students chose), de German. Google Play requires: an in-app way and a public web page to ask for the deletion of the account and data. */
export const accountTranslations: Record<string, { de: string; uz: string }> = {
  // Settings card
  cardTitle: { de: "Konto löschen", uz: "Akkauntni o‘chirish" },
  cardText: {
    de: "Du kannst die Löschung deines Kontos und deiner persönlichen Daten beantragen. Wir prüfen den Antrag und löschen die Daten innerhalb von 30 Tagen. Das kann nicht rückgängig gemacht werden.",
    uz: "Akkauntingiz va shaxsiy ma’lumotlaringizni o‘chirishni so‘rashingiz mumkin. So‘rov tekshirilib, ma’lumotlar 30 kun ichida o‘chiriladi. Buni qaytarib bo‘lmaydi.",
  },
  cardCta: { de: "Löschung beantragen", uz: "O‘chirishni so‘rash" },
  cardPending: { de: "Dein Antrag auf Löschung ist eingegangen und wird bearbeitet.", uz: "O‘chirish so‘rovingiz qabul qilindi va ko‘rib chiqilmoqda." },
  confirmTitle: { de: "Konto wirklich löschen?", uz: "Akkauntni haqiqatan o‘chirasizmi?" },
  confirmText: {
    de: "Dein Name, deine E-Mail, Telefonnummer und dein Profilfoto werden gelöscht, du wirst abgemeldet und kannst dich nicht mehr anmelden. Zahlungsbelege müssen wir laut Gesetz aufbewahren.",
    uz: "Ismingiz, email, telefon raqamingiz va profil rasmingiz o‘chiriladi, tizimdan chiqarilasiz va qayta kira olmaysiz. To‘lov hujjatlarini qonun bo‘yicha saqlashimiz shart.",
  },
  password: { de: "Passwort zur Bestätigung", uz: "Tasdiqlash uchun parol" },
  reason: { de: "Grund (freiwillig)", uz: "Sabab (ixtiyoriy)" },
  confirmCheck: { de: "Ich möchte mein Konto löschen lassen.", uz: "Akkauntimni o‘chirishni xohlayman." },
  send: { de: "Löschung beantragen", uz: "O‘chirishni so‘rash" },
  cancel: { de: "Abbrechen", uz: "Bekor qilish" },
  sent: { de: "Antrag eingegangen. Wir melden uns, wenn die Löschung abgeschlossen ist.", uz: "So‘rov qabul qilindi. O‘chirish yakunlangach xabar beramiz." },
  errPassword: { de: "Das Passwort ist falsch.", uz: "Parol noto‘g‘ri." },
  errGeneric: { de: "Der Antrag konnte nicht gesendet werden. Bitte später erneut versuchen.", uz: "So‘rovni yuborib bo‘lmadi. Keyinroq qayta urinib ko‘ring." },
  errRate: { de: "Zu viele Anfragen. Bitte später erneut versuchen.", uz: "So‘rovlar juda ko‘p. Keyinroq qayta urinib ko‘ring." },
  // public page /delete-account
  pageTitle: { de: "VIZU-DEUTSCH: Konto und Daten löschen", uz: "VIZU-DEUTSCH: akkaunt va ma’lumotlarni o‘chirish" },
  pageApp: { de: "App: VIZU-DEUTSCH (VIZU Academy) – vizu-deutsch.com", uz: "Ilova: VIZU-DEUTSCH (VIZU Academy) – vizu-deutsch.com" },
  pageHowH: { de: "So beantragst du die Löschung", uz: "O‘chirishni qanday so‘rash mumkin" },
  pageHowB: {
    de: "In der App oder auf der Website: Einstellungen → „Konto löschen“ (Passwort zur Bestätigung). Ohne Anmeldung: Formular unten mit deiner E-Mail, Telefonnummer oder deinem Benutzernamen. Wir prüfen, dass das Konto dir gehört (z. B. über unseren Support), und bearbeiten den Antrag innerhalb von 30 Tagen.",
    uz: "Ilova yoki saytda: Sozlamalar → «Akkauntni o‘chirish» (tasdiqlash uchun parol). Tizimga kirmasdan: quyidagi forma orqali email, telefon raqam yoki foydalanuvchi nomingizni yuboring. Akkaunt sizga tegishli ekanini tekshiramiz (masalan, support orqali) va so‘rovni 30 kun ichida bajaramiz.",
  },
  pageDeletedH: { de: "Was gelöscht wird", uz: "Nima o‘chiriladi" },
  pageDeletedB: {
    de: "Name, E-Mail, Benutzername, Telefonnummer, Telegram-Verknüpfung, Profilfoto, Passwort, Anmeldeverlauf, Bestätigungsversuche der Telefonnummer, persönliche Benachrichtigungen und alle Anmeldungen. Das Konto wird geschlossen. Deine Lernergebnisse, Abgaben und Chat-Beiträge bleiben nur noch ohne jeden Bezug zu dir erhalten. Gespeicherte Sprachaufnahmen entfernt das Team beim Bearbeiten des Antrags.",
    uz: "Ism, email, foydalanuvchi nomi, telefon raqam, Telegram bog‘lanishi, profil rasmi, parol, kirish tarixi, telefon tasdiqlash urinishlari, shaxsiy bildirishnomalar va barcha sessiyalar. Akkaunt yopiladi. O‘quv natijalari, topshiriqlar va chat xabarlari faqat sizga hech qanday bog‘lanishsiz qoladi. Saqlangan ovozli yozuvlarni jamoa so‘rovni ko‘rib chiqayotganda o‘chiradi.",
  },
  pageKeptH: { de: "Was aufbewahrt wird und wie lange", uz: "Nima saqlanadi va qancha vaqt" },
  pageKeptB: {
    de: "Zahlungs- und Bestelldaten (Betrag, Datum, Status) sowie Sicherheitsprotokolle der Verwaltung bleiben, solange Buchhaltungs- und Betrugsschutz-Pflichten es verlangen; sie werden nicht mehr für Werbung oder Kontakt genutzt.",
    uz: "To‘lov va buyurtma ma’lumotlari (summa, sana, holat) hamda boshqaruvning xavfsizlik yozuvlari buxgalteriya va firibgarlikdan himoya majburiyatlari talab qilguncha saqlanadi; ular reklama yoki aloqa uchun ishlatilmaydi.",
  },
  formTitle: { de: "Löschung ohne Anmeldung beantragen", uz: "Kirmasdan o‘chirishni so‘rash" },
  formIdentifier: { de: "E-Mail, Telefonnummer oder Benutzername des Kontos", uz: "Akkauntning email, telefon raqami yoki foydalanuvchi nomi" },
  formMessage: { de: "Nachricht (freiwillig)", uz: "Xabar (ixtiyoriy)" },
  formSend: { de: "Antrag senden", uz: "So‘rovni yuborish" },
  formDone: {
    de: "Danke. Dein Antrag ist eingegangen. Wir prüfen ihn und bearbeiten ihn innerhalb von 30 Tagen. Aus Datenschutzgründen sagen wir hier nicht, ob ein Konto existiert.",
    uz: "Rahmat. So‘rovingiz qabul qilindi. Uni tekshirib, 30 kun ichida bajaramiz. Maxfiylik uchun bu yerda akkaunt mavjudligini aytmaymiz.",
  },
  formSupport: { de: "Fragen? Schreibe an den Support in Telegram:", uz: "Savol bormi? Telegramda supportga yozing:" },
  back: { de: "Zurück", uz: "Orqaga" },
  // general part of /privacy
  privTitle: { de: "Datenschutzerklärung VIZU-DEUTSCH", uz: "VIZU-DEUTSCH maxfiylik siyosati" },
  privUpdated: { de: "Stand: 30. Dezember 2026", uz: "Yangilangan: 2026-yil 30-dekabr" },
  privIntro: {
    de: "VIZU-DEUTSCH (VIZU Academy) ist eine Lernplattform für Deutsch auf vizu-deutsch.com und als Android-App. Diese Erklärung nennt, welche Daten wir erheben, wofür wir sie nutzen, wer sie verarbeitet und wie du sie löschen lassen kannst. Die Seite ist ohne Anmeldung lesbar.",
    uz: "VIZU-DEUTSCH (VIZU Academy) — vizu-deutsch.com saytida va Android ilovasida nemis tilini o‘rgatuvchi platforma. Bu sahifada qaysi ma’lumotlar yig‘ilishi, nima uchun ishlatilishi, kim qayta ishlashi va uni qanday o‘chirtirish mumkinligi aytiladi. Sahifani tizimga kirmasdan o‘qish mumkin.",
  },
  privCollectH: { de: "Welche Daten wir erheben", uz: "Qaysi ma’lumotlar yig‘iladi" },
  privCollectB: {
    de: "Konto: Vor- und Nachname, E-Mail oder Telefonnummer zum Anmelden, Benutzername, Passwort (nur als geschützter Hash), Land, Sprache, optional Profilfoto, bei Anmeldung über Telegram die Telegram-ID, der Telegram-Benutzername und der im Bot eingegebene Name. Lernen: Fortschritt, Testergebnisse und Punkte, schriftliche Antworten, Sprachaufnahmen der Sprech-Aufgaben, Chat- und Gruppen-Nachrichten, Lernzeit (gezählt wird nur aktives Lernen), Spiel- und Coin-Daten. Zahlungen: Betrag, Datum, Status und das hochgeladene Zahlungsbeleg-Bild bei Überweisung auf die Karte. Technisch: IP-Adresse, Gerät, Betriebssystem und Browser beim Anmelden sowie Sitzungs-Token. Wir nutzen keine Werbe- oder Drittanbieter-Analyse-SDKs.",
    uz: "Akkaunt: ism va familiya, kirish uchun email yoki telefon raqam, foydalanuvchi nomi, parol (faqat himoyalangan xesh ko‘rinishida), mamlakat, til, ixtiyoriy profil rasmi, Telegram orqali kirilganda Telegram ID, Telegram foydalanuvchi nomi va botga yozilgan ism. O‘qish: yutuqlar, test natijalari va ballar, yozma javoblar, gapirish topshiriqlarining ovozli yozuvlari, chat va guruh xabarlari, o‘qish vaqti (faqat faol o‘qish hisoblanadi), o‘yin va Coin ma’lumotlari. To‘lovlar: summa, sana, holat va kartaga o‘tkazilganda yuklangan to‘lov cheki rasmi. Texnik: kirishda IP manzil, qurilma, operatsion tizim va brauzer hamda sessiya tokenlari. Reklama yoki uchinchi tomon analitika SDK’laridan foydalanmaymiz.",
  },
  privUseH: { de: "Wofür wir die Daten nutzen", uz: "Ma’lumotlar nima uchun ishlatiladi" },
  privUseB: {
    de: "Um das Konto und den Zugang zu Kursen bereitzustellen, Fortschritt und Ergebnisse zu speichern, schriftliche und mündliche Aufgaben zu bewerten (durch Lehrkräfte und KI), Zahlungen zu prüfen, Missbrauch zu verhindern und das Angebot zu verbessern. Wir verkaufen keine Daten und nutzen sie nicht für Werbung.",
    uz: "Akkaunt va kurslarga kirishni ta’minlash, yutuq va natijalarni saqlash, yozma va og‘zaki topshiriqlarni (o‘qituvchi va sun’iy intellekt orqali) baholash, to‘lovlarni tekshirish, suiiste’molning oldini olish va xizmatni yaxshilash uchun. Ma’lumotlarni sotmaymiz va reklama uchun ishlatmaymiz.",
  },
  privShareH: { de: "Wer Daten verarbeitet", uz: "Ma’lumotni kim qayta ishlaydi" },
  privShareB: {
    de: "Für KI-Rückmeldungen und Spracherkennung können Texte und Sprachaufnahmen an KI-Dienste gesendet werden (derzeit Google Gemini und Groq). Telegram verarbeitet deine Nachrichten an unseren Bot, wenn du dich über Telegram anmeldest. Cloudflare leitet den Datenverkehr der Website und schützt ihn; unser Hosting-Anbieter betreibt den Server. Lehrkräfte und Administratoren sehen die Ergebnisse und Abgaben, die für ihre Aufgabe nötig sind.",
    uz: "Sun’iy intellekt fikrlari va ovozni tanish uchun matn va ovozli yozuvlar AI xizmatlariga yuborilishi mumkin (hozir Google Gemini va Groq). Telegram orqali kirganingizda botimizga yozgan xabarlaringizni Telegram qayta ishlaydi. Cloudflare sayt trafigini o‘tkazadi va himoya qiladi; xosting provayderi serverni yuritadi. O‘qituvchi va administratorlar o‘z vazifasi uchun zarur natija va topshiriqlarni ko‘radi.",
  },
  privSecurityH: { de: "Sicherheit", uz: "Xavfsizlik" },
  privSecurityB: {
    de: "Die Verbindung ist per HTTPS verschlüsselt, Passwörter werden nur als Hash gespeichert, Sprachaufnahmen und Belege liegen in geschütztem Speicher und sind nur für Berechtigte abrufbar.",
    uz: "Aloqa HTTPS bilan shifrlangan, parollar faqat xesh ko‘rinishida saqlanadi, ovozli yozuvlar va cheklar himoyalangan xotirada turadi va faqat ruxsati borlarga ochiladi.",
  },
  privDeleteH: { de: "Löschung deines Kontos und deiner Daten", uz: "Akkaunt va ma’lumotlarni o‘chirish" },
  privDeleteB: {
    de: "Du kannst jederzeit die Löschung beantragen: in der App unter Einstellungen → „Konto löschen“ oder öffentlich ohne Anmeldung auf der Seite /delete-account. Wir bearbeiten den Antrag innerhalb von 30 Tagen. Dort steht auch, was gelöscht und was aufbewahrt wird.",
    uz: "O‘chirishni istalgan vaqt so‘rashingiz mumkin: ilovada Sozlamalar → «Akkauntni o‘chirish» yoki tizimga kirmasdan /delete-account sahifasida. So‘rovni 30 kun ichida bajaramiz. Nima o‘chirilishi va nima saqlanishi o‘sha sahifada yozilgan.",
  },
  privContactH: { de: "Kontakt", uz: "Aloqa" },
  privContactB: {
    de: "Fragen zum Datenschutz oder zu deinen Daten: schreibe dem Support in Telegram (Link unten) oder nutze das Formular auf /delete-account.",
    uz: "Maxfiylik yoki ma’lumotlaringiz bo‘yicha savollar: Telegramdagi supportga yozing (havola pastda) yoki /delete-account sahifasidagi formadan foydalaning.",
  },
  privPhoneTitle: { de: "Früher bestätigte Telefonnummern", uz: "Avval tasdiqlangan telefon raqamlar" },
};
