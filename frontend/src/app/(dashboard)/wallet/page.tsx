"use client";

import { Suspense } from "react";
import { Coins } from "lucide-react";

import PageHeader from "@/components/dashboard/page-header";
import WalletView from "@/features/coin/components/wallet-view";

/** VIZU Wallet: Balans / Qanday ishlaydi? / Shop (the tab is in the URL). */
export default function WalletPage() {
  return (
    <div className="space-y-2">
      <PageHeader icon={Coins} titleKey="coin.walletTitle" gradient="from-amber-500 to-orange-500" />
      <Suspense fallback={<div className="mx-auto h-40 w-full max-w-4xl animate-pulse rounded-card bg-surface-hover" aria-busy="true" />}>
        <WalletView />
      </Suspense>
    </div>
  );
}
