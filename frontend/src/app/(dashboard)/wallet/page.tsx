"use client";

import { Coins } from "lucide-react";

import PageHeader from "@/components/dashboard/page-header";
import WalletView from "@/features/coin/components/wallet-view";

/** VIZU Coin wallet: balances by origin, VC packages, history. */
export default function WalletPage() {
  return (
    <div className="space-y-2">
      <PageHeader icon={Coins} titleKey="coin.walletTitle" gradient="from-amber-500 to-orange-500" />
      <WalletView />
    </div>
  );
}
