"use client";

import { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { GraduationCap, MonitorPlay } from "lucide-react";

import LmsSkeleton from "@/components/lms/lms-skeleton";
import PageHeader from "@/components/dashboard/page-header";
import LmsErrorCard from "@/components/lms/lms-error-card";
import LmsLevelCard from "@/components/lms/lms-level-card";
import WegMap from "@/components/weg/weg-map";
import { useLmsLevels } from "@/features/lms/hooks/use-lms";
import { isMyCourse } from "@/features/lms/level-status";
import { Pill } from "@/features/teacher-market/components/ui";
import { getMyCourses } from "@/features/teacher-market/services/market-service";
import { useTranslation } from "@/lib/i18n/use-translation";
import { resolveMediaUrl } from "@/lib/media";

/** VIZU LMS — the five CEFR levels with the student's progress; "Mening kurslarim" = the levels already open to the student. Every count
 * (lessons per level, available, completed) comes from GET /lms/levels. */
export default function KursePageClient() {
  const { t } = useTranslation();
  const { data, isLoading, error, refetch } = useLmsLevels();
  const [tab, setTab] = useState<"all" | "mine">("all");
  const mine = data?.levels.filter(isMyCourse) ?? [];
  const shown = tab === "mine" ? mine : data?.levels ?? [];
  // the student's online courses (bought, waiting for the payment check or opened by the admin) belong to "Mening kurslarim"
  const enrolled = useQuery({ queryKey: ["my-teacher-courses"], queryFn: getMyCourses });
  const online = enrolled.data?.filter((e) => ["ACTIVE", "COMPLETED", "PENDING_PAYMENT"].includes(e.status)) ?? [];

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

      {data && <WegMap levels={data.levels} />}

      {data && (
        <>
          <div role="tablist" className="inline-flex gap-1 rounded-full bg-surface-card p-1 ring-1 ring-surface-border">
            {(["all", "mine"] as const).map((key) => (
              <button key={key} type="button" role="tab" aria-selected={tab === key} onClick={() => setTab(key)} data-testid={`courses-tab-${key}`}
                      className={`rounded-full px-4 py-2 text-sm font-semibold ${tab === key ? "bg-accent-blue text-white" : "text-text-secondary hover:text-accent-blue"}`}>
                {t(key === "all" ? "lms.allCourses" : "lms.myCourses")}{key === "mine" ? ` (${mine.length + online.length})` : ""}
              </button>
            ))}
          </div>

          {tab === "mine" && mine.length === 0 && online.length === 0 ? (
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

          {tab === "mine" && online.length > 0 && (
            <section className="space-y-3" data-testid="my-online-courses">
              <h2 className="text-lg font-bold text-text-primary">{t("online.myOnline")}</h2>
              <ul className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
                {online.map((e) => (
                  <li key={e.id}>
                    <Link href={`/online-kurse/${e.course.id}`} data-testid="my-online-course"
                          className="flex h-full items-center gap-3 rounded-card bg-surface-card p-3 ring-1 ring-surface-border transition hover:ring-accent-blue">
                      {e.course.image_url
                        // eslint-disable-next-line @next/next/no-img-element -- our own file in /uploads
                        ? <img src={resolveMediaUrl(e.course.image_url)!} alt="" className="h-16 w-24 shrink-0 rounded-lg object-cover" />
                        : <span className="flex h-16 w-24 shrink-0 items-center justify-center rounded-lg bg-accent-blue/10 text-accent-blue"><MonitorPlay size={22} aria-hidden /></span>}
                      <span className="min-w-0 space-y-1">
                        <span className="block break-words text-sm font-bold text-text-primary">{e.course.title}</span>
                        <span className="block text-xs text-text-secondary">{e.course.level} · {e.course.teacher.name}</span>
                        <Pill tone={e.status === "PENDING_PAYMENT" ? "PENDING" : "APPROVED"} testId="my-online-status">{t(`market.enrollmentStatus_${e.status}`)}</Pill>
                      </span>
                    </Link>
                  </li>
                ))}
              </ul>
            </section>
          )}
        </>
      )}
    </div>
  );
}
