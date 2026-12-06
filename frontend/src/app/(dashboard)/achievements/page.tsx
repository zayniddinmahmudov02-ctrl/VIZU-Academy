"use client";

import { Medal } from "lucide-react";

import PageHeader from "@/components/dashboard/page-header";
import AchievementsCard from "@/components/dashboard/home/achievements-card";
import MockRewardsCard from "@/components/dashboard/home/mock-rewards-card";

/** All medals of the student (earned and locked, with conditions and rewards) — the existing medal card; the dashboard shows a one-line preview. */
export default function AchievementsPage() {
  return (
    <div className="space-y-6">
      <PageHeader icon={Medal} titleKey="medalStrip.pageTitle" subtitleKey="medalStrip.pageSubtitle" gradient="from-emerald-500 to-teal-500" />
      <div className="mx-auto w-full max-w-3xl space-y-6">
        <AchievementsCard />
        <MockRewardsCard />
      </div>
    </div>
  );
}
