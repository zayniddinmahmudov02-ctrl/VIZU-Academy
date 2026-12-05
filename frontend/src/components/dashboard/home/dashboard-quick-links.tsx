"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { BookText, Bot, MessageCircleQuestion, MonitorPlay, UserRoundSearch } from "lucide-react";

import { buttonInk, buttonVariants } from "@/components/ui/button";
import { aiTeacherKeys, getAiUsage } from "@/features/ai-teacher/services/ai-teacher-service";
import { getQuestionUsage, questionKeys } from "@/features/teacher-questions/services/teacher-questions-service";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

// Quick buttons Mein Lehrer/in, Online Kurslar and Lug'at: directly under the Werbung banner (owner 2026-11-29; before they sat in
// the welcome header). One row of three; beside the banner as a column on very wide screens.
const QUICK = [
  { id: "my-teacher", href: "/my-teacher", icon: UserRoundSearch, title: "hub.teacherTitle", desc: "hub.teacherDesc", variant: "purple" },
  { id: "online-courses", href: "/online-kurse", icon: MonitorPlay, title: "hub.onlineTitle", desc: "hub.onlineDesc", variant: "primary" },
  { id: "dictionary", href: "/woerterbuch", icon: BookText, title: "hub.dictTitle", desc: "hub.dictDesc", variant: "navy" },
  // AI Teacher and Ustozga Savol (2026-12-05): the same 44 px button, a second small line shows today's used/limit from the server
  { id: "ai-teacher", href: "/ai-teacher", icon: Bot, title: "aiTeacher.cardTitle", desc: "aiTeacher.subtitle", variant: "gold", usage: "ai" },
  { id: "ask-teacher", href: "/ustozga-savol", icon: MessageCircleQuestion, title: "askTeacher.cardTitle", desc: "askTeacher.subtitle", variant: "success", usage: "ask" },
] as const;

/** "12/50 · 38" — used / daily limit and the questions left; empty until the server has answered (or when the call fails). */
function useUsageLine(kind: "ai" | "ask" | undefined): string | null {
  const { t } = useTranslation();
  const ai = useQuery({ queryKey: aiTeacherKeys.usage, queryFn: getAiUsage, enabled: kind === "ai", staleTime: 30_000, retry: false });
  const ask = useQuery({ queryKey: questionKeys.usage, queryFn: getQuestionUsage, enabled: kind === "ask", staleTime: 30_000, retry: false });
  const data = kind === "ai" ? ai.data : kind === "ask" ? ask.data : undefined;
  if (!data) return null;
  return `${data.used}/${data.limit} · ${t(kind === "ai" ? "aiTeacher.remaining" : "askTeacher.remaining", { n: data.remaining })}`;
}

function QuickLink({ item }: { item: (typeof QUICK)[number] }) {
  const { t } = useTranslation();
  const { id, href, icon: Icon, title, desc, variant } = item;
  const usage = useUsageLine("usage" in item ? item.usage : undefined);
  return (
    <Link href={href} prefetch={false} title={t(desc)} data-testid="quick-link" data-link={id}
          className={cn(buttonVariants({ variant }), "group h-auto min-h-[44px] min-w-0 whitespace-normal px-1.5 py-1.5 hover:shadow-md max-[359px]:last:col-span-2 sm:px-3")}>
      <span className={`inline-flex min-w-0 items-center justify-center gap-1.5 text-center text-xs font-bold leading-tight sm:gap-2 sm:text-sm 3xl:text-lg ${buttonInk[variant]}`}>
        <Icon size={18} aria-hidden="true" className="shrink-0 min-[360px]:max-[479px]:hidden motion-safe:group-hover:translate-x-0.5" />
        <span className="flex min-w-0 flex-col items-center 3xl:flex-row 3xl:gap-3">
          <span className="min-w-0 break-words">{t(title)}</span>
          {usage && <span className="text-[10px] font-semibold leading-tight opacity-80 sm:text-[11px] 3xl:text-sm" data-testid="quick-usage">{usage}</span>}
        </span>
      </span>
    </Link>
  );
}

export default function DashboardQuickLinks() {
  const { t } = useTranslation();

  return (
    <nav aria-label={t("hub.quickNav")} data-testid="dashboard-quick-links"
         // the narrowest phones: two beside each other, the rest below, so that no word has to break
         className="grid grid-cols-2 gap-2 min-[360px]:grid-cols-3 sm:grid-cols-5 sm:gap-3 3xl:grid-cols-1 3xl:content-between">
      {QUICK.map((item) => <QuickLink key={item.id} item={item} />)}
    </nav>
  );
}
