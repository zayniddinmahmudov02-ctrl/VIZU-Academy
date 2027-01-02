"use client";

import { useState } from "react";
import Link from "next/link";
import { keepPreviousData, useQuery, useQueryClient } from "@tanstack/react-query";
import { Loader2 } from "lucide-react";

import { AdminButton, AdminCard, AdminInput, AdminLabel, AdminPageHeader, AdminSelect } from "@/components/admin/admin-ui";
import { apiErrorMessage } from "@/features/admin/services/lesson-skills-admin-service";
import { deleteGroup, getAdminStats, getAllGroups, getGroupOptions, LEVELS, updateGroup, type GroupStatus } from "@/features/groups/groups-service";
import { tx } from "@/lib/i18n/tx";

const STATUS_LABEL: Record<string, string> = { get active() { return tx("Aktiv"); }, get paused() { return tx("Pausiert"); }, get archived() { return tx("Archiviert"); }, get blocked() { return tx("Gesperrt"); } };
const fmt = (iso: string | null) => (iso ? new Date(iso).toLocaleString("de-DE", { dateStyle: "short", timeStyle: "short" }) : "—");

type Filters = { search?: string; level?: string; status?: string; teacher_id?: string; course_id?: string; created_from?: string; created_to?: string; page: number };

/** Admin -> Gruppen: every group with server-side filters, statistics and the
 *  administrator-only actions (block / unblock, archive, delete). A group itself is
 *  opened in the Teacher Panel view, where a SUPER_ADMIN has full access. */
