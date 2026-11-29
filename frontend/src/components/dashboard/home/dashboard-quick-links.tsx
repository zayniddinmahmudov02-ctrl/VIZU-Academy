"use client";

import Link from "next/link";
import { BookText, MonitorPlay, UserRoundSearch } from "lucide-react";

import { useTranslation } from "@/lib/i18n/use-translation";

// Quick buttons Mein Lehrer/in, Online Kurslar and Lug'at: a row directly under the Werbung banner (owner 2026-11-29; before they sat in
// the welcome header). On phones two side by side, the last one takes the whole second row.
const QUICK = [
  { id: "my-teacher", href: "/my-teacher", icon: UserRoundSearch, title: "hub.teacherTitle", desc: "hub.teacherDesc", gradient: "from-sky-500 to-indigo-600" },
  { id: "online-courses", href: "/online-kurse", icon: MonitorPlay, title: "hub.onlineTitle", desc: "hub.onlineDesc", gradient: "from-violet-600 to-fuchsia-500" },
  { id: "dictionary", href: "/woerterbuch", icon: BookText, title: "hub.dictTitle", desc: "hub.dictDesc", gradient: "from-teal-600 to-cyan-500" },
] as const;

export default function DashboardQuickLinks() {
  const { t } = useTranslation();

  return (
    <nav aria-label={t("hub.quickNav")} className="grid grid-cols-2 gap-2 sm:grid-cols-3 sm:gap-3" data-testid="dashboard-quick-links">
      {QUICK.map(({ id, href, icon: Icon, title, desc, gradient }) => (
        <Link key={id} href={href} prefetch={false} title={t(desc)} data-testid="quick-link" data-link={id}
              className={`inline-flex min-h-11 min-w-0 items-center justify-center gap-2 rounded-xl bg-gradient-to-br px-3 text-sm font-bold text-white shadow-[var(--shadow-card)] transition-transform duration-200 last:col-span-2 hover:-translate-y-0.5 hover:shadow-[var(--shadow-card-hover)] sm:px-4 sm:last:col-span-1 ${gradient}`}>
          <Icon size={17} aria-hidden="true" className="shrink-0" />
          <span className="truncate">{t(title)}</span>
        </Link>
      ))}
    </nav>
  );
}
