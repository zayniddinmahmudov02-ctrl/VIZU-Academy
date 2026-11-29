"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import { ArrowRight, Award, GraduationCap, Layers, Library, Tag } from "lucide-react";

import { dashboardTile, tileAction, tileIcon } from "@/components/dashboard/home/tile";
import ProgressBar from "@/components/ui/progress-bar";
import { useLmsLevels } from "@/features/lms/hooks/use-lms";
import { cardEntrance, staggerContainer } from "@/lib/motion";
import { useTranslation } from "@/lib/i18n/use-translation";

// The five main entries of the student panel. One card each — the A1–C1 levels are no longer five separate buttons here:
// "A1–C1 Kurse" opens the course overview (/kurse) where every level has its own card and status. Mein Lehrer/in, Online Kurslar and
// Lug'at are quick buttons under the Werbung banner (dashboard-quick-links.tsx); one row of five here keeps the Battle banner high up.
// colour only where it means something: blue = learning, gold = certificates, green = buying
const BLUE = "bg-accent-blue/10 text-accent-blue group-hover:bg-brand-600 group-hover:text-white";
const CARDS = [
  { id: "courses", href: "/kurse", icon: Layers, title: "hub.coursesTitle", desc: "hub.coursesDesc", tone: BLUE },
  { id: "media", href: "/medien", icon: Library, title: "hub.mediaTitle", desc: "hub.mediaDesc", tone: BLUE },
  { id: "prep", href: "/vorbereitung", icon: GraduationCap, title: "hub.prepTitle", desc: "hub.prepDesc", tone: BLUE },
  { id: "certificates", href: "/certificates", icon: Award, title: "hub.certTitle", desc: "hub.certDesc", tone: "bg-accent-gold-soft text-gold-700 dark:text-accent-gold" },
  { id: "purchase", href: "/angebote", icon: Tag, title: "hub.buyTitle", desc: "hub.buyDesc", tone: "bg-success/10 text-emerald-700 dark:text-success" },
] as const;

export default function DashboardHub() {
  const { t } = useTranslation();
  const { data } = useLmsLevels();
  const done = data?.levels.reduce((n, l) => n + l.lessons_completed, 0) ?? 0;
  const total = data?.levels.reduce((n, l) => n + l.lessons_published, 0) ?? 0;
  const percent = total ? Math.round((100 * done) / total) : 0;

  return (
    <section aria-label={t("hub.mainNav")} data-testid="dashboard-hub">
      <motion.div variants={staggerContainer} initial="hidden" animate="show" className="grid auto-rows-fr grid-cols-1 gap-3 sm:gap-4 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5">
        {CARDS.map(({ id, href, icon: Icon, title, desc, tone }, index) => (
          <motion.div key={id} variants={cardEntrance} className={`h-full min-w-0 ${index === CARDS.length - 1 ? "md:col-span-2 xl:col-span-1" : ""}`}>
            <Link href={href} prefetch={false} data-testid="hub-card" data-card={id} className={`${dashboardTile} min-h-[168px] md:min-h-[200px]`}>
              <div className={`${tileIcon} ${tone}`}>
                <Icon size={20} aria-hidden="true" />
              </div>
              <h3 className="mt-3 break-words text-base font-bold leading-snug text-text-primary">{t(title)}</h3>
              <p className="mt-1 text-sm leading-relaxed text-text-secondary">{t(desc)}</p>
              {id === "courses" && total > 0 && (
                <div className="mt-3" data-testid="hub-courses-progress">
                  <ProgressBar value={percent} trackClassName="h-1.5" indicatorClassName="bg-accent-blue bg-none" />
                  <p className="mt-1 text-xs text-text-secondary">{t("hub.coursesProgress", { done, total })}</p>
                </div>
              )}
              <span className={tileAction}>
                <span>{t("hub.open")}</span>
                <ArrowRight size={15} aria-hidden="true" className="shrink-0 transition-transform duration-200 group-hover:translate-x-1" />
              </span>
            </Link>
          </motion.div>
        ))}
      </motion.div>
    </section>
  );
}
