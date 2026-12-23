"use client";

import { useState } from "react";
import { Bot, MessageSquare, Mic } from "lucide-react";

import PageHeader from "@/components/dashboard/page-header";
import AiTeacherChat from "@/features/ai-teacher/components/ai-teacher-chat";
import AiTeacherVoiceChat from "@/features/ai-teacher/components/ai-teacher-voice-chat";
import { useTranslation } from "@/lib/i18n/use-translation";

type Tab = "text" | "voice";

/** AI Teacher: two panels with a switch on top: the typed chat (50 questions a day) and the VIZU-Teacher voice chat (20 minutes a day). Limits, scope and safety are enforced by the backend. */
export default function AiTeacherPage() {
  const { t } = useTranslation();
  const [tab, setTab] = useState<Tab>("text");
  const tabs: { id: Tab; icon: typeof Bot; label: string }[] = [
    { id: "text", icon: MessageSquare, label: t("aiTeacher.voiceChat.tabText") },
    { id: "voice", icon: Mic, label: t("aiTeacher.voiceChat.tabVoice") },
  ];
  return (
    <div className="space-y-5">
      {tab === "text" && <PageHeader icon={Bot} titleKey="aiTeacher.title" subtitleKey="aiTeacher.subtitle" gradient="from-accent-blue to-indigo-500" />}
      <div role="tablist" aria-label={t("aiTeacher.voiceChat.tabsAria")} className="mx-auto flex w-full max-w-md gap-1 rounded-2xl bg-surface-card p-1 ring-1 ring-surface-border" data-testid="ai-teacher-tabs">
        {tabs.map(({ id, icon: Icon, label }) => (
          <button key={id} type="button" role="tab" id={`ai-tab-${id}`} aria-selected={tab === id} aria-controls={`ai-panel-${id}`} data-testid={`ai-tab-${id}`}
            onClick={() => setTab(id)}
            className={`flex min-h-11 flex-1 items-center justify-center gap-2 rounded-xl px-3 text-sm font-bold transition ${tab === id ? "bg-accent-blue text-white shadow" : "text-text-secondary hover:bg-surface-hover"}`}>
            <Icon size={16} />
            {label}
          </button>
        ))}
      </div>
      <div role="tabpanel" id={`ai-panel-${tab}`} aria-labelledby={`ai-tab-${tab}`}>
        {tab === "text" ? <AiTeacherChat /> : <AiTeacherVoiceChat onOpenText={() => setTab("text")} />}
      </div>
    </div>
  );
}
