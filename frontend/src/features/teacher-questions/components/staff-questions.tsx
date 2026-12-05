"use client";

import { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Loader2, Paperclip, Send } from "lucide-react";

import { EmptyState, ErrorState, Loading, Panel, TeacherPageTitle } from "@/components/teacher/teacher-ui";
import { useCurrentUser } from "@/features/auth/hooks/use-current-user";
import { useTranslation } from "@/lib/i18n/use-translation";
import {
  LEVELS, STATUSES, assignQuestion, getQuestionStats, getQuestionTeachers, getStaffQuestion, getStaffQuestions, openAttachment, questionErrorKey,
  replyToQuestion, setQuestionStatus, staffAttachmentPath, staffKeys,
} from "../services/teacher-questions-service";
import type { QuestionItem, QuestionStatus, StaffFilters } from "../services/teacher-questions-service";
import { StatusPill, formatDate } from "./question-status";

const FIELD = "min-h-[44px] w-full rounded-xl border border-surface-border bg-surface-hover px-3 text-sm text-text-primary outline-none focus:border-accent-blue/60";

function Stats() {
  const { t, language } = useTranslation();
  const q = useQuery({ queryKey: staffKeys.stats, queryFn: getQuestionStats, retry: false });
  if (!q.data) return null;
  const s = q.data;
  return (
    <Panel title={t("askTeacher.statsTitle")} className="mb-4" testId="question-stats">
      <div className="flex flex-wrap gap-x-6 gap-y-2 text-sm text-text-secondary">
        <p><span className="text-xl font-extrabold text-text-primary" data-testid="stats-unanswered">{s.unanswered}</span> {t("askTeacher.statsUnanswered")}</p>
        {STATUSES.map((st) => <p key={st}><span className="font-bold text-text-primary">{s.by_status[st]}</span> {t(`askTeacher.status_${st}`)}</p>)}
        {s.avg_first_response_hours !== null && <p>{t("askTeacher.statsAvg", { h: s.avg_first_response_hours })}</p>}
        {s.oldest_unanswered_at && <p>{t("askTeacher.statsOldest", { date: formatDate(s.oldest_unanswered_at, language) })}</p>}
        <p>{t("askTeacher.statsActive", { n: s.active_students_7d })}</p>
      </div>
      {s.answered_by_teacher.length > 0 && (
        <p className="mt-2 text-xs text-text-muted">{t("askTeacher.statsByTeacher")}: {s.answered_by_teacher.map((a) => `${a.name} (${a.questions})`).join(", ")}</p>
      )}
    </Panel>
  );
}

