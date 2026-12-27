/** Daily study reminders (namespace "reminders"): the offer, the settings card and the help texts. de / uz; en / ru in
 * extra/part16.ts. The reminder messages themselves come from the server (backend/app/data/reminder_texts.json). */
export const reminderTranslations: Record<string, { de: string; uz: string }> = {
  promptTitle: { de: "Lern-Erinnerungen einschalten?", uz: "Dars eslatmalarini yoqasizmi?" },
  promptBody: {
    de: "Ein paar kurze Erinnerungen am Tag: Kurs, neue Wörter und ein deutsches Lied oder ein Film. Du kannst sie jederzeit ausschalten.",
    uz: "Kuniga bir necha qisqa eslatma: dars, yangi so'zlar va nemischa qo'shiq yoki film. Istalgan payt o'chirishingiz mumkin.",
  },
  enable: { de: "Einschalten", uz: "Yoqish" },
  later: { de: "Später", uz: "Keyinroq" },
  close: { de: "Schließen", uz: "Yopish" },
  working: { de: "Einen Moment …", uz: "Bir soniya …" },
  doneTitle: { de: "Eingeschaltet!", uz: "Yoqildi!" },
  doneBody: {
    de: "Zeiten und Arten änderst du unter Einstellungen → Erinnerungen.",
    uz: "Vaqt va turlarni Sozlamalar → Eslatmalar bo'limida o'zgartirishingiz mumkin.",
  },
  failed: { de: "Das hat nicht geklappt. Bitte versuche es noch einmal.", uz: "Yoqib bo'lmadi. Yana bir bor urinib ko'ring." },
  deniedTitle: { de: "Benachrichtigungen sind blockiert", uz: "Bildirishnomalarga ruxsat berilmagan" },
  deniedDesktop: {
    de: "Klicke links neben der Adresse auf das Schloss- bzw. Regler-Symbol → Benachrichtigungen → Zulassen und lade die Seite neu.",
    uz: "Manzil qatorining chap tomonidagi qulf yoki sozlagich belgisini bosing → Bildirishnomalar → Ruxsat berish, so'ng sahifani yangilang.",
  },
  deniedAndroid: {
    de: "In Chrome: ⋮ → Einstellungen → Website-Einstellungen → Benachrichtigungen → vizu-deutsch.com → Zulassen.",
    uz: "Chrome'da: ⋮ → Sozlamalar → Sayt sozlamalari → Bildirishnomalar → vizu-deutsch.com → Ruxsat berish.",
  },
  deniedIos: {
    de: "iPhone-Einstellungen → Mitteilungen → VIZU DEUTSCH → Mitteilungen erlauben.",
    uz: "iPhone Sozlamalari → Bildirishnomalar → VIZU DEUTSCH → Bildirishnomalarga ruxsat.",
  },
  deniedApp: {
    de: "Telefon-Einstellungen → Apps → VIZU-DEUTSCH → Benachrichtigungen einschalten.",
    uz: "Telefon Sozlamalari → Ilovalar → VIZU-DEUTSCH → Bildirishnomalarni yoqing.",
  },
  openSettings: { de: "Telefon-Einstellungen öffnen", uz: "Telefon sozlamalarini ochish" },
  iosTitle: { de: "Erinnerungen auf dem iPhone", uz: "iPhone'da eslatmalar" },
  iosSteps: {
    de: "Auf dem iPhone gibt es Erinnerungen nur, wenn die Seite auf dem Home-Bildschirm liegt (iOS 16.4+): in Safari „Teilen“ → „Zum Home-Bildschirm“, dann VIZU über das Symbol öffnen und die Erinnerungen einschalten.",
    uz: "iPhone'da eslatmalar faqat sayt Bosh ekranga qo'shilganda ishlaydi (iOS 16.4+): Safari'da «Ulashish» → «Bosh ekranga qo'shish», so'ng VIZU'ni ikonkasidan ochib, eslatmalarni yoqing.",
  },
  updateApp: {
    de: "Für Erinnerungen installiere bitte die neue Version der App.",
    uz: "Eslatmalar uchun ilovaning yangi versiyasini o'rnating.",
  },
  unsupported: {
    de: "Dieser Browser kann keine Benachrichtigungen anzeigen.",
    uz: "Bu brauzer bildirishnomalarni ko'rsata olmaydi.",
  },
  unavailable: { de: "Erinnerungen sind gerade nicht verfügbar.", uz: "Eslatmalar hozircha mavjud emas." },
  title: { de: "Erinnerungen", uz: "Eslatmalar" },
  subtitle: { de: "Kurs, Wörter und deutsche Medien zur richtigen Zeit.", uz: "Dars, so'z va nemischa media vaqtini eslatib turamiz." },
  master: { de: "Erinnerungen erhalten", uz: "Eslatmalarni olish" },
  kurs: { de: "Kurs", uz: "Kurs" },
  wortschatz: { de: "Wortschatz", uz: "Wortschatz" },
  media: { de: "Musik & Filme", uz: "Musiqa va filmlar" },
  time: { de: "Uhrzeit", uz: "Vaqt" },
  timezone: { de: "Zeitzone: {zone}", uz: "Vaqt mintaqasi: {zone}" },
  useDeviceZone: { de: "Zeitzone dieses Geräts verwenden", uz: "Qurilma vaqt mintaqasiga o'tkazish" },
  thisDevice: { de: "Auf diesem Gerät einschalten", uz: "Bu qurilmada yoqish" },
  deviceOn: { de: "Auf diesem Gerät eingeschaltet", uz: "Bu qurilmada yoqilgan" },
  test: { de: "Testnachricht senden", uz: "Sinov xabari yuborish" },
  testSent: { de: "Gesendet. Sie kommt in wenigen Sekunden.", uz: "Yuborildi. Bir necha soniyada keladi." },
  testFailed: { de: "Senden fehlgeschlagen. Bitte versuche es später erneut.", uz: "Yuborib bo'lmadi. Birozdan keyin urinib ko'ring." },
  testWait: { de: "Bitte warte kurz und versuche es erneut.", uz: "Biroz kuting va qayta urinib ko'ring." },
  saveError: { de: "Speichern fehlgeschlagen.", uz: "Saqlab bo'lmadi." },
};
