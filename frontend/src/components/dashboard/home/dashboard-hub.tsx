"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { ArrowRight } from "lucide-react";

import HubArt, { type HubArtId } from "@/components/dashboard/home/hub-art";
import { dashboardTile, tileCta, tileText, tileTitle } from "@/components/dashboard/home/tile";
import { buttonVariants } from "@/components/ui/button";
import ProgressBar from "@/components/ui/progress-bar";
import { aiTeacherKeys, getAiUsage } from "@/features/ai-teacher/services/ai-teacher-service";
import { useLmsLevels } from "@/features/lms/hooks/use-lms";
import { usePlayBuild } from "@/features/mobile-app/hooks/use-play-build";
import { isPlayHiddenPath } from "@/features/mobile-app/utils/play-build";
import { getQuestionUsage, questionKeys } from "@/features/teacher-questions/services/teacher-questions-service";
import { cardEntrance, staggerContainer } from "@/lib/motion";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

// Every entry of the student panel is one card of the SAME size (owner 2026-12-23): a small animated picture (hub-art.tsx), title, one line
// of text and the button. The A1–C1 levels live on /kurse. The cards stay white; colour sits on the picture and the button.
// `ink` repeats the button hover for the whole card (the button is a part of the card link). AI Teacher and Ask-the-teacher show today's
// used/limit from the server under the text.
const CARDS = [
  { id: "courses", href: "/kurse", title: "hub.coursesTitle", desc: "hub.coursesDesc", cta: "hub.open", variant: "primary",
    tint: "from-blue-500/25 to-sky-400/10", ink: "group-hover:bg-brand-700" },
  { id: "online-courses", href: "/online-kurse", title: "hub.onlineTitle", desc: "hub.onlineDesc", cta: "hub.open", variant: "primary",
    tint: "from-indigo-500/25 to-blue-400/10", ink: "group-hover:bg-brand-700" },
  // E-books took the place of "Mein Lehrer/in" (owner 2026-12-23; the teacher marketplace stays in the sidebar)
  { id: "ebooks", href: "/e-books", title: "hub.ebooksTitle", desc: "hub.ebooksDesc", cta: "hub.open", variant: "gold",
    tint: "from-amber-400/30 to-orange-300/10", ink: "group-hover:bg-[#e2c35a]" },
  { id: "dictionary", href: "/woerterbuch", title: "hub.dictTitle", desc: "hub.dictDesc", cta: "hub.open", variant: "navy",
    tint: "from-slate-500/25 to-slate-400/10", ink: "group-hover:bg-[#1b2a52] dark:group-hover:bg-[#2c437a]" },
  { id: "media", href: "/medien", title: "hub.mediaTitle", desc: "hub.mediaDesc", cta: "hub.open", variant: "purple",
    tint: "from-purple-500/25 to-violet-400/10", ink: "group-hover:bg-violet-700" },
  { id: "prep", href: "/vorbereitung", title: "hub.prepTitle", desc: "hub.prepDesc", cta: "hub.open", variant: "navy",
    tint: "from-slate-600/25 to-sky-400/10", ink: "group-hover:bg-[#1b2a52] dark:group-hover:bg-[#2c437a]" },
  { id: "ai-teacher", href: "/ai-teacher", title: "hub.aiTitle", desc: "hub.aiDesc", cta: "hub.open", variant: "gold",
    tint: "from-amber-400/30 to-yellow-300/10", ink: "group-hover:bg-[#e2c35a]", usage: "ai" },
  { id: "ask-teacher", href: "/ustozga-savol", title: "hub.askTitle", desc: "hub.askDesc", cta: "hub.open", variant: "success",
    tint: "from-emerald-500/25 to-teal-400/10", ink: "group-hover:bg-emerald-400", usage: "ask" },
  { id: "games", href: "/spiele", title: "hub.gamesTitle", desc: "hub.gamesDesc", cta: "hub.gamesCta", variant: "gold", aria: "hub.gamesTitle",
    tint: "from-orange-400/30 to-amber-300/10", ink: "group-hover:bg-[#e2c35a]" },
  { id: "multilevel", href: "/vizu-multilevel", title: "hub.levelTitle", desc: "hub.levelDesc", cta: "hub.levelCta", variant: "purple", aria: "dashboard.vizuMultilevelAria",
    tint: "from-violet-500/25 to-emerald-400/10", ink: "group-hover:bg-violet-700" },
  { id: "medals", href: "/achievements", title: "hub.medalsTitle", desc: "hub.medalsDesc", cta: "hub.open", variant: "gold",
    tint: "from-yellow-400/30 to-amber-300/10", ink: "group-hover:bg-[#e2c35a]" },
  { id: "purchase", href: "/purchases", title: "hub.buyTitle", desc: "hub.buyDesc", cta: "hub.open", variant: "success",
    tint: "from-emerald-500/25 to-lime-400/10", ink: "group-hover:bg-emerald-400" },
] as const;

