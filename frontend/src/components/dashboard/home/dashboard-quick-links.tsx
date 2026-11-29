"use client";

import Link from "next/link";
import { BookText, MonitorPlay, UserRoundSearch } from "lucide-react";

import { buttonInk, buttonVariants } from "@/components/ui/button";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

// Quick buttons Mein Lehrer/in, Online Kurslar and Lug'at: directly under the Werbung banner (owner 2026-11-29; before they sat in
// the welcome header). One row of three; beside the banner as a column on very wide screens.
const QUICK = [
  { id: "my-teacher", href: "/my-teacher", icon: UserRoundSearch, title: "hub.teacherTitle", desc: "hub.teacherDesc", variant: "purple" },
  { id: "online-courses", href: "/online-kurse", icon: MonitorPlay, title: "hub.onlineTitle", desc: "hub.onlineDesc", variant: "primary" },
  { id: "dictionary", href: "/woerterbuch", icon: BookText, title: "hub.dictTitle", desc: "hub.dictDesc", variant: "navy" },
] as const;

export default function DashboardQuickLinks() {
  const { t } = useTranslation();

  return (
    <nav aria-label={t("hub.quickNav")} data-testid="dashboard-quick-links"
         // the narrowest phones: two beside each other and the third below, so that no word has to break
         className="grid grid-cols-2 gap-2 min-[360px]:grid-cols-3 sm:gap-3 3xl:grid-cols-1 3xl:content-between">
      {QUICK.map(({ id, href, icon: Icon, title, desc, variant }) => (
        <Link key={id} href={href} prefetch={false} title={t(desc)} data-testid="quick-link" data-link={id}
              className={cn(buttonVariants({ variant }), "group h-auto min-h-[44px] min-w-0 whitespace-normal px-1.5 py-1.5 hover:shadow-md max-[359px]:last:col-span-2 sm:px-3")}>
          <span className={`inline-flex min-w-0 items-center justify-center gap-1.5 text-center text-xs font-bold leading-tight sm:gap-2 sm:text-sm 3xl:text-lg ${buttonInk[variant]}`}>
            <Icon size={18} aria-hidden="true" className="shrink-0 min-[360px]:max-[479px]:hidden motion-safe:group-hover:translate-x-0.5" />
            <span className="min-w-0 break-words">{t(title)}</span>
          </span>
        </Link>
      ))}
    </nav>
  );
}
