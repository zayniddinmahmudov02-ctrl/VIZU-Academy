"use client";

import { MessageCircleQuestion } from "lucide-react";

import PageHeader from "@/components/dashboard/page-header";
import AskTeacherPage from "@/features/teacher-questions/components/ask-teacher-page";

/** Ustozga Savol — ask a teacher (5 questions per day, counted by the backend). */
export default function UstozgaSavolPage() {
  return (
    <div className="space-y-6">
      <PageHeader icon={MessageCircleQuestion} titleKey="askTeacher.title" subtitleKey="askTeacher.subtitle" gradient="from-emerald-500 to-teal-500" />
      <AskTeacherPage />
    </div>
  );
}
