"use client";

import Link from "next/link";
import { ArrowRight, Coins } from "lucide-react";

import { buttonVariants } from "@/components/ui/button";
import { fmt } from "@/features/coin/lib/format";
import { useWalletSummary } from "@/features/coin/hooks/use-wallet-summary";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

/** Compact wallet card of the student dashboard: icon, VC, so'm value, the latest reward and one button. Numbers come from the server; hidden while the wallet is off. */
export default function WalletWidget() {
  const { t } = useTranslation();
  const { data, off, isError, isLoading } = useWalletSummary();
  if (off || isError) return null;
  return (
    <section className="@container flex flex-col gap-3 rounded-card bg-surface-card px-4 py-3 shadow-[var(--shadow-card)] ring-1 ring-surface-border @min-[520px]:flex-row @min-[520px]:items-center @min-[520px]:gap-5 desk-short:py-2 3xl:px-6 3xl:py-5"
             aria-label={t("coin.widgetTitle")} data-testid="dashboard-wallet">
      <div className="flex min-w-0 items-center gap-3">
        <span className="flex size-[44px] shrink-0 items-center justify-center rounded-xl bg-accent-gold-soft text-gold-700 dark:text-accent-gold 3xl:size-[60px]"><Coins size={22} aria-hidden="true" /></span>
        <div className="min-w-0">
          <h2 className="text-[13px] font-semibold text-text-secondary 3xl:text-lg">{t("coin.widgetTitle")}</h2>
          {isLoading || !data ? (
            <div className="mt-1 h-7 w-32 animate-pulse rounded-lg bg-surface-hover" aria-busy="true" />
          ) : (
            <p className="text-2xl font-extrabold leading-tight text-text-primary 3xl:text-4xl" data-testid="dashboard-wallet-total">
              {fmt(data.total)} <span className="text-sm font-bold text-accent-gold">VC</span>
              <span className="ml-2 text-xs font-medium text-text-muted" data-testid="dashboard-wallet-uzs">{t("coin.inUzs", { uzs: fmt(data.total_uzs) })}</span>
            </p>
          )}
        </div>
      </div>
      <p className="min-w-0 flex-1 text-[13px] leading-snug text-text-secondary 3xl:text-lg" data-testid="dashboard-wallet-recent">
        {data?.last_reward
          ? t("coin.widgetLast", { n: fmt(data.last_reward.amount), label: data.last_reward.label })
          : data ? t("coin.widgetNoReward") : ""}
        {data && data.rewards_7d > 0 && <span className="block text-xs text-text-muted">{t("coin.widgetWeek", { n: fmt(data.rewards_7d) })}</span>}
      </p>
      <Link href="/wallet" prefetch={false} data-testid="dashboard-wallet-open" className={cn(buttonVariants({ variant: "gold" }), "shrink-0")}>
        {t("coin.widgetOpen")}
        <ArrowRight size={15} aria-hidden="true" />
      </Link>
    </section>
  );
}
