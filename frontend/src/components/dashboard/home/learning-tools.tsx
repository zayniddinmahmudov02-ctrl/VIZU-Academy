"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import { ArrowRight, Gauge } from "lucide-react";

import BattleBanner from "@/components/dashboard/home/battle-banner";
import { dashboardTile, tileAction, tileIcon } from "@/components/dashboard/home/tile";
import { cardEntrance, staggerContainer } from "@/lib/motion";
import { useTranslation } from "@/lib/i18n/use-translation";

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
    <section aria-labelledby="learning-tools-title" data-testid="dashboard-learning-tools">
      <h2 id="learning-tools-title" className="mb-3 text-base font-bold text-text-primary">
        {t("dashboard.learningTools")}
      </h2>

      <motion.div
        variants={staggerContainer}
        initial="hidden"
        animate="show"
        className="grid auto-rows-fr grid-cols-1 gap-3 sm:grid-cols-2 sm:gap-4"
      >
        <motion.div variants={cardEntrance} className="h-full min-w-0">
          <BattleBanner />
        </motion.div>

        {tools.map((tool) => {
          const Icon = tool.icon;

          return (
            <motion.div key={tool.href} variants={cardEntrance} className="h-full min-w-0">
              <Link href={tool.href} prefetch={false} aria-label={t(tool.ariaKey)} className={`${dashboardTile} min-h-[204px]`}>
                <div className={`${tileIcon} bg-accent-blue/10 text-accent-blue group-hover:bg-brand-600 group-hover:text-white`}>
                  <Icon size={20} aria-hidden="true" />
                </div>

                <div className="mt-3">
                  {/* hyphens-manual: only soft hyphens in the labels may break a word ("Zertifikats-prüfungen") */}
                  <h3 className="hyphens-manual break-words text-base font-bold leading-snug text-text-primary">
                    {t(tool.titleKey)}
                  </h3>
                  <p className="mt-1 text-sm leading-relaxed text-text-secondary">
                    {t(tool.subtitleKey)}
                  </p>
                </div>

                <span className={tileAction}>
                  <span>{t(tool.ctaKey)}</span>
                  <ArrowRight
                    size={15}
                    aria-hidden="true"
                    className="shrink-0 transition-transform duration-200 group-hover:translate-x-1"
                  />
                </span>
              </Link>
            </motion.div>
          );
        })}
      </motion.div>
    </section>
  );
}