export default function AdminGroupsPage() {
  const qc = useQueryClient();
  const [f, setF] = useState<Filters>({ page: 1 });
  const set = (p: Partial<Filters>) => setF((cur) => ({ ...cur, ...p, page: p.page ?? 1 }));
  const list = useQuery({ queryKey: ["admin", "groups", f], queryFn: () => getAllGroups(f), placeholderData: keepPreviousData });
  const stats = useQuery({ queryKey: ["admin", "groups", "stats"], queryFn: getAdminStats });
  const options = useQuery({ queryKey: ["groups", "options"], queryFn: getGroupOptions });
  const [busy, setBusy] = useState<string | null>(null);
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const pages = list.data ? Math.max(1, Math.ceil(list.data.total / list.data.page_size)) : 1;

  async function remove(id: string, name: string) {
    if (!window.confirm(tx("„{0}\" endgültig löschen? Chat, Aufgaben, Abgaben in der Gruppe, Ankündigungen und Video-Lektionen werden entfernt. Der Lernfortschritt der Schüler bleibt erhalten.", name))) return;
    setBusy(id);
    setMsg(null);
    try {
      await deleteGroup(id);
      await qc.invalidateQueries({ queryKey: ["admin", "groups"] });
      setMsg({ ok: true, text: tx("„{0}\" wurde gelöscht.", name) });
    } catch (err) {
      const text = apiErrorMessage(err, tx("Löschen fehlgeschlagen."));
      setMsg({ ok: false, text: text === "group_has_course_students" ? tx("Diese Gruppe gehört zu einem Online-Kurs mit Teilnehmern und kann nicht gelöscht werden.") : text });
    } finally {
      setBusy(null);
    }
  }

  async function setStatus(id: string, status: GroupStatus) {
    setBusy(id);
    setMsg(null);
    try {
      await updateGroup(id, { status });
      await qc.invalidateQueries({ queryKey: ["admin", "groups"] });
      setMsg({ ok: true, text: tx("Status: {0}", STATUS_LABEL[status]) });
    } catch (err) {
      setMsg({ ok: false, text: apiErrorMessage(err, tx("Aktion fehlgeschlagen.")) });
    } finally {
      setBusy(null);
    }
  }

  return (
    <div className="space-y-6" data-testid="admin-groups">
      <AdminPageHeader title={tx("Gruppen / Guruhlar")} description={tx("Alle Lerngruppen, ihre Lehrkräfte und Aktivität. Gruppen lassen sich archivieren oder endgültig löschen.")} />

      <div className="grid grid-cols-2 gap-3 md:grid-cols-5">
        {[[tx("Gruppen"), stats.data?.groups], [tx("Aktiv"), stats.data?.by_status?.active ?? 0], [tx("Schüler"), stats.data?.students], [tx("Lehrkräfte"), stats.data?.teachers], [tx("Nachrichten (7 T.)"), stats.data?.messages_7d]].map(([label, value]) => (
          <AdminCard key={label as string}><p className="text-xs text-[var(--admin-text-muted)]">{label}</p><p className="text-2xl font-bold text-[var(--admin-text-primary)]">{value ?? "—"}</p></AdminCard>
        ))}
      </div>

      <AdminCard>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <div><AdminLabel>{tx("Suche")}</AdminLabel><AdminInput placeholder={tx("Gruppenname")} value={f.search ?? ""} onChange={(e) => set({ search: e.target.value || undefined })} /></div>
          <div><AdminLabel>{tx("Lehrkraft")}</AdminLabel>
            <AdminSelect value={f.teacher_id ?? ""} onChange={(e) => set({ teacher_id: e.target.value || undefined })}>
              <option value="">{tx("Alle")}</option>{(options.data?.teachers ?? []).map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
            </AdminSelect></div>
          <div><AdminLabel>{tx("Niveau")}</AdminLabel>
            <AdminSelect value={f.level ?? ""} onChange={(e) => set({ level: e.target.value || undefined })}>
              <option value="">{tx("Alle")}</option>{LEVELS.map((l) => <option key={l} value={l}>{l}</option>)}
            </AdminSelect></div>
          <div><AdminLabel>{tx("Status")}</AdminLabel>
            <AdminSelect value={f.status ?? ""} onChange={(e) => set({ status: e.target.value || undefined })}>
              <option value="">{tx("Alle")}</option>{Object.entries(STATUS_LABEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </AdminSelect></div>
          <div><AdminLabel>{tx("Kurs")}</AdminLabel>
            <AdminSelect value={f.course_id ?? ""} onChange={(e) => set({ course_id: e.target.value || undefined })}>
              <option value="">{tx("Alle")}</option>{(options.data?.courses ?? []).map((c) => <option key={c.id} value={c.id}>{c.title}</option>)}
            </AdminSelect></div>
          <div><AdminLabel>{tx("Erstellt ab")}</AdminLabel><AdminInput type="date" value={f.created_from ?? ""} onChange={(e) => set({ created_from: e.target.value || undefined })} /></div>
          <div><AdminLabel>{tx("Erstellt bis")}</AdminLabel><AdminInput type="date" value={f.created_to ?? ""} onChange={(e) => set({ created_to: e.target.value || undefined })} /></div>
          <div className="flex items-end"><Link href="/teacher/groups" className="text-sm font-semibold text-[var(--admin-primary)]">{tx("+ Neue Gruppe (Lehrer-Ansicht)")}</Link></div>
        </div>
      </AdminCard>

      {msg && <p role="status" className={`text-sm ${msg.ok ? "text-[var(--admin-success)]" : "text-[var(--admin-danger)]"}`}>{msg.text}</p>}

      <AdminCard className="overflow-x-auto p-0">
        {list.isLoading ? <div className="p-6"><Loader2 className="animate-spin text-[var(--admin-text-muted)]" /></div> : list.isError ? (
          <p className="p-6 text-sm text-[var(--admin-danger)]">{apiErrorMessage(list.error, tx("Konnte nicht geladen werden (Super-Admin nötig)."))}</p>
        ) : (list.data?.items ?? []).length === 0 ? <p className="p-6 text-sm text-[var(--admin-text-muted)]">{tx("Keine Gruppen.")}</p> : (
          <table className="w-full min-w-[900px] text-left text-sm">
            <thead className="text-[11px] uppercase tracking-wide text-[var(--admin-text-muted)]">
              <tr className="border-b border-[var(--admin-border)]">{[tx("Gruppe"), tx("Lehrkraft"), tx("Niveau"), tx("Schüler"), tx("Einladungslink"), tx("Status"), tx("Beginn"), tx("Letzte Aktivität"), tx("Aktionen")].map((h) => <th key={h} className="px-3 py-2.5">{h}</th>)}</tr>
            </thead>
            <tbody>
              {list.data!.items.map((g) => (
                <tr key={g.id} className="border-b border-[var(--admin-border)] last:border-0">
                  <td className="max-w-[220px] px-3 py-2.5"><Link href={`/teacher/groups/${g.id}`} className="font-semibold text-[var(--admin-text-primary)] hover:underline">{g.name}</Link>
                    <p className="truncate text-xs text-[var(--admin-text-muted)]">
                      {g.multilevel ? <span className="font-semibold text-[var(--admin-primary)]" data-testid="admin-group-ml">{tx("Multilevel-Modelltests ·")}{" "}</span> : null}
                      {g.courses.map((c) => c.title).join(", ") || (g.multilevel ? "" : tx("kein Kurs"))}
                    </p></td>
                  <td className="px-3 py-2.5 text-xs text-[var(--admin-text-secondary)]">{g.teacher.name}</td>
                  <td className="px-3 py-2.5 text-xs text-[var(--admin-text-secondary)]">{g.level}</td>
                  <td className="px-3 py-2.5 text-xs text-[var(--admin-text-secondary)]">{g.student_count}{g.capacity ? `/${g.capacity}` : ""}</td>
                  <td className="px-3 py-2.5 text-xs text-[var(--admin-text-secondary)]">{g.invite ? `${g.invite.usable && g.status === "active" ? tx("aktiv") : tx("nicht nutzbar")} · ${g.invite.use_count}×` : "—"}</td>
                  <td className="px-3 py-2.5 text-xs font-semibold text-[var(--admin-text-primary)]">{STATUS_LABEL[g.status]}</td>
                  <td className="px-3 py-2.5 text-xs text-[var(--admin-text-secondary)]">{g.start_date ?? "—"}</td>
                  <td className="px-3 py-2.5 text-xs text-[var(--admin-text-secondary)]">{fmt(g.last_activity_at)}</td>
                  <td className="px-3 py-2.5">
                    <div className="flex flex-wrap gap-1.5">
                      {g.status === "blocked" ? (
                        <AdminButton size="sm" variant="secondary" disabled={busy === g.id} onClick={() => setStatus(g.id, "active")}>{tx("Entsperren")}</AdminButton>
                      ) : (
                        <AdminButton size="sm" variant="secondary" disabled={busy === g.id} onClick={() => window.confirm(tx("„{0}\" sperren?", g.name)) && setStatus(g.id, "blocked")}>{tx("Sperren")}</AdminButton>
                      )}
                      {g.status !== "archived" && (
                        <AdminButton size="sm" variant="secondary" disabled={busy === g.id} onClick={() => window.confirm(tx("„{0}\" archivieren?", g.name)) && setStatus(g.id, "archived")}>{tx("Archivieren")}</AdminButton>
                      )}
                      <AdminButton size="sm" variant="danger" disabled={busy === g.id} onClick={() => void remove(g.id, g.name)} data-testid="admin-group-delete">{tx("Löschen")}</AdminButton>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        {pages > 1 && (
          <div className="flex items-center gap-2 p-3 text-sm text-[var(--admin-text-secondary)]">
            <AdminButton size="sm" variant="secondary" disabled={f.page <= 1} onClick={() => set({ page: f.page - 1 })}>{tx("Zurück")}</AdminButton>
            {tx("Seite {0} / {1}", f.page, pages)}
            <AdminButton size="sm" variant="secondary" disabled={f.page >= pages} onClick={() => set({ page: f.page + 1 })}>{tx("Weiter")}</AdminButton>
          </div>
        )}
      </AdminCard>
    </div>
  );
}