type Card = (typeof CARDS)[number];

/** "12/50 · 38 left" — used / daily limit and what is left; empty until the server has answered (or when the call fails). */
function useUsageLine(kind: "ai" | "ask" | undefined): string | null {
  const { t } = useTranslation();
  const ai = useQuery({ queryKey: aiTeacherKeys.usage, queryFn: getAiUsage, enabled: kind === "ai", staleTime: 30_000, retry: false });
  const ask = useQuery({ queryKey: questionKeys.usage, queryFn: getQuestionUsage, enabled: kind === "ask", staleTime: 30_000, retry: false });
  const data = kind === "ai" ? ai.data : kind === "ask" ? ask.data : undefined;
  if (!data) return null;
  return `${data.used}/${data.limit} · ${t("hub.left", { n: data.remaining })}`;
}

function HubCard({ card, courses }: { card: Card; courses: { done: number; total: number; percent: number } }) {
  const { t } = useTranslation();
  const usage = useUsageLine("usage" in card ? card.usage : undefined);
  return (
    <Link href={card.href} prefetch={false} data-testid="hub-card" data-card={card.id} aria-label={"aria" in card ? t(card.aria) : undefined}
      className={`${dashboardTile} wide-tall:min-h-[20vh]`}>
      <HubArt id={card.id as HubArtId} tint={card.tint} />
      <h3 className={`${tileTitle} mt-3 min-w-0`}>{t(card.title)}</h3>
      <p className={`${tileText} mt-1`}>{t(card.desc)}</p>
      {card.id === "courses" && courses.total > 0 && (
        <div className="mt-2" data-testid="hub-courses-progress">
          <ProgressBar value={courses.percent} trackClassName="h-1.5" indicatorClassName="bg-accent-blue bg-none" />
          <p className="mt-1 text-[11px] leading-tight text-text-secondary 3xl:text-sm">{t("hub.coursesProgress", { done: courses.done, total: courses.total })}</p>
        </div>
      )}
      {usage && <p className="mt-2 text-[11px] font-semibold leading-tight text-text-secondary 3xl:text-sm" data-testid="quick-usage">{usage}</p>}
      <span className={tileCta}>
        <span data-ui="button" className={cn(buttonVariants({ variant: card.variant, fullWidth: true }), card.ink, "group-hover:shadow-md")}>
          {t(card.cta)}
          <ArrowRight size={15} aria-hidden="true" className="group-hover:translate-x-[3px] motion-reduce:transition-none" />
        </span>
      </span>
    </Link>
  );
}

export default function DashboardHub() {
  const { t } = useTranslation();
  const { data } = useLmsLevels();
  const play = usePlayBuild();
  const cards = play ? CARDS.filter((c) => !isPlayHiddenPath(c.href)) : CARDS; // Google Play build: no purchase card
  const done = data?.levels.reduce((n, l) => n + l.lessons_completed, 0) ?? 0;
  const total = data?.levels.reduce((n, l) => n + l.lessons_published, 0) ?? 0;
  const courses = { done, total, percent: total ? Math.round((100 * done) / total) : 0 };

  return (
    // columns follow the width the section really has: 1 -> 2 -> 3 -> 4 -> six per row on a wide screen (12 cards = whole rows each time)
    <section aria-label={t("hub.mainNav")} data-testid="dashboard-hub" className="@container">
      <motion.div variants={staggerContainer} initial="hidden" animate="show"
        className="grid auto-rows-fr grid-cols-1 gap-3 @min-[320px]:grid-cols-2 @min-[620px]:grid-cols-3 @min-[900px]:grid-cols-4 @min-[1400px]:grid-cols-6 3xl:gap-5">
        {cards.map((card) => (
          <motion.div key={card.id} variants={cardEntrance} className="h-full min-w-0">
            <HubCard card={card} courses={courses} />
          </motion.div>
        ))}
      </motion.div>
    </section>
  );
}
