"use client";

import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

import { STATUS_TONE, type Tone } from "../lib";
import type { SectionStatus } from "../types";

/** Grey = not started / nothing to evaluate, blue = in progress, gold = waits for a person, green = evaluated. */
export const TONE_CLASS: Record<Tone, string> = {
  muted: "bg-surface-hover text-text-secondary",
  info: "bg-accent-blue/10 text-accent-blue",
  warning: "bg-warning/20 text-text-primary",
  success: "bg-success/15 text-success",
};

export default function ExamStatusBadge({ status, className }: { status: SectionStatus; className?: string }) {
  const { t } = useTranslation();
  return (
    <span
      className={cn("inline-flex items-center whitespace-nowrap rounded-full px-2.5 py-0.5 text-xs font-semibold", TONE_CLASS[STATUS_TONE[status]], className)}
      data-testid="exam-status"
      data-status={status}
    >
      {t(`texam.status_${status}`)}
    </span>
  );
}
