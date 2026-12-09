// Header search of the student panel: matching rules and the pages it can jump to. Pure (unit test: tests/unit/global-search.test.mjs).

/** Lower case, no accents, no apostrophes: "Lug‘at" = "lugat", "Wörter" = "worter", "ß" = "ss". */
export function normalizeSearch(text: string): string {
  return text
    .normalize("NFD")
    .replace(/\p{M}/gu, "")
    .toLowerCase()
    .replace(/ß/g, "ss")
    .replace(/['’‘ʻʼ`´]/g, "")
    .replace(/\s+/g, " ")
    .trim();
}

/** Every word of the query occurs in the texts. A single letter only counts at the start of a word. */
export function matchesSearch(query: string, ...texts: (string | null | undefined)[]): boolean {
  const words = normalizeSearch(query).split(" ").filter(Boolean);
  if (!words.length) return false;
  const haystack = normalizeSearch(texts.filter(Boolean).join(" "));
  const starts = haystack.split(/[^\p{L}\p{N}]+/u);
  return words.every((word) => (word.length > 1 ? haystack.includes(word) : starts.some((s) => s.startsWith(word))));
}

export interface SearchSection {
  href: string;
  /** translation key of the page name, or a fixed brand name */
  titleKey?: string;
  title?: string;
  /** extra words in Uzbek, German, English and Russian: a page is found in any of them, whatever the interface language is */
  keywords: string;
}

export const SEARCH_SECTIONS: SearchSection[] = [
  { href: "/dashboard", titleKey: "sidebar.dashboard", keywords: "boshqaruv bosh sahifa asosiy dashboard startseite home главная" },
  { href: "/kurse", titleKey: "sidebar.courses", keywords: "kurslar darslar kurse lektionen courses lessons курсы уроки a1 a2 b1 b2 c1" },
  { href: "/online-kurse", titleKey: "sidebar.onlineCourses", keywords: "online onlayn kurslar kurse courses онлайн курсы" },
  { href: "/purchases", titleKey: "sidebar.purchases", keywords: "xarid tolov narx sotib olish kauf kaufen angebote preise bezahlen purchase buy price payment shop покупка купить цены оплата" },
  { href: "/achievements", titleKey: "sidebar.medals", keywords: "medallar yutuqlar medaillen erfolge medals achievements медали достижения" },
  { href: "/ai-teacher", titleKey: "sidebar.aiTeacher", keywords: "ai ustoz ki lehrer teacher artificial intelligence savol frage ии учитель" },
  { href: "/ustozga-savol", titleKey: "sidebar.askTeacher", keywords: "ustozga savol frag lehrer ask teacher question вопрос учителю" },
  { href: "/vorbereitung", titleKey: "sidebar.vorbereitung", keywords: "imtihon test tayyorgarlik vorbereitung prüfung pruefung modelltest exam preparation экзамен подготовка" },
  { href: "/vorbereitung/multilevel", title: "VIZU Multilevel", keywords: "multilevel modelltest imtihon test exam экзамен" },
  { href: "/groups", titleKey: "sidebar.groups", keywords: "guruhlar gruppen groups группы" },
  { href: "/certificates", titleKey: "sidebar.certificates", keywords: "sertifikatlar zertifikate certificates сертификаты" },
  { href: "/woerterbuch", titleKey: "sidebar.dictionary", keywords: "lugat sozlar wörterbuch woerterbuch dictionary words словарь слова" },
  { href: "/spiele", titleKey: "games.sidebar", keywords: "oyinlar o'yinlar spiele games oyin spiel game игры игра" },
  { href: "/dialog", titleKey: "dialog.sidebar", keywords: "dialog suhbat gespräch dialogue vizu bot mikrofon gapirish speaking sprechen диалог разговор" },
  { href: "/wallet", titleKey: "coin.sidebar", keywords: "vizu coin vc hamyon coin wallet geldbörse münzen кошелек монеты balans balance" },
  { href: "/coin-shop", titleKey: "coin.navShop", keywords: "coin dokon shop do'kon magazin магазин avatar ramka frame vc" },
  { href: "/battle", titleKey: "sidebar.battle", keywords: "battle oyin spiel game игра" },
  { href: "/spiele/shashka", titleKey: "games.navShashka", keywords: "shashka dame checkers draughts bot shashka oyini шашки онлайн" },
  { href: "/medien", titleKey: "sidebar.medien", keywords: "medien media медиа" },
  { href: "/medien/bibliothek", titleKey: "medien.library", keywords: "kutubxona kitoblar bibliothek bücher library books библиотека книги" },
  { href: "/medien/filme", titleKey: "medien.films", keywords: "filmlar kino filme movies films фильмы кино" },
  { href: "/medien/musik", titleKey: "medien.music", keywords: "musiqa qoshiqlar musik lieder music songs музыка песни" },
  { href: "/informationen", titleKey: "sidebar.informationen", keywords: "malumot informationen information info информация" },
  { href: "/my-teacher", titleKey: "sidebar.myTeacher", keywords: "oqituvchi ustoz lehrer lehrerin teacher учитель преподаватель" },
  { href: "/settings", titleKey: "sidebar.settings", keywords: "sozlamalar profil parol einstellungen passwort settings profile password настройки профиль пароль" },
  { href: "/notifications", titleKey: "header.notifications", keywords: "bildirishnomalar benachrichtigungen notifications уведомления" },
  { href: "/calendar", titleKey: "calendar.title", keywords: "kalendar taqvim kalender calendar календарь" },
];
