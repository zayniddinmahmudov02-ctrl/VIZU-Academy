"use client";

import { useParams } from "next/navigation";

import ExamOverview from "@/features/vorbereitung/components/multilevel/exam-overview";
import { inGoetheOrder } from "@/features/vorbereitung/lib/goethe-a1";
import { useTranslation } from "@/lib/i18n/use-translation";

export default function GoetheA1ExamPage() {
  const { attemptId } = useParams<{ attemptId: string }>();
  const { t } = useTranslation();
  return <ExamOverview attemptId={attemptId} basePath="/vorbereitung/goethe-a1" brand="VIZU · Goethe A1 Modelltest" backLabel={t("goetheA1.back")}
    historyKey="goethe-a1-history" sortSections={inGoetheOrder} />;
}
