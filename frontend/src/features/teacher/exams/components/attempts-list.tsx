"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, Search, X } from "lucide-react";

import { EmptyState, ErrorState, fieldClass, Loading, Pager, Panel } from "@/components/teacher/teacher-ui";
import { formatDateTime } from "@/features/activity/lib/format";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

import { useExamAttempts } from "../hooks";
import { attemptHref, formatPoints, formatScore, STATUS_TONE } from "../lib";
import { ATTEMPT_STATUSES, EXAM_SECTIONS, SECTION_STATUSES } from "../types";
import type { AttemptFilters, AttemptListItem, AttemptSort, AttemptStatus, ExamSectionType, SectionStatus } from "../types";
import ExamStatusBadge, { TONE_CLASS } from "./exam-status-badge";

const SORTS: AttemptSort[] = ["newest", "oldest", "name", "score"];
const PAGE_SIZE = 25;

/** The four sections of an attempt as small chips: the colour is the status, the number the score (a dash when there is none — never 0). */
function SectionChips({ item }: { item: AttemptListItem }) {
  const { t, language } = useTranslation();
  return (
    <ul className="flex flex-wrap gap-1" data-testid="attempt-sections">
      {EXAM_SECTIONS.map((k) => {
        const s = item.sections[k];
        return (
          <li
            key={k}
            title={`${t(`texam.section_${k}`)}: ${t(`texam.status_${s.status}`)} · ${formatScore(s.score, s.max, language)}`}
            className={cn("rounded-md px-1.5 py-0.5 text-[11px] font-semibold tabular-nums", TONE_CLASS[STATUS_TONE[s.status]])}
            data-testid={`attempt-section-${k}`}
            data-status={s.status}
          >
            {t(`texam.sectionShort_${k}`)} {formatPoints(s.score, language)}
          </li>
        );
      })}
    </ul>
  );
}

function StudentCell({ item }: { item: AttemptListItem }) {
  return (
    <div className="min-w-0">
      <p className="truncate font-medium text-text-primary">{item.student.name}</p>
      <p className="truncate text-xs text-text-muted">{item.student.username ?? item.student.email ?? ""}</p>
    </div>
  );
}

function OpenProfile({ item }: { item: AttemptListItem }) {
  const { t } = useTranslation();
  return (
    <Link
      href={attemptHref(item.attempt_id, item.exam_key)}
      className="inline-flex min-h-9 items-center rounded-xl bg-accent-blue px-3 py-1.5 transition hover:opacity-90"
      data-testid="open-profile"
    >
      {/* the colour sits on the span: the global `a { color: inherit }` would override a text colour set on the link itself */}
      <span className="inline-flex items-center gap-1.5 whitespace-nowrap text-xs font-semibold text-white">
        {t("texam.openProfile")} <ArrowRight size={14} />
      </span>
    </Link>
  );
}

/** Who evaluated (people only — automatic scoring is no evaluator) and which sections still wait; `labelled` (cards) adds the column name and shows nothing when there is nothing to say. */
function Evaluators({ item, labelled = false }: { item: AttemptListItem; labelled?: boolean }) {
  const { t } = useTranslation();
  const pending = item.pending_sections.length ? t("texam.pendingIn", { sections: item.pending_sections.map((k) => t(`texam.section_${k}`)).join(", ") }) : null;
  if (!item.evaluators.length && !pending) return labelled ? null : <span className="text-text-muted">—</span>;
  return (
    <>
      {item.evaluators.length > 0 && (
        <span className="block">
          {labelled && <span className="text-text-muted">{t("texam.colEvaluator")}: </span>}
          {item.evaluators.join(", ")}
        </span>
      )}
      {pending && <span className="block text-text-muted">{pending}</span>}
    </>
  );
}

