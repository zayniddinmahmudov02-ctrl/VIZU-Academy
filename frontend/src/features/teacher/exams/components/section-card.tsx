"use client";

import Link from "next/link";
import { BookOpen, CheckCircle2, Headphones, Mic, PenLine, XCircle } from "lucide-react";

import { Panel } from "@/components/teacher/teacher-ui";
import { formatDateTime } from "@/features/activity/lib/format";
import AiEvaluationDetails from "@/features/vorbereitung/components/multilevel/ai-evaluation-details";
import { useTranslation } from "@/lib/i18n/use-translation";

import { formatPercent, formatPoints, formatScore } from "../lib";
import type { AutoTeil, ExamKind, ExamSectionType, QuestionResult, SectionDetail, SpeakingSection, SpeakingTeil, WritingTeil } from "../types";
import ExamStatusBadge from "./exam-status-badge";
import RecordingPlayer from "./recording-player";
import SpeakingEvaluationForm from "./speaking-evaluation-form";

const ICONS: Record<ExamSectionType, typeof BookOpen> = { LESEN: BookOpen, HOEREN: Headphones, SCHREIBEN: PenLine, SPRECHEN: Mic };

function Block({ label, meta, children }: { label: string; meta?: string; children: React.ReactNode }) {
  return (
    <div>
      <p className="flex flex-wrap items-baseline justify-between gap-2 text-xs font-semibold text-text-muted"><span>{label}</span>{meta && <span className="font-normal">{meta}</span>}</p>
      <div className="mt-1 whitespace-pre-line rounded-lg bg-surface-hover/50 p-2.5 text-sm text-text-secondary">{children}</div>
    </div>
  );
}

function TeilSummary({ title, score, max, percentage, extra }: { title: string; score: number | null; max: number | null; percentage: number | null; extra?: string }) {
  const { t, language } = useTranslation();
  return (
    <summary className="flex cursor-pointer flex-wrap items-center justify-between gap-2 px-3 py-2.5 text-sm">
      <span className="font-semibold text-text-primary">{title}</span>
      <span className="text-text-secondary">
        {max === null ? t("texam.noKey") : score === null ? `— / ${formatPoints(max, language)} · ${t("texam.notScoredYet")}` : `${formatScore(score, max, language)} · ${formatPercent(percentage, language)}`}
        {extra && ` · ${extra}`}
      </span>
    </summary>
  );
}

// ---- Lesen / Hören: every question with the student's answer, the correct answer and the points

function QuestionRow({ q, index }: { q: QuestionResult; index: number }) {
  const { t, language } = useTranslation();
  const keyed = q.correct_answer !== null;
  return (
    <li className="space-y-1 rounded-lg bg-surface-hover/40 p-2.5 text-sm" data-testid="question-row">
      <p className="flex items-start justify-between gap-2">
        <span className="whitespace-pre-line font-medium text-text-primary">{index + 1}. {q.text}</span>
        <span className="shrink-0 text-xs text-text-muted">{keyed ? formatScore(q.points_earned, q.points, language) : t("texam.noKey")}</span>
      </p>
      <p className="flex items-start gap-1.5 text-text-secondary">
        {q.is_correct === true && <CheckCircle2 size={15} className="mt-0.5 shrink-0 text-success" aria-label={t("texam.correct")} />}
        {q.is_correct === false && <XCircle size={15} className="mt-0.5 shrink-0 text-danger" aria-label={t("texam.wrong")} />}
        <span><span className="text-text-muted">{t("texam.studentAnswer")}: </span>{q.answered ? q.student_answer.join(", ") : t("texam.noAnswer")}</span>
      </p>
      {keyed && q.is_correct !== true && <p className="text-text-secondary"><span className="text-text-muted">{t("texam.correctAnswer")}: </span>{q.correct_answer?.join(", ")}</p>}
    </li>
  );
}

function AutoTeile({ teile }: { teile: AutoTeil[] }) {
  const { t } = useTranslation();
  if (!teile.length) return <p className="text-sm text-text-muted">{t("texam.noTeile")}</p>;
  return (
    <div className="space-y-2">
      {teile.map((teil) => (
        <details key={teil.key} className="rounded-xl ring-1 ring-surface-border" data-testid="teil">
          <TeilSummary title={teil.title} score={teil.points} max={teil.max} percentage={teil.percentage} extra={t("texam.questionCount", { n: teil.questions.length })} />
          <ol className="space-y-2 border-t border-surface-border p-3">{teil.questions.map((q, i) => <QuestionRow key={q.id} q={q} index={i} />)}</ol>
        </details>
      ))}
    </div>
  );
}

