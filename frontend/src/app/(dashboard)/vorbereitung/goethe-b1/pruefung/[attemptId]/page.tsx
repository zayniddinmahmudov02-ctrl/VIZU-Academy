"use client";

import { useParams } from "next/navigation";

import ExamOverview from "@/features/vorbereitung/components/multilevel/exam-overview";
import GoetheB1Footer from "@/features/vorbereitung/components/goethe-b1-footer";
import { inGoetheB1Order } from "@/features/vorbereitung/lib/goethe-b1";
import { useTranslation } from "@/lib/i18n/use-translation";

export default function GoetheB1ExamPage() {
  const { attemptId } = useParams<{ attemptId: string }>();
  const { t } = useTranslation();
  return (
    <>
      <ExamOverview attemptId={attemptId} basePath="/vorbereitung/goethe-b1" brand="VIZU · Goethe B1 Modelltest" backLabel={t("goetheB1.back")}
        historyKey="goethe-b1-history" sortSections={inGoetheB1Order} />
      <div className="mx-auto max-w-3xl"><GoetheB1Footer /></div>
    </>
  );
}
