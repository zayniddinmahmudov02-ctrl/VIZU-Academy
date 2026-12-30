"use client";

import { BookOpen, GraduationCap, Users } from "lucide-react";

import BrandenburgGate from "@/components/auth/brandenburg-gate";
import { useTranslation } from "@/lib/i18n/use-translation";

import VizuPenguin, { type PenguinItem } from "./vizu-penguin";

const FEATURES = [
  { icon: GraduationCap, labelKey: "auth.featureCourses" },
  { icon: BookOpen, labelKey: "auth.featureLessons" },
  { icon: Users, labelKey: "auth.featureLearners" },
];

/** The frame of the sign-in pages: an orange panel with the penguin (above the form on a phone, beside it on a computer) and the white card. */
export default function AuthShell({ holding, children }: { holding: PenguinItem; children: React.ReactNode }) {
  const { t } = useTranslation();

  return (
    <div className="mx-auto grid w-full max-w-md overflow-hidden rounded-[28px] bg-surface-card shadow-[var(--shadow-lg)] ring-1 ring-surface-border lg:max-w-5xl lg:grid-cols-[1.05fr_1fr]">
      <aside className="relative flex flex-col items-center overflow-hidden bg-gradient-to-br from-[#f36b0a] to-[#b93a0b] px-6 pt-5 text-center text-white lg:justify-between lg:px-10 lg:pb-8 lg:pt-10">
        <div aria-hidden="true" className="pointer-events-none absolute -right-16 -top-16 h-56 w-56 rounded-full bg-white/15 blur-2xl" />
        <div aria-hidden="true" className="pointer-events-none absolute -bottom-20 -left-16 h-56 w-56 rounded-full bg-[#ffc400]/25 blur-3xl" />
        <BrandenburgGate className="pointer-events-none absolute bottom-0 left-1/2 h-[140px] w-[420px] -translate-x-1/2 text-white/15" />

        <p className="relative text-lg font-extrabold leading-snug tracking-tight lg:text-3xl lg:leading-tight">
          {t("auth.heroTitleLine1")} <br className="hidden lg:block" />
          {t("auth.heroTitleLine2")}
        </p>

        <VizuPenguin holding={holding} className="relative mt-2 h-40 w-auto motion-safe:animate-[auth-float_5s_ease-in-out_infinite] sm:h-48 lg:mt-6 lg:h-[19rem]" />

        <ul className="relative mt-4 hidden w-full gap-2 lg:grid">
          {FEATURES.map(({ icon: Icon, labelKey }) => (
            <li key={labelKey} className="flex items-center gap-3 rounded-2xl bg-white/15 px-4 py-2.5 backdrop-blur-md">
              <Icon size={18} aria-hidden="true" />
              <span className="text-sm font-semibold">{t(labelKey)}</span>
            </li>
          ))}
        </ul>
      </aside>

      <div className="relative p-6 sm:p-9">{children}</div>
    </div>
  );
}