// ---- Schreiben: the task, the student's text, the points of the Teil

function WritingTeile({ teile }: { teile: WritingTeil[] }) {
  const { t, language } = useTranslation();
  if (!teile.length) return <p className="text-sm text-text-muted">{t("texam.noTeile")}</p>;
  return (
    <div className="space-y-2">
      {teile.map((teil) => (
        <details key={teil.key} className="rounded-xl ring-1 ring-surface-border" data-testid="teil">
          <TeilSummary title={teil.title} score={teil.score} max={teil.max} percentage={teil.percentage} />
          <div className="space-y-3 border-t border-surface-border p-3">
            {teil.task && <Block label={t("texam.task")}>{teil.task}</Block>}
            <Block label={t("texam.studentText")} meta={[teil.word_count !== null ? t("texam.words", { n: teil.word_count }) : "", teil.word_limit ? t("texam.wordLimit", { n: teil.word_limit }) : ""].filter(Boolean).join(" · ")}>
              {teil.answered && teil.answer ? teil.answer : <span className="text-text-muted">{t("texam.noText")}</span>}
            </Block>
            {teil.explanation && <Block label={t("texam.feedback")}>{teil.explanation}</Block>}
            {teil.teacher_score !== null && <p className="text-xs text-text-muted">{t("texam.oldTeacherScore", { score: formatPoints(teil.teacher_score, language) })}{teil.teacher_feedback ? ` — ${teil.teacher_feedback}` : ""}</p>}
          </div>
        </details>
      ))}
    </div>
  );
}

// ---- Sprechen: the task, the recording, the transcript, the points of the Teil

function SpeakingTeilCard({ teil }: { teil: SpeakingTeil }) {
  const { t, language } = useTranslation();
  return (
    <div className="rounded-xl p-3 ring-1 ring-surface-border" data-testid="speaking-teil" data-teil={teil.key}>
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h3 className="font-semibold text-text-primary">{teil.title}</h3>
        <span className="font-bold text-text-primary" data-testid="speaking-teil-score">
          {teil.score === null ? `— / ${formatPoints(teil.max, language)}` : `${formatScore(teil.score, teil.max, language)} (${formatPercent(teil.percentage, language)})`}
        </span>
      </div>
      {teil.task && <p className="mt-1 whitespace-pre-line text-xs text-text-secondary">{teil.task}</p>}
      {teil.recording ? <RecordingPlayer submissionId={teil.recording.submission_id} /> : <p className="mt-2 text-xs text-text-muted">{t("texam.noRecording")}</p>}
      {teil.transcript && (
        <details className="mt-2 text-xs">
          <summary className="cursor-pointer font-medium text-text-secondary">{t("texam.transcript")}</summary>
          <p className="mt-1 whitespace-pre-wrap text-text-secondary">{teil.transcript}</p>
        </details>
      )}
      {teil.feedback && <p className="mt-2 whitespace-pre-line rounded-lg bg-surface-hover/50 p-2 text-xs text-text-secondary">{teil.feedback}</p>}
      {teil.evaluated_by?.kind === "PERSON" && teil.score !== null && (
        <p className="mt-1 text-xs text-text-muted">{t("texam.evaluatedBy")}: {teil.evaluated_by.name ?? "—"}</p>
      )}
    </div>
  );
}

