"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import { ArrowRight, Award, GraduationCap, Layers, Library, ShoppingBag } from "lucide-react";

import { dashboardTile, tileCta, tileHead, tileIcon, tileText, tileTitle } from "@/components/dashboard/home/tile";
import { buttonVariants } from "@/components/ui/button";
import ProgressBar from "@/components/ui/progress-bar";
import { useLmsLevels } from "@/features/lms/hooks/use-lms";
import { cardEntrance, staggerContainer } from "@/lib/motion";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

// The five main entries of the student panel. One card each — the A1–C1 levels are no longer five separate buttons here:
// "A1–C1 Kurse" opens the course overview (/kurse) where every level has its own card and status. Mein Lehrer/in, Online Kurslar and
// Lug'at are quick buttons under the Werbung banner (dashboard-quick-links.tsx).
// The cards stay white; colour sits on the icon and the button: blue = courses, purple = media, navy = exams, gold = certificates,
// green = buying. `ink` repeats the button hover for the whole card (the button is a part of the card link).
const CARDS = [
  { id: "courses", href: "/kurse", icon: Layers, title: "hub.coursesTitle", desc: "hub.coursesDesc", variant: "primary",
    tone: "bg-accent-blue/10 text-accent-blue", ink: "group-hover:bg-brand-700" },
  { id: "media", href: "/medien", icon: Library, title: "hub.mediaTitle", desc: "hub.mediaDesc", variant: "purple",
    tone: "bg-violet-500/10 text-violet-700 dark:text-violet-300", ink: "group-hover:bg-violet-700" },
  { id: "prep", href: "/vorbereitung", icon: GraduationCap, title: "hub.prepTitle", desc: "hub.prepDesc", variant: "navy",
    tone: "bg-slate-900/[0.07] text-slate-900 dark:bg-white/10 dark:text-white", ink: "group-hover:bg-[#1b2a52] dark:group-hover:bg-[#2c437a]" },
  { id: "certificates", href: "/certificates", icon: Award, title: "hub.certTitle", desc: "hub.certDesc", variant: "gold",
    tone: "bg-accent-gold-soft text-gold-700 dark:text-accent-gold", ink: "group-hover:bg-[#e2c35a]" },
  { id: "purchase", href: "/purchases", icon: ShoppingBag, title: "hub.buyTitle", desc: "hub.buyDesc", variant: "success",
    tone: "bg-success/10 text-emerald-700 dark:text-success", ink: "group-hover:bg-emerald-400" },
] as const;

export default function DashboardHub() {
  const { t } = useTranslation();
  const { data } = useLmsLevels();
  const done = data?.levels.reduce((n, l) => n + l.lessons_completed, 0) ?? 0;
  const total = data?.levels.reduce((n, l) => n + l.lessons_published, 0) ?? 0;
  const percent = total ? Math.round((100 * done) / total) : 0;

  return (
    // columns follow the width the section really has: 1 → 2 → 3 (the last two wider) → one row of five
    <section aria-label={t("hub.mainNav")} data-testid="dashboard-hub" className="@container">
      <motion.div variants={staggerContainer} initial="hidden" animate="show"
        className="grid auto-rows-fr grid-cols-1 gap-3 @min-[320px]:grid-cols-2 @min-[620px]:grid-cols-6 @min-[900px]:grid-cols-5 3xl:gap-5">
        {CARDS.map(({ id, href, icon: Icon, title, desc, tone, variant, ink }, index) => (
          <motion.div key={id} variants={cardEntrance}
            className={cn("h-full min-w-0 @min-[900px]:col-span-1", index < 3 ? "@min-[620px]:col-span-2" : "@min-[620px]:col-span-3",
              index === CARDS.length - 1 && "@min-[320px]:col-span-2")}>
            <Link href={href} prefetch={false} data-testid="hub-card" data-card={id} className={`${dashboardTile} wide-tall:min-h-[20vh]`}>
              <div className={tileHead}>
                <span className={`${tileIcon} ${tone}`}>
                  <Icon aria-hidden="true" className="size-[20px] 3xl:size-[28px]" />
                </span>
                <h3 className={`${tileTitle} min-w-0`}>{t(title)}</h3>
              </div>
              <p className={tileText}>{t(desc)}</p>
              {id === "courses" && total > 0 && (
                <div className="mt-2" data-testid="hub-courses-progress">
                  <ProgressBar value={percent} trackClassName="h-1.5" indicatorClassName="bg-accent-blue bg-none" />
                  <p className="mt-1 text-[11px] leading-tight text-text-secondary 3xl:text-sm">{t("hub.coursesProgress", { done, total })}</p>
                </div>
              )}
              <span className={tileCta}>
                <span data-ui="button" className={cn(buttonVariants({ variant, fullWidth: true }), ink, "group-hover:shadow-md")}>
                  {t("hub.open")}
                  <ArrowRight size={15} aria-hidden="true" className="group-hover:translate-x-[3px] motion-reduce:transition-none" />
                </span>
              </span>
            </Link>
          </motion.div>
        ))}
      </motion.div>
    </section>
  );
}
