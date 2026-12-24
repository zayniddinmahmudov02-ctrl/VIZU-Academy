"use client";

import { usePlayBuild } from "@/features/mobile-app/hooks/use-play-build";
import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, Clock3, Gift, History, Lock, LockOpen, PlayCircle } from "lucide-react";

import Button from "@/components/ui/button";
import GoetheA2Footer from "@/features/vorbereitung/components/goethe-a2-footer";
import { gradeToneA2, inGoetheA2Order } from "@/features/vorbereitung/lib/goethe-a2";
import { formatDuration, SECTION_LABEL_KEY, totalLabel } from "@/features/vorbereitung/lib/multilevel-labels";
import { getGoetheA2Exams, getGoetheA2History } from "@/features/vorbereitung/services/goethe-a2-service";
import { startAttempt } from "@/features/vorbereitung/services/multilevel-exam-service";
import type { ExamListItem } from "@/features/vorbereitung/types/multilevel-exam.types";
import { useTranslation } from "@/lib/i18n/use-translation";

// Vorbereitung → Goethe A2: ten timed Modelltests in the exam format (Lesen, Hören, Schreiben, Sprechen — no exercise mode), 100 points, passed from 60.
// Access is decided by the server (`is_locked`: Modelltest 1 is free once, 2–10 need the Goethe A2 purchase); a test that is not published yet shows "Tayyorlanmoqda".
export default function GoetheA2Page() {
  const { t } = useTranslation();
  const play = usePlayBuild(); // Google Play build: no purchase entry point
  const router = useRouter();
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const { data: exams = [], isLoading } = useQuery({ queryKey: ["goethe-a2-exams"], queryFn: getGoetheA2Exams });
  const { data: history = [] } = useQuery({ queryKey: ["goethe-a2-history"], queryFn: getGoetheA2History });

  async function start(exam: ExamListItem) {
    if (exam.open_attempt_id) {
      router.push(`/vorbereitung/goethe-a2/pruefung/${exam.open_attempt_id}`);
      return;
    }
    setBusy(exam.model_test_id);
    setError(null);
    try {
      const attempt = await startAttempt(exam.model_test_id);
      router.push(`/vorbereitung/goethe-a2/pruefung/${attempt.attempt_id}`);
    } catch {
      setError(t("multilevelExam.error"));
      setBusy(null);
    }
  }

  return (
    <div className="mx-auto max-w-3xl space-y-8" data-testid="goethe-a2">
      <Link href="/vorbereitung" className="inline-flex items-center gap-1.5 text-sm font-medium text-text-secondary transition-colors hover:text-accent-blue">
        <ArrowLeft size={16} />
        {t("sidebar.vorbereitung")}
      </Link>

      <header>
        <p className="text-xs font-bold uppercase tracking-wide text-accent-blue">{t("goetheA2.kicker")}</p>
        <h1 className="text-2xl font-bold tracking-tight text-text-primary sm:text-3xl">{t("goetheA2.title")}</h1>
        <p className="mt-2 text-text-secondary">{t("goetheA2.subtitle")}</p>
        <p className="mt-1 text-sm text-text-muted">{t("goetheA2.howItWorks")}</p>
        <p className="mt-1 text-sm text-text-muted" data-testid="goethe-a2-free-note">{t("goetheA2.freeNote")}</p>
      </header>

      {error && <p className="rounded-xl bg-danger/10 px-4 py-3 text-sm text-danger">{error}</p>}
      {isLoading && <p className="text-sm text-text-secondary">…</p>}
      {!isLoading && exams.length === 0 && (
        <p className="rounded-2xl bg-surface-card p-6 text-center text-sm text-text-secondary ring-1 ring-surface-border">{t("multilevelExam.noExams")}</p>
      )}

      <div className="grid gap-4 sm:grid-cols-2">
        {exams.map((exam) => {
          const preparing = !exam.available;
          const access = preparing ? "PREPARING" : exam.is_locked ? "LOCKED" : "OPEN";
          const last = exam.last_result;
          return (
            <div key={exam.model_test_id} className="flex flex-col gap-3 rounded-2xl bg-surface-card p-5 shadow-[var(--shadow-sm)] ring-1 ring-surface-border"
              data-testid={`goethe-exam-${exam.number}`} data-state={exam.state} data-access={access}>
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <p className="font-semibold text-text-primary">{t("goetheA2.test", { number: exam.number })}</p>
                  {exam.description && <p className="text-xs text-text-muted">{exam.description.replace(/^Thema:\s*/, "")}</p>}
                </div>
                <span className={`flex shrink-0 items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-bold ${
                  access === "LOCKED" ? "bg-amber-500/15 text-amber-600 dark:text-amber-400" : access === "OPEN" ? "bg-success/15 text-success" : "bg-surface-hover text-text-muted"}`}>
                  {access === "LOCKED" ? <Lock size={12} /> : access === "OPEN" ? <LockOpen size={12} /> : <Clock3 size={12} />}
                  {t(access === "LOCKED" ? "goetheA2.locked" : access === "OPEN" ? (exam.number === 1 ? "goetheA2.free" : "goetheA2.open") : "goetheA2.preparing")}
                </span>
              </div>
              {exam.reward_unlocked && !exam.is_locked && (
                <p className="inline-flex w-fit items-center gap-1 rounded-full bg-success/10 px-2.5 py-0.5 text-xs font-bold text-success" title={t("mockRewards.badgeTitle")} data-testid="exam-reward-badge">
                  <Gift size={12} aria-hidden="true" /> {t("mockRewards.badge")}
                </p>
              )}
              <ul className="space-y-1.5 text-sm">
                {inGoetheA2Order(exam.sections).map((s) => (
                  <li key={s.type} className="flex items-center justify-between gap-2">
                    <span className="text-text-primary">{t(SECTION_LABEL_KEY[s.type])}</span>
                    <span className="text-text-muted">{t("multilevelExam.minutes", { count: s.duration_minutes })}</span>
                  </li>
                ))}
              </ul>
              {exam.total_minutes > 0 && (
                <p className="flex items-center gap-1.5 border-t border-surface-border pt-2 text-sm font-semibold text-text-primary">
                  <Clock3 size={14} className="text-text-muted" /> {totalLabel(t, exam.total_minutes)}
                </p>
              )}
              {exam.attempts > 0 && <p className="text-xs text-text-muted">{t("multilevelExam.attempts", { count: exam.attempts })}</p>}
              {last && last.status !== "IN_PROGRESS" && (
                <p className="text-sm text-text-secondary">
                  {t("multilevelExam.lastResult")}:{" "}
                  <span className={`rounded-full px-2 py-0.5 text-xs font-bold ${gradeToneA2(last.result_level)}`}>{t(`goetheA2.grade${last.result_level ?? "PENDING"}`)}</span>{" "}
                  {last.total_score !== null && `${last.total_score} / ${last.max_score}`}
                </p>
              )}
              <div className="mt-auto">
                {preparing ? (
                  <p className="flex items-center justify-center gap-1.5 rounded-xl bg-surface-hover px-4 py-2.5 text-sm font-semibold text-text-muted" data-testid="exam-preparing">
                    <Clock3 size={14} /> {t("goetheA2.preparing")}
                  </p>
                ) : exam.is_locked && play ? (
                  <span className="flex items-center justify-center gap-1.5 rounded-xl bg-surface-hover px-4 py-2.5 text-sm font-semibold text-text-muted" data-testid="exam-locked">
                    <Lock size={14} /> {t("weg.playLocked")}
                  </span>
                ) : exam.is_locked ? (
                  <Link href="/purchases/mock-tests" data-testid="unlock-exam"
                    className="flex items-center justify-center gap-1.5 rounded-xl border border-amber-500/40 px-4 py-2.5 text-sm font-bold text-amber-600 transition hover:bg-amber-500/10 dark:text-amber-400">
                    <Lock size={14} /> {t("goetheA2.unlock")}
                  </Link>
                ) : (
                  <Button fullWidth onClick={() => void start(exam)} disabled={busy === exam.model_test_id} data-testid="start-exam">
                    <PlayCircle size={16} />
                    {exam.open_attempt_id ? t("multilevelExam.continue") : exam.attempts ? t("multilevelExam.retake") : t("multilevelExam.start")}
                  </Button>
                )}
              </div>
            </div>
          );
        })}
      </div>

      <section>
        <h2 className="mb-3 flex items-center gap-2 text-lg font-bold text-text-primary"><History size={18} /> {t("multilevelExam.history")}</h2>
        {history.length === 0 ? (
          <p className="text-sm text-text-muted">{t("multilevelExam.noHistory")}</p>
        ) : (
          <ul className="space-y-2" data-testid="goethe-history">
            {history.map((h) => (
              <li key={h.attempt_id} className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-surface-card px-4 py-3 ring-1 ring-surface-border">
                <div className="min-w-0">
                  <p className="text-sm font-semibold text-text-primary">{h.title}</p>
                  <p className="text-xs text-text-muted">{new Date(h.started_at).toLocaleDateString("de-DE")} · {formatDuration(h.duration_seconds)}</p>
                </div>
                <div className="flex items-center gap-2">
                  {h.status !== "IN_PROGRESS" && (
                    <>
                      {h.total_score !== null && <span className="text-sm font-bold text-text-primary">{h.total_score} / {h.max_score}</span>}
                      <span className={`rounded-full px-2 py-0.5 text-xs font-bold ${gradeToneA2(h.result_level)}`}>{t(`goetheA2.grade${h.result_level ?? "PENDING"}`)}</span>
                    </>
                  )}
                  <Link href={`/vorbereitung/goethe-a2/${h.status === "IN_PROGRESS" ? "pruefung" : "ergebnis"}/${h.attempt_id}`}
                    className="text-sm font-semibold text-accent-blue hover:underline">
                    {h.status === "IN_PROGRESS" ? t("multilevelExam.continue") : t("multilevelExam.viewResult")}
                  </Link>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>

      <GoetheA2Footer />
    </div>
  );
}
