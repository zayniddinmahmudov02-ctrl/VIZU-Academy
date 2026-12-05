import {
  Award,
  Bot,
  BookOpen,
  BookText,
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

import BattleIcon from "@/components/icons/battle-icon";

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
  {
    titleKey: "sidebar.battle",
    href: "/battle",
    icon: BattleIcon,
  },
  {
    titleKey: "sidebar.medien",
    href: "/medien",
    icon: Library,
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
