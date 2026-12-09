"use client";

import { useState } from "react";
import { Award, BookOpen, ChevronDown, GraduationCap, PlayCircle, Users, type LucideIcon } from "lucide-react";

import { useTranslation } from "@/lib/i18n/use-translation";
import { useAboutStatistics } from "../hooks/use-about-statistics";
import { useCountUp } from "../hooks/use-count-up";
import { formatCount, formatUpdated } from "../lib/results-format";
import { EXTRA_RESULT_KEYS, type AboutStatistics, type ExtraResultKey } from "../types/results";

const EXTRA_LABELS: Record<ExtraResultKey, string> = {
  total_registered_users: "informationen.totalRegisteredUsers",
  total_video_courses: "informationen.totalVideoCourses",
  total_online_courses: "informationen.totalOnlineCourses",
  completed_model_tests: "informationen.completedModelTests",
  completed_lessons: "informationen.completedLessons",
  total_teachers: "informationen.totalTeachers",
  learned_words: "informationen.learnedWords",
};

function AnimatedNumber({ value, testId, className }: { value: number; testId: string; className: string }) {
  const { ref, value: shown } = useCountUp<HTMLSpanElement>(value);
  return (
    <span ref={ref} data-testid={testId} data-value={value} className={`${className} tabular-nums`}>
      {formatCount(shown)}
    </span>
  );
}

function HeadlineCard({ Icon, label, hint, value, testId }: { Icon: LucideIcon; label: string; hint: string; value: number; testId: string }) {
  return (
    <div className="group relative min-w-0 overflow-hidden rounded-2xl bg-surface-hover/60 p-5 ring-1 ring-surface-border transition-all duration-200 hover:-translate-y-1 hover:shadow-[var(--shadow-md)] hover:ring-gold-500/50">
      <span className="flex h-12 w-12 items-center justify-center rounded-xl bg-gradient-to-br from-navy-700 to-navy-950 text-gold-400 shadow-md ring-1 ring-gold-500/40">
        <Icon size={22} aria-hidden="true" />
      </span>
      <AnimatedNumber value={value} testId={testId} className="mt-4 block break-words text-3xl font-extrabold leading-none text-text-primary sm:text-4xl" />
      <span className="mt-3 block h-0.5 w-10 rounded-full bg-gold-500" aria-hidden="true" />
      <p className="mt-3 text-sm font-semibold text-text-primary">{label}</p>
      <p className="mt-1 text-xs text-text-muted">{hint}</p>
    </div>
  );
}

function ExtraCard({ label, value, testId }: { label: string; value: number; testId: string }) {
  return (
    <div className="min-w-0 rounded-xl bg-surface-card p-4 ring-1 ring-surface-border">
      <AnimatedNumber value={value} testId={testId} className="block break-words text-2xl font-bold text-text-primary" />
      <p className="mt-1 text-xs font-medium text-text-secondary">{label}</p>
    </div>
  );
}

function Skeleton() {
  return (
    <div className="mt-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4" data-testid="results-loading" aria-hidden="true">
      {[0, 1, 2, 3].map((n) => (
        <div key={n} className="h-44 animate-pulse rounded-2xl bg-surface-hover/60 ring-1 ring-surface-border" />
      ))}
    </div>
  );
}

function Results({ data }: { data: AboutStatistics }) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const extras = EXTRA_RESULT_KEYS.filter((key) => data.enabled_optional.includes(key) && typeof data[key] === "number");
  const updated = formatUpdated(data.generated_at);

  return (
    <>
      <div className="mt-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <HeadlineCard
          Icon={Users}
          label={t("informationen.activeStudents")}
          hint={t("informationen.activeStudentsHint", { days: data.activity_period_days })}
          value={data.active_students}
          testId="result-active-students"
        />
        <HeadlineCard
          Icon={Award}
          label={t("informationen.certificatesIssued")}
          hint={t("informationen.certificatesIssuedHint")}
          value={data.certificates_issued}
          testId="result-certificates"
        />
        <HeadlineCard
          Icon={PlayCircle}
          label={t("informationen.videoCompleters")}
          hint={t("informationen.videoCompletersHint")}
          value={data.video_course_completers}
          testId="result-video-completers"
        />
        <HeadlineCard
          Icon={BookOpen}
          label={t("informationen.onlineStudents")}
          hint={t("informationen.onlineStudentsHint")}
          value={data.active_online_students}
          testId="result-online-students"
        />
      </div>

      {extras.length > 0 && (
        <div className="mt-6">
          <button
            type="button"
            onClick={() => setOpen((v) => !v)}
            aria-expanded={open}
            aria-controls="results-more-panel"
            data-testid="results-more-toggle"
            className="inline-flex items-center gap-2 rounded-full bg-navy-900 px-5 py-2.5 text-sm font-semibold text-gold-300 shadow-md ring-1 ring-gold-500/40 transition hover:bg-navy-800 focus:outline-none focus-visible:ring-2 focus-visible:ring-gold-400"
          >
            <GraduationCap size={16} aria-hidden="true" />
            {t("informationen.moreResults")}
            <ChevronDown size={16} aria-hidden="true" className={`transition-transform duration-200 ${open ? "rotate-180" : ""}`} />
          </button>

          {open && (
            <div id="results-more-panel" data-testid="results-more-panel" className="mt-4 grid grid-cols-2 gap-3 lg:grid-cols-4">
              {extras.map((key) => (
                <ExtraCard key={key} label={t(EXTRA_LABELS[key])} value={data[key] as number} testId={`result-extra-${key}`} />
              ))}
            </div>
          )}
        </div>
      )}

      {updated && <p className="mt-5 text-xs text-text-muted">{t("informationen.resultsUpdated", { date: updated })}</p>}
    </>
  );
}

/** "VIZU Academy natijalari" on the Ma'lumot page: four headline numbers + an expandable list of extras, all from `/public/statistics/about`. */
export default function ResultsSection() {
  const { t } = useTranslation();
  const { data, isLoading, isError, refetch } = useAboutStatistics();

  return (
    <section data-testid="results-section" className="relative overflow-hidden rounded-card bg-surface-card p-7 shadow-[var(--shadow-md)] ring-1 ring-surface-border">
      <span className="absolute inset-x-0 top-0 h-1 bg-gradient-to-r from-gold-600 via-gold-300 to-gold-600" aria-hidden="true" />
      <h2 className="text-lg font-bold text-text-primary">{t("informationen.resultsTitle")}</h2>
      <p className="mt-1 text-sm text-text-secondary">{t("informationen.resultsSubtitle")}</p>

      {isLoading && <Skeleton />}
      {isError && (
        <div className="mt-6 flex flex-wrap items-center gap-3 rounded-2xl bg-surface-hover/60 p-5 ring-1 ring-surface-border" role="alert" data-testid="results-error">
          <p className="text-sm text-text-secondary">{t("informationen.resultsError")}</p>
          <button type="button" onClick={() => refetch()} className="rounded-full bg-navy-900 px-4 py-1.5 text-sm font-semibold text-gold-300 ring-1 ring-gold-500/40 hover:bg-navy-800">
            {t("informationen.resultsRetry")}
          </button>
        </div>
      )}
      {data && <Results data={data} />}
    </section>
  );
}
