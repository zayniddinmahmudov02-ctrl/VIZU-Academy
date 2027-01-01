"use client";

import { localeFor } from "@/constants/languages";
import { useTranslation } from "@/lib/i18n/use-translation";
import type { QuestionStatus } from "../services/teacher-questions-service";

const TONE: Record<QuestionStatus, string> = {
  PENDING: "bg-warning/15 text-warning",
  IN_REVIEW: "bg-accent-blue/15 text-accent-blue",
  ANSWERED: "bg-success/15 text-success",
  CLOSED: "bg-surface-hover text-text-muted",
};

export function StatusPill({ status }: { status: QuestionStatus }) {
  const { t } = useTranslation();
  return (
    <span className={`inline-flex shrink-0 items-center rounded-full px-2.5 py-0.5 text-xs font-bold ${TONE[status] ?? TONE.CLOSED}`} data-testid="question-status" data-status={status}>
      {t(`askTeacher.status_${status}`)}
    </span>
  );
}

export function formatDate(iso: string, language: string): string {
  return new Date(iso).toLocaleString(localeFor(language), { dateStyle: "medium", timeStyle: "short" });
}
