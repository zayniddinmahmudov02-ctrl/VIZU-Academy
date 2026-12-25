"use client";

import { Star } from "lucide-react";

import { useWegStars } from "@/features/lms/weg-stars";
import { useTranslation } from "@/lib/i18n/use-translation";

/** Settings switch: show the Wiederholung / Abschluss-Wiederholung stars on the Mein Weg map (browser setting, default on). */
export default function WegStarsCard() {
  const { t } = useTranslation();
  const [on, setOn] = useWegStars();
  return (
    <section data-testid="settings-weg-stars" className="rounded-card bg-surface-card p-7 shadow-[var(--shadow-md)] ring-1 ring-surface-border">
      <h2 className="flex items-center gap-2 text-lg font-bold text-text-primary">
        <Star size={18} className="text-accent-blue" />
        {t("weg.starsTitle")}
      </h2>
      <p className="mt-1 text-sm text-text-secondary">{t("weg.starsHint")}</p>
      <button type="button" role="switch" aria-checked={on} onClick={() => setOn(!on)} data-testid="settings-weg-stars-switch"
              className="mt-4 flex w-full items-center justify-between gap-3 rounded-2xl border border-surface-border px-4 py-3.5 text-left text-sm font-semibold text-text-primary">
        <span>{on ? t("weg.starsOn") : t("weg.starsOff")}</span>
        <span aria-hidden className={`relative h-6 w-11 rounded-full transition-colors ${on ? "bg-accent-blue" : "bg-surface-border"}`}>
          <span className={`absolute top-0.5 h-5 w-5 rounded-full bg-white shadow transition-all ${on ? "left-[22px]" : "left-0.5"}`} />
        </span>
      </button>
    </section>
  );
}
