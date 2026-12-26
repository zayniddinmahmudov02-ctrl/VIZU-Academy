"use client";

import { useState } from "react";
import Link from "next/link";
import { keepPreviousData, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, Trash2, Users, UsersRound } from "lucide-react";

import PageHeader from "@/components/dashboard/page-header";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";
import { createGroup, deleteGroup, getTeachingGroups, LEVELS, type GroupSummary } from "../groups-service";
import GroupForm from "./group-form";
import InviteLink, { CopyLinkButton } from "./invite-link";
import { card, ErrorBox, fmtDate, input, LevelPill, Loading, primaryBtn, secondaryBtn, StatusPill, useErrorText } from "./ui";

/** Teacher → Gruppen: own groups (server-side search / filters / pages) and creating one. */
export default function TeacherGroups() {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const [filters, setFilters] = useState<{ search?: string; level?: string; status?: string; page: number }>({ page: 1 });
  const [creating, setCreating] = useState(false);
  const [created, setCreated] = useState<{ id: string; name: string; path: string } | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const errorText = useErrorText();
  const list = useQuery({ queryKey: ["groups", "teaching", filters], queryFn: () => getTeachingGroups(filters), placeholderData: keepPreviousData });
  const set = (p: Partial<typeof filters>) => setFilters((f) => ({ ...f, ...p, page: p.page ?? 1 }));
  const pages = list.data ? Math.max(1, Math.ceil(list.data.total / list.data.page_size)) : 1;

  async function remove(g: GroupSummary) {
    if (!window.confirm(t("groups.deleteGroupConfirm", { name: g.name }))) return;
    setBusy(g.id);
    setError(null);
    try {
      await deleteGroup(g.id);
      if (created?.id === g.id) setCreated(null);
      await qc.invalidateQueries({ queryKey: ["groups", "teaching"] });
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(null);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <PageHeader icon={UsersRound} titleKey="groups.title" subtitleKey="groups.teacherSubtitle" gradient="from-accent-blue to-purple-600" />
        {!creating && <button type="button" className={primaryBtn} onClick={() => { setCreating(true); setCreated(null); }} data-testid="new-group"><Plus size={16} /> {t("groups.newGroup")}</button>}
      </div>

      {created && (
        <div className="space-y-3 rounded-card bg-success/10 p-5 ring-1 ring-success/30" role="status" data-testid="group-created">
          <p className="text-sm font-bold text-text-primary">{t("groups.inviteLink")} — {created.name}</p>
          <p className="text-xs text-text-secondary">{t("groups.inviteHint")}</p>
          <InviteLink path={created.path} name={created.name} />
          <Link href={`/teacher/groups/${created.id}`} className="inline-block text-sm font-semibold text-accent-blue">{t("groups.open")} →</Link>
        </div>
      )}
      {creating && (
        <GroupForm onCancel={() => setCreating(false)} onSubmit={async (data) => {
          const res = await createGroup(data);
          setCreating(false);
          setCreated({ id: res.group.id, name: res.group.name, path: res.invite.path });
          await qc.invalidateQueries({ queryKey: ["groups", "teaching"] });
        }} />
      )}

      <div className={cn(card, "grid gap-3 p-4 sm:grid-cols-3")}>
        <input className={input} placeholder={t("groups.search")} value={filters.search ?? ""} onChange={(e) => set({ search: e.target.value || undefined })} />
        <select className={input} value={filters.level ?? ""} onChange={(e) => set({ level: e.target.value || undefined })}>
          <option value="">{t("groups.allLevels")}</option>{LEVELS.map((l) => <option key={l} value={l}>{l}</option>)}
        </select>
        <select className={input} value={filters.status ?? ""} onChange={(e) => set({ status: e.target.value || undefined })}>
          <option value="">{t("groups.allStatuses")}</option>
          {["active", "paused", "archived", "blocked"].map((s) => <option key={s} value={s}>{t(`groups.status_${s}`)}</option>)}
        </select>
      </div>

      {error && <p role="alert" className="text-sm text-danger">{error}</p>}
      {list.isLoading ? <Loading /> : list.isError ? <ErrorBox error={list.error} onRetry={() => list.refetch()} /> : (list.data?.items ?? []).length === 0 ? (
        <p className={cn(card, "p-8 text-center text-sm text-text-muted")}>{t("groups.noTeachingGroups")}</p>
      ) : (
        <div className={cn(card, "overflow-x-auto")}>
          <table className="w-full min-w-[820px] text-left text-sm">
            <thead className="text-[11px] uppercase tracking-wide text-text-muted">
              <tr className="border-b border-surface-border">
                {[t("groups.name"), t("groups.level"), t("groups.students"), t("groups.inviteLink"), t("groups.status"), t("groups.startDate"), t("groups.lastActivity")].map((h) => <th key={h} className="px-4 py-3">{h}</th>)}
                <th className="px-4 py-3" aria-label={t("groups.deleteGroup")} />
              </tr>
            </thead>
            <tbody>
              {list.data!.items.map((g) => (
                <tr key={g.id} className="border-b border-surface-border last:border-0 hover:bg-surface-hover/50">
                  <td className="px-4 py-3"><Link href={`/teacher/groups/${g.id}`} className="font-semibold text-text-primary hover:text-accent-blue">{g.name}</Link>
                    <p className="text-xs text-text-muted">{g.courses.map((c) => c.title).join(", ") || t("groups.noCourses")}</p></td>
                  <td className="px-4 py-3"><LevelPill level={g.level} /></td>
                  <td className="px-4 py-3 text-text-secondary"><span className="inline-flex items-center gap-1"><Users size={13} /> {g.student_count}{g.capacity ? `/${g.capacity}` : ""}</span></td>
                  <td className="px-4 py-3 text-xs text-text-secondary">
                    {g.invite?.usable && g.status === "active" ? <CopyLinkButton path={g.invite.path} className="min-h-9 px-3 py-1 text-xs" />
                      : g.invite ? t("groups.linkNotUsable") : t("groups.noLink")}
                  </td>
                  <td className="px-4 py-3"><StatusPill status={g.status} /></td>
                  <td className="px-4 py-3 text-xs text-text-secondary">{fmtDate(g.start_date)}</td>
                  <td className="px-4 py-3 text-xs text-text-secondary">{fmtDate(g.last_activity_at, true)}</td>
                  <td className="px-2 py-3">
                    <button type="button" className="rounded-lg p-2 text-text-muted hover:text-danger disabled:opacity-50" aria-label={`${t("groups.deleteGroup")}: ${g.name}`}
                            title={t("groups.deleteGroup")} disabled={busy === g.id} onClick={() => void remove(g)} data-testid="group-row-delete"><Trash2 size={16} /></button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {pages > 1 && (
            <div className="flex items-center gap-2 p-3 text-sm text-text-secondary">
              <button type="button" className={secondaryBtn} disabled={filters.page <= 1} onClick={() => set({ page: filters.page - 1 })}>←</button>
              {filters.page} / {pages}
              <button type="button" className={secondaryBtn} disabled={filters.page >= pages} onClick={() => set({ page: filters.page + 1 })}>→</button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
