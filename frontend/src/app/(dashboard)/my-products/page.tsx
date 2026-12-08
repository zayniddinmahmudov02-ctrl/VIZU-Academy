"use client";

import { PackageCheck } from "lucide-react";

import PageHeader from "@/components/dashboard/page-header";
import CoinNav from "@/features/coin/components/coin-nav";
import MyProductsView from "@/features/coin/components/my-products-view";

/** My products: Olingan (bought / given) and Aktiv (open now). */
export default function MyProductsPage() {
  return (
    <div className="space-y-2">
      <PageHeader icon={PackageCheck} titleKey="coin.myProductsTitle" gradient="from-amber-500 to-orange-500" />
      <CoinNav />
      <MyProductsView />
    </div>
  );
}
