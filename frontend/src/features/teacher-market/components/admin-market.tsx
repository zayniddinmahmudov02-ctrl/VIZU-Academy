"use client";

/* eslint-disable @next/next/no-img-element -- teacher photos are our own re-encoded WebP files */
import { useState, type ReactNode } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { AdminButton, AdminCard, AdminCheckbox, AdminInput, AdminPageHeader, AdminSelect } from "@/components/admin/admin-ui";
import { apiErrorMessage } from "@/features/admin/services/lesson-skills-admin-service";
import { resolveMediaUrl } from "@/lib/media";
import { cn } from "@/lib/utils";

import {
  adminCancelLesson, adminCertificates, adminCourses, adminLessons, adminModerateReview, adminOverview, adminReviewCertificate, adminReviewCourse,
  adminReviewLesson, adminReviews, adminSaveSettings, adminTeachers, adminUpdateTeacher, certificateBlobUrl,
} from "../services/market-service";
import { formatPrice } from "./ui";
import { tx } from "@/lib/i18n/tx";

type Tab = "uebersicht" | "lehrer" | "zertifikate" | "kurse" | "spezialstunden" | "bewertungen" | "einstellungen";
const TABS: { id: Tab; label: string }[] = [
  { id: "uebersicht", get label() { return tx("Übersicht"); } }, { id: "lehrer", get label() { return tx("Lehrer"); } }, { id: "zertifikate", get label() { return tx("Zertifikate"); } },
  { id: "kurse", get label() { return tx("Kurse"); } }, { id: "spezialstunden", get label() { return tx("Spezialstunden"); } }, { id: "bewertungen", get label() { return tx("Bewertungen"); } },
  { id: "einstellungen", get label() { return tx("Einstellungen"); } },
];

const dt = (v: string | null | undefined) => (v ? new Date(v).toLocaleString("de-DE", { timeZone: "Asia/Tashkent", dateStyle: "short", timeStyle: "short" }) : "—");

function Badge({ tone, children }: { tone: "ok" | "warn" | "bad" | "muted"; children: ReactNode }) {
  const c = { ok: "bg-emerald-500/15 text-emerald-400", warn: "bg-amber-500/15 text-amber-400", bad: "bg-red-500/15 text-red-400", muted: "bg-white/5 text-[var(--admin-text-secondary)]" }[tone];
  return <span className={cn("inline-flex rounded-full px-2 py-0.5 text-xs font-semibold", c)}>{children}</span>;
}

function tone(status: string): "ok" | "warn" | "bad" | "muted" {
  if (["APPROVED", "verified", "ENDED"].includes(status)) return "ok";
  if (["PENDING", "pending"].includes(status)) return "warn";
  if (["REJECTED", "rejected", "CANCELLED", "UNPUBLISHED"].includes(status)) return "bad";
  return "muted";
}

/** Row action that needs a reason (reject / unpublish / hide / cancel): the reason field opens under the buttons. */
function ReasonAction({ label, onConfirm, busy, variant = "danger", testId }: {
  label: string; onConfirm: (reason: string) => void; busy?: boolean; variant?: "danger" | "secondary"; testId?: string;
}) {
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState("");
  if (!open) return <AdminButton size="sm" variant={variant} onClick={() => setOpen(true)} data-testid={testId}>{label}</AdminButton>;
  return (
    <span className="flex w-full flex-wrap items-center gap-2">
      <AdminInput className="min-w-[200px] flex-1" placeholder={tx("Grund")} value={reason} onChange={(e) => setReason(e.target.value)} data-testid={testId ? `${testId}-reason` : undefined} />
      <AdminButton size="sm" variant="danger" disabled={busy || reason.trim().length < 3} onClick={() => onConfirm(reason)} data-testid={testId ? `${testId}-confirm` : undefined}>
        {label}</AdminButton>
      <AdminButton size="sm" variant="ghost" onClick={() => setOpen(false)}>{tx("Abbrechen")}</AdminButton>
    </span>
  );
}

