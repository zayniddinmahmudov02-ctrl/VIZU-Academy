"use client";

/* eslint-disable @next/next/no-img-element -- course images are our own files in /uploads */
import { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { BookOpen, CalendarClock, Megaphone, MonitorPlay } from "lucide-react";

import PageHeader from "@/components/dashboard/page-header";
import { EmptyState, ErrorState, Loading } from "@/components/teacher/teacher-ui";
import { PaymentModal } from "@/features/teacher-market/components/course-dialog";
import { Pill, buttonPrimary, buttonSecondary, formatPrice } from "@/features/teacher-market/components/ui";
import { useTranslation } from "@/lib/i18n/use-translation";
import { resolveMediaUrl } from "@/lib/media";

import { getOnlineCourses } from "../services/online-service";
import type { OnlineCard } from "../types";
import { SeatsBanner } from "./seats-banner";
import { usePlayBuild } from "@/features/mobile-app/hooks/use-play-build";

function Card({ course, onPay }: { course: OnlineCard; onPay: () => void }) {
  const { t } = useTranslation();
  const play = usePlayBuild(); // Google Play build: paid courses show no price and no enrol / payment button
  const img = resolveMediaUrl(course.image_url);
  const href = `/online-kurse/${course.id}`;
  const status = course.my_enrollment?.status;
  const live = status === "ACTIVE" || status === "COMPLETED" || status === "PENDING_PAYMENT";
  return (
    <article className="flex min-w-0 flex-col overflow-hidden rounded-2xl bg-surface-card shadow-[var(--shadow-md)] ring-1 ring-surface-border" data-testid="online-card">
      <Link href={href} className="relative block aspect-video bg-gradient-to-br from-brand-700/30 to-brand-900/50" tabIndex={-1} aria-hidden>
        {img && <img src={img} alt="" className="absolute inset-0 h-full w-full object-cover" loading="lazy" />}
        <span className="absolute left-3 top-3 rounded-full bg-black/60 px-2.5 py-0.5 text-xs font-bold text-white" data-testid="online-card-level">{course.level}</span>
      </Link>
      <div className="flex flex-1 flex-col gap-2 p-4">
        {course.announcement && (
          <p className="flex items-start gap-1.5 rounded-lg bg-amber-500/10 px-2.5 py-1.5 text-xs font-semibold text-amber-700 dark:text-amber-300" data-testid="online-card-announcement">
            <Megaphone size={14} className="mt-0.5 shrink-0" aria-hidden /> <span className="min-w-0 break-words">{t("online.announcement")}: {course.announcement.title}</span></p>
        )}
        {course.on_sale && <SeatsBanner seatsLeft={course.seats_left} testId="online-card-seats" className="!py-1.5 !text-xs" />}
        <h2 className="break-words text-base font-bold text-text-primary"><Link href={href} className="hover:text-accent-blue" data-testid="online-card-title">{course.title}</Link></h2>
        <p className="text-sm text-text-secondary" data-testid="online-card-teacher">{t("online.teacher")}: {course.teacher.name}</p>
        {course.description && <p className="line-clamp-3 text-sm text-text-muted">{course.description}</p>}
        <p className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-text-secondary" data-testid="online-card-facts">
          {course.duration_weeks ? <span className="inline-flex items-center gap-1"><CalendarClock size={13} aria-hidden /> {t("online.weeks", { n: course.duration_weeks })}</span> : null}
          {course.lesson_count ? <span className="inline-flex items-center gap-1"><BookOpen size={13} aria-hidden /> {t("online.lessons", { n: course.lesson_count })}</span> : null}
        </p>
        <div className="mt-auto space-y-2 pt-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-lg font-extrabold text-text-primary" data-testid="online-card-price">
              {course.course_type === "FREE" ? t("market.free") : play ? "" : t("market.price", { price: formatPrice(course.price) })}</span>
            {live && <Pill tone={status === "PENDING_PAYMENT" ? "PENDING" : "APPROVED"} testId="online-card-enrollment">
              {status === "PENDING_PAYMENT" ? t("market.enrollmentStatus_PENDING_PAYMENT") : t("online.enrolled")}</Pill>}
          </div>
          {/* "Kursga yozilish" under every course that takes enrollments: paid → the payment window, free → the course page */}
          {course.enroll_open && !(play && course.course_type === "PAID") && (course.course_type === "PAID"
            ? <button type="button" onClick={onPay} className={`${buttonPrimary} w-full`} data-testid="online-card-enroll">{t("online.enroll")}</button>
            : <Link href={`${href}?enroll=1`} className={`${buttonPrimary} w-full`} data-testid="online-card-enroll">{t("online.enroll")}</Link>)}
          {!course.enroll_open && course.my_enrollment?.group_id && (
            <Link href={`/groups/${course.my_enrollment.group_id}`} className={`${buttonPrimary} w-full`} data-testid="online-card-group">{t("online.group")}</Link>
          )}
          <Link href={href} className={`${buttonSecondary} w-full`} data-testid="online-card-details">{t("online.details")}</Link>
        </div>
      </div>
    </article>
  );
}

export default function OnlineCatalog() {
  const { t } = useTranslation();
  const q = useQuery({ queryKey: ["online-courses"], queryFn: getOnlineCourses });
  const [payFor, setPayFor] = useState<string | null>(null);
  return (
    <div className="space-y-6" data-testid="online-catalog">
      <PageHeader icon={MonitorPlay} titleKey="online.title" subtitleKey="online.subtitle" gradient="from-violet-600 to-fuchsia-500" />
      {q.isLoading ? <Loading /> : q.isError ? <ErrorState onRetry={() => q.refetch()} /> : !q.data?.length
        ? <EmptyState text={t("online.empty")} testId="online-empty" />
        : <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">{q.data.map((c) => <Card key={c.id} course={c} onPay={() => setPayFor(c.id)} />)}</div>}
      <PaymentModal course={q.data?.find((c) => c.id === payFor) ?? null} onClose={() => setPayFor(null)} />
    </div>
  );
}
