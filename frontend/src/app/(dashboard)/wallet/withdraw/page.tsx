"use client";

import { Landmark } from "lucide-react";

import PageHeader from "@/components/dashboard/page-header";
import WithdrawView from "@/features/coin/components/withdraw-view";

/** VIZU Coin cash-out request page — shows only a closed notice while cash-out is disabled (the default). */
export default function WithdrawPage() {
  return (
    <div className="space-y-2">
      <PageHeader icon={Landmark} titleKey="coin.withdrawTitle" gradient="from-slate-500 to-slate-700" />
      <WithdrawView />
    </div>
  );
}
