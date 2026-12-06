"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ChevronDown, Medal } from "lucide-react";

import Avatar from "@/components/ui/avatar";
import { getLearningLeaderboard, type LeaderboardPeriod } from "@/features/dashboard/services/learning-activity-service";
import { useTranslation } from "@/lib/i18n/use-translation";
import { resolveMediaUrl } from "@/lib/media";
import { cn } from "@/lib/utils";

type T = (key: string, vars?: Record<string, string | number>) => string;

function duration(t: T, seconds: number): string {
  const total = Math.floor(seconds / 60);
  const h = Math.floor(total / 60);
  const m = total % 60;
  if (h === 0) return t("dashboard.minutes", { m });
  return m === 0 ? t("dashboard.hours", { h }) : t("dashboard.hoursMinutes", { h, m });
}

const PLACE_COLOR = ["text-amber-500", "text-slate-400", "text-orange-600"];

/** Small collapsible "most learning time" panel (top 15). Closed it still shows the student's own place. */
export default function LearningLeaderboard() {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const [period, setPeriod] = useState<LeaderboardPeriod>("week");
  const { data, isLoading, isError } = useQuery({
    queryKey: ["dashboard", "learning-leaderboard", period],
    queryFn: () => getLearningLeaderboard(period),
    staleTime: 60_000,
    retry: 1,
  });
  const me = data?.me;
  const summary = !me ? "" : me.position ? `#${me.position} · ${duration(t, me.seconds)}` : t("dashboard.lbNoPlace");

  return (
    <section className="rounded-card bg-surface-card shadow-[var(--shadow-card)] ring-1 ring-surface-border" aria-labelledby="lb-title" data-testid="dashboard-leaderboard">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        aria-controls="lb-panel"
        data-testid="leaderboard-toggle"
        className="flex min-h-[48px] w-full items-center gap-2 rounded-card px-4 py-2 text-left 3xl:px-6"
      >
        <span className="flex size-[32px] shrink-0 items-center justify-center rounded-lg bg-amber-500/15 text-amber-500"><Medal size={16} aria-hidden="true" /></span>
        <h2 id="lb-title" className="min-w-0 flex-1 truncate text-sm font-bold text-text-primary 3xl:text-xl">{t("dashboard.lbTitle")}</h2>
        {!open && summary && <span className="shrink-0 text-xs font-semibold text-text-secondary" data-testid="leaderboard-me">{summary}</span>}
        <ChevronDown size={16} aria-hidden="true" className={cn("shrink-0 text-text-muted transition-transform", open && "rotate-180")} />
      </button>

      {open && (
        <div id="lb-panel" className="border-t border-surface-border px-4 pb-3 pt-2 3xl:px-6">
          <div className="mb-2 flex gap-1.5" role="tablist" aria-label={t("dashboard.lbTitle")}>
            {(["week", "all"] as const).map((p) => (
              <button
                key={p}
                type="button"
                role="tab"
                aria-selected={period === p}
                onClick={() => setPeriod(p)}
                data-testid={`leaderboard-${p}`}
                className={cn("min-h-[32px] rounded-full px-3 text-xs font-bold ring-1 ring-surface-border transition-colors",
                  period === p ? "bg-accent-blue text-white ring-accent-blue" : "text-text-secondary hover:bg-surface-hover")}
              >
                {t(p === "week" ? "dashboard.lbWeek" : "dashboard.lbAll")}
              </button>
            ))}
          </div>

          {isLoading ? (
            <div className="h-24 animate-pulse rounded-xl bg-surface-hover" aria-busy="true" aria-label={t("dashboard.loading")} />
          ) : isError || !data ? (
            <p className="text-sm text-text-secondary">{t("dashboard.loadError")}</p>
          ) : data.items.length === 0 ? (
            <p className="text-sm text-text-secondary" data-testid="leaderboard-empty">{t("dashboard.lbEmpty")}</p>
          ) : (
            <ol className="grid gap-1 md:grid-cols-2 md:gap-x-4" data-testid="leaderboard-list">
              {data.items.map((row) => (
                <li
                  key={row.position}
                  className={cn("flex min-w-0 items-center gap-2 rounded-lg px-2 py-1", row.me && "bg-accent-blue/10 ring-1 ring-accent-blue/30")}
                  data-testid="leaderboard-row"
                >
                  <span className={cn("w-6 shrink-0 text-center text-sm font-extrabold tabular-nums", PLACE_COLOR[row.position - 1] ?? "text-text-muted")}>{row.position}</span>
                  <Avatar src={resolveMediaUrl(row.photo) ?? undefined} name={row.name} size={28} />
                  <span className="min-w-0 flex-1 truncate text-sm font-semibold text-text-primary">{row.name}{row.me ? ` (${t("dashboard.lbYou")})` : ""}</span>
                  <span className="shrink-0 text-xs font-bold tabular-nums text-text-secondary">{duration(t, row.seconds)}</span>
                </li>
              ))}
            </ol>
          )}

          {data && me && !data.items.some((r) => r.me) && (
            <p className="mt-2 rounded-lg bg-accent-blue/10 px-2 py-1.5 text-sm font-semibold text-text-primary" data-testid="leaderboard-own">
              {me.position ? `#${me.position} · ${t("dashboard.lbYou")} · ${duration(t, me.seconds)}` : t("dashboard.lbNoPlace")}
            </p>
          )}
          <p className="mt-2 text-[11px] leading-tight text-text-muted">{t("dashboard.lbHint")}</p>
        </div>
      )}
    </section>
  );
}
