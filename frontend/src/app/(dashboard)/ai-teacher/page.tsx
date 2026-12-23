"use client";

import { useEffect, useRef, useState } from "react";
import { Bot, MessageSquare, Mic } from "lucide-react";

import PageHeader from "@/components/dashboard/page-header";
import AiTeacherChat from "@/features/ai-teacher/components/ai-teacher-chat";
import AiTeacherVoiceChat from "@/features/ai-teacher/components/ai-teacher-voice-chat";
import { useTranslation } from "@/lib/i18n/use-translation";

type Tab = "text" | "voice";

/** Distance from the viewport top where the switch pins itself: right under the sticky site header (12 px + 62 px + a gap). */
const PIN_TOP = 84;

/** AI Teacher: two panels with a switch on top: the typed chat (50 questions a day) and the VIZU-Teacher voice chat (20 minutes a day). Limits, scope and safety are enforced by the backend. */
export default function AiTeacherPage() {
  const { t } = useTranslation();
  const [tab, setTab] = useState<Tab>("text");
  // The dashboard's <main> is an overflow container, so CSS `sticky` cannot pin anything inside it: the switch is pinned by hand (fixed) once its slot scrolls under the header.
  const slot = useRef<HTMLDivElement>(null);
  const [pin, setPin] = useState<{ left: number; width: number } | null>(null);
  useEffect(() => {
    const update = () => {
      const rect = slot.current?.getBoundingClientRect();
      const next = rect && rect.top < PIN_TOP ? { left: rect.left, width: rect.width } : null;
      setPin((prev) => (next && prev && prev.left === next.left && prev.width === next.width ? prev : next));
    };
    update();
    window.addEventListener("scroll", update, { passive: true, capture: true });
    window.addEventListener("resize", update);
    return () => {
      window.removeEventListener("scroll", update, true);
      window.removeEventListener("resize", update);
    };
  }, []);
  const tabs: { id: Tab; icon: typeof Bot; label: string }[] = [
    { id: "text", icon: MessageSquare, label: t("aiTeacher.voiceChat.tabText") },
    { id: "voice", icon: Mic, label: t("aiTeacher.voiceChat.tabVoice") },
  ];
  return (
    <div className="space-y-5">
      {tab === "text" && <PageHeader icon={Bot} titleKey="aiTeacher.title" subtitleKey="aiTeacher.subtitle" gradient="from-accent-blue to-indigo-500" />}
      {/* stays visible while the chat scrolls (under the site header), so the voice chat is always one tap away */}
      <div ref={slot} className="h-[3.25rem]" data-testid="ai-teacher-tabs-bar">
      <div className={pin ? "fixed z-20" : ""} style={pin ? { top: PIN_TOP, left: pin.left, width: pin.width } : undefined}>
      <div role="tablist" aria-label={t("aiTeacher.voiceChat.tabsAria")} className="mx-auto flex w-full max-w-md gap-1 rounded-2xl bg-surface-card p-1 shadow-md ring-1 ring-surface-border" data-testid="ai-teacher-tabs">
        {tabs.map(({ id, icon: Icon, label }) => (
          <button key={id} type="button" role="tab" id={`ai-tab-${id}`} aria-selected={tab === id} aria-controls={`ai-panel-${id}`} data-testid={`ai-tab-${id}`}
            onClick={() => setTab(id)}
            className={`flex min-h-11 flex-1 items-center justify-center gap-2 rounded-xl px-3 text-sm font-bold transition ${tab === id ? "bg-accent-blue text-white shadow" : "text-text-secondary hover:bg-surface-hover"}`}>
            <Icon size={16} />
            {label}
          </button>
        ))}
      </div>
      </div>
      </div>
      <div role="tabpanel" id={`ai-panel-${tab}`} aria-labelledby={`ai-tab-${tab}`}>
        {tab === "text" ? <AiTeacherChat /> : <AiTeacherVoiceChat onOpenText={() => setTab("text")} />}
      </div>
    </div>
  );
}
