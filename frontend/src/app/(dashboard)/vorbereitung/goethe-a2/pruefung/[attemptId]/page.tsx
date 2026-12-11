"use client";

import { useParams } from "next/navigation";

import ExamOverview from "@/features/vorbereitung/components/multilevel/exam-overview";
import GoetheA2Footer from "@/features/vorbereitung/components/goethe-a2-footer";
import { inGoetheA2Order } from "@/features/vorbereitung/lib/goethe-a2";
import { useTranslation } from "@/lib/i18n/use-translation";

export default function GoetheA2ExamPage() {
  const { attemptId } = useParams<{ attemptId: string }>();
  const { t } = useTranslation();
  return (
    <>
      <ExamOverview attemptId={attemptId} basePath="/vorbereitung/goethe-a2" brand="VIZU · Goethe A2 Modelltest" backLabel={t("goetheA2.back")}
        historyKey="goethe-a2-history" sortSections={inGoetheA2Order} />
      <div className="mx-auto max-w-3xl"><GoetheA2Footer /></div>
    </>
  );
}
