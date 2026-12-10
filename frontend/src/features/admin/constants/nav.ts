import {
  Bell,
  BookOpenCheck,
  Award,
  BookOpen,
  Coins,
  Contact,
  CreditCard,
  Crown,
  Grid3x3,
  FlaskConical,
  Layers,
  KeyRound,
  Globe,
  GraduationCap,
  AudioLines,
  Film,
  Library,
  Mic,
  Music,
  LayoutDashboard,
  Medal,
  Megaphone,
  MessagesSquare,
  MonitorPlay,
  Clapperboard,
  PanelsTopLeft,
  School,
  Settings,
  ShieldCheck,
  Smartphone,
  Store,
  Swords,
  Tag,
  TrendingUp,
  Users,
  UsersRound,
  Video,
  type LucideIcon,
} from "lucide-react";

export interface AdminNavItem {
  label: string;
  href: string;
  icon: LucideIcon;
  /** shown indented under the item above it (e.g. Lösung under LMS A1–C1) */
  child?: boolean;
}

export interface AdminNavGroup {
  items: AdminNavItem[];
}

// The sidebar exposes only top-level sections. A lesson's own content
// (Videokurs, Hören Audio, Schreiben / Sprechen Aufgaben) is managed
// through Kurse (LMS) -> Level -> Lesson. There are no test/quiz/vocabulary/
// grammar creators or generators, and no Schreiben/Sprechen grading in
// the admin panel: that content is produced externally (Claude) and
// imported into the database, and student submissions are reviewed in
// the Teacher Panel.
export const ADMIN_NAV_GROUPS: AdminNavGroup[] = [
  {
    items: [
      { label: "Dashboard", href: "/admin", icon: LayoutDashboard },
      { label: "Werbung-Banner", href: "/admin/werbung-banner", icon: Megaphone },
      { label: "Notifications", href: "/admin/notifications", icon: Bell },
      { label: "Global Chat", href: "/admin/global-chat", icon: MessagesSquare },
      { label: "Languages", href: "/admin/languages", icon: Globe },
      { label: "Kurse (LMS)", href: "/admin/kurse", icon: BookOpenCheck },
      { label: "LMS A1–C1", href: "/admin/lms", icon: Layers },
      { label: "Lösung", href: "/admin/lms/loesung", icon: KeyRound, child: true },
      { label: "Media Management", href: "/admin/media-management", icon: Clapperboard },
      { label: "Medien", href: "/admin/medien", icon: Library },
      { label: "Bibliothek", href: "/admin/medien/bibliothek", icon: BookOpen, child: true },
      { label: "Musik", href: "/admin/medien/musik", icon: Music, child: true },
      { label: "Filme", href: "/admin/medien/filme", icon: Film, child: true },
      { label: "Vorbereitung", href: "/admin/mock-exams", icon: ShieldCheck },
      { label: "Multilevel Modelltest", href: "/admin/mock-exams/multilevel", icon: GraduationCap, child: true },
      { label: "Multilevel Audio", href: "/admin/mock-exams/multilevel-audio", icon: AudioLines, child: true },
      { label: "Goethe A1 Modelltest", href: "/admin/mock-exams/goethe-a1", icon: GraduationCap, child: true },
      { label: "Stufe Bestimmung", href: "/admin/vizu-multilevel", icon: FlaskConical },
      { label: "Users", href: "/admin/users", icon: Users },
      { label: "Verifizierung", href: "/admin/authentication/verification", icon: ShieldCheck, child: true },
      { label: "Team", href: "/admin/team", icon: Contact },
      { label: "Lehrer-Zuweisungen", href: "/admin/teacher-assignments", icon: School },
      { label: "Lehrer-Marktplatz", href: "/admin/lehrer-marktplatz", icon: Store },
      { label: "Online Kurslar", href: "/admin/online-kurse", icon: MonitorPlay },
      { label: "Gruppen / Guruhlar", href: "/admin/groups", icon: UsersRound },
      { label: "Videounterricht", href: "/admin/video-rooms", icon: Video, child: true },
      { label: "Premium-Users", href: "/admin/premium-users", icon: Crown },
      { label: "Zertifikate", href: "/admin/certificates", icon: Award },
      { label: "Achievements / Medals", href: "/admin/achievements", icon: Medal },
      { label: "Battle (Game Management)", href: "/admin/battle", icon: Swords },
      { label: "Shashka (Game Management)", href: "/admin/games/checkers", icon: Crown },
      { label: "Kreuzworträtsel (Game Management)", href: "/admin/games/crossword", icon: Grid3x3 },
      { label: "VIZU Dialog", href: "/admin/dialog", icon: Mic },
      { label: "Bücher", href: "/admin/books", icon: BookOpen },
      { label: "VIZU Economy", href: "/admin/economy", icon: Coins },
      { label: "Payments", href: "/admin/payments", icon: CreditCard },
      { label: "Angebote & Preise", href: "/admin/angebote", icon: Tag },
      { label: "Analytics", href: "/admin/analytics", icon: TrendingUp },
      { label: "Settings", href: "/admin/settings", icon: Settings },
      { label: "Page Management", href: "/admin/page-management", icon: PanelsTopLeft },
      { label: "App Management", href: "/admin/app-management", icon: Smartphone },
    ],
  },
];
