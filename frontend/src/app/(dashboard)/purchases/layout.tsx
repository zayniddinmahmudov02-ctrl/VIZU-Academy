"use client";

import type { ReactNode } from "react";
import { ShoppingBag } from "lucide-react";

import PageHeader from "@/components/dashboard/page-header";
import PurchaseTabs from "@/features/purchases/components/purchase-tabs";

/** Xarid qilish — one place for the video courses, the mock tests and the online courses (all prices and access come from the backend). */
export default function PurchasesLayout({ children }: { children: ReactNode }) {
  return (
    <div className="space-y-2">
      <PageHeader icon={ShoppingBag} titleKey="buy.title" subtitleKey="buy.subtitle" gradient="from-accent-blue to-orange-500" />
      <PurchaseTabs />
      {children}
    </div>
  );
}
