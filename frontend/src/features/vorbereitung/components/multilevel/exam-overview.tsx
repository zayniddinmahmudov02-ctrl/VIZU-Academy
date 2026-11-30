"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, CheckCircle2, Clock3, PlayCircle } from "lucide-react";

import Button from "@/components/ui/button";
import VizuMultilevelFinishConfirmDialog from "@/features/vizu-multilevel/components/finish-confirm-dialog";
import { useTranslation } from "@/lib/i18n/use-translation";

import { SECTION_LABEL_KEY, totalLabel } from "../../lib/multilevel-labels";
import { finishAttempt, getAttempt, getSection, startSection } from "../../services/multilevel-exam-service";
import type { AttemptView, ExamSection as Section, SectionPaper } from "../../types/multilevel-exam.types";
import ExamSection from "./exam-section";

interface Props {
  attemptId: string;
  /** the exam's list page; the result page is `${basePath}/ergebnis/{attempt}` */
  basePath: string;
  /** line above the title, e.g. "VIZU MULTILEVEL MODELLTEST" */
  brand: string;
  backLabel: string;
  historyKey: string;
  /** display order of the four sections (default: as the server sends them) */
  sortSections?: (sections: AttemptView["sections"]) => AttemptView["sections"];
}

// Exam mode of one attempt: section overview → one running section at a time (server timer) → result page.
export default function ExamOverview({ attemptId, basePath, brand, backLabel, historyKey, sortSections }: Props) {
  const { t } = useTranslation();
  const router = useRouter();
  const queryClient = useQueryClient();
  const [paper, setPaper] = useState<SectionPaper | null>(null);
  const [busy, setBusy] = useState(false);
  const [confirmFinish, setConfirmFinish] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const { data: view, isError } = useQuery({ queryKey: ["multilevel-attempt", attemptId], queryFn: () => getAttempt(attemptId) });
  const resultHref = `${basePath}/ergebnis/${attemptId}`;

  async function open(section: Section, status: string) {
    setBusy(true);
    setError(null);
    try {
      setPaper(status === "OPEN" ? await getSection(attemptId, section) : await startSection(attemptId, section));
    } catch {
      setError(t("multilevelExam.error"));
      await queryClient.invalidateQueries({ queryKey: ["multilevel-attempt", attemptId] });
    } finally {
      setBusy(false);
    }
  }

  async function closed() {
    await queryClient.invalidateQueries({ queryKey: ["multilevel-attempt", attemptId] });
    setTimeout(() => setPaper(null), 1200);
  }

  async function finish() {
    setBusy(true);
    try {
      const finished = await finishAttempt(attemptId);
      if (finished.status === "CANCELLED") {
        await queryClient.invalidateQueries({ queryKey: ["multilevel-attempt", attemptId] });
        return;
      }
      await queryClient.invalidateQueries({ queryKey: [historyKey] });
      router.push(resultHref);
    } finally {
      setBusy(false);
      setConfirmFinish(false);
    }
  }

  if (isError) return <p className="mx-auto max-w-3xl text-sm text-text-secondary">{t("multilevelExam.error")}</p>;
  if (paper) return <div className="mx-auto max-w-3xl"><ExamSection paper={paper} onClosed={closed} /></div>;

  const anyOpen = view?.sections.some((s) => s.status === "OPEN");
  const sections = view ? (sortSections ? sortSections(view.sections) : view.sections) : [];
  const back = (
    <Link href={basePath} className="inline-flex items-center gap-1.5 text-sm font-medium text-text-secondary hover:text-accent-blue">
      <ArrowLeft size={16} /> {backLabel}
    </Link>
  );

  // the Modelltest was replaced by a new version while this attempt was running: no sections, no result
  if (view?.status === "CANCELLED") {
    return (
      <div className="mx-auto max-w-3xl space-y-6" data-testid="exam-cancelled">
        {back}
        <div className="rounded-2xl bg-surface-card p-5 ring-1 ring-surface-border">
          <h1 className="text-lg font-bold text-text-primary">{t("multilevelExam.cancelledTitle")}</h1>
          <p className="mt-2 text-sm text-text-secondary">{t("multilevelExam.cancelledText")}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6" data-testid="exam-overview">
      {back}
      <header>
        <p className="text-xs font-bold uppercase tracking-wide text-accent-blue" data-testid="exam-brand">{brand}{view?.number ? ` ${view.number}` : ""}</p>
        <h1 className="text-2xl font-bold text-text-primary">{view?.title ?? "…"}</h1>
        {view?.total_minutes ? <p className="mt-1 text-sm font-semibold text-text-secondary" data-testid="exam-total">{totalLabel(t, view.total_minutes)}</p> : null}
        <p className="mt-1 text-sm text-text-muted">{t("multilevelExam.timerNote")}</p>
        <p className="mt-1 text-sm text-text-muted">{t("multilevelExam.resultsAfterFinish")}</p>
      </header>
      {error && <p className="rounded-xl bg-danger/10 px-4 py-3 text-sm text-danger">{error}</p>}

      <div className="grid gap-3 sm:grid-cols-2">
        {sections.map((s, index) => {
          const done = s.status === "SUBMITTED" || s.status === "EXPIRED";
          return (
            <div key={s.type} className="flex flex-col gap-3 rounded-2xl bg-surface-card p-5 ring-1 ring-surface-border" data-testid={`exam-section-${s.type}`} data-minutes={s.duration_minutes}>
              <div className="flex items-center justify-between gap-2">
                <p className="font-semibold text-text-primary">{index + 1}. {t(SECTION_LABEL_KEY[s.type])}</p>
                <span className="flex items-center gap-1 text-xs text-text-muted"><Clock3 size={13} /> {t("multilevelExam.minutes", { count: s.duration_minutes })}</span>
              </div>
              <p className={`flex items-center gap-1.5 text-sm ${done ? "text-success" : "text-text-secondary"}`}>
                {done && <CheckCircle2 size={14} />} {t(`multilevelExam.status${s.status}`)}
              </p>
              {!view!.finished && !done && (
                <Button onClick={() => void open(s.type, s.status)} disabled={busy || (s.status !== "OPEN" && !s.can_start)} variant={s.status === "OPEN" ? "primary" : "secondary"}>
                  <PlayCircle size={15} /> {s.status === "OPEN" ? t("multilevelExam.openSection") : t("multilevelExam.startSection")}
                </Button>
              )}
              {!view!.finished && s.status === "NOT_STARTED" && anyOpen && <p className="text-xs text-text-muted">{t("multilevelExam.oneAtATime")}</p>}
            </div>
          );
        })}
      </div>

      {view && (view.finished ? (
        <Link href={resultHref}><Button fullWidth>{t("multilevelExam.viewResult")}</Button></Link>
      ) : (
        <Button variant="secondary" fullWidth onClick={() => setConfirmFinish(true)} disabled={busy} data-testid="finish-exam">
          {t("multilevelExam.finishExam")}
        </Button>
      ))}

      <VizuMultilevelFinishConfirmDialog
        open={confirmFinish}
        onCancel={() => setConfirmFinish(false)}
        onConfirm={() => void finish()}
        isSubmitting={busy}
        title={t("multilevelExam.finishExam")}
        body={t("multilevelExam.confirmFinish")}
        confirmLabel={t("multilevelExam.finishExam")}
      />
    </div>
  );
}
