"use client";

import { Store } from "lucide-react";

import PageHeader from "@/components/dashboard/page-header";
import ShopView from "@/features/coin/components/shop-view";

/** VIZU Coin Shop: spend VC on avatars, frames, hints and more. */
export default function CoinShopPage() {
  return (
    <div className="space-y-2">
      <PageHeader icon={Store} titleKey="coin.shopTitle" subtitleKey="coin.shopLead" gradient="from-fuchsia-500 to-purple-600" />
      <ShopView />
    </div>
  );
}
