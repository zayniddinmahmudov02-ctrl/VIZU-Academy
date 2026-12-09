"use client";

import Link from "next/link";
import { Clock, Mic, Play, RotateCcw, Trophy } from "lucide-react";
import { useQuery } from "@tanstack/react-query";

import { SceneThumb } from "@/features/dialog/components/scenes";
import { fetchTopics } from "@/features/dialog/services/dialog-service";
import "@/features/dialog/dialog.css";
import { useTranslation } from "@/lib/i18n/use-translation";

const card = "overflow-hidden rounded-card bg-surface-card shadow-[var(--shadow-card)] ring-1 ring-surface-border";

/** /dialog: the topics of VIZU Dialog (only what the admin published). Starting a topic resumes an unfinished conversation. */
export default function TopicsView() {
  const { t, language } = useTranslation();
  const q = useQuery({ queryKey: ["dialog-topics"], queryFn: fetchTopics, retry: false });
  const uz = language !== "de";

  return (
    <div className="vd-root mx-auto w-full max-w-5xl space-y-5" data-testid="dialog-topics">
      <header className="space-y-1 text-center">
        <h1 className="flex items-center justify-center gap-2 text-2xl font-extrabold text-text-primary">
          <Mic className="text-accent-blue" size={26} aria-hidden="true" /> {t("dialog.title")}
        </h1>
        <p className="mx-auto max-w-2xl text-sm text-text-secondary">{t("dialog.lead")}</p>
        <p className="text-xs text-text-muted">{t("dialog.privacy")}</p>
      </header>

      {q.isLoading && <div className="h-40 animate-pulse rounded-card bg-surface-hover" aria-busy="true" />}
      {q.isError && (
        <div className={`${card} flex flex-wrap items-center justify-between gap-3 p-4`} role="alert">
          <p className="text-sm text-danger">{t("dialog.loadError")}</p>
          <button type="button" onClick={() => q.refetch()} className="rounded-lg bg-accent-blue px-3 py-1.5 text-sm font-semibold text-white">{t("dialog.retryLoad")}</button>
        </div>
      )}
      {q.data && q.data.topics.length === 0 && <p className={`${card} p-5 text-sm text-text-secondary`} data-testid="dialog-empty">{t("dialog.noTopics")}</p>}

      {q.data && q.data.topics.length > 0 && (
        <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3" data-testid="dialog-topic-list">
          {q.data.topics.map((topic) => (
            <li key={topic.slug} className={card} data-testid="dialog-topic" data-slug={topic.slug}>
              <SceneThumb sceneKey={topic.scene_key} />
              <div className="space-y-2 p-4">
                <div className="flex items-start justify-between gap-2">
                  <h2 className="text-base font-bold text-text-primary">{uz ? topic.title_uz : topic.title_de}</h2>
                  <span className="shrink-0 rounded-full bg-accent-blue/10 px-2 py-0.5 text-[11px] font-bold text-accent-blue">{topic.level}</span>
                </div>
                {(uz ? topic.description_uz : topic.description_de) && <p className="text-sm text-text-secondary">{uz ? topic.description_uz : topic.description_de}</p>}
                <p className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-text-muted">
                  <span className="inline-flex items-center gap-1"><Clock size={13} aria-hidden="true" /> {t("dialog.minutes", { n: topic.estimated_minutes })}</span>
                  <span>{t("dialog.turnsCount", { n: topic.student_turns })}</span>
                  {topic.completions > 0 && <span className="inline-flex items-center gap-1"><Trophy size={13} aria-hidden="true" /> {t("dialog.done", { n: topic.completions })}</span>}
                  {topic.best_score !== null && <span>{t("dialog.best", { n: topic.best_score })}</span>}
                </p>
                {topic.active && (
                  <div className="h-1.5 overflow-hidden rounded-full bg-surface-hover" aria-hidden="true">
                    <div className="h-full bg-accent-blue" style={{ width: `${topic.active.percent}%` }} />
                  </div>
                )}
                <Link href={`/dialog/${topic.slug}`} prefetch={false} data-testid="dialog-topic-open"
                      className="inline-flex min-h-11 w-full items-center justify-center gap-2 rounded-lg bg-accent-blue px-4 py-2 text-sm font-semibold text-white hover:opacity-90">
                  {topic.active ? <RotateCcw size={16} aria-hidden="true" /> : <Play size={16} aria-hidden="true" />}
                  {topic.active ? t("dialog.resume", { n: topic.active.percent }) : t("dialog.open")}
                </Link>
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
