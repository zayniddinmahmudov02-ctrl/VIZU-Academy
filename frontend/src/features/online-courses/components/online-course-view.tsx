"use client";

/* eslint-disable @next/next/no-img-element -- course images are our own files in /uploads */
import { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, CheckCircle2, Lock, Megaphone } from "lucide-react";

import { EmptyState, ErrorState, Loading } from "@/components/teacher/teacher-ui";
import { PaymentModal } from "@/features/teacher-market/components/course-dialog";
import { Pill, buttonPrimary, formatDate, formatPrice, useErrorText } from "@/features/teacher-market/components/ui";
import { enrollFree } from "@/features/teacher-market/services/market-service";
import { usePlayBuild } from "@/features/mobile-app/hooks/use-play-build";
import { useTranslation } from "@/lib/i18n/use-translation";
import { resolveMediaUrl } from "@/lib/media";

import { getOnlineCourse } from "../services/online-service";
import type { OnlineDetail } from "../types";
import MaterialList from "./material-list";
import { SeatsBanner } from "./seats-banner";

const card = "rounded-2xl bg-surface-card p-5 shadow-[var(--shadow-md)] ring-1 ring-surface-border";

function Enrollment({ course, startPaying }: { course: OnlineDetail; startPaying: boolean }) {
  const { t } = useTranslation();
  const play = usePlayBuild(); // Google Play build: paid courses show no price and no payment
  const errorText = useErrorText();
  const qc = useQueryClient();
  const [paying, setPaying] = useState(() => !play && startPaying && !!course.enroll_open && course.course_type === "PAID");
  const [message, setMessage] = useState("");
  const refresh = () => {
    for (const queryKey of [["online-course", course.id], ["online-courses"], ["my-teacher-courses"], ["teacher-profile"]]) {
      void qc.invalidateQueries({ queryKey });
    }
  };
  const free = useMutation({ mutationFn: () => enrollFree(course.id), onSuccess: () => { setMessage(t("online.enrollDone")); refresh(); } });
  const mine = course.my_enrollment;
  const status = mine?.status;

  return (
    <section className={`${card} space-y-3`} data-testid="online-enrollment">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <span className="text-2xl font-extrabold text-text-primary" data-testid="online-price">
          {course.course_type === "FREE" ? t("market.free") : play ? "" : t("market.price", { price: formatPrice(course.price) })}</span>
        {status && <Pill tone={status === "ACTIVE" || status === "COMPLETED" ? "APPROVED" : status === "PENDING_PAYMENT" ? "PENDING" : "REJECTED"} testId="online-my-status">
          {t(`market.enrollmentStatus_${status}`)}</Pill>}
      </div>
      {message && <p className="flex items-center gap-2 rounded-xl bg-emerald-500/10 px-3 py-2 text-sm text-emerald-700 dark:text-emerald-300" role="status" data-testid="online-message">
        <CheckCircle2 size={16} /> {message}</p>}
      {free.isError && <p className="text-sm text-danger" role="alert">{errorText(free.error)}</p>}

      {status === "ACTIVE" || status === "COMPLETED" ? (
        mine?.group_id ? <Link href={`/groups/${mine.group_id}`} className={buttonPrimary} data-testid="online-classroom">{t("online.classroom")}</Link> : null
      ) : status === "PENDING_PAYMENT" ? (
        <p className="text-sm text-text-secondary" data-testid="online-pending">{t("online.pendingNote")}</p>
      ) : (
        <>
          {status === "REJECTED" && <p className="text-sm text-danger">{t("online.rejectedNote")}</p>}
          {play && course.course_type === "PAID" ? null : !course.enroll_open ? (
            <p className="text-sm text-text-secondary" data-testid="online-unavailable">
              {course.on_sale && course.seats_left === 0 ? t("online.full") : t("online.notOnSale")}</p>
          ) : (
            <button type="button" className={`${buttonPrimary} w-full`} disabled={free.isPending} data-testid="online-enroll"
                    onClick={() => (course.course_type === "FREE" ? free.mutate() : setPaying(true))}>{t("online.enroll")}</button>
          )}
        </>
      )}
      <PaymentModal course={paying && !play ? course : null} onClose={() => setPaying(false)} />
    </section>
  );
}

