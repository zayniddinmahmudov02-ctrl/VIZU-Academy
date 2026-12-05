"use client";

import type { ReactNode } from "react";

import { Panel } from "@/components/teacher/teacher-ui";
import { formatDateTime, formatDuration } from "@/features/activity/lib/format";
import { useTranslation } from "@/lib/i18n/use-translation";

import { formatPercent, formatScore, resultLabel } from "../lib";
import type { AttemptDetail } from "../types";
import ExamStatusBadge from "./exam-status-badge";
import SectionCard from "./section-card";

function Info({ label, children, testId }: { label: string; children: ReactNode; testId?: string }) {
  return (
    <div>
      <dt className="text-xs text-text-muted">{label}</dt>
      <dd className="text-sm text-text-primary" data-testid={testId}>{children}</dd>
    </div>
  );
}

function Heading({ children }: { children: ReactNode }) {
  return <h3 className="mb-3 text-xs font-semibold uppercase tracking-wide text-text-muted">{children}</h3>;
}

/** The profile of one attempt: student, exam, attempt, total and evaluation state, then the four sections with every Teil. */
export default function AttemptProfile({ data }: { data: AttemptDetail }) {
  const { t, language } = useTranslation();
  const { attempt, student, exam, evaluation } = data;
  const pending = evaluation.pending_sections.map((k) => t(`texam.section_${k}`)).join(", ");
  const level = resultLabel(t, data.kind, attempt.cefr_level ?? attempt.result_level);
  const statusNote = pending ? t("texam.pendingSections", { sections: pending }) : attempt.status === "EVALUATED" ? t("texam.allEvaluated") : null;
  return (
    <div className="space-y-4" data-testid="exam-attempt-profile">
      <Panel>
        <div className="grid gap-6 lg:grid-cols-3">
          <section>
            <Heading>{t("texam.studentSection")}</Heading>
            <dl className="space-y-2.5">
              <Info label={t("texam.studentName")} testId="profile-student-name"><strong>{student.name}</strong></Info>
              <Info label={t("texam.studentId")} testId="profile-student-id"><span className="break-all font-mono text-xs">{student.id}</span></Info>
              <Info label={t("texam.username")}>{student.username ?? "—"}</Info>
              <Info label={t("texam.email")}><span className="break-all">{student.email ?? "—"}</span></Info>
              <Info label={t("texam.groups")}>{student.groups.length ? student.groups.map((g) => `${g.name} (${g.level})`).join(", ") : <span className="text-text-muted">{t("texam.noGroups")}</span>}</Info>
            </dl>
          </section>

          <section>
            <Heading>{t("texam.examSection")}</Heading>
            <dl className="space-y-2.5">
              <Info label={t("texam.examType")} testId="profile-exam-name">{exam.name}</Info>
              <Info label={t("texam.examLevel")} testId="profile-exam-level">{exam.level}</Info>
              {attempt.test_title && <Info label={t("texam.testTitle")}>{attempt.test_title}</Info>}
              <Info label={t("texam.attempt")} testId="profile-attempt-number">{t("texam.attemptNo", { n: attempt.number })}</Info>
              <Info label={t("texam.startedAt")}>{formatDateTime(attempt.started_at, language)}</Info>
              <Info label={t("texam.submittedAt")}>{attempt.submitted_at ? formatDateTime(attempt.submitted_at, language) : "—"}</Info>
              {attempt.duration_seconds !== null && <Info label={t("texam.duration")}>{formatDuration(attempt.duration_seconds, language)}</Info>}
            </dl>
          </section>

          <section>
            <Heading>{t("texam.resultSection")}</Heading>
            <dl className="space-y-2.5">
              <Info label={t("texam.evaluationStatus")} testId="profile-evaluation-status">
                <ExamStatusBadge status={attempt.status} />
                {statusNote && <span className="mt-1 block text-xs text-text-secondary" data-testid="profile-status-note">{statusNote}</span>}
              </Info>
              <Info label={t("texam.totalScore")} testId="profile-total">
                <span className="text-lg font-bold">{attempt.total_score === null ? "—" : formatScore(attempt.total_score, attempt.max_score, language)}</span>
                {attempt.percentage !== null && <span className="ml-2 text-text-secondary">{formatPercent(attempt.percentage, language)}</span>}
              </Info>
              {level && <Info label={t("texam.resultLevel")}>{level}</Info>}
              {attempt.final_score !== null && (
                <Info label={t("texam.finalScore")}>
                  {formatScore(attempt.final_score, attempt.final_max, language)}
                  {attempt.passed !== null && <span className="ml-2 font-semibold">{attempt.passed ? t("texam.passed") : t("texam.notPassed")}</span>}
                </Info>
              )}
              <Info label={t("texam.evaluators")} testId="profile-evaluators">{evaluation.evaluators.length ? evaluation.evaluators.join(", ") : <span className="text-text-muted">—</span>}</Info>
            </dl>
          </section>
        </div>
        {data.kind === "VIZU_LEVEL_CHECK" && <p className="mt-4 rounded-lg bg-surface-hover/60 p-3 text-xs text-text-secondary">{t("texam.vizuNote")}</p>}
      </Panel>

      {data.sections.map((section) => <SectionCard key={section.type} attemptId={attempt.id} section={section} kind={data.kind} />)}
    </div>
  );
}