/** Teacher Panel → Schülerfragen: filterable list. The server limits what a teacher sees (unassigned + own); the Super Admin sees all. */
export function StaffQuestionList() {
  const { t, language } = useTranslation();
  const { user } = useCurrentUser();
  const [filters, setFilters] = useState<StaffFilters>({ page: 1 });
  const list = useQuery({ queryKey: staffKeys.list(filters), queryFn: () => getStaffQuestions(filters), refetchInterval: 60_000 });
  const set = (patch: Partial<StaffFilters>) => setFilters((f) => ({ ...f, ...patch, page: 1 }));
  const pages = list.data ? Math.max(1, Math.ceil(list.data.total / list.data.page_size)) : 1;

  return (
    <div data-testid="staff-questions">
      <TeacherPageTitle title={t("askTeacher.staffTitle")} subtitle={t("askTeacher.staffSubtitle")} />
      {user?.role === "SUPER_ADMIN" && <Stats />}

      <div className="mb-4 grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
        <select aria-label={t("askTeacher.filterStatus")} value={filters.status ?? ""} onChange={(e) => set({ status: e.target.value || undefined })} data-testid="filter-status" className={FIELD}>
          <option value="">{t("askTeacher.filterStatus")}: {t("askTeacher.filterAll")}</option>
          {STATUSES.map((s) => <option key={s} value={s}>{t(`askTeacher.status_${s}`)}</option>)}
        </select>
        <select aria-label={t("askTeacher.filterLevel")} value={filters.level ?? ""} onChange={(e) => set({ level: e.target.value || undefined })} data-testid="filter-level" className={FIELD}>
          <option value="">{t("askTeacher.filterLevel")}: {t("askTeacher.filterAll")}</option>
          {LEVELS.map((l) => <option key={l} value={l}>{l}</option>)}
        </select>
        <input aria-label={t("askTeacher.filterStudent")} placeholder={t("askTeacher.filterStudent")} value={filters.student ?? ""} maxLength={60}
          onChange={(e) => set({ student: e.target.value })} data-testid="filter-student" className={FIELD} />
        <label className="flex min-h-[44px] items-center gap-2 text-sm text-text-secondary">
          <input type="checkbox" checked={!!filters.unassigned} onChange={(e) => set({ unassigned: e.target.checked })} data-testid="filter-unassigned" /> {t("askTeacher.filterUnassigned")}
        </label>
      </div>

      {list.isLoading && <Loading />}
      {list.isError && <ErrorState onRetry={() => void list.refetch()} />}
      {list.data && list.data.items.length === 0 && <EmptyState text={t("askTeacher.noQuestions")} testId="staff-empty" />}
      <ul className="space-y-2" data-testid="staff-list">
        {list.data?.items.map((q) => (
          <li key={q.id}>
            <Link href={`/teacher/fragen/${q.id}`} data-testid="staff-row"
              className="flex flex-wrap items-center justify-between gap-2 rounded-2xl bg-surface-card p-4 shadow-[var(--shadow-md)] ring-1 ring-surface-border hover:bg-surface-hover">
              <div className="min-w-0">
                <p className="truncate font-semibold text-text-primary">{q.title}</p>
                <p className="text-xs text-text-muted">
                  {q.student_name} · {q.level} · {t(`askTeacher.cat_${q.category}`)} · {formatDate(q.created_at, language)} · {q.teacher_name ?? t("askTeacher.notAssigned")}
                </p>
              </div>
              <StatusPill status={q.status} />
            </Link>
          </li>
        ))}
      </ul>

      {list.data && pages > 1 && (
        <div className="mt-4 flex items-center justify-center gap-3 text-sm">
          <button type="button" disabled={(filters.page ?? 1) <= 1} onClick={() => setFilters((f) => ({ ...f, page: (f.page ?? 1) - 1 }))}
            className="min-h-[44px] rounded-xl px-4 font-semibold ring-1 ring-surface-border disabled:opacity-40">{t("askTeacher.prev")}</button>
          <span className="text-text-secondary">{filters.page ?? 1} / {pages}</span>
          <button type="button" disabled={(filters.page ?? 1) >= pages} onClick={() => setFilters((f) => ({ ...f, page: (f.page ?? 1) + 1 }))}
            className="min-h-[44px] rounded-xl px-4 font-semibold ring-1 ring-surface-border disabled:opacity-40">{t("askTeacher.next")}</button>
        </div>
      )}
    </div>
  );
}

function AssignBox({ question, onDone }: { question: QuestionItem; onDone: (q: QuestionItem) => void }) {
  const { t } = useTranslation();
  const teachers = useQuery({ queryKey: staffKeys.teachers, queryFn: getQuestionTeachers });
  const [value, setValue] = useState(question.assigned_teacher_id ?? "");
  const save = useMutation({ mutationFn: () => assignQuestion(question.id, value || null), onSuccess: onDone });
  return (
    <Panel title={t("askTeacher.assign")} testId="assign-box">
      <div className="flex flex-wrap gap-2">
        <select aria-label={t("askTeacher.assign")} value={value} onChange={(e) => setValue(e.target.value)} data-testid="assign-select" className={`${FIELD} sm:max-w-xs`}>
          <option value="">{t("askTeacher.assignNone")}</option>
          {teachers.data?.map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}
        </select>
        <button type="button" onClick={() => save.mutate()} disabled={save.isPending} data-testid="assign-save"
          className="min-h-[44px] rounded-xl bg-accent-blue px-5 text-sm font-bold text-white hover:brightness-110 disabled:opacity-50">{t("askTeacher.assignSave")}</button>
      </div>
    </Panel>
  );
}