export default function OnlineCourseView({ courseId, startPaying }: { courseId: string; startPaying: boolean }) {
  const { t, language } = useTranslation();
  const q = useQuery({ queryKey: ["online-course", courseId], queryFn: () => getOnlineCourse(courseId), retry: false });
  const code = (q.error as { response?: { status?: number } } | null)?.response?.status;
  const c = q.data;
  const img = resolveMediaUrl(c?.image_url);
  const facts: [string, string | null][] = c ? [
    [t("online.teacher"), c.teacher.name],
    [t("online.level"), c.level],
    [t("online.duration"), c.duration_weeks ? t("online.weeks", { n: c.duration_weeks }) : null],
    [t("online.lessonCount"), c.lesson_count ? String(c.lesson_count) : null],
    [t("online.start"), c.start_date ? formatDate(c.start_date, language) : null],
    [t("online.schedule"), [c.weekdays.join(", "), c.lesson_time, c.lesson_minutes ? t("market.minutes", { n: c.lesson_minutes }) : null].filter(Boolean).join(" · ") || null],
  ] : [];

  return (
    <div className="mx-auto max-w-3xl space-y-4" data-testid="online-course">
      <Link href="/online-kurse" className="inline-flex min-h-10 items-center gap-2 text-sm font-semibold text-text-secondary hover:text-text-primary">
        <ArrowLeft size={16} /> {t("online.back")}</Link>
      {q.isLoading ? <Loading /> : code === 404 ? <EmptyState text={t("online.notFound")} testId="online-not-found" />
        : !c ? <ErrorState onRetry={() => q.refetch()} /> : (
          <>
            {img && <img src={img} alt="" className="aspect-video w-full rounded-2xl object-cover" />}
            <h1 className="break-words text-2xl font-bold text-text-primary" data-testid="online-title">{c.title}</h1>
            {c.on_sale && <SeatsBanner seatsLeft={c.seats_left} testId="online-seats-banner" />}
            {c.announcement && (
              <div className="flex items-start gap-2 rounded-2xl bg-amber-500/10 p-4 text-sm text-amber-800 dark:text-amber-200" data-testid="online-announcement">
                <Megaphone size={18} className="mt-0.5 shrink-0" aria-hidden />
                <div className="min-w-0"><p className="font-semibold">{c.announcement.title}</p>
                  {c.announcement.description && <p className="whitespace-pre-line break-words">{c.announcement.description}</p>}</div>
              </div>
            )}
            <Enrollment course={c} startPaying={startPaying} />
            <section className={card}>
              <h2 className="mb-3 text-base font-bold text-text-primary">{t("online.about")}</h2>
              {c.description && <p className="mb-4 whitespace-pre-line break-words text-sm text-text-secondary">{c.description}</p>}
              <dl className="grid gap-2 text-sm sm:grid-cols-2">
                {facts.filter(([, v]) => v).map(([label, value]) => (
                  <div key={label}><dt className="inline text-text-muted">{label}: </dt><dd className="inline text-text-primary">{value}</dd></div>
                ))}
              </dl>
              <Link href={`/my-teacher/${c.teacher.id}`} className="mt-3 inline-block text-sm font-semibold text-accent-blue hover:underline">
                {t("online.teacher")}: {c.teacher.name} →</Link>
            </section>
            {(c.access || c.materials_count > 0) && (
              <section className={`${card} space-y-3`} data-testid="online-materials">
                <h2 className="text-base font-bold text-text-primary">{t("online.materials")}</h2>
                {c.access && c.materials ? <MaterialList materials={c.materials} /> : (
                  <p className="flex items-center gap-2 text-sm text-text-muted" data-testid="online-materials-locked">
                    <Lock size={16} aria-hidden /> {t("online.materialsLocked", { n: c.materials_count })}</p>
                )}
              </section>
            )}
          </>
        )}
    </div>
  );
}