function SpeakingBody({ attemptId, section }: { attemptId: string; section: SpeakingSection }) {
  const { t, language } = useTranslation();
  const history = section.history ?? [];
  return (
    <div className="space-y-3">
      {section.teile.map((teil) => <SpeakingTeilCard key={teil.key} teil={teil} />)}
      {section.needs_teil_review && <p className="rounded-lg bg-warning/10 p-3 text-xs text-text-secondary" data-testid="needs-teil-review">{t("texam.needsTeilReview")}</p>}
      {section.evaluation && <AiEvaluationDetails evaluation={section.evaluation} open={false} />}
      {section.can_evaluate ? <SpeakingEvaluationForm attemptId={attemptId} section={section} />
        : section.evaluate_blocked && <p className="rounded-lg bg-surface-hover/60 p-3 text-xs text-text-secondary" data-testid="evaluate-blocked">{t(`texam.blocked_${section.evaluate_blocked}`)}</p>}
      {history.length > 0 && (
        <details className="text-xs" data-testid="evaluation-history">
          <summary className="cursor-pointer font-medium text-text-secondary">{t("texam.historyTitle")} ({history.length})</summary>
          <ul className="mt-1.5 space-y-1 text-text-secondary">
            {history.map((h) => (
              <li key={h.id}>
                {formatDateTime(h.created_at, language)} · {h.actor ?? (h.source === "AI" ? t("texam.by_AI") : "—")} · {h.raw !== null ? `${formatPoints(h.raw, language)} / ${formatPoints(h.raw_max, language)} → ` : ""}{h.cleared ? "—" : formatPoints(h.new_score ?? h.score, language)} / {section.max}
              </li>
            ))}
          </ul>
        </details>
      )}
    </div>
  );
}

/** One of the four sections: status, score / maximum / percentage, who evaluated and when, the feedback and every Teil. */
export default function SectionCard({ attemptId, section, kind }: { attemptId: string; section: SectionDetail; kind: ExamKind }) {
  const { t, language } = useTranslation();
  const Icon = ICONS[section.type];
  const by = section.evaluated_by;
  const who = by?.kind === "PERSON" ? by.name ?? "—" : by?.kind === "AI" ? t("texam.by_AI") : by?.kind === "AUTO" ? t("texam.by_AUTO") : null;
  const started = section.status !== "NOT_STARTED";
  return (
    <Panel testId={`exam-section-${section.type}`} className="space-y-4">
      <header className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex items-center gap-3">
          <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-accent-blue/10 text-accent-blue"><Icon size={19} /></span>
          <div>
            <h2 className="text-lg font-bold text-text-primary">{t(`texam.section_${section.type}`)}</h2>
            <p className="text-xs text-text-muted" data-testid="section-evaluator">
              {who ? `${t("texam.evaluatedBy")}: ${who}${by?.at ? ` · ${formatDateTime(by.at, language)}` : ""}` : started ? t("texam.notScoredYet") : t("texam.notStartedYet")}
            </p>
          </div>
        </div>
        <div className="w-full sm:w-auto sm:text-right">
          <ExamStatusBadge status={section.status} />
          <p className="mt-1 text-xl font-bold text-text-primary" data-testid="section-score">{section.score === null ? "—" : formatScore(section.score, section.max, language)}</p>
          <p className="text-xs text-text-muted">{[section.percentage !== null ? formatPercent(section.percentage, language) : "", section.level ?? "", section.source ? t(`texam.source_${section.source}`) : ""].filter(Boolean).join(" · ")}</p>
        </div>
      </header>

      {section.no_key && <p className="rounded-lg bg-warning/10 p-2.5 text-xs text-text-secondary">{t("texam.noKeySection")}</p>}
      {section.feedback && <Block label={t("texam.feedback")}>{section.feedback}</Block>}

      {started && kind === "VIZU_LEVEL_CHECK" && (section.details?.correct != null || !!section.details?.review_path) && (
        <div className="space-y-2 text-sm text-text-secondary" data-testid="vizu-section">
          {section.details?.correct != null && <p>{t("texam.vizuCounts", { correct: section.details.correct, wrong: section.details.wrong ?? 0, unanswered: section.details.unanswered ?? 0 })}</p>}
          {section.details?.review_path && <Link href={section.details.review_path} className="font-medium hover:underline"><span className="text-accent-blue">{t("texam.vizuReview")}</span></Link>}
        </div>
      )}
      {started && kind !== "VIZU_LEVEL_CHECK" && (section.type === "LESEN" || section.type === "HOEREN") && <AutoTeile teile={section.teile} />}
      {started && kind !== "VIZU_LEVEL_CHECK" && section.type === "SCHREIBEN" && (
        <>
          <WritingTeile teile={section.teile} />
          {section.evaluation && <AiEvaluationDetails evaluation={section.evaluation} open={false} />}
        </>
      )}
      {started && kind !== "VIZU_LEVEL_CHECK" && section.type === "SPRECHEN" && <SpeakingBody attemptId={attemptId} section={section} />}
    </Panel>
  );
}
