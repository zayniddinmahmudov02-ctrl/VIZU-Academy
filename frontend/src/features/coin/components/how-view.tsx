"use client";

import { useQuery } from "@tanstack/react-query";

import { fmt } from "@/features/coin/lib/format";
import { getRewards, getWalletProgress, type RewardRow } from "@/features/coin/services/coin-service";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

const card = "rounded-card bg-surface-card p-5 shadow-[var(--shadow-card)] ring-1 ring-surface-border";

function limits(t: (key: string, vars?: Record<string, string | number>) => string, r: RewardRow): string {
  const parts: string[] = [];
  if (r.min_score) parts.push(t("coin.howThreshold", { n: r.min_score }));
  if (r.daily_limit) parts.push(t("coin.howDaily", { n: r.daily_limit }));
  if (r.monthly_limit) parts.push(t("coin.howMonthly", { n: r.monthly_limit }));
  return parts.join(" · ");
}

/** The "Qanday ishlaydi?" tab: how VC works (plain rules) + the reward table straight from the admin-managed rules + the student's own progress. Nothing is hard-coded here. */
export default function HowPanel() {
  const { t } = useTranslation();
  const rewards = useQuery({ queryKey: ["coin-rewards"], queryFn: getRewards, retry: false, staleTime: 5 * 60_000 });
  const progress = useQuery({ queryKey: ["coin-wallet", "progress"], queryFn: getWalletProgress, retry: false });
  const rules = ["howRate", "howEarn", "howBuy", "howSpend", "howNot", "howNoTransfer", "howCashout"] as const;

  return (
    <div className="space-y-5" data-testid="wallet-how">
      <section className={card}>
        <h2 className="text-lg font-bold text-text-primary">{t("coin.howTitle")}</h2>
        <p className="mt-1 text-sm text-text-secondary">{t("coin.howLead")}</p>
        <ul className="mt-3 list-disc space-y-1.5 pl-5 text-sm text-text-primary" data-testid="how-rules">
          {rules.map((k) => <li key={k}>{t(`coin.${k}`)}</li>)}
        </ul>
      </section>

      {progress.data && (
        <section className={card} data-testid="how-progress">
          <h2 className="text-lg font-bold text-text-primary">{t("coin.howProgressTitle")}</h2>
          <ul className="mt-2 space-y-1 text-sm text-text-secondary">
            <li>{t("coin.howStreak", { n: progress.data.streak.streak, left: progress.data.streak.next_bonus_in })}</li>
            <li>{t("coin.howWords", { n: progress.data.dictionary.words, left: progress.data.dictionary.next_in })}</li>
            <li>{t("coin.howMusic", { min: Math.ceil(progress.data.music.next_in_seconds / 60) })}</li>
          </ul>
        </section>
      )}

      <section className={card} data-testid="reward-table">
        <h2 className="text-lg font-bold text-text-primary">{t("coin.howTableTitle")}</h2>
        {rewards.isLoading && <div className="mt-3 h-32 animate-pulse rounded-xl bg-surface-hover" aria-busy="true" />}
        {rewards.isError && <p className="mt-3 text-sm text-danger">{t("coin.loadError")}</p>}
        {rewards.data && (
          <div className="mt-3 overflow-x-auto">
            <table className="w-full min-w-[280px] text-sm">
              <thead>
                <tr className="text-left text-xs text-text-muted">
                  <th className="py-1.5 pr-3 font-semibold">{t("coin.howColActivity")}</th>
                  <th className="py-1.5 text-right font-semibold">{t("coin.howColReward")}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-surface-border">
                {rewards.data.items.map((r) => (
                  <tr key={r.event_type} data-testid="reward-row" data-event={r.event_type} data-active={r.is_active ? "1" : "0"}>
                    <td className="py-2 pr-3 align-top">
                      <p className="font-medium text-text-primary">{r.label}</p>
                      {limits(t, r) && <p className="text-xs text-text-muted">{limits(t, r)}</p>}
                    </td>
                    <td className="py-2 text-right align-top">
                      <p className={cn("font-bold", r.is_active ? "text-text-primary" : "text-text-muted")} data-testid="reward-amount">+{fmt(r.amount)} VC</p>
                      <p className="text-xs text-text-muted">{r.is_active ? t("coin.inUzs", { uzs: fmt(r.amount_uzs) }) : t("coin.howNotOpen")}</p>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
