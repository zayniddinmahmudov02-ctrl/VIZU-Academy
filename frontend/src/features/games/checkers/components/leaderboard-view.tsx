"use client";

import { useState } from "react";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { Crown } from "lucide-react";

import { ErrorState, GlassPanel, LoadingState } from "@/features/battle/components/battle-ui";
import { CheckersAvatar } from "@/features/games/checkers/components/checkers-parts";
import { signed, winRatePct } from "@/features/games/checkers/lib/board";
import { getLeaderboard, type Period } from "@/features/games/checkers/services/checkers-service";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

const PERIODS: { id: Period; key: string }[] = [
  { id: "all", key: "games.lbAll" },
  { id: "week", key: "games.lbWeek" },
  { id: "month", key: "games.lbMonth" },
];

/** Shashka leaderboard: all time (Elo), this week / this month (Elo gained in the period). Public fields only; Top 100. */
export default function CheckersLeaderboard() {
  const { t, language } = useTranslation();
  const [period, setPeriod] = useState<Period>("all");
  const [page, setPage] = useState(1);
  const q = useQuery({ queryKey: ["checkers-leaderboard", period, page], queryFn: () => getLeaderboard(period, page), placeholderData: keepPreviousData });
  const pages = q.data ? Math.max(1, Math.ceil(q.data.total / q.data.page_size)) : 1;
  const podium = page === 1 && period === "all" ? (q.data?.items.slice(0, 3) ?? []) : [];

  return (
    <div className="mx-auto max-w-4xl space-y-5" data-testid="checkers-leaderboard">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <h1 className="bt-display text-4xl sm:text-5xl">{t("games.lbTitle")}</h1>
        <span className="rounded-full bg-white/10 px-3 py-1 text-xs font-bold text-white/70">{t("games.lbTop", { n: q.data?.top_limit ?? 100 })}</span>
      </div>
      <div className="flex gap-2 overflow-x-auto pb-1" role="tablist">
        {PERIODS.map((p) => (
          <button key={p.id} type="button" role="tab" aria-selected={period === p.id} onClick={() => { setPeriod(p.id); setPage(1); }} data-testid={`lb-tab-${p.id}`}
                  className={cn("shrink-0 rounded-xl px-4 py-2 text-sm font-black ring-1 transition", period === p.id ? "bg-[var(--bt-gold)] text-[var(--bt-navy)] ring-[var(--bt-gold)]" : "bt-glass ring-white/10 hover:bg-white/10")}>
            {t(p.key)}
          </button>
        ))}
      </div>

      {q.isLoading ? <LoadingState /> : q.isError || !q.data ? <ErrorState onRetry={() => q.refetch()} /> : (
        <>
          {podium.length > 0 && (
            <div className="grid grid-cols-3 items-end gap-2 sm:gap-4" data-testid="lb-podium">
              {[podium[1], podium[0], podium[2]].map((p, i) => p && (
                <GlassPanel key={p.position} className={cn("flex flex-col items-center p-3 text-center sm:p-4", i === 1 && "pb-6 shadow-[var(--bt-glow-gold)]")}>
                  {p.position === 1 && <Crown className="text-[var(--bt-gold)]" size={22} aria-hidden="true" />}
                  <CheckersAvatar name={p.name} photo={p.photo} size={i === 1 ? 72 : 56} />
                  <p className="mt-1 max-w-full truncate text-sm font-black">{p.name}</p>
                  <p className="text-2xl font-black text-[var(--bt-gold)]">#{p.position}</p>
                  <p className="text-xs font-bold text-white/70">{p.rating} {t("games.elo")}</p>
                </GlassPanel>
              ))}
            </div>
          )}

          <GlassPanel className="overflow-hidden">
            {q.data.items.length === 0 ? <p className="p-6 text-center text-sm text-white/65" data-testid="lb-empty">{t("games.lbEmpty")}</p> : (
              <ol>
                {q.data.items.map((row) => (
                  <li key={`${row.position}-${row.name}`} data-testid="lb-row" data-me={row.me ? "1" : undefined}
                      className={cn("flex items-center gap-3 border-b border-white/5 px-3 py-2.5 sm:px-5", row.me && "bg-[var(--bt-blue)]/20")}>
                    <span className={cn("w-8 text-center text-base font-black", row.position <= 3 ? "text-[var(--bt-gold)]" : "text-white/60")}>{row.position}</span>
                    <CheckersAvatar name={row.name} photo={row.photo} size={40} />
                    <span className="min-w-0 flex-1">
                      <span className="block truncate text-sm font-black">{row.name}</span>
                      <span className="text-[11px] font-semibold text-white/60">{language === "uz" ? row.rank_uz ?? row.rank : row.rank} · {row.wins} {t("games.winsShort")} · {row.games} {t("games.gamesShort")} · {winRatePct(row.win_rate)}</span>
                    </span>
                    {row.period_gain !== null && (
                      <span className={cn("text-xs font-black tabular-nums", row.period_gain >= 0 ? "text-emerald-300" : "text-red-300")}>{signed(row.period_gain)}</span>
                    )}
                    <span className="w-14 text-right text-sm font-black tabular-nums text-[var(--bt-gold)]">{row.rating}</span>
                  </li>
                ))}
              </ol>
            )}
            <div className="flex items-center justify-between gap-2 px-4 py-3 text-sm">
              <button type="button" disabled={page <= 1} onClick={() => setPage((p) => p - 1)} className="rounded-lg px-3 py-1.5 font-bold hover:bg-white/10 disabled:opacity-40">{t("games.prev")}</button>
              <span className="text-white/65">{page}/{pages}</span>
              <button type="button" disabled={page >= pages} onClick={() => setPage((p) => p + 1)} className="rounded-lg px-3 py-1.5 font-bold hover:bg-white/10 disabled:opacity-40">{t("games.next")}</button>
            </div>
          </GlassPanel>

          <GlassPanel className="flex flex-wrap items-center gap-3 p-4" data-testid="lb-me">
            <span className="text-sm font-bold text-white/70">{t("games.lbYou")}</span>
            <span className="text-2xl font-black">{q.data.me.position ? `#${q.data.me.position}` : "–"}</span>
            <span className="text-sm font-bold text-white/70">{q.data.me.rank.name}</span>
            {q.data.me.period_gain !== null && period !== "all" && <span className="text-sm font-black text-emerald-300">{signed(q.data.me.period_gain)}</span>}
            <span className="ml-auto text-xl font-black tabular-nums text-[var(--bt-gold)]">{q.data.me.rating} {t("games.elo")}</span>
          </GlassPanel>
        </>
      )}
    </div>
  );
}
