"use client";

import { Trophy } from "lucide-react";

import { GlassPanel, ProgressBar, SectionTitle } from "@/features/battle/components/battle-ui";
import type { RankInfo } from "@/features/battle/services/battle-service";
import { useTranslation } from "@/lib/i18n/use-translation";

/** The 500-point level view of Battle: current level (CEFR code + German name), total points, progress inside the level, points still needed and a
 * preview of the next level. The server decides the level from the cumulative Battle Points; this only shows it. */
export default function LevelPanel({ rank, points }: { rank: RankInfo; points: number }) {
  const { t } = useTranslation();
  const lv = rank.level;
  return (
    <GlassPanel strong className="p-5 sm:p-6" data-testid="battle-level" data-level={lv.code}>
      <SectionTitle>{t("battle.levelTitle")}</SectionTitle>
      <div className="grid gap-5 md:grid-cols-[1fr_1fr] md:items-center">
        <div>
          <div className="flex items-end gap-3">
            <p className="bt-gold-text text-5xl font-black leading-none" data-testid="level-code">{lv.completed_all ? "A1–C1" : lv.code}</p>
            <p className="pb-1 text-lg font-black" data-testid="level-label">{lv.label}</p>
          </div>
          <p className="mt-2 text-sm font-semibold text-white/70">
            {t("battle.levelTotal")}: <b className="text-[var(--bt-gold)]" data-testid="level-total">{points.toLocaleString("de-DE")}</b> BP
          </p>
          <p className="mt-1 text-xs text-white/50">{t("battle.levelStep")}</p>
        </div>

        <div>
          {lv.completed_all ? (
            <p className="flex items-center gap-2 text-sm font-bold text-[var(--bt-gold)]" data-testid="level-all-done"><Trophy size={18} aria-hidden="true" /> {t("battle.levelAllDone")}</p>
          ) : (
            <>
              <ProgressBar value={lv.progress} label={t("battle.levelTitle")} />
              <div className="mt-2 flex flex-wrap justify-between gap-x-3 gap-y-1 text-xs font-semibold text-white/75">
                <span data-testid="level-progress">{t("battle.levelProgress", { in: lv.in_level ?? 0, step: 500 })}</span>
                <span data-testid="level-needed">{t("battle.levelNeeded", { n: lv.remaining ?? 0, next: lv.next_code ?? "" })}</span>
              </div>
              {lv.next_code && (
                <div className="mt-3 flex items-center gap-3 rounded-2xl bg-white/5 px-3 py-2 ring-1 ring-white/10" data-testid="level-next">
                  <span className="grid h-10 w-10 place-items-center rounded-xl bg-[var(--bt-gold)]/15 text-sm font-black text-[var(--bt-gold)] ring-1 ring-[var(--bt-gold)]/40">{lv.next_code}</span>
                  <span className="min-w-0 text-xs">
                    <span className="block font-bold uppercase tracking-wide text-white/55">{t("battle.levelNext")}</span>
                    <span className="block truncate text-sm font-black">{lv.next_label}{lv.next_subtitle ? ` · ${lv.next_subtitle}` : ""}</span>
                  </span>
                  <span className="ml-auto text-xs font-black text-white/60">{lv.next_at} BP</span>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </GlassPanel>
  );
}
