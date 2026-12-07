"use client";

import Link from "next/link";
import { Coins } from "lucide-react";

import { fmt } from "@/features/coin/lib/format";
import { useDailyVisit, useWalletSummary } from "@/features/coin/hooks/use-wallet-summary";
import { useTranslation } from "@/lib/i18n/use-translation";

/** 1 234 -> "1.2K", 1 500 000 -> "1.5M" (small screens). */
export function shortVc(n: number): string {
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(1).replace(/\.0$/, "")}M`;
  if (n >= 10_000) return `${Math.round(n / 1000)}K`;
  if (n >= 1000) return `${(n / 1000).toFixed(1).replace(/\.0$/, "")}K`;
  return String(n);
}

/** Header wallet indicator: the REAL balance from the server, compact on phones, a click opens /wallet, the tooltip shows the so'm value. Hidden when the wallet is off. */
export default function WalletChip() {
  const { t } = useTranslation();
  const { data, off, isError } = useWalletSummary();
  useDailyVisit();
  if (off || isError || !data) return null;
  return (
    <Link href="/wallet" prefetch={false} data-testid="header-wallet" title={t("coin.chipTitle", { vc: fmt(data.total), uzs: fmt(data.total_uzs) })}
          aria-label={t("coin.chipAria", { vc: fmt(data.total) })}
          className="flex h-[40px] shrink-0 items-center gap-1.5 rounded-xl bg-accent-gold-soft px-2.5 text-sm font-extrabold text-gold-700 ring-1 ring-accent-gold/30 transition-colors hover:ring-accent-gold/70 dark:text-accent-gold">
      <Coins size={16} aria-hidden="true" />
      <span className="sm:hidden" data-testid="header-wallet-short">{shortVc(data.total)}</span>
      <span className="hidden sm:inline" data-testid="header-wallet-full">{fmt(data.total)} <span className="text-[11px] font-bold opacity-80">VC</span></span>
    </Link>
  );
}
