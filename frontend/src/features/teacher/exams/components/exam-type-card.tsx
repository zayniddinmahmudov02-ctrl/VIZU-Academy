"use client";

import { ClipboardCheck, GraduationCap, Layers } from "lucide-react";

import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

import { formatPercent, formatPoints, formatScore } from "../lib";
import type { ExamKind, ExamTypeOverview } from "../types";

const ICONS: Record<ExamKind, typeof Layers> = { MULTILEVEL: Layers, GOETHE_A1: GraduationCap, GOETHE_A2: GraduationCap, GOETHE_B1: GraduationCap, VIZU_LEVEL_CHECK: ClipboardCheck };

function Stat({ label, value, hint, highlight, testId }: { label: string; value: string | number; hint?: string; highlight?: boolean; testId: string }) {
  return (
    <div className={cn("rounded-xl px-2 py-2 text-center", highlight ? "bg-warning/15" : "bg-surface-hover/60")}>
      <p className="text-lg font-bold leading-tight text-text-primary" data-testid={testId}>{value}</p>
      <p className="mt-0.5 text-[11px] leading-tight text-text-muted">{label}</p>
      {hint && <p className="text-[10px] leading-tight text-text-muted">{hint}</p>}
    </div>
  );
}

/** One exam type: how many students took it, how many attempts are done / wait for a person / are evaluated, the average and the four sections. */
export default function ExamTypeCard({ type, active, onSelect }: { type: ExamTypeOverview; active: boolean; onSelect: () => void }) {
  const { t, language } = useTranslation();
  const Icon = ICONS[type.kind] ?? Layers;
  const hasAverage = type.average_percentage !== null;
  return (
    <button
      type="button"
      onClick={onSelect}
      aria-pressed={active}
      data-testid="exam-type-card"
      data-exam-key={type.key}
      className={cn(
        "flex h-full w-full flex-col gap-4 rounded-2xl p-5 text-left shadow-[var(--shadow-md)] transition",
        active ? "bg-accent-blue/5 ring-2 ring-accent-blue" : "bg-surface-card ring-1 ring-surface-border hover:-translate-y-0.5 hover:bg-surface-hover",
      )}
    >
      <div className="flex items-start gap-3">
        <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-accent-blue/10 text-accent-blue"><Icon size={20} /></span>
        <div className="min-w-0">
          <p className="truncate text-base font-bold text-text-primary" title={type.name}>{type.name}</p>
          <p className="text-xs text-text-muted">{t(`texam.kind_${type.kind}`)} · {type.level}</p>
        </div>
      </div>

      <div className="grid grid-cols-3 gap-2">
        <Stat label={t("texam.students")} value={type.students} testId="exam-students" />
        <Stat label={t("texam.attempts")} value={type.attempts} testId="exam-attempts" />
        <Stat label={t("texam.completed")} value={type.completed} testId="exam-completed" />
        <Stat label={t("texam.status_AWAITING_EVALUATION")} value={type.awaiting} highlight={type.awaiting > 0} testId="exam-awaiting" />
        <Stat label={t("texam.status_EVALUATED")} value={type.evaluated} testId="exam-evaluated" />
        <Stat
          label={t("texam.average")}
          value={hasAverage ? formatPercent(type.average_percentage, language) : "—"}
          hint={hasAverage ? formatScore(type.average_score, type.average_max, language) : t("texam.noAverage")}
          testId="exam-average"
        />
      </div>

      {type.attempts > 0 && (
        <div className="border-t border-surface-border pt-3">
          <table className="w-full text-xs text-text-secondary" data-testid="exam-sections">
            <thead>
              <tr className="text-[10px] uppercase tracking-wide text-text-muted">
                <th scope="col" className="pb-1 text-left font-medium">{t("texam.filterSection")}</th>
                <th scope="col" className="pb-1 pl-2 text-right font-medium">{t("texam.colStarted")}</th>
                <th scope="col" className="pb-1 pl-2 text-right font-medium">{t("texam.colWaiting")}</th>
                <th scope="col" className="pb-1 pl-2 text-right font-medium">{t("texam.colEvaluated")}</th>
                <th scope="col" className="pb-1 pl-2 text-right font-medium">{t("texam.colAvg")}</th>
              </tr>
            </thead>
            <tbody>
              {type.sections.map((s) => (
                <tr key={s.type} data-testid={`exam-section-${s.type}`}>
                  <th scope="row" className="py-0.5 text-left font-semibold text-text-primary">{t(`texam.section_${s.type}`)}</th>
                  <td className="py-0.5 pl-2 text-right tabular-nums">{s.started}</td>
                  <td className={cn("py-0.5 pl-2 text-right tabular-nums", s.awaiting > 0 && "font-semibold text-warning")}>{s.awaiting}</td>
                  <td className="py-0.5 pl-2 text-right tabular-nums">{s.evaluated}</td>
                  <td className="whitespace-nowrap py-0.5 pl-2 text-right tabular-nums">
                    {s.average === null ? "—" : `${formatPoints(s.average, language)} / ${formatPoints(s.max, language)}`}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </button>
  );
}
