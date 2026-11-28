"use client";

import { useState } from "react";
import { GraduationCap } from "lucide-react";

import LmsSkeleton from "@/components/lms/lms-skeleton";
import PageHeader from "@/components/dashboard/page-header";
import LmsErrorCard from "@/components/lms/lms-error-card";
import LmsLevelCard from "@/components/lms/lms-level-card";
import { useLmsLevels } from "@/features/lms/hooks/use-lms";
import { isMyCourse } from "@/features/lms/level-status";
import { useTranslation } from "@/lib/i18n/use-translation";

/** VIZU LMS — the five CEFR levels with the student's progress; "Mening kurslarim" = the levels already open to the student. Every count
 * (lessons per level, available, completed) comes from GET /lms/levels. */
export default function KursePageClient() {
  const { t } = useTranslation();
  const { data, isLoading, error, refetch } = useLmsLevels();
  const [tab, setTab] = useState<"all" | "mine">("all");
  const mine = data?.levels.filter(isMyCourse) ?? [];
  const shown = tab === "mine" ? mine : data?.levels ?? [];

  return (
    <div className="space-y-8">
      <PageHeader
        icon={GraduationCap}
        titleKey="lms.levelsTitle"
        subtitleKey="lms.levelsSubtitle"
        subtitleVars={{ count: data?.total_lessons_target ?? "…" }}
        gradient="from-accent-blue to-purple-600"
      />

      {isLoading && <LmsSkeleton variant="grid" />}
      {error ? <LmsErrorCard error={error} onRetry={() => refetch()} /> : null}

      {data && (
        <>
          <div role="tablist" className="inline-flex gap-1 rounded-full bg-surface-card p-1 ring-1 ring-surface-border">
            {(["all", "mine"] as const).map((key) => (
              <button key={key} type="button" role="tab" aria-selected={tab === key} onClick={() => setTab(key)} data-testid={`courses-tab-${key}`}
                      className={`rounded-full px-4 py-2 text-sm font-semibold ${tab === key ? "bg-accent-blue text-white" : "text-text-secondary hover:text-accent-blue"}`}>
                {t(key === "all" ? "lms.allCourses" : "lms.myCourses")}{key === "mine" ? ` (${mine.length})` : ""}
              </button>
            ))}
          </div>

          {tab === "mine" && mine.length === 0 ? (
            <p className="rounded-card bg-surface-card p-6 text-center text-sm text-text-secondary ring-1 ring-surface-border" data-testid="courses-mine-empty">
              {t("lms.myCoursesEmpty")}
            </p>
          ) : (
            <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3" data-testid="lms-levels">
              {shown.map((level) => (
                <LmsLevelCard key={level.level} level={level} />
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}
