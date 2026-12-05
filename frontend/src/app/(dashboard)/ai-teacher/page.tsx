"use client";

import { Bot } from "lucide-react";

import PageHeader from "@/components/dashboard/page-header";
import AiTeacherChat from "@/features/ai-teacher/components/ai-teacher-chat";

/** AI Teacher — German-language tutor (limit, scope and safety rules are enforced by the backend). */
export default function AiTeacherPage() {
  return (
    <div className="space-y-6">
      <PageHeader icon={Bot} titleKey="aiTeacher.title" subtitleKey="aiTeacher.subtitle" gradient="from-accent-blue to-indigo-500" />
      <AiTeacherChat />
    </div>
  );
}
