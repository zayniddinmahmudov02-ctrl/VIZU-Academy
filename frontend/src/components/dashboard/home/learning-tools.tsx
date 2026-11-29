"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import { ArrowRight, Gauge } from "lucide-react";

import BattleBanner from "@/components/dashboard/home/battle-banner";
import { dashboardTile, tileCta, tileHead, tileIcon, tileText, tileTitle } from "@/components/dashboard/home/tile";
import { buttonVariants } from "@/components/ui/button";
import { cardEntrance, staggerContainer } from "@/lib/motion";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

const tools = [
  {
    titleKey: "dashboard.vizuMultilevelTitle",
    subtitleKey: "dashboard.vizuMultilevelSubtitle",
    ariaKey: "dashboard.vizuMultilevelAria",
    ctaKey: "dashboard.vizuMultilevelCta",
    href: "/vizu-multilevel",
    icon: Gauge,
  },
  // Wörterbuch (Lug'at) is a quick button under the Werbung banner — one link, no duplicate here
];

export default function LearningTools() {
  const { t } = useTranslation();

  return (
    <section aria-labelledby="learning-tools-title" data-testid="dashboard-learning-tools" className="@container">
      <h2 id="learning-tools-title" className="mb-2 text-base font-bold leading-tight text-text-primary desk-short:mb-1 3xl:mb-3 3xl:text-2xl">
        {t("dashboard.learningTools")}
      </h2>

      {/* Battle gets the wider half: side by side from 640 px of room, one under the other below it */}
      <motion.div
        variants={staggerContainer}
        initial="hidden"
        animate="show"
        className="grid grid-cols-1 gap-3 @min-[640px]:grid-cols-[minmax(0,3fr)_minmax(0,2fr)] 3xl:gap-5 wide-tall:min-h-[22vh]"
      >
        <motion.div variants={cardEntrance} className="h-full min-w-0">
          <BattleBanner />
        </motion.div>

        {tools.map((tool) => {
          const Icon = tool.icon;

          return (
            <motion.div key={tool.href} variants={cardEntrance} className="h-full min-w-0">
              <Link href={tool.href} prefetch={false} aria-label={t(tool.ariaKey)} className={dashboardTile}>
                <div className={tileHead}>
                  <span className={`${tileIcon} bg-violet-500/10 text-violet-700 dark:text-violet-300`}>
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
