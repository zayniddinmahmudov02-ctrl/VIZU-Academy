"use client";

import { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Loader2, MessageCircleQuestion, Paperclip, Send } from "lucide-react";

import { useTranslation } from "@/lib/i18n/use-translation";
import {
  ATTACHMENT_EXTENSIONS, CATEGORIES, LEVELS, MAX_ATTACHMENT_BYTES, getMyQuestions, getQuestionUsage, questionErrorKey, questionKeys, submitQuestion,
} from "../services/teacher-questions-service";
import { StatusPill, formatDate } from "./question-status";

const INPUT = "w-full rounded-xl border border-surface-border bg-surface-hover p-3 text-sm text-text-primary outline-none focus:border-accent-blue/60";

/** Ustozga Savol: the question form and the student's own history. The 5-per-day limit and who may read a question are the server's. */
export default function AskTeacherPage() {
  const { t, language } = useTranslation();
  const qc = useQueryClient();
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [level, setLevel] = useState("A1");
  const [category, setCategory] = useState<string>(CATEGORIES[0]);
  const [file, setFile] = useState<File | null>(null);
  const [fileKey, setFileKey] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState(false);

  const usage = useQuery({ queryKey: questionKeys.usage, queryFn: getQuestionUsage });
  const mine = useQuery({ queryKey: questionKeys.mine, queryFn: () => getMyQuestions(1) });

  const send = useMutation({
    mutationFn: () => submitQuestion({ title, body, level, category, file }),
    onSuccess: () => {
      setTitle(""); setBody(""); setFile(null); setFileKey((k) => k + 1); setError(null); setDone(true);
      void qc.invalidateQueries({ queryKey: questionKeys.usage });
      void qc.invalidateQueries({ queryKey: questionKeys.mine });
    },
    onError: (err) => {
      setDone(false);
      setError(t(questionErrorKey(err)));
      void qc.invalidateQueries({ queryKey: questionKeys.usage });
    },
  });

  function pickFile(next: File | null) {
    setError(null);
    if (!next) return setFile(null);
    const ext = next.name.slice(next.name.lastIndexOf(".")).toLowerCase();
    if (!ATTACHMENT_EXTENSIONS.includes(ext)) { setFile(null); setFileKey((k) => k + 1); return setError(t("askTeacher.fileType")); }
    if (next.size > MAX_ATTACHMENT_BYTES) { setFile(null); setFileKey((k) => k + 1); return setError(t("askTeacher.fileSize")); }
    setFile(next);
  }

  const limitReached = !!usage.data && usage.data.remaining <= 0;
  const valid = title.trim().length >= 3 && body.trim().length >= 10;

  return (
    <div className="mx-auto w-full max-w-3xl space-y-8" data-testid="ask-teacher">
      <section className="space-y-4 rounded-card bg-surface-card p-4 ring-1 ring-surface-border sm:p-6" aria-labelledby="ask-new">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 id="ask-new" className="flex items-center gap-2 text-lg font-bold text-text-primary"><MessageCircleQuestion size={18} /> {t("askTeacher.newQuestion")}</h2>
          <p className="text-sm font-semibold text-text-secondary" data-testid="ask-usage">
            {usage.data ? `${t("askTeacher.usage", { used: usage.data.used, limit: usage.data.limit })} · ${t("askTeacher.remaining", { n: usage.data.remaining })}` : "…"}
          </p>
        </div>

        <form className="space-y-3" onSubmit={(e) => { e.preventDefault(); if (valid && !limitReached) send.mutate(); }}>
          <div>
            <label htmlFor="ask-title" className="mb-1.5 block text-xs font-semibold text-text-secondary">{t("askTeacher.fieldTitle")}</label>
            <input id="ask-title" value={title} maxLength={160} onChange={(e) => setTitle(e.target.value)} data-testid="ask-title" className={INPUT} />
          </div>
          <div>
            <label htmlFor="ask-body" className="mb-1.5 block text-xs font-semibold text-text-secondary">{t("askTeacher.fieldDetails")}</label>
            <textarea id="ask-body" rows={5} value={body} maxLength={4000} onChange={(e) => setBody(e.target.value)} data-testid="ask-body" className={INPUT} />
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label htmlFor="ask-level" className="mb-1.5 block text-xs font-semibold text-text-secondary">{t("askTeacher.fieldLevel")}</label>
              <select id="ask-level" value={level} onChange={(e) => setLevel(e.target.value)} data-testid="ask-level" className={INPUT}>
                {LEVELS.map((l) => <option key={l} value={l}>{l}</option>)}
              </select>
            </div>
            <div>
              <label htmlFor="ask-category" className="mb-1.5 block text-xs font-semibold text-text-secondary">{t("askTeacher.fieldCategory")}</label>
              <select id="ask-category" value={category} onChange={(e) => setCategory(e.target.value)} data-testid="ask-category" className={INPUT}>
                {CATEGORIES.map((c) => <option key={c} value={c}>{t(`askTeacher.cat_${c}`)}</option>)}
              </select>
            </div>
          </div>
          <div>
            <p className="mb-1.5 text-xs font-semibold text-text-secondary">{t("askTeacher.fieldAttachment")}</p>
            <label className="flex cursor-pointer items-center gap-2 rounded-xl border border-dashed border-surface-border px-3 py-3 text-sm text-text-secondary transition hover:bg-surface-hover">
              <Paperclip size={16} className="shrink-0" />
              <span className="min-w-0 truncate">{file ? file.name : t("askTeacher.chooseFile")}</span>
              <input key={fileKey} type="file" className="sr-only" accept=".jpg,.jpeg,.png,.pdf,image/jpeg,image/png,application/pdf" data-testid="ask-file"
                onChange={(e) => pickFile(e.target.files?.[0] ?? null)} />
            </label>
          </div>

          {error && <p className="rounded-xl bg-danger/10 px-3 py-2 text-sm text-danger" role="alert" data-testid="ask-error">{error}</p>}
          {limitReached && <p className="rounded-xl bg-warning/10 px-3 py-2 text-sm font-medium text-warning" data-testid="ask-limit">{t("askTeacher.limitReached")}</p>}
          {done && !error && <p className="rounded-xl bg-success/10 px-3 py-2 text-sm font-medium text-success" role="status" data-testid="ask-sent">{t("askTeacher.sent")}</p>}

          <button type="submit" disabled={!valid || limitReached || send.isPending} data-testid="ask-submit"
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-accent-blue px-4 py-3 text-sm font-bold text-white transition hover:brightness-110 disabled:opacity-40 sm:w-auto">
            {send.isPending ? <Loader2 size={15} className="animate-spin" /> : <Send size={15} />}
            {send.isPending ? t("askTeacher.sending") : t("askTeacher.submit")}
          </button>
        </form>
      </section>

      <section aria-labelledby="ask-mine">
        <h2 id="ask-mine" className="mb-3 text-lg font-bold text-text-primary">{t("askTeacher.myQuestions")}</h2>
        {mine.isLoading && <p className="text-sm text-text-muted">…</p>}
        {mine.isError && <p className="text-sm text-danger">{t("askTeacher.loadError")}</p>}
        {mine.data && mine.data.items.length === 0 && (
          <p className="rounded-card bg-surface-card p-6 text-center text-sm text-text-secondary ring-1 ring-surface-border" data-testid="ask-empty">{t("askTeacher.empty")}</p>
        )}
        <ul className="space-y-2" data-testid="ask-list">
          {mine.data?.items.map((q) => (
            <li key={q.id}>
              <Link href={`/ustozga-savol/${q.id}`} data-testid="ask-row"
                className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-surface-card px-4 py-3 ring-1 ring-surface-border transition hover:ring-accent-blue/45">
                <div className="min-w-0">
                  <p className="truncate font-semibold text-text-primary">{q.title}</p>
                  <p className="text-xs text-text-muted">{q.level} · {t(`askTeacher.cat_${q.category}`)} · {formatDate(q.created_at, language)}</p>
                </div>
                <StatusPill status={q.status} />
              </Link>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
