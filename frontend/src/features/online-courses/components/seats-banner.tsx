"use client";

import { Users } from "lucide-react";

import { useTranslation } from "@/lib/i18n/use-translation";

/** Free places of an online course in red: only the free number (admission number − the classroom group's students, computed by the backend). */
export function SeatsBanner({ seatsLeft, testId, className = "" }: { seatsLeft: number; testId: string; className?: string }) {
  const { t } = useTranslation();
  return (
    <p className={`flex items-center gap-2 rounded-lg bg-red-500/10 px-3 py-2 text-sm font-bold text-red-600 dark:text-red-400 ${className}`} data-testid={testId}
       data-seats-left={seatsLeft}>
      <Users size={16} className="shrink-0" aria-hidden />
      <span className="min-w-0 break-words">{seatsLeft > 0 ? t("online.seatsLeft", { n: seatsLeft }) : t("online.full")}</span>
    </p>
  );
}