function useAction<T>(fn: (arg: T) => Promise<unknown>, keys: string[][]) {
  const qc = useQueryClient();
  const [error, setError] = useState("");
  const m = useMutation({
    mutationFn: fn,
    onSuccess: () => { setError(""); keys.forEach((k) => void qc.invalidateQueries({ queryKey: k })); },
    onError: (e) => setError(apiErrorMessage(e, tx("Aktion fehlgeschlagen"))),
  });
  return { ...m, error };
}

function Overview({ go }: { go: (t: Tab) => void }) {
  const q = useQuery({ queryKey: ["admin-market-overview"], queryFn: adminOverview });
  const d = q.data;
  const tiles: { label: string; value: number | undefined; tab: Tab; warn?: boolean }[] = [
    { label: tx("Lehrer"), value: d?.teachers.teachers, tab: "lehrer" },
    { label: tx("Verified Teacher"), value: d?.teachers.verified, tab: "lehrer" },
    { label: tx("Zertifikate zu prüfen"), value: d?.teachers.pending_certificates, tab: "zertifikate", warn: true },
    { label: tx("Kurse zur Freigabe"), value: d?.courses.pending ?? 0, tab: "kurse", warn: true },
    { label: tx("Veröffentlichte Kurse"), value: d?.courses.approved ?? 0, tab: "kurse" },
    { label: tx("Spezialstunden-Anträge"), value: d?.special_lessons.pending ?? 0, tab: "spezialstunden", warn: true },
    { label: tx("Live-Räume jetzt"), value: d?.special_lessons.live ?? 0, tab: "spezialstunden" },
    { label: tx("Gemeldete Bewertungen"), value: d?.reviews.open_reports, tab: "bewertungen", warn: true },
  ];
  return (
    <div className="grid grid-cols-2 gap-3 md:grid-cols-4" data-testid="market-overview">
      {tiles.map((x) => (
        <button key={x.label} type="button" onClick={() => go(x.tab)} className="text-left">
          <AdminCard className="h-full transition hover:ring-[var(--admin-primary)]">
            <p className={cn("text-2xl font-bold", x.warn && (x.value ?? 0) > 0 ? "text-amber-400" : "text-[var(--admin-text-primary)]")}>{x.value ?? "…"}</p>
            <p className="text-sm text-[var(--admin-text-secondary)]">{x.label}</p>
          </AdminCard>
        </button>
      ))}
    </div>
  );
}

