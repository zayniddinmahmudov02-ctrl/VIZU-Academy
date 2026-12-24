"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { GraduationCap, MonitorPlay } from "lucide-react";

import LmsSkeleton from "@/components/lms/lms-skeleton";
import PageHeader from "@/components/dashboard/page-header";
import LmsErrorCard from "@/components/lms/lms-error-card";
import WegMap from "@/components/weg/weg-map";
import { useLmsLevels } from "@/features/lms/hooks/use-lms";
import { Pill } from "@/features/teacher-market/components/ui";
import { getMyCourses } from "@/features/teacher-market/services/market-service";
import { useTranslation } from "@/lib/i18n/use-translation";
import { resolveMediaUrl } from "@/lib/media";

/** VIZU LMS — the lessons of A1–C1 open ONLY through the "Mein Weg nach Deutschland" map (owner 2026-12-24: the old level cards / "Mening
 * kurslarim" tabs are gone). Every count comes from GET /lms/levels. The student's online courses (bought, waiting for the payment check or
 * opened by the admin) are listed under the map. */
export default function KursePageClient() {
  const { t } = useTranslation();
  const { data, isLoading, error, refetch } = useLmsLevels();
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

      {data && online.length > 0 && (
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
    </div>
  );
}
