"use client";

import Link from "next/link";
import { ArrowLeft } from "lucide-react";

import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

/** The way out of the game pages (Spiele and Battle have no dashboard sidebar): back to the dashboard.
 * `compact` keeps only the arrow below `lg`, for the crowded Battle header. */
export default function BackButton({ compact = false }: { compact?: boolean }) {
  const { t } = useTranslation();
  return (
    <Link href="/dashboard" prefetch={false} data-testid="games-back"
          className="flex h-10 min-w-10 shrink-0 items-center justify-center gap-1.5 rounded-xl bg-white/10 px-2.5 text-sm font-bold ring-1 ring-white/15 hover:bg-white/15">
      <ArrowLeft size={18} aria-hidden="true" />
      <span className={cn(compact && "max-lg:sr-only")}>{t("games.back")}</span>
    </Link>
  );
}