/** Teacher Panel → one question: the thread, a reply (optionally closing), the status and (Super Admin) the assignment. */
export function StaffQuestionDetail({ id }: { id: string }) {
  const { t, language } = useTranslation();
  const qc = useQueryClient();
  const { user } = useCurrentUser();
  const [text, setText] = useState("");
  const [error, setError] = useState<string | null>(null);
  const q = useQuery({ queryKey: staffKeys.one(id), queryFn: () => getStaffQuestion(id), retry: false });

  const done = (data: QuestionItem) => {
    qc.setQueryData(staffKeys.one(id), data);
    void qc.invalidateQueries({ queryKey: ["teacher-questions", "staff", "list"] });
    void qc.invalidateQueries({ queryKey: staffKeys.stats });
    setError(null);
  };
  const reply = useMutation({
    mutationFn: (status?: QuestionStatus) => replyToQuestion(id, text, status),
    onSuccess: (data) => { done(data); setText(""); },
    onError: (err) => setError(t(questionErrorKey(err))),
  });
  const status = useMutation({ mutationFn: (s: QuestionStatus) => setQuestionStatus(id, s), onSuccess: done, onError: (err) => setError(t(questionErrorKey(err))) });

  const question = q.data;
  return (
    <div className="space-y-4" data-testid="staff-question">
      <Link href="/teacher/fragen" className="inline-flex items-center gap-1.5 text-sm font-medium text-text-secondary hover:text-accent-blue"><ArrowLeft size={16} /> {t("askTeacher.back")}</Link>
      {q.isLoading && <Loading />}
      {q.isError && <ErrorState onRetry={() => void q.refetch()} />}
      {question && (
        <>
          <Panel>
            <div className="flex flex-wrap items-start justify-between gap-2">
              <h1 className="min-w-0 break-words text-xl font-bold text-text-primary" data-testid="staff-question-title">{question.title}</h1>
              <StatusPill status={question.status} />
            </div>
            <p className="mt-1 text-xs text-text-muted">
              {t("askTeacher.student")}: {question.student_name} · {question.level} · {t(`askTeacher.cat_${question.category}`)} · {formatDate(question.created_at, language)} · {t("askTeacher.assignedTo")}: {question.teacher_name ?? t("askTeacher.notAssigned")}
            </p>
            <p className="mt-3 whitespace-pre-wrap break-words text-sm text-text-primary">{question.body}</p>
            {question.has_attachment && (
              <button type="button" onClick={() => void openAttachment(staffAttachmentPath(id))} data-testid="staff-attachment"
                className="mt-3 inline-flex items-center gap-1.5 text-sm font-semibold text-accent-blue hover:underline"><Paperclip size={14} /> {question.attachment_name ?? t("askTeacher.attachment")}</button>
            )}
          </Panel>

          <ul className="space-y-3" data-testid="staff-replies">
            {(question.replies ?? []).map((r) => {
              const teacher = r.author_role === "TEACHER";
              return (
                <li key={r.id} className={`flex ${teacher ? "justify-end" : ""}`}>
                  <div className={`max-w-[90%] rounded-2xl px-4 py-2.5 text-sm ${teacher ? "bg-accent-blue/10" : "bg-surface-card ring-1 ring-surface-border"} text-text-primary`}>
                    <p className="mb-1 text-xs font-bold text-text-secondary">{r.author_name} · {formatDate(r.created_at, language)}</p>
                    <p className="whitespace-pre-wrap break-words">{r.body}</p>
                  </div>
                </li>
              );
            })}
          </ul>

          <Panel title={t("askTeacher.changeStatus")}>
            <div className="flex flex-wrap gap-2">
              {STATUSES.filter((s) => s !== "PENDING").map((s) => (
                <button key={s} type="button" disabled={status.isPending || question.status === s} onClick={() => status.mutate(s)} data-testid={`status-${s}`}
                  className="min-h-[44px] rounded-xl px-4 text-sm font-semibold ring-1 ring-surface-border hover:bg-surface-hover disabled:opacity-40">{t(`askTeacher.status_${s}`)}</button>
              ))}
            </div>
          </Panel>

          {question.status !== "CLOSED" && (
            <Panel title={t("askTeacher.reply")}>
              <textarea rows={4} value={text} maxLength={4000} onChange={(e) => setText(e.target.value)} placeholder={t("askTeacher.replyPlaceholder")} data-testid="staff-reply-input"
                className="w-full rounded-xl border border-surface-border bg-surface-hover p-3 text-sm text-text-primary outline-none focus:border-accent-blue/60" />
              {error && <p className="mt-2 rounded-xl bg-danger/10 px-3 py-2 text-sm text-danger" role="alert">{error}</p>}
              <div className="mt-2 flex flex-wrap gap-2">
                <button type="button" disabled={!text.trim() || reply.isPending} onClick={() => reply.mutate(undefined)} data-testid="staff-reply-send"
                  className="inline-flex min-h-[44px] items-center gap-2 rounded-xl bg-accent-blue px-5 text-sm font-bold text-white hover:brightness-110 disabled:opacity-40">
                  {reply.isPending ? <Loader2 size={15} className="animate-spin" /> : <Send size={15} />} {t("askTeacher.replySend")}
                </button>
                <button type="button" disabled={!text.trim() || reply.isPending} onClick={() => reply.mutate("CLOSED")} data-testid="staff-reply-close"
                  className="min-h-[44px] rounded-xl px-4 text-sm font-semibold ring-1 ring-surface-border hover:bg-surface-hover disabled:opacity-40">{t("askTeacher.replyAndClose")}</button>
              </div>
            </Panel>
          )}

          {user?.role === "SUPER_ADMIN" && <AssignBox key={question.assigned_teacher_id ?? "none"} question={question} onDone={done} />}
        </>
      )}
    </div>
  );
}
