"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Crown } from "lucide-react";

import { signed, winRatePct } from "@/features/games/checkers/lib/board";
import { getMyStats } from "@/features/games/checkers/services/checkers-service";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

/** "Shashka" block on the profile (settings) page: own rating, rank, counters and the last games with a replay link. Own data only —
 * opponents appear with their public display name, never with private details. */
export default function CheckersProfileCard() {
  const { t, language } = useTranslation();
  const q = useQuery({ queryKey: ["checkers-me"], queryFn: getMyStats, staleTime: 30_000, retry: 1 });
  if (q.isLoading || q.isError || !q.data) return null; // a failed game service never disturbs the profile
  const me = q.data;
  const rank = language === "uz" ? me.rank.name_uz : me.rank.name;

  return (
    <section className="rounded-card bg-surface-card p-7 shadow-[var(--shadow-md)] ring-1 ring-surface-border" data-testid="profile-checkers">
      <div className="flex flex-wrap items-center gap-4">
        <span className="grid h-12 w-12 place-items-center rounded-2xl bg-accent-gold-soft text-gold-700 dark:text-accent-gold"><Crown size={24} aria-hidden="true" /></span>
        <div className="min-w-0">
          <h2 className="text-lg font-bold text-text-primary">{t("games.profileTitle")}</h2>
          <p className="text-sm text-text-secondary"><b className="text-text-primary" data-testid="profile-checkers-rating">{t("games.elo")} {me.rating}</b> · {rank}{me.position ? ` · ${t("games.position")} #${me.position}` : ""}</p>
        </div>
        <Link href="/spiele/shashka" prefetch={false} className="ml-auto rounded-xl bg-accent-blue px-4 py-2 text-sm font-semibold text-white hover:opacity-90">{t("games.profileOpen")}</Link>
      </div>

      <dl className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-5">
        {([["games.games", me.games], ["games.wins", me.wins], ["games.losses", me.losses], ["games.draws", me.draws], ["games.winRate", winRatePct(me.win_rate)]] as const).map(([k, v]) => (
          <div key={k} className="rounded-2xl bg-surface-hover p-3 text-center">
            <dd className="text-xl font-bold text-text-primary">{v}</dd>
            <dt className="text-xs text-text-secondary">{t(k)}</dt>
          </div>
        ))}
      </dl>

      <h3 className="mt-6 text-sm font-semibold text-text-primary">{t("games.recent")}</h3>
      {me.recent.length === 0 ? <p className="mt-2 text-sm text-text-secondary">{t("games.noGames")}</p> : (
        <ul className="mt-2 divide-y divide-surface-border" data-testid="profile-checkers-history">
          {me.recent.map((g) => (
            <li key={g.id} className="flex items-center gap-3 py-2 text-sm">
              <span className={cn("w-20 font-semibold", g.outcome === "win" ? "text-success" : g.outcome === "loss" ? "text-danger" : "text-text-secondary")}>
                {g.outcome === "win" ? t("games.victory") : g.outcome === "loss" ? t("games.defeat") : t("games.drawResult")}
              </span>
              <span className="min-w-0 flex-1 truncate text-text-primary">{t("games.against", { name: g.opponent ?? "…" })}</span>
              {g.rating_delta !== null && <span className="text-xs text-text-secondary">{signed(g.rating_delta)}</span>}
              <Link href={`/spiele/shashka/verlauf/${g.id}`} prefetch={false} className="text-xs font-semibold text-accent-blue hover:underline">{t("games.watchReplay")}</Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
