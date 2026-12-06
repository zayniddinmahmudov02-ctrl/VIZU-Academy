"use client";

/* eslint-disable @next/next/no-img-element -- course images are our own files in /uploads */
import { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { CalendarClock, Check, Clock3 } from "lucide-react";

import { getOnlineCourses } from "@/features/online-courses/services/online-service";
import type { OnlineCard } from "@/features/online-courses/types";
import { PaymentModal } from "@/features/teacher-market/components/course-dialog";
import { buttonPrimary, formatDate, formatPrice } from "@/features/teacher-market/components/ui";
import { useTranslation } from "@/lib/i18n/use-translation";
import { resolveMediaUrl } from "@/lib/media";
import { ErrorBox, ListSkeleton } from "./purchase-ui";

/** Online-Kurslar: the existing online courses (same endpoint and payment window as /online-kurse) as compact rows with the
 * enrollment status of the student. Enrollment, payment and access stay the online-courses module's. */
export default function OnlineCoursesList() {
  const { t, language } = useTranslation();
  const q = useQuery({ queryKey: ["online-courses"], queryFn: getOnlineCourses });
  const [payFor, setPayFor] = useState<string | null>(null);

  if (q.isLoading) return <ListSkeleton />;
  if (q.isError) return <ErrorBox onRetry={() => void q.refetch()} />;
  // finished / cancelled courses are not part of the sales section (they stay reachable from the student's own courses)
  const courses: OnlineCard[] = (q.data ?? []).filter((c) => c.status !== "ABGESCHLOSSEN" && c.status !== "ABGESAGT");

  return (
    <div className="mx-auto w-full max-w-5xl space-y-3" data-testid="purchase-online-list">
      {courses.length === 0 && <p className="rounded-card bg-surface-card p-6 text-center text-sm text-text-secondary ring-1 ring-surface-border" data-testid="purchase-online-empty">{t("online.empty")}</p>}
      {courses.map((c) => {
        const img = resolveMediaUrl(c.image_url);
        const enrollment = c.my_enrollment?.status;
        const enrolled = enrollment === "ACTIVE" || enrollment === "COMPLETED";
        const pendingPay = enrollment === "PENDING_PAYMENT";
        const schedule = [c.weekdays.join(", "), c.lesson_time].filter(Boolean).join(" · ");
        const href = `/online-kurse/${c.id}`;
        return (
          <article key={c.id} data-testid="purchase-online-row" data-state={enrolled ? "enrolled" : pendingPay ? "pending" : "available"}
            className="flex flex-wrap items-center gap-3 rounded-card bg-surface-card p-3 shadow-[var(--shadow-sm)] ring-1 ring-surface-border sm:flex-nowrap sm:gap-4 sm:p-4">
            <Link href={href} tabIndex={-1} aria-hidden="true"
              className="relative block aspect-video w-28 shrink-0 overflow-hidden rounded-xl bg-gradient-to-br from-brand-700/40 to-brand-900/60 sm:w-40">
              {img && <img src={img} alt="" className="absolute inset-0 h-full w-full object-cover" loading="lazy" />}
              <span className="absolute left-1.5 top-1.5 rounded-full bg-black/60 px-2 py-0.5 text-[11px] font-bold text-white">{c.level}</span>
            </Link>
            <div className="min-w-0 flex-1 basis-[45%]">
              <h2 className="break-words text-base font-bold text-text-primary"><Link href={href} className="hover:text-accent-blue">{c.title}</Link></h2>
              <p className="text-xs text-text-secondary">{t("buy.onlineTeacher")}: {c.teacher.name}</p>
              {c.description && <p className="mt-0.5 line-clamp-2 text-sm text-text-muted">{c.description}</p>}
              <p className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-0.5 text-xs text-text-secondary">
                {c.start_date && <span className="inline-flex items-center gap-1"><CalendarClock size={12} aria-hidden="true" />{t("buy.onlineStart", { date: formatDate(c.start_date, language) })}</span>}
                {schedule && <span>{t("buy.onlineSchedule", { schedule })}</span>}
                {c.duration_weeks ? <span>{t("buy.onlineWeeks", { n: c.duration_weeks })}</span> : null}
              </p>
            </div>
            <div className="flex w-full shrink-0 items-center justify-between gap-3 sm:w-auto sm:flex-col sm:items-end sm:gap-2">
              <p className="text-lg font-extrabold text-accent-blue" data-testid="purchase-online-price">
                {c.course_type === "FREE" ? t("buy.free") : t("buy.price", { price: formatPrice(c.price) })}
              </p>
              {enrolled && <span className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl bg-emerald-500/12 px-4 text-sm font-bold text-emerald-600 dark:text-emerald-400" data-testid="purchase-owned"><Check size={15} aria-hidden="true" /> {t("buy.onlineEnrolled")}</span>}
              {pendingPay && <span className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl bg-warning/10 px-4 text-sm font-bold text-warning"><Clock3 size={15} aria-hidden="true" /> {t("buy.onlinePendingPay")}</span>}
              {!enrolled && !pendingPay && c.enroll_open && (c.course_type === "PAID"
                ? <button type="button" onClick={() => setPayFor(c.id)} className={buttonPrimary} data-testid="purchase-buy">{t("buy.buy")}</button>
                : <Link href={`${href}?enroll=1`} className={buttonPrimary} data-testid="purchase-buy">{t("buy.onlineEnroll")}</Link>)}
              {!enrolled && !pendingPay && !c.enroll_open && <Link href={href} className="text-sm font-semibold text-accent-blue hover:underline">{t("buy.details")}</Link>}
            </div>
          </article>
        );
      })}
      <PaymentModal course={courses.find((c) => c.id === payFor) ?? null} onClose={() => setPayFor(null)} />
    </div>
  );
}
