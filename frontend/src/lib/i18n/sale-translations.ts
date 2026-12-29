/** The time-limited A1–C1 offer (namespace "sale"): banner, countdown and the checkout's notes. de / uz; en / ru in extra/part17.ts. Prices and the deadline
 * come from the server (GET /vizu-pay/action). */
export const saleTranslations: Record<string, { de: string; uz: string }> = {
  title: { de: "Komplettpaket A1–C1", uz: "A1–C1 to'liq paketi" },
  lead: { de: "Alle Videokurse von A1 bis C1 mit einer Zahlung", uz: "A1 dan C1 gacha barcha video kurslar bitta to'lovda" },
  price: { de: "{price} UZS", uz: "{price} so'm" },
  until: { de: "Nur bis {date} (Taschkent)", uz: "Faqat {date} gacha (Toshkent vaqti)" },
  left: { de: "Verbleibende Zeit", uz: "Qolgan vaqt" },
  days: { de: "{n} T.", uz: "{n} kun" },
  buy: { de: "Jetzt kaufen", uz: "Sotib olish" },
  noDiscounts: {
    de: "Aktionspreis: ohne Promo-Code und ohne VIZU Coin. Nach der Aktion gilt VIZU Coin wieder, höchstens für die Hälfte des Preises.",
    uz: "Aksiya narxi: promo kod va VIZU Coin qo'llanmaydi. Aksiyadan keyin VIZU Coin yana ishlaydi, narxning ko'pi bilan yarmiga.",
  },
  priceChanged: {
    de: "Der Preis hat sich geändert. Bitte prüfe den neuen Betrag. Hast du den alten Betrag schon überwiesen, schreib an die Administration.",
    uz: "Narx o'zgardi. Yangi summani tekshiring. Eski summani allaqachon o'tkazgan bo'lsangiz, administratorga yozing.",
  },
};
