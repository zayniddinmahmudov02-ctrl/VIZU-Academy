"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import { ArrowRight, Gamepad2, Gauge, MessagesSquare } from "lucide-react";

import { dashboardTile, tileCta, tileHead, tileIcon, tileText, tileTitle } from "@/components/dashboard/home/tile";
import { buttonVariants } from "@/components/ui/button";
import { cardEntrance, staggerContainer } from "@/lib/motion";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

const tools = [
  // 2026-12-06 (owner): the Battle banner and the "O'quv vositalari" heading are gone; the games hub (/spiele, Battle lives inside it) takes the slot
  {
    titleKey: "games.hubTitle",
    subtitleKey: "games.hubLead",
    ariaKey: "games.hubTitle",
    ctaKey: "games.play",
    href: "/spiele",
    icon: Gamepad2,
    tone: "bg-amber-500/10 text-amber-700 dark:text-amber-300",
    testId: "dashboard-games-tile",
  },
  {
    titleKey: "dashboard.vizuMultilevelTitle",
    subtitleKey: "dashboard.vizuMultilevelSubtitle",
    ariaKey: "dashboard.vizuMultilevelAria",
    ctaKey: "dashboard.vizuMultilevelCta",
    href: "/vizu-multilevel",
    icon: Gauge,
    tone: "bg-violet-500/10 text-violet-700 dark:text-violet-300",
    testId: "dashboard-multilevel-tile",
  },
  // 2026-12-09 (owner): VIZU-Dialogen = the AI voice conversations (/dialog)
  {
    titleKey: "dialog.hubTitle",
    subtitleKey: "dialog.hubLead",
    ariaKey: "dialog.hubAria",
    ctaKey: "dialog.open",
    href: "/dialog",
    icon: MessagesSquare,
    tone: "bg-emerald-500/10 text-emerald-700 dark:text-emerald-300",
    testId: "dashboard-dialog-tile",
  },
  // Wörterbuch (Lug'at) is a quick button under the Werbung banner — one link, no duplicate here
];

export default function LearningTools() {
  const { t } = useTranslation();

  return (
    <section aria-label={t("games.hubTitle")} data-testid="dashboard-learning-tools" className="@container">
      {/* side by side from 640 px of room, one under the other below it */}
      <motion.div
        variants={staggerContainer}
        initial="hidden"
        animate="show"
        className="grid grid-cols-1 gap-3 @min-[640px]:grid-cols-2 @min-[900px]:grid-cols-3 3xl:gap-5 wide-tall:min-h-[22vh]"
      >
        {tools.map((tool) => {
          const Icon = tool.icon;

          return (
            <motion.div key={tool.href} variants={cardEntrance} className="h-full min-w-0 @min-[640px]:last:odd:col-span-2 @min-[900px]:last:odd:col-span-1">
              <Link href={tool.href} prefetch={false} aria-label={t(tool.ariaKey)} className={dashboardTile} data-testid={tool.testId}>
                <div className={tileHead}>
                  <span className={`${tileIcon} ${tool.tone}`}>
                    <Icon aria-hidden="true" className="size-[20px] 3xl:size-[28px]" />
                  </span>
                  {/* hyphens-manual: only soft hyphens in the labels may break a word ("Zertifikats-prüfungen") */}
                  <h3 className={`${tileTitle} min-w-0`}>{t(tool.titleKey)}</h3>
                </div>
                <p className={tileText}>{t(tool.subtitleKey)}</p>

                <span className={tileCta}>
                  <span data-ui="button" className={cn(buttonVariants({ variant: "purple", fullWidth: true }), "group-hover:bg-violet-700 group-hover:shadow-md")}>
                    {t(tool.ctaKey)}
                    <ArrowRight size={15} aria-hidden="true" className="group-hover:translate-x-[3px] motion-reduce:transition-none" />
                  </span>
                </span>
              </Link>
            </motion.div>
          );
        })}
      </motion.div>
    </section>
  );
}
