"use client";

import { Suspense } from "react";
import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { Mic, PenLine } from "lucide-react";

import { EmptyState, ErrorState, Loading, Panel, TeacherPageTitle } from "@/components/teacher/teacher-ui";
import AttemptsList from "@/features/teacher/exams/components/attempts-list";
import ExamTypeCard from "@/features/teacher/exams/components/exam-type-card";
import { useExamOverview } from "@/features/teacher/exams/hooks";
import { useTranslation } from "@/lib/i18n/use-translation";

/** Prüfungen / Imtihonlar: every exam type that exists (read from the database, none invented) with its counts, and the attempts of the chosen type.
 *  The exam type lives in the address (?exam=…), so a profile's "back" and a reload return to the same list. */
function ExamsContent() {
  const { t } = useTranslation();
  const router = useRouter();
  const pathname = usePathname();
  const wanted = useSearchParams().get("exam");
  const overview = useExamOverview();
  const types = overview.data?.exam_types ?? [];
  // no ?exam=: the first type that has attempts waiting for an evaluation, else the first one with attempts, else the first
  const selected = types.find((x) => x.key === wanted) ?? types.find((x) => x.awaiting > 0) ?? types.find((x) => x.attempts > 0) ?? types[0];

  const select = (key: string) => router.replace(`${pathname}?exam=${encodeURIComponent(key)}`, { scroll: false });
  const links = [
    { href: "/teacher/schreiben", label: t("tpanel.examWriting"), icon: PenLine, testId: "exam-writing" },
    { href: "/teacher/sprechen", label: t("tpanel.examSpeaking"), icon: Mic, testId: "exam-speaking" },
  ];

  return (
    <div data-testid="teacher-pruefungen">
      <TeacherPageTitle title={t("tpanel.examsTitle")} subtitle={overview.data?.scope === "ALL" ? t("texam.subtitleAdmin") : t("texam.subtitle")} />

      {overview.isLoading && <Loading />}
      {overview.isError && <ErrorState onRetry={() => overview.refetch()} />}
      {overview.data && types.length === 0 && <EmptyState text={t("texam.noExamTypes")} testId="exam-types-empty" />}

      {overview.data && types.length > 0 && (
        <>
          <p className="mb-4 text-xs text-text-muted" data-testid="exam-scope">{overview.data.scope === "ALL" ? t("texam.scopeAll") : t("texam.scopeTeacher")}</p>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3" data-testid="exam-type-grid">
            {types.map((type) => <ExamTypeCard key={type.key} type={type} active={type.key === selected?.key} onSelect={() => select(type.key)} />)}
          </div>
          {selected && (
            <section className="mt-6" aria-labelledby="exam-attempts-title">
              <h2 id="exam-attempts-title" className="mb-3 text-lg font-bold text-text-primary">{selected.name}</h2>
              <AttemptsList key={selected.key} examKey={selected.key} />
            </section>
          )}
        </>
      )}

      <Panel title={t("texam.legacyTitle")} className="mt-6">
        <p className="mb-3 text-sm text-text-secondary">{t("texam.legacyHint")}</p>
        <div className="flex flex-wrap gap-2">
          {links.map(({ href, label, icon: Icon, testId }) => (
            <Link key={href} href={href} data-testid={testId} className="inline-flex min-h-10 items-center gap-2 rounded-xl bg-surface-hover px-4 py-2 text-sm font-semibold text-text-primary ring-1 ring-surface-border transition hover:bg-surface-card">
              <Icon size={16} className="text-accent-blue" /> {label}
            </Link>
          ))}
        </div>
      </Panel>
    </div>
  );
}

export default function TeacherExamsPage() {
  return (
    <Suspense fallback={<Loading />}>
      <ExamsContent />
    </Suspense>
  );
}
