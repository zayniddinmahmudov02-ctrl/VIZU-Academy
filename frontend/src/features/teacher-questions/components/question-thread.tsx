"use client";

import { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Loader2, Paperclip, Send } from "lucide-react";

import { useTranslation } from "@/lib/i18n/use-translation";
import { getMyQuestion, openAttachment, questionErrorKey, questionKeys, sendFollowUp, studentAttachmentPath } from "../services/teacher-questions-service";
import { StatusPill, formatDate } from "./question-status";

/** One question with its answers; the student may write a follow-up until the question is closed. */
export default function QuestionThread({ id }: { id: string }) {
  const { t, language } = useTranslation();
  const qc = useQueryClient();
  const [text, setText] = useState("");
  const [error, setError] = useState<string | null>(null);

  const q = useQuery({ queryKey: questionKeys.one(id), queryFn: () => getMyQuestion(id), retry: false });
  const follow = useMutation({
    mutationFn: () => sendFollowUp(id, text),
    onSuccess: (data) => { qc.setQueryData(questionKeys.one(id), data); setText(""); setError(null); void qc.invalidateQueries({ queryKey: questionKeys.mine }); },
    onError: (err) => setError(t(questionErrorKey(err))),
  });

  const question = q.data;
  return (
    <div className="mx-auto w-full max-w-3xl space-y-5" data-testid="question-thread">
      <Link href="/ustozga-savol" className="inline-flex items-center gap-1.5 text-sm font-medium text-text-secondary transition-colors hover:text-accent-blue">
        <ArrowLeft size={16} /> {t("askTeacher.back")}
      </Link>

      {q.isLoading && <p className="text-sm text-text-muted">…</p>}
      {q.isError && <p className="rounded-card bg-surface-card p-6 text-center text-sm text-danger ring-1 ring-surface-border">{t("askTeacher.loadError")}</p>}

      {question && (
        <>
          <header className="space-y-2 rounded-card bg-surface-card p-4 ring-1 ring-surface-border sm:p-5">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <h1 className="min-w-0 break-words text-xl font-bold text-text-primary" data-testid="question-title">{question.title}</h1>
              <StatusPill status={question.status} />
            </div>
            <p className="text-xs text-text-muted">{question.level} · {t(`askTeacher.cat_${question.category}`)} · {t("askTeacher.asked", { date: formatDate(question.created_at, language) })}</p>
            <p className="whitespace-pre-wrap break-words text-sm text-text-primary" data-testid="question-body">{question.body}</p>
            {question.has_attachment && (
              <button type="button" onClick={() => void openAttachment(studentAttachmentPath(id))} data-testid="question-attachment"
                className="inline-flex items-center gap-1.5 text-sm font-semibold text-accent-blue hover:underline">
                <Paperclip size={14} /> {question.attachment_name ?? t("askTeacher.attachment")}
              </button>
            )}
          </header>

          <ul className="space-y-3" data-testid="question-replies">
            {(question.replies ?? []).map((r) => {
              const mine = r.author_role === "STUDENT";
              return (
                <li key={r.id} data-testid={mine ? "reply-student" : "reply-teacher"} className={`flex ${mine ? "justify-end" : ""}`}>
                  <div className={`max-w-[90%] rounded-2xl px-4 py-2.5 text-sm ${mine ? "bg-accent-blue/10 text-text-primary" : "bg-surface-card text-text-primary ring-1 ring-success/30"}`}>
                    <p className="mb-1 text-xs font-bold text-text-secondary">{mine ? t("askTeacher.you") : `${t("askTeacher.teacher")} · ${r.author_name}`} · {formatDate(r.created_at, language)}</p>
                    <p className="whitespace-pre-wrap break-words">{r.body}</p>
                  </div>
                </li>
              );
            })}
            {(question.replies ?? []).length === 0 && <li className="text-center text-sm text-text-muted" data-testid="question-no-reply">{t("askTeacher.noReply")}</li>}
          </ul>

          {question.status === "CLOSED" ? (
            <p className="rounded-xl bg-surface-hover px-4 py-3 text-center text-sm text-text-secondary" data-testid="question-closed">{t("askTeacher.closedNote")}</p>
          ) : (
            <form className="space-y-2" onSubmit={(e) => { e.preventDefault(); if (text.trim()) follow.mutate(); }}>
              <label htmlFor="follow-up" className="block text-xs font-semibold text-text-secondary">{t("askTeacher.followUp")}</label>
              <textarea id="follow-up" rows={3} value={text} maxLength={4000} onChange={(e) => setText(e.target.value)} placeholder={t("askTeacher.followUpPlaceholder")} data-testid="follow-up-input"
                className="w-full rounded-xl border border-surface-border bg-surface-hover p-3 text-sm text-text-primary outline-none focus:border-accent-blue/60" />
              {error && <p className="rounded-xl bg-danger/10 px-3 py-2 text-sm text-danger" role="alert">{error}</p>}
              <button type="submit" disabled={!text.trim() || follow.isPending} data-testid="follow-up-send"
                className="flex items-center gap-2 rounded-xl bg-accent-blue px-4 py-2.5 text-sm font-bold text-white transition hover:brightness-110 disabled:opacity-40">
                {follow.isPending ? <Loader2 size={15} className="animate-spin" /> : <Send size={15} />} {t("askTeacher.followUpSend")}
              </button>
            </form>
          )}
        </>
      )}
    </div>
  );
}
