/** [en, ru] — the time-limited A1–C1 offer (namespace sale; uz / de in ../sale-translations.ts). */
export const part17: Record<string, Record<string, [string, string]>> = {
  sale: {
    title: ["Full A1–C1 package", "Полный пакет A1–C1"],
    lead: ["All video courses from A1 to C1 in one payment", "Все видеокурсы от A1 до C1 одним платежом"],
    price: ["{price} UZS", "{price} сум"],
    until: ["Only until {date} (Tashkent)", "Только до {date} (по Ташкенту)"],
    left: ["Time left", "Осталось"],
    days: ["{n} d", "{n} дн."],
    buy: ["Buy now", "Купить"],
    noDiscounts: [
      "Special price: no promo code and no VIZU Coin. After the offer VIZU Coin works again, for at most half of the price.",
      "Акционная цена: без промокода и без VIZU Coin. После акции VIZU Coin снова действует — не более чем на половину цены.",
    ],
    priceChanged: [
      "The price has changed. Please check the new amount. If you already transferred the old amount, write to the administration.",
      "Цена изменилась. Проверьте новую сумму. Если вы уже перевели старую сумму, напишите администрации.",
    ],
  },
};
