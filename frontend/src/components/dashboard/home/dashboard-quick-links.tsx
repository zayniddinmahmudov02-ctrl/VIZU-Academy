"use client";

import Link from "next/link";
import { BookText, MonitorPlay, UserRoundSearch } from "lucide-react";

import { buttonVariants } from "@/components/ui/button";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

// Quick buttons Mein Lehrer/in, Online Kurslar and Lug'at: a row directly under the Werbung banner (owner 2026-11-29; before they sat in
// the welcome header). On phones two side by side, the last one takes the whole second row.
const QUICK = [
  { id: "my-teacher", href: "/my-teacher", icon: UserRoundSearch, title: "hub.teacherTitle", desc: "hub.teacherDesc" },
  { id: "online-courses", href: "/online-kurse", icon: MonitorPlay, title: "hub.onlineTitle", desc: "hub.onlineDesc" },
  { id: "dictionary", href: "/woerterbuch", icon: BookText, title: "hub.dictTitle", desc: "hub.dictDesc" },
] as const;

export default function DashboardQuickLinks() {
  const { t } = useTranslation();

  return (
    <nav aria-label={t("hub.quickNav")} className="grid grid-cols-2 gap-2 sm:grid-cols-3 sm:gap-3" data-testid="dashboard-quick-links">
      {QUICK.map(({ id, href, icon: Icon, title, desc }) => (
        <Link key={id} href={href} prefetch={false} title={t(desc)} data-testid="quick-link" data-link={id}
              className={cn(buttonVariants({ variant: "secondary" }),
                "group h-auto min-h-[48px] min-w-0 whitespace-normal px-3 py-2 font-bold last:col-span-2 hover:bg-surface-hover hover:shadow-md hover:ring-accent-blue/45 motion-safe:active:scale-[0.97] sm:last:col-span-1")}>
          <Icon size={18} aria-hidden="true" className="shrink-0 text-accent-blue motion-safe:group-hover:translate-x-0.5" />
          <span className="min-w-0 text-center leading-tight">{t(title)}</span>
        </Link>
      ))}
    </nav>
  );
}
