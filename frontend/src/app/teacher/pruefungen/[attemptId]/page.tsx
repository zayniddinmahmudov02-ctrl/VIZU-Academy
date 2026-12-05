"use client";

import { Suspense } from "react";
import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";
import { ArrowLeft } from "lucide-react";

import { EmptyState, ErrorState, Loading, TeacherPageTitle } from "@/components/teacher/teacher-ui";
import AttemptProfile from "@/features/teacher/exams/components/attempt-profile";
import ExamStatusBadge from "@/features/teacher/exams/components/exam-status-badge";
import { useExamAttempt } from "@/features/teacher/exams/hooks";
import { useTranslation } from "@/lib/i18n/use-translation";

/** "Profil öffnen": the full profile of one exam attempt — the student, the exam, the total and the four sections with every Teil. */
function AttemptContent() {
  const { attemptId } = useParams<{ attemptId: string }>();
  const examKey = useSearchParams().get("exam");
  const { t } = useTranslation();
  const { data, isLoading, isError, error, refetch } = useExamAttempt(attemptId);
  const notFound = (error as { response?: { status?: number } } | null)?.response?.status === 404;
  const back = examKey ? `/teacher/pruefungen?exam=${encodeURIComponent(examKey)}` : "/teacher/pruefungen";

  return (
    <div data-testid="teacher-exam-attempt">
      <Link href={back} className="mb-4 inline-flex items-center gap-1.5 text-sm font-medium text-text-secondary hover:text-accent-blue" data-testid="exam-back">
        <ArrowLeft size={16} /> {t("texam.back")}
      </Link>
      {isLoading && <Loading />}
      {isError && (notFound ? <EmptyState text={t("texam.notFound")} testId="exam-attempt-not-found" /> : <ErrorState onRetry={() => refetch()} />)}
      {data && (
        <>
          <TeacherPageTitle
            title={data.student.name}
            subtitle={`${t("texam.profileTitle")} · ${data.exam.name} · ${t("texam.attemptNo", { n: data.attempt.number })}`}
            actions={<ExamStatusBadge status={data.attempt.status} className="text-sm" />}
          />
          <AttemptProfile data={data} />
        </>
      )}
    </div>
  );
}

export default function TeacherExamAttemptPage() {
  return (
    <Suspense fallback={<Loading />}>
      <AttemptContent />
    </Suspense>
  );
}
