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
import { tx } from "@/lib/i18n/tx";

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
      { get label() { return tx("Dashboard"); }, href: "/admin", icon: LayoutDashboard },
      { get label() { return tx("Werbung-Banner"); }, href: "/admin/werbung-banner", icon: Megaphone },
      { get label() { return tx("Notifications"); }, href: "/admin/notifications", icon: Bell },
      { get label() { return tx("Global Chat"); }, href: "/admin/global-chat", icon: MessagesSquare },
      { get label() { return tx("Languages"); }, href: "/admin/languages", icon: Globe },
      { get label() { return tx("Kurse (LMS)"); }, href: "/admin/kurse", icon: BookOpenCheck },
      { label: "LMS A1–C1", href: "/admin/lms", icon: Layers },
      { get label() { return tx("Lösung"); }, href: "/admin/lms/loesung", icon: KeyRound, child: true },
      { get label() { return tx("Media Management"); }, href: "/admin/media-management", icon: Clapperboard },
      { get label() { return tx("Medien"); }, href: "/admin/medien", icon: Library },
      { get label() { return tx("Bibliothek"); }, href: "/admin/medien/bibliothek", icon: BookOpen, child: true },
      { get label() { return tx("Musik"); }, href: "/admin/medien/musik", icon: Music, child: true },
      { get label() { return tx("Filme"); }, href: "/admin/medien/filme", icon: Film, child: true },
      { get label() { return tx("Vorbereitung"); }, href: "/admin/mock-exams", icon: ShieldCheck },
      { get label() { return tx("Multilevel Modelltest"); }, href: "/admin/mock-exams/multilevel", icon: GraduationCap, child: true },
      { get label() { return tx("Multilevel Audio"); }, href: "/admin/mock-exams/multilevel-audio", icon: AudioLines, child: true },
      { get label() { return tx("Goethe A1 Modelltest"); }, href: "/admin/mock-exams/goethe-a1", icon: GraduationCap, child: true },
      { get label() { return tx("Stufe Bestimmung"); }, href: "/admin/vizu-multilevel", icon: FlaskConical },
      { get label() { return tx("Users"); }, href: "/admin/users", icon: Users },
      { get label() { return tx("Verifizierung"); }, href: "/admin/authentication/verification", icon: ShieldCheck, child: true },
      { get label() { return tx("Team"); }, href: "/admin/team", icon: Contact },
      { get label() { return tx("Lehrer-Zuweisungen"); }, href: "/admin/teacher-assignments", icon: School },
      { get label() { return tx("Lehrer-Marktplatz"); }, href: "/admin/lehrer-marktplatz", icon: Store },
      { get label() { return tx("Online Kurslar"); }, href: "/admin/online-kurse", icon: MonitorPlay },
      { get label() { return tx("Gruppen / Guruhlar"); }, href: "/admin/groups", icon: UsersRound },
      { get label() { return tx("Videounterricht"); }, href: "/admin/video-rooms", icon: Video, child: true },
      { get label() { return tx("Premium-Users"); }, href: "/admin/premium-users", icon: Crown },
      { get label() { return tx("Zertifikate"); }, href: "/admin/certificates", icon: Award },
      { get label() { return tx("Achievements / Medals"); }, href: "/admin/achievements", icon: Medal },
      { get label() { return tx("Battle (Game Management)"); }, href: "/admin/battle", icon: Swords },
      { get label() { return tx("Shashka (Game Management)"); }, href: "/admin/games/checkers", icon: Crown },
      { get label() { return tx("Kreuzworträtsel (Game Management)"); }, href: "/admin/games/crossword", icon: Grid3x3 },
      { get label() { return tx("VIZU Economy"); }, href: "/admin/economy", icon: Coins },
      { get label() { return tx("Payments"); }, href: "/admin/payments", icon: CreditCard },
      { get label() { return tx("Angebote & Preise"); }, href: "/admin/angebote", icon: Tag },
      { get label() { return tx("Analytics"); }, href: "/admin/analytics", icon: TrendingUp },
      { get label() { return tx("Settings"); }, href: "/admin/settings", icon: Settings },
      { get label() { return tx("Page Management"); }, href: "/admin/page-management", icon: PanelsTopLeft },
      { get label() { return tx("App Management"); }, href: "/admin/app-management", icon: Smartphone },
    ],
  },
];
