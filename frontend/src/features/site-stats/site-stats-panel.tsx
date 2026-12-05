"use client";

import { useQuery } from "@tanstack/react-query";
import { Users } from "lucide-react";

import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

import { getSiteStats } from "./service";

const REFRESH_MS = 30_000;
const number = (n: number) => new Intl.NumberFormat("ru-RU").format(n).replace(/\s/g, " ");

/** The compact "Abonnenten / Jetzt online" strip at the top of the site. Refreshes itself every 30 s while the tab is visible (React Query pauses
 *  background polling), renders nothing until the first answer and nothing when the numbers cannot be loaded — never a zero it does not know. */
export default function SiteStatsPanel({ className }: { className?: string }) {
  const { t } = useTranslation();
  const q = useQuery({ queryKey: ["site-stats"], queryFn: getSiteStats, refetchInterval: REFRESH_MS, staleTime: REFRESH_MS / 2, retry: 1 });
  if (!q.data) return null;
  return (
    <div className={cn("flex items-center gap-3 rounded-xl bg-surface-hover/70 px-3 py-1.5 text-xs text-text-secondary ring-1 ring-surface-border", className)}
         data-testid="site-stats" aria-label={t("siteStats.label")}>
      <span className="flex items-center gap-1.5" title={t("siteStats.subscribersHint")} data-testid="site-stats-subscribers">
        <Users size={13} aria-hidden="true" className="text-accent-blue" />
        <span className="font-bold tabular-nums text-text-primary">{number(q.data.subscribers)}</span>
        <span>{t("siteStats.subscribers")}</span>
      </span>
      <span className="h-3.5 w-px bg-surface-border" aria-hidden="true" />
      <span className="flex items-center gap-1.5" title={t("siteStats.onlineHint")} data-testid="site-stats-online">
        <span className="h-2 w-2 rounded-full bg-success shadow-[0_0_0_3px_rgba(34,197,94,0.18)]" aria-hidden="true" />
        <span className="font-bold tabular-nums text-text-primary">{number(q.data.online)}</span>
        <span>{t("siteStats.online")}</span>
      </span>
    </div>
  );
}