function Teachers() {
  const [q, setQ] = useState("");
  const [flag, setFlag] = useState("");
  const list = useQuery({ queryKey: ["admin-market-teachers", q, flag], queryFn: () => adminTeachers({ q: q || undefined, flag: flag || undefined }) });
  const act = useAction(({ id, data }: { id: string; data: Record<string, boolean> }) => adminUpdateTeacher(id, data), [["admin-market-teachers"], ["admin-market-overview"]]);
  return (
    <AdminCard>
      <div className="mb-4 flex flex-wrap gap-2">
        <AdminInput className="max-w-xs" placeholder={tx("Name / Benutzername")} value={q} onChange={(e) => setQ(e.target.value)} data-testid="admin-teacher-search" />
        <AdminSelect value={flag} onChange={(e) => setFlag(e.target.value)}>
          <option value="">{tx("Alle")}</option><option value="verified">{tx("Verified")}</option><option value="unverified">{tx("Nicht verifiziert")}</option>
          <option value="hidden">{tx("Ausgeblendet")}</option><option value="disabled">{tx("Deaktiviert")}</option>
        </AdminSelect>
      </div>
      {act.error && <p className="mb-3 text-sm text-red-400" role="alert">{act.error}</p>}
      <div className="overflow-x-auto">
        <table className="w-full min-w-[820px] text-left text-sm text-[var(--admin-text-primary)]">
          <thead className="text-xs uppercase text-[var(--admin-text-muted)]"><tr>
            <th className="py-2 pr-3">{tx("Lehrer")}</th><th className="py-2 pr-3">{tx("Profil")}</th><th className="py-2 pr-3">{tx("Bewertung")}</th><th className="py-2 pr-3">{tx("Kurse")}</th>
            <th className="py-2 pr-3">{tx("Katalog")}</th><th className="py-2 pr-3">{tx("Verified")}</th><th className="py-2">{tx("Deaktiviert")}</th>
          </tr></thead>
          <tbody>
            {list.data?.items.map((x) => (
              <tr key={x.id} className="border-t border-[var(--admin-border)]" data-testid="admin-teacher-row">
                <td className="py-2 pr-3">
                  <div className="flex items-center gap-2">
                    {x.photo_url ? <img src={resolveMediaUrl(x.photo_url)!} alt="" className="h-12 w-[27px] rounded object-cover" /> : <span className="h-12 w-[27px] rounded bg-white/5" />}
                    <div><p className="font-semibold">{x.name}</p><p className="text-xs text-[var(--admin-text-muted)]">{x.username}{x.admin_account ? " " + tx("· Admin + Lehrkraft") : ""}{!x.account_active ? " " + tx("· Konto inaktiv") : ""}</p></div>
                  </div>
                </td>
                <td className="py-2 pr-3">{x.profile_complete ? <Badge tone="ok">{tx("vollständig")}</Badge> : <Badge tone="muted">{tx("unvollständig")}</Badge>}</td>
                <td className="py-2 pr-3">{x.rating_count ? `${x.rating_avg.toFixed(1)} ★ (${x.rating_count})` : "—"}</td>
                <td className="py-2 pr-3">{x.courses}{x.pending_courses ? " " + tx("({0} offen)", x.pending_courses) : ""}</td>
                <td className="py-2 pr-3">
                  <AdminCheckbox checked={!x.catalog_hidden} onCheckedChange={(v) => act.mutate({ id: x.id, data: { catalog_hidden: !v } })} aria-label={tx("Im Katalog zeigen")} data-testid="admin-teacher-visible" />
                </td>
                <td className="py-2 pr-3">
                  <AdminCheckbox checked={x.verified} onCheckedChange={(v) => act.mutate({ id: x.id, data: { verified: !!v } })} aria-label={tx("Verified Teacher")} data-testid="admin-teacher-verified" />
                </td>
                <td className="py-2">
                  <AdminCheckbox checked={x.profile_disabled} onCheckedChange={(v) => act.mutate({ id: x.id, data: { profile_disabled: !!v } })} aria-label={tx("Profil deaktivieren")} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mt-3 text-xs text-[var(--admin-text-muted)]">{tx("Konten anlegen / sperren: Admin → Team. Bewertungen ändert niemand von Hand — sie entstehen nur aus Schülerbewertungen.")}</p>
    </AdminCard>
  );
}

function Certificates() {
  const [status, setStatus] = useState("pending");
  const list = useQuery({ queryKey: ["admin-market-certs", status], queryFn: () => adminCertificates(status || undefined) });
  const act = useAction(({ id, decision, reason }: { id: string; decision: "verify" | "reject"; reason?: string }) => adminReviewCertificate(id, decision, reason),
                        [["admin-market-certs"], ["admin-market-overview"]]);
  const open = async (url: string) => { const w = window.open("", "_blank"); try { const b = await certificateBlobUrl(url); if (w) w.location.href = b; } catch { w?.close(); } };
  return (
    <AdminCard>
      <AdminSelect className="mb-4 max-w-xs" value={status} onChange={(e) => setStatus(e.target.value)}>
        <option value="pending">{tx("Zu prüfen")}</option><option value="verified">{tx("Geprüft")}</option><option value="rejected">{tx("Abgelehnt")}</option><option value="">{tx("Alle")}</option>
      </AdminSelect>
      {act.error && <p className="mb-3 text-sm text-red-400" role="alert">{act.error}</p>}
      {!list.data?.length ? <p className="text-sm text-[var(--admin-text-secondary)]">{tx("Keine Zertifikate.")}</p> : (
        <ul className="space-y-3">
          {list.data.map((c) => (
            <li key={c.id} className="rounded-xl bg-white/5 p-3" data-testid="admin-cert-row">
              <div className="flex flex-wrap items-center justify-between gap-2 text-sm text-[var(--admin-text-primary)]">
                <span><b>{c.title}</b> · {c.issuer}{c.level ? ` · ${c.level}` : ""} — {c.teacher.name}</span><Badge tone={tone(c.status!)}>{c.status}</Badge>
              </div>
              {c.reject_reason && <p className="text-xs text-red-400">{c.reject_reason}</p>}
              <div className="mt-2 flex flex-wrap items-center gap-2">
                <AdminButton size="sm" variant="secondary" onClick={() => open(c.file_url)}>{tx("Datei ansehen ({0})", c.file_type)}</AdminButton>
                {c.status !== "verified" && <AdminButton size="sm" onClick={() => act.mutate({ id: c.id, decision: "verify" })} data-testid="admin-cert-verify">{tx("Bestätigen")}</AdminButton>}
                {c.status !== "rejected" && <ReasonAction label={tx("Ablehnen")} busy={act.isPending} onConfirm={(r) => act.mutate({ id: c.id, decision: "reject", reason: r })} />}
              </div>
            </li>
          ))}
        </ul>
      )}
    </AdminCard>
  );
}

function Courses() {
  const [approval, setApproval] = useState("PENDING");
  const list = useQuery({ queryKey: ["admin-market-courses", approval], queryFn: () => adminCourses(approval || undefined) });
  const act = useAction(({ id, decision, reason }: { id: string; decision: "approve" | "reject" | "unpublish"; reason?: string }) => adminReviewCourse(id, decision, reason),
                        [["admin-market-courses"], ["admin-market-overview"]]);
  return (
    <AdminCard>
      <AdminSelect className="mb-4 max-w-xs" value={approval} onChange={(e) => setApproval(e.target.value)} data-testid="admin-course-filter">
        <option value="PENDING">{tx("Zur Freigabe")}</option><option value="APPROVED">{tx("Veröffentlicht")}</option><option value="REJECTED">{tx("Abgelehnt")}</option>
        <option value="UNPUBLISHED">{tx("Zurückgezogen")}</option><option value="DRAFT">{tx("Entwürfe")}</option><option value="">{tx("Alle")}</option>
      </AdminSelect>
      {act.error && <p className="mb-3 text-sm text-red-400" role="alert">{act.error}</p>}
      {!list.data?.length ? <p className="text-sm text-[var(--admin-text-secondary)]">{tx("Keine Kurse.")}</p> : (
        <ul className="space-y-3">
          {list.data.map((c) => (
            <li key={c.id} className="rounded-xl bg-white/5 p-3 text-sm text-[var(--admin-text-primary)]" data-testid="admin-course-row">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span><b>{c.title}</b> · {c.teacher.name} · {c.level} · {c.course_type === "FREE" ? tx("kostenlos") : tx("{0} so'm", formatPrice(c.price))} ({c.course_type})</span>
                <Badge tone={tone(c.approval_status)}>{c.approval_status}</Badge>
              </div>
              <p className="mt-1 text-xs text-[var(--admin-text-secondary)]">
                {tx("Status {0} · Plätze {1}/{2} · Beginn {3} · eingereicht {4}{5}", c.status, c.enrolled, c.max_students, c.start_date ?? "—", dt(c.submitted_at), c.revenue ? " " + tx("· bestätigte Zahlungen {0} so'm", formatPrice(c.revenue)) : "")}
              </p>
              {c.description && <p className="mt-1 line-clamp-3 whitespace-pre-line text-xs text-[var(--admin-text-secondary)]">{c.description}</p>}
              {c.reject_reason && <p className="text-xs text-red-400">{c.reject_reason}</p>}
              <div className="mt-2 flex flex-wrap items-center gap-2">
                {["PENDING", "REJECTED", "UNPUBLISHED"].includes(c.approval_status) && (
                  <AdminButton size="sm" disabled={act.isPending} onClick={() => act.mutate({ id: c.id, decision: "approve" })} data-testid="admin-course-approve">{tx("Freigeben")}</AdminButton>
                )}
                {c.approval_status === "PENDING" && <ReasonAction label={tx("Ablehnen")} busy={act.isPending} onConfirm={(r) => act.mutate({ id: c.id, decision: "reject", reason: r })} testId="admin-course-reject" />}
                {c.approval_status === "APPROVED" && <ReasonAction label={tx("Zurückziehen")} busy={act.isPending} onConfirm={(r) => act.mutate({ id: c.id, decision: "unpublish", reason: r })} />}
              </div>
            </li>
          ))}
        </ul>
      )}
      <p className="mt-3 text-xs text-[var(--admin-text-muted)]">{tx("Zahlungen für kostenpflichtige Kurse: Admin → Payments → Zahlungsanfragen („My Teacher Kurs“). Erst die bestätigte Zahlung meldet den Schüler an.")}</p>
    </AdminCard>
  );
}

function Lessons() {
  const [status, setStatus] = useState("PENDING");
  const list = useQuery({ queryKey: ["admin-market-lessons", status], queryFn: () => adminLessons(status || undefined), refetchInterval: 30_000 });
  const [moveTo, setMoveTo] = useState<Record<string, string>>({});
  const act = useAction(({ id, decision, reason, startsAt }: { id: string; decision: "approve" | "reject"; reason?: string; startsAt?: string }) =>
    adminReviewLesson(id, decision, reason, startsAt), [["admin-market-lessons"], ["admin-market-overview"]]);
  const cancel = useAction(({ id, reason }: { id: string; reason: string }) => adminCancelLesson(id, reason), [["admin-market-lessons"], ["admin-market-overview"]]);
  return (
    <AdminCard>
      <AdminSelect className="mb-4 max-w-xs" value={status} onChange={(e) => setStatus(e.target.value)} data-testid="admin-lesson-filter">
        <option value="PENDING">{tx("Anträge")}</option><option value="APPROVED">{tx("Freigegeben")}</option><option value="ENDED">{tx("Beendet")}</option>
        <option value="REJECTED">{tx("Abgelehnt")}</option><option value="CANCELLED">{tx("Abgesagt")}</option><option value="">{tx("Alle")}</option>
      </AdminSelect>
      {(act.error || cancel.error) && <p className="mb-3 text-sm text-red-400" role="alert">{act.error || cancel.error}</p>}
      {!list.data?.length ? <p className="text-sm text-[var(--admin-text-secondary)]">{tx("Keine Spezialstunden.")}</p> : (
        <ul className="space-y-3">
          {list.data.map((l) => (
            <li key={l.id} className="rounded-xl bg-white/5 p-3 text-sm text-[var(--admin-text-primary)]" data-testid="admin-lesson-row">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span><b>{l.title}</b> · {l.teacher.name} · {l.topic} · {l.level} · {l.language}</span>
                <span className="flex gap-2"><Badge tone={tone(l.status)}>{l.status}</Badge>{l.room && <Badge tone={l.room.status === "live" ? "warn" : "muted"}>{tx("Raum: {0}", l.room.status)}</Badge>}</span>
              </div>
              <p className="mt-1 text-xs text-[var(--admin-text-secondary)]">
                {tx("Beginn {0} · {1} Min. · max. {2} · Anmeldungen {3}{4}", dt(l.starts_at), l.duration_minutes, l.max_participants, l.signups, l.room ? " " + tx("· online {0} · teilgenommen {1}", l.room.online, l.participants_total ?? 0) : "")}
              </p>
              {l.objectives && <p className="mt-1 text-xs text-[var(--admin-text-secondary)]">{tx("Lernziele: {0}", l.objectives)}</p>}
              {(l.reject_reason || l.cancel_reason) && <p className="text-xs text-red-400">{l.reject_reason ?? l.cancel_reason}</p>}
              <div className="mt-2 flex flex-wrap items-center gap-2">
                {l.status === "PENDING" && (
                  <>
                    <AdminInput type="datetime-local" className="w-56" aria-label={tx("Neuer Beginn (optional)")} value={moveTo[l.id] ?? ""}
                                onChange={(e) => setMoveTo({ ...moveTo, [l.id]: e.target.value })} />
                    <AdminButton size="sm" disabled={act.isPending} data-testid="admin-lesson-approve"
                                 onClick={() => act.mutate({ id: l.id, decision: "approve", startsAt: moveTo[l.id] ? new Date(moveTo[l.id]).toISOString() : undefined })}>
                      {tx("Freigeben")}</AdminButton>
                    <ReasonAction label={tx("Ablehnen")} busy={act.isPending} onConfirm={(r) => act.mutate({ id: l.id, decision: "reject", reason: r })} />
                  </>
                )}
                {l.status === "APPROVED" && <ReasonAction label={tx("Freigabe zurücknehmen / absagen")} busy={cancel.isPending} onConfirm={(r) => cancel.mutate({ id: l.id, reason: r })} />}
                {l.room?.status === "live" && <Link href="/admin/video-rooms" className="text-xs font-semibold text-[var(--admin-primary)]">{tx("Live-Räume überwachen")}</Link>}
              </div>
            </li>
          ))}
        </ul>
      )}
    </AdminCard>
  );
}

function Reviews() {
  const [view, setView] = useState<"reported" | "hidden" | "all">("reported");
  const list = useQuery({ queryKey: ["admin-market-reviews", view], queryFn: () => adminReviews(view) });
  const act = useAction(({ id, action, reason }: { id: string; action: "hide" | "show" | "dismiss"; reason?: string }) => adminModerateReview(id, action, reason),
                        [["admin-market-reviews"], ["admin-market-overview"]]);
  return (
    <AdminCard>
      <AdminSelect className="mb-4 max-w-xs" value={view} onChange={(e) => setView(e.target.value as typeof view)}>
        <option value="reported">{tx("Gemeldet")}</option><option value="hidden">{tx("Ausgeblendet")}</option><option value="all">{tx("Alle")}</option>
      </AdminSelect>
      {act.error && <p className="mb-3 text-sm text-red-400" role="alert">{act.error}</p>}
      {!list.data?.length ? <p className="text-sm text-[var(--admin-text-secondary)]">{tx("Keine Bewertungen.")}</p> : (
        <ul className="space-y-3">
          {list.data.map((r) => (
            <li key={r.id} className="rounded-xl bg-white/5 p-3 text-sm text-[var(--admin-text-primary)]" data-testid="admin-review-row">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span>{"★".repeat(r.rating)}{"☆".repeat(5 - r.rating)} · {r.student.name} → {r.teacher.name} · {r.course?.title ?? (r.source === "PEER" ? tx("Kollege") : tx("Gruppe"))}</span>
                <span className="flex gap-2">{r.open_reports > 0 && <Badge tone="warn">{tx("{0} Meldung(en)", r.open_reports)}</Badge>}<Badge tone={r.status === "hidden" ? "bad" : "ok"}>{r.status}</Badge></span>
              </div>
              {r.body && <p className="mt-1 whitespace-pre-line text-xs text-[var(--admin-text-secondary)]">{r.body}</p>}
              {r.reports.map((rep, i) => <p key={i} className="text-xs text-amber-400">{tx("Meldung: {0} ({1}, {2})", rep.reason, rep.status, dt(rep.created_at))}</p>)}
              {r.hidden_reason && <p className="text-xs text-red-400">{tx("Ausgeblendet: {0}", r.hidden_reason)}</p>}
              <div className="mt-2 flex flex-wrap gap-2">
                {r.status === "visible" ? (
                  <ReasonAction label={tx("Ausblenden")} busy={act.isPending} onConfirm={(reason) => act.mutate({ id: r.id, action: "hide", reason })} testId="admin-review-hide" />
                ) : <AdminButton size="sm" variant="secondary" onClick={() => act.mutate({ id: r.id, action: "show" })}>{tx("Wieder zeigen")}</AdminButton>}
                {r.open_reports > 0 && <AdminButton size="sm" variant="ghost" onClick={() => act.mutate({ id: r.id, action: "dismiss" })}>{tx("Meldungen schließen")}</AdminButton>}
              </div>
            </li>
          ))}
        </ul>
      )}
      <p className="mt-3 text-xs text-[var(--admin-text-muted)]">{tx("Die Durchschnittsbewertung wird nach jeder Änderung automatisch aus den sichtbaren Bewertungen berechnet. Jede Moderation steht im Audit-Log.")}</p>
    </AdminCard>
  );
}

function SettingsTab() {
  const q = useQuery({ queryKey: ["admin-market-overview"], queryFn: adminOverview });
  const act = useAction((v: boolean) => adminSaveSettings(v), [["admin-market-overview"]]);
  const on = q.data?.settings.course_auto_publish ?? false;
  return (
    <AdminCard className="space-y-3">
      <label className="flex items-center gap-3 text-sm text-[var(--admin-text-primary)]">
        <AdminCheckbox checked={on} onCheckedChange={(v) => act.mutate(!!v)} aria-label={tx("Kurse automatisch veröffentlichen")} data-testid="admin-auto-publish" />
        {tx("Kurse ohne Prüfung automatisch veröffentlichen")}
      </label>
      <p className="text-xs text-[var(--admin-text-secondary)]">{tx("Empfohlen: aus. Dann prüft ein Super Admin jeden neuen Kurs und jede Änderung von Titel, Beschreibung, Niveau, Sprache, Art oder Preis. Spezialstunden brauchen immer eine Freigabe.")}</p>
      <p className="text-xs text-[var(--admin-text-secondary)]">{tx("Zahlungen: Kartenüberweisung + Beleg, Prüfung in Admin → Payments (kein Online-Zahlungsanbieter eingerichtet; für Click / Payme werden Händler-ID und Geheimschlüssel als Server-Einstellungen gebraucht).")}</p>
      {act.error && <p className="text-sm text-red-400" role="alert">{act.error}</p>}
    </AdminCard>
  );
}

export default function AdminMarket() {
  const [tab, setTab] = useState<Tab>(() => {
    if (typeof window === "undefined") return "uebersicht";
    const p = new URLSearchParams(window.location.search).get("tab") as Tab | null;
    return p && TABS.some((x) => x.id === p) ? p : "uebersicht";
  });
  return (
    <div data-testid="admin-teacher-market">
      <AdminPageHeader title={tx("Lehrer-Marktplatz")} description={tx("My Teacher: Lehrerprofile, Zertifikate, Kurse, kostenlose Spezialstunden und Bewertungen")} />
      <div className="mb-5 flex flex-wrap gap-1" role="tablist">
        {TABS.map((x) => (
          <button key={x.id} type="button" role="tab" aria-selected={tab === x.id} onClick={() => setTab(x.id)} data-testid={`market-tab-${x.id}`}
                  className={cn("rounded-lg px-3 py-2 text-sm font-semibold", tab === x.id ? "bg-[var(--admin-primary)] text-white" : "text-[var(--admin-text-secondary)] hover:bg-[var(--admin-hover)]")}>
            {x.label}
          </button>
        ))}
      </div>
      {tab === "uebersicht" && <Overview go={setTab} />}
      {tab === "lehrer" && <Teachers />}
      {tab === "zertifikate" && <Certificates />}
      {tab === "kurse" && <Courses />}
      {tab === "spezialstunden" && <Lessons />}
      {tab === "bewertungen" && <Reviews />}
      {tab === "einstellungen" && <SettingsTab />}
    </div>
  );
}
