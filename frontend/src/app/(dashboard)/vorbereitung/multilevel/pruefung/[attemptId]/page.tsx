"use client";

import { useParams } from "next/navigation";

import ExamOverview from "@/features/vorbereitung/components/multilevel/exam-overview";
import { useTranslation } from "@/lib/i18n/use-translation";

export default function MultilevelExamPage() {
  const { attemptId } = useParams<{ attemptId: string }>();
  const { t } = useTranslation();
  return <ExamOverview attemptId={attemptId} basePath="/vorbereitung/multilevel" brand="VIZU MULTILEVEL MODELLTEST" backLabel={t("multilevelExam.back")}
    historyKey="multilevel-history" />;
}
