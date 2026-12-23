import {
  BookMarked,
  Award,
  Bot,
  BookOpen,
  BookText,
  Coins,
  Gamepad2,
  GraduationCap,
  Info,
  LayoutDashboard,
  Library,
  Medal,
  MessageCircleQuestion,
  MonitorPlay,
  Settings,
  UserRoundSearch,
  Users,
} from "lucide-react";

export const sidebarItems = [
  {
    titleKey: "sidebar.dashboard",
    href: "/dashboard",
    icon: LayoutDashboard,
  },
  {
    titleKey: "sidebar.courses",
    href: "/kurse",
    icon: BookOpen,
  },
  {
    titleKey: "sidebar.onlineCourses",
    href: "/online-kurse",
    icon: MonitorPlay,
  },
  {
    titleKey: "sidebar.vorbereitung",
    href: "/vorbereitung",
    icon: GraduationCap,
  },
  {
    titleKey: "sidebar.groups",
    href: "/groups",
    icon: Users,
  },
  {
    titleKey: "sidebar.certificates",
    href: "/certificates",
    icon: Award,
  },
  {
    titleKey: "sidebar.dictionary",
    href: "/woerterbuch",
    icon: BookText,
  },
  // "Spiele / O‘yinlar" (2026-12-06): the games hub; Battle moved into it (hub card → /battle), next to Shashka.
  {
    titleKey: "games.sidebar",
    href: "/spiele",
    icon: Gamepad2,
  },
  // VIZU Coin (2026-12-07): wallet, VC packages, Coin Shop and the (closed) cash-out page live under one entry; /coin-shop and /wallet/withdraw are reached from its tabs.
  {
    titleKey: "coin.sidebar",
    href: "/wallet",
    icon: Coins,
  },
  {
    titleKey: "sidebar.medien",
    href: "/medien",
    icon: Library,
  },
  // E-books (2026-12-23): the Bibliothek and the level books shelf "VIZU-BOOKS JAVONI"
  {
    titleKey: "ebooks.nav",
    href: "/e-books",
    icon: BookMarked,
  },
  {
    titleKey: "sidebar.informationen",
    href: "/informationen",
    icon: Info,
  },
  // "Angebote / Xarid qilish" left the system on 2026-12-05 (owner): /angebote redirects to the Xarid markazi (/purchases), which is reached from the
  // dashboard tile (no sidebar entry); the Medallar section (/achievements) took its place here.
  {
    titleKey: "sidebar.medals",
    href: "/achievements",
    icon: Medal,
  },
  // "Hilfe Anfragen" (/support) left the menu on 2026-11-24 (owner) and the feature was removed on 2026-12-06: /support redirects to
  // "Ustozga Savol" (next.config.ts). The tables `support_tickets` / `support_messages` stay in the database (archive).
  {
    titleKey: "sidebar.aiTeacher",
    href: "/ai-teacher",
    icon: Bot,
  },
  {
    titleKey: "sidebar.askTeacher",
    href: "/ustozga-savol",
    icon: MessageCircleQuestion,
  },
  {
    titleKey: "sidebar.myTeacher",
    href: "/my-teacher",
    icon: UserRoundSearch,
  },
  {
    titleKey: "sidebar.settings",
    href: "/settings",
    icon: Settings,
  },
];
