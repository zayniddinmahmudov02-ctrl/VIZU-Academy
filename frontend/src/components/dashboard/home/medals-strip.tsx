"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Medal as MedalLucide } from "lucide-react";

import MedalIcon from "@/components/achievements/medal-icon";
import { getMyAchievements, localized } from "@/features/achievements/achievements-service";
import { useTranslation } from "@/lib/i18n/use-translation";

const SHOWN = 5;

/** The dashboard's medals, one line inside the "Lernserie" strip (it adds no height on wide screens): earned medals first, the newest
 * first, then the locked ones greyed out; the count is the progress. The full list with names and conditions is /achievements.
 * Same endpoint as the existing medal card (GET /achievements/me) — medals are awarded by the server only. */
export default function MedalsStrip() {
  const { t, language } = useTranslation();
  const { data } = useQuery({ queryKey: ["achievements", "me"], queryFn: getMyAchievements, staleTime: 30_000, retry: false });
  if (!data || data.total === 0) return null;

  const earned = data.items.filter((m) => m.earned).sort((a, b) => (b.awarded_at ?? "").localeCompare(a.awarded_at ?? ""));
  const locked = data.items.filter((m) => !m.earned);
  const shown = [...earned, ...locked].slice(0, SHOWN);
  const newest = earned[0];

  return (
    <Link href="/achievements" data-testid="dashboard-medals-strip" aria-label={t("medalStrip.viewAll")}
          title={newest ? t("medalStrip.recent", { name: localized(newest, "name", language) }) : t("medalStrip.none")}
          className="flex shrink-0 items-center gap-2 rounded-xl px-1 py-1 transition-colors hover:bg-surface-hover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-blue">
      <span className="flex items-center gap-1 text-xs font-bold text-text-secondary">
        <MedalLucide size={14} className="text-emerald-500" aria-hidden="true" />
        <span data-testid="medals-progress">{t("medalStrip.progress", { earned: data.earned, total: data.total })}</span>
      </span>
      <span className="flex items-center -space-x-1">
        {shown.map((m) => (
          <span key={m.id} data-testid="strip-medal" data-earned={m.earned} title={localized(m, "name", language)}>
            <MedalIcon preset={m.icon_preset} color={m.icon_color} imageUrl={m.image_url} earned={m.earned} size={30} />
          </span>
        ))}
      </span>
    </Link>
  );
}