/** The attempts of one exam type: tabs by status (pending and evaluated apart), search, section / date filters, sort, paging, "Profil öffnen". */
export default function AttemptsList({ examKey }: { examKey: string }) {
  const { t, language } = useTranslation();
  const [status, setStatus] = useState<AttemptStatus | "">("");
  const [section, setSection] = useState<ExamSectionType | "">("");
  const [sectionStatus, setSectionStatus] = useState<SectionStatus>("AWAITING_EVALUATION");
  const [search, setSearch] = useState("");
  const [q, setQ] = useState("");
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [sort, setSort] = useState<AttemptSort>("newest");
  const [page, setPage] = useState(1);

  useEffect(() => {
    const id = window.setTimeout(() => { setQ(search.trim()); setPage(1); }, 300);
    return () => window.clearTimeout(id);
  }, [search]);

  const filters: AttemptFilters = {
    exam: examKey, status, section, section_status: section ? sectionStatus : "", search: q, date_from: from, date_to: to, sort, page, page_size: PAGE_SIZE,
  };
  const list = useExamAttempts(filters);
  const data = list.data;
  const filtered = !!(q || from || to || section);
  const counts = data?.counts;
  const all = counts ? ATTEMPT_STATUSES.reduce((n, s) => n + counts[s], 0) : null;

  function reset() {
    setStatus(""); setSection(""); setSearch(""); setQ(""); setFrom(""); setTo(""); setSort("newest"); setPage(1);
  }

  const tabs: { key: AttemptStatus | ""; label: string; n: number | null }[] = [
    { key: "", label: t("texam.tabAll"), n: all },
    ...ATTEMPT_STATUSES.map((s) => ({ key: s, label: t(`texam.status_${s}`), n: counts ? counts[s] : null })),
  ];

  return (
    <Panel testId="exam-attempts-panel">
      <div role="tablist" aria-label={t("texam.colStatus")} className="flex gap-1.5 overflow-x-auto rounded-xl bg-surface-hover p-1 ring-1 ring-surface-border">
        {tabs.map((tab) => (
          <button
            key={tab.key || "all"}
            type="button"
            role="tab"
            aria-selected={status === tab.key}
            onClick={() => { setStatus(tab.key); setPage(1); }}
            data-testid={`exam-tab-${tab.key || "ALL"}`}
            className={cn(
              "min-h-10 shrink-0 whitespace-nowrap rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors",
              status === tab.key ? "bg-accent-blue text-white" : "text-text-secondary hover:bg-surface-card",
            )}
          >
            {tab.label}{tab.n !== null && <span className="ml-1.5 opacity-80">{tab.n}</span>}
          </button>
        ))}
      </div>

      <div className="mt-3 flex flex-wrap items-end gap-2">
        <label className="relative min-w-[14rem] flex-1">
          <span className="sr-only">{t("texam.search")}</span>
          <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-text-muted" />
          <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder={t("texam.searchPlaceholder")} maxLength={120} className={`${fieldClass} w-full pl-9`} data-testid="exam-search" />
        </label>
        <select value={section} onChange={(e) => { setSection(e.target.value as ExamSectionType | ""); setPage(1); }} aria-label={t("texam.filterSection")} className={fieldClass} data-testid="exam-filter-section">
          <option value="">{t("texam.allSections")}</option>
          {EXAM_SECTIONS.map((k) => <option key={k} value={k}>{t(`texam.section_${k}`)}</option>)}
        </select>
        {section && (
          <select value={sectionStatus} onChange={(e) => { setSectionStatus(e.target.value as SectionStatus); setPage(1); }} aria-label={t("texam.filterSectionStatus")} className={fieldClass} data-testid="exam-filter-section-status">
            {SECTION_STATUSES.map((s) => <option key={s} value={s}>{t(`texam.status_${s}`)}</option>)}
          </select>
        )}
        <label className="flex items-center gap-1.5 text-xs text-text-muted">
          {t("texam.dateFrom")}
          <input type="date" value={from} max={to || undefined} onChange={(e) => { setFrom(e.target.value); setPage(1); }} className={fieldClass} data-testid="exam-date-from" />
        </label>
        <label className="flex items-center gap-1.5 text-xs text-text-muted">
          {t("texam.dateTo")}
          <input type="date" value={to} min={from || undefined} onChange={(e) => { setTo(e.target.value); setPage(1); }} className={fieldClass} data-testid="exam-date-to" />
        </label>
        <select value={sort} onChange={(e) => { setSort(e.target.value as AttemptSort); setPage(1); }} aria-label={t("texam.sort")} className={fieldClass} data-testid="exam-sort">
          {SORTS.map((s) => <option key={s} value={s}>{t(`texam.sort_${s}`)}</option>)}
        </select>
        {(filtered || status) && (
          <button type="button" onClick={reset} className="inline-flex min-h-9 items-center gap-1 rounded-xl px-3 py-2 text-xs font-medium text-text-secondary ring-1 ring-surface-border hover:bg-surface-hover" data-testid="exam-reset">
            <X size={14} /> {t("texam.reset")}
          </button>
        )}
      </div>

      <div className="mt-4">
        {list.isLoading && <Loading />}
        {list.isError && <ErrorState onRetry={() => list.refetch()} />}
        {data && data.items.length === 0 && <EmptyState text={filtered || status ? t("texam.noMatch") : t("texam.noAttempts")} testId="exam-attempts-empty" />}
        {data && data.items.length > 0 && (
          <>
            <div className="hidden overflow-x-auto md:block">
              <table className="w-full min-w-[860px] text-left text-sm" data-testid="exam-attempts-table">
                <thead>
                  <tr className="text-xs text-text-muted">
                    {["colStudent", "colAttempt", "colStatus", "colTotal", "colSections", "colEvaluator", "colAction"].map((k) => <th key={k} className="pb-2 pr-3 font-medium">{t(`texam.${k}`)}</th>)}
                  </tr>
                </thead>
                <tbody className="text-text-secondary">
                  {data.items.map((a) => (
                    <tr key={a.attempt_id} className="border-t border-surface-border align-middle" data-testid="exam-attempt-row" data-status={a.status}>
                      <td className="max-w-[14rem] py-2.5 pr-3"><StudentCell item={a} /></td>
                      <td className="whitespace-nowrap py-2.5 pr-3">
                        <p className="font-medium text-text-primary">{t("texam.attemptNo", { n: a.attempt_number })}</p>
                        <p className="text-xs text-text-muted">{formatDateTime(a.started_at, language)}</p>
                      </td>
                      <td className="py-2.5 pr-3"><ExamStatusBadge status={a.status} /></td>
                      <td className="whitespace-nowrap py-2.5 pr-3 font-semibold text-text-primary" data-testid="attempt-total">{a.total_score === null ? "—" : formatScore(a.total_score, a.max_score, language)}</td>
                      <td className="py-2.5 pr-3"><SectionChips item={a} /></td>
                      <td className="max-w-[12rem] py-2.5 pr-3 text-xs"><Evaluators item={a} /></td>
                      <td className="py-2.5"><OpenProfile item={a} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <ul className="space-y-3 md:hidden" data-testid="exam-attempts-cards">
              {data.items.map((a) => (
                <li key={a.attempt_id} className="space-y-2.5 rounded-2xl p-3.5 ring-1 ring-surface-border" data-testid="exam-attempt-card" data-status={a.status}>
                  <div className="flex items-start justify-between gap-2">
                    <StudentCell item={a} />
                    <ExamStatusBadge status={a.status} />
                  </div>
                  <p className="text-xs text-text-muted">{t("texam.attemptNo", { n: a.attempt_number })} · {formatDateTime(a.started_at, language)}</p>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-sm font-semibold text-text-primary">{a.total_score === null ? t("texam.noScoreYet") : formatScore(a.total_score, a.max_score, language)}</span>
                    <SectionChips item={a} />
                  </div>
                  {(a.evaluators.length > 0 || a.pending_sections.length > 0) && <div className="text-xs text-text-secondary"><Evaluators item={a} labelled /></div>}
                  <OpenProfile item={a} />
                </li>
              ))}
            </ul>
            <Pager page={data.page} pageSize={data.page_size} total={data.total} onPage={setPage} />
          </>
        )}
      </div>
    </Panel>
  );
}
