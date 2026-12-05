"use client";

import { useQuery } from "@tanstack/react-query";
import { Flame } from "lucide-react";
import { localeFor } from "@/constants/languages";

import { getLearningActivity } from "@/features/dashboard/services/learning-activity-service";
import { useTranslation } from "@/lib/i18n/use-translation";
import MedalsStrip from "./medals-strip";

type T = (key: string, vars?: Record<string, string | number>) => string;

function duration(t: T, seconds: number): string {
  const total = Math.floor(seconds / 60);
  const h = Math.floor(total / 60);
  const m = total % 60;
  if (h === 0 && m === 0) return t("dashboard.hours", { h: 0 });
  if (h === 0) return t("dashboard.minutes", { m });
  return m === 0 ? t("dashboard.hours", { h }) : t("dashboard.hoursMinutes", { h, m });
}

/** Compact "Lernserie" summary; all displayed statistics are server-confirmed. */
export default function LearningStreakCard() {
  const { t, language } = useTranslation();
  const { data, isLoading, isError, refetch } = useQuery({ queryKey: ["dashboard", "learning-activity"], queryFn: getLearningActivity, staleTime: 60_000 });
  const locale = localeFor(language);

  return (
    // one low strip on wide screens: title, then the four facts beside it; the right padding keeps them clear of the floating buttons
    <section className="@container rounded-card bg-surface-card px-4 py-3 shadow-[var(--shadow-card)] ring-1 ring-surface-border desk-short:py-2 lg:pr-16 3xl:px-6 3xl:py-5 wide-tall:py-10" aria-labelledby="streak-title" data-testid="dashboard-streak">
      <div className="flex flex-col gap-2 @min-[760px]:flex-row @min-[760px]:items-center @min-[760px]:gap-6">
        <div className="flex shrink-0 items-center gap-2">
          <span className="flex size-[36px] items-center justify-center rounded-lg bg-orange-500/15 text-orange-500"><Flame size={16} aria-hidden="true" /></span>
          <h2 id="streak-title" className="font-bold text-text-primary 3xl:text-2xl">{t("dashboard.streakTitle")}</h2>
        </div>

        {isLoading ? (
          <div className="h-10 flex-1 animate-pulse rounded-xl bg-surface-hover" aria-busy="true" aria-label={t("dashboard.loading")} />
        ) : isError || !data ? (
          <p className="text-sm text-text-secondary">
            {t("dashboard.loadError")}{" "}
            <button type="button" onClick={() => refetch()} className="min-h-[44px] font-semibold text-accent-blue hover:underline">{t("dashboard.retry")}</button>
          </p>
        ) : (
          <div className="grid min-w-0 flex-1 grid-cols-2 gap-x-3 gap-y-2 @min-[560px]:grid-cols-4">
            <div className="min-w-0">
              <p className="text-base font-extrabold leading-tight text-text-primary sm:text-lg 3xl:text-3xl" data-testid="streak-days">
                {data.streak_days === 1 ? t("dashboard.streakDay") : t("dashboard.streakDays", { n: data.streak_days })}
              </p>
              <p className="text-[11px] leading-tight text-text-muted 3xl:text-base">{t("dashboard.streakCurrent")}</p>
            </div>
            <div className="min-w-0">
              <p className="text-base font-extrabold leading-tight text-text-primary sm:text-lg 3xl:text-3xl" data-testid="streak-active-days">
                {data.active_days_week} / 7
              </p>
              <p className="text-[11px] leading-tight text-text-muted 3xl:text-base">{t("dashboard.streakActiveDays")}</p>
            </div>
            <div className="min-w-0">
              <p className="text-base font-extrabold leading-tight text-text-primary sm:text-lg 3xl:text-3xl" data-testid="streak-time">{duration(t, data.total_seconds)}</p>
              <p className="text-[11px] leading-tight text-text-muted 3xl:text-base">{t("dashboard.totalTime")}</p>
            </div>
            <div className="min-w-0">
              <p className="text-sm font-semibold leading-tight text-text-primary 3xl:text-xl">
                {data.last_activity_at
                  ? new Date(data.last_activity_at).toLocaleString(locale, { dateStyle: "medium", timeStyle: "short" })
                  : t("dashboard.noActivity")}
              </p>
              <p className="text-[11px] leading-tight text-text-muted 3xl:text-base">{t("dashboard.lastActivity")}</p>
            </div>
          </div>
        )}
        <MedalsStrip />
      </div>
    </section>
  );
}
