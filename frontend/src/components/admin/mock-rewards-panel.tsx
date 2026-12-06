"use client";

import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { History, Loader2, Search, X } from "lucide-react";

import { AdminButton, AdminCard, AdminCheckbox, AdminInput, AdminLabel, AdminSelect } from "@/components/admin/admin-ui";
import { apiErrorMessage } from "@/features/admin/services/lesson-skills-admin-service";
import {
  applyMockRewardBackfill,
  getMockRewardBackfillPlan,
  getMockRewardHistory,
  getMockRewardRules,
  getMockRewardUser,
  grantMockReward,
  listMockRewardEntitlements,
  revokeMockReward,
  updateMockRewardRule,
  type MockRewardEntitlementItem,
  type MockRewardRule,
  type MockRewardRuleUpdate,
} from "@/features/admin/services/achievements-admin-service";

const LEVELS = ["A1", "A2", "B1", "B2", "C1"];
const SOURCE_LABEL: Record<string, string> = { AUTO: "automatisch", BACKFILL: "Nachholung", ADMIN: "manuell" };
const dt = (iso: string | null) => (iso ? new Date(iso).toLocaleString("de-DE") : "—");
const REASON_HINT = "Begründung (mind. 5 Zeichen) — wird im Audit-Log gespeichert";

/** Admin -> Medals -> "Mock-Belohnungen": which finished course level opens which free Mock Modelltests, who got it, manual grant / revoke
 * (reason required, audited) and the reviewed backfill. Every decision is made by the server; Super Admin only. */
export default function MockRewardsPanel() {
  const qc = useQueryClient();
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [q, setQ] = useState("");
  const [level, setLevel] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const [reason, setReason] = useState("");
  const [grant, setGrant] = useState({ user_id: "", course_level: "A1", reason: "", days: "" });
  const [historyFor, setHistoryFor] = useState<MockRewardEntitlementItem | null>(null);
  const [userId, setUserId] = useState<string | null>(null);
  const [backfillReason, setBackfillReason] = useState("");

  const rules = useQuery({ queryKey: ["admin", "mock-rewards", "rules"], queryFn: getMockRewardRules });
  const list = useQuery({ queryKey: ["admin", "mock-rewards", "list", q, level, status, page], queryFn: () => listMockRewardEntitlements({ q: q || undefined, level: level || undefined, status: status || undefined, page, size: 25 }) });
  const history = useQuery({ queryKey: ["admin", "mock-rewards", "history", historyFor?.id], queryFn: () => getMockRewardHistory(historyFor!.id), enabled: !!historyFor });
  const userView = useQuery({ queryKey: ["admin", "mock-rewards", "user", userId], queryFn: () => getMockRewardUser(userId!), enabled: !!userId });
  const plan = useQuery({ queryKey: ["admin", "mock-rewards", "plan"], queryFn: getMockRewardBackfillPlan, enabled: false });

  const refresh = () => qc.invalidateQueries({ queryKey: ["admin", "mock-rewards"] });
  const fail = (err: unknown, fallback: string) => setMsg({ ok: false, text: apiErrorMessage(err, fallback) });

  async function saveRule(rule: MockRewardRule, patch: MockRewardRuleUpdate) {
    setMsg(null);
    try {
      await updateMockRewardRule(rule.course_level, patch);
      setMsg({ ok: true, text: `Regel ${rule.course_level} gespeichert.` });
      await refresh();
    } catch (err) {
      fail(err, "Regel konnte nicht gespeichert werden.");
    }
  }

  async function doGrant() {
    setMsg(null);
    try {
      await grantMockReward({ user_id: grant.user_id.trim(), course_level: grant.course_level, reason: grant.reason, expires_in_days: grant.days ? Number(grant.days) : null });
      setMsg({ ok: true, text: "Belohnung vergeben." });
      setGrant({ ...grant, user_id: "", reason: "", days: "" });
      await refresh();
    } catch (err) {
      fail(err, "Vergabe fehlgeschlagen.");
    }
  }

  async function doRevoke(e: MockRewardEntitlementItem) {
    setMsg(null);
    try {
      await revokeMockReward(e.id, reason);
      setMsg({ ok: true, text: "Belohnung widerrufen." });
      setReason("");
      await refresh();
    } catch (err) {
      fail(err, "Widerruf fehlgeschlagen.");
    }
  }

  async function doBackfill() {
    if (!plan.data) return;
    setMsg(null);
    try {
      const r = await applyMockRewardBackfill({ plan_id: plan.data.plan_id, reason: backfillReason });
      setMsg({ ok: true, text: `Nachholung abgeschlossen: ${r.granted} von ${r.eligible} vergeben.` });
      setBackfillReason("");
      await refresh();
    } catch (err) {
      fail(err, "Nachholung fehlgeschlagen.");
    }
  }

  const productOptions = rules.data?.products ?? [];

  return (
    <section className="space-y-4" data-testid="admin-mock-rewards">
      <div>
        <h2 className="text-lg font-semibold text-[var(--admin-text-primary)]">Mock-Belohnungen (Kursabschluss)</h2>
        <p className="text-sm text-[var(--admin-text-secondary)]">
          Wer einen Kurs vollständig abschließt und die passende Medaille besitzt, erhält kostenlosen Zugang zu den Mock Modelltests der Regel. Keine Zahlung, keine Bestellung. Nur Super Admin.
        </p>
      </div>
      {msg && <p className={`rounded-lg px-3 py-2 text-sm ${msg.ok ? "bg-[var(--admin-success)]/15 text-[var(--admin-success)]" : "bg-[var(--admin-danger)]/15 text-[var(--admin-danger)]"}`} role="status" data-testid="mr-msg">{msg.text}</p>}

      <AdminCard className="overflow-x-auto p-0">
        {rules.isLoading ? <div className="p-6"><Loader2 className="animate-spin text-[var(--admin-text-muted)]" /></div> : rules.isError ? (
          <p className="p-6 text-sm text-[var(--admin-danger)]">{apiErrorMessage(rules.error, "Nur für Super Admin.")}</p>
        ) : (
          <table className="w-full min-w-[900px] text-left text-sm" data-testid="mr-rules">
            <thead className="text-[11px] uppercase tracking-wide text-[var(--admin-text-muted)]">
              <tr className="border-b border-[var(--admin-border)]">{["Niveau", "Medaille", "Freigeschaltete Tests", "Gültigkeit (Tage)", "Bestehende Absolventen", "Vergeben", "Aktiv"].map((h) => <th key={h} className="px-4 py-3">{h}</th>)}</tr>
            </thead>
            <tbody>
              {rules.data!.rules.map((r) => {
                const medals = rules.data!.medals.filter((m) => m.condition_params?.level === r.course_level);
                return (
                  <tr key={r.course_level} className="border-b border-[var(--admin-border)] align-top last:border-0" data-testid={`mr-rule-${r.course_level}`}>
                    <td className="px-4 py-3 font-semibold text-[var(--admin-text-primary)]">{r.course_level}</td>
                    <td className="px-4 py-3">
                      <AdminSelect value={r.medal?.id ?? ""} onChange={(e) => saveRule(r, { achievement_id: e.target.value || null })} aria-label={`Medaille ${r.course_level}`} data-testid={`mr-medal-${r.course_level}`}>
                        <option value="">— keine —</option>
                        {medals.map((m) => <option key={m.id} value={m.id}>{m.name_de}{m.is_active ? "" : " (inaktiv)"}</option>)}
                      </AdminSelect>
                      {r.medal && <p className="mt-1 text-xs text-[var(--admin-text-muted)]">{r.medal.owners} Inhaber{r.medal.is_active ? "" : " · Medaille inaktiv"}</p>}
                    </td>
                    <td className="px-4 py-3">
                      <AdminSelect value={r.product ?? ""} onChange={(e) => saveRule(r, { product: e.target.value || null })} aria-label={`Produkt ${r.course_level}`} data-testid={`mr-product-${r.course_level}`}>
                        <option value="">— keine Tests (vorgemerkt) —</option>
                        {productOptions.map((p) => <option key={p.code} value={p.code}>{p.label}</option>)}
                      </AdminSelect>
                      <p className="mt-1 text-xs text-[var(--admin-text-muted)]">{r.product ? `${r.published_tests} veröffentlicht` : "wird nur gespeichert"}</p>
                    </td>
                    <td className="px-4 py-3">
                      <AdminInput type="number" min={1} max={3650} placeholder="unbegrenzt" defaultValue={r.valid_days ?? ""} key={`${r.course_level}-${r.valid_days}`} className="w-28"
                                  onBlur={(e) => { const v = e.target.value.trim(); const n = v ? Number(v) : null; if (n !== r.valid_days) void saveRule(r, { valid_days: n }); }}
                                  aria-label={`Gültigkeit ${r.course_level}`} data-testid={`mr-days-${r.course_level}`} />
                    </td>
                    <td className="px-4 py-3">
                      <label className="flex items-center gap-1.5 text-xs text-[var(--admin-text-secondary)]">
                        <AdminCheckbox checked={r.grant_existing} onCheckedChange={(v) => saveRule(r, { grant_existing: Boolean(v) })} /> sofort vergeben
                      </label>
                    </td>
                    <td className="px-4 py-3 text-xs text-[var(--admin-text-secondary)]">{r.active} aktiv · {r.revoked} widerrufen</td>
                    <td className="px-4 py-3">
                      <label className="flex items-center gap-1.5 text-xs text-[var(--admin-text-primary)]">
                        <AdminCheckbox checked={r.is_enabled} onCheckedChange={(v) => saveRule(r, { is_enabled: Boolean(v) })} data-testid={`mr-enabled-${r.course_level}`} /> {r.is_enabled ? "an" : "aus"}
                      </label>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </AdminCard>

      <AdminCard>
        <h3 className="mb-3 text-sm font-semibold text-[var(--admin-text-primary)]">Manuell vergeben</h3>
        <div className="grid gap-3 md:grid-cols-[2fr_1fr_1fr_3fr_auto]">
          <div><AdminLabel>Student-ID (UUID)</AdminLabel><AdminInput value={grant.user_id} onChange={(e) => setGrant({ ...grant, user_id: e.target.value })} data-testid="mr-grant-user" /></div>
          <div><AdminLabel>Niveau</AdminLabel>
            <AdminSelect value={grant.course_level} onChange={(e) => setGrant({ ...grant, course_level: e.target.value })} data-testid="mr-grant-level">{LEVELS.map((l) => <option key={l}>{l}</option>)}</AdminSelect></div>
          <div><AdminLabel>Tage (leer = Regel)</AdminLabel><AdminInput type="number" min={1} max={3650} value={grant.days} onChange={(e) => setGrant({ ...grant, days: e.target.value })} /></div>
          <div><AdminLabel>Begründung</AdminLabel><AdminInput value={grant.reason} placeholder={REASON_HINT} onChange={(e) => setGrant({ ...grant, reason: e.target.value })} data-testid="mr-grant-reason" /></div>
          <div className="flex items-end"><AdminButton onClick={doGrant} disabled={!grant.user_id.trim() || grant.reason.trim().length < 5} data-testid="mr-grant">Vergeben</AdminButton></div>
        </div>
      </AdminCard>

      <AdminCard>
        <div className="mb-3 flex flex-wrap items-end gap-3">
          <div className="w-60"><AdminLabel>Student suchen</AdminLabel>
            <div className="relative"><Search size={14} className="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 text-[var(--admin-text-muted)]" />
              <AdminInput className="pl-8" value={q} placeholder="Name oder E-Mail" onChange={(e) => { setQ(e.target.value); setPage(1); }} data-testid="mr-search" /></div></div>
          <div><AdminLabel>Niveau</AdminLabel>
            <AdminSelect value={level} onChange={(e) => { setLevel(e.target.value); setPage(1); }} data-testid="mr-filter-level"><option value="">Alle</option>{LEVELS.map((l) => <option key={l}>{l}</option>)}</AdminSelect></div>
          <div><AdminLabel>Status</AdminLabel>
            <AdminSelect value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }} data-testid="mr-filter-status"><option value="">Alle</option><option value="ACTIVE">Aktiv</option><option value="REVOKED">Widerrufen</option></AdminSelect></div>
          <div className="min-w-[220px] flex-1"><AdminLabel>Begründung für Widerruf</AdminLabel><AdminInput value={reason} placeholder={REASON_HINT} onChange={(e) => setReason(e.target.value)} data-testid="mr-revoke-reason" /></div>
        </div>
        {list.isLoading ? <Loader2 className="animate-spin text-[var(--admin-text-muted)]" /> : list.isError ? (
          <p className="text-sm text-[var(--admin-danger)]">{apiErrorMessage(list.error, "Konnte nicht geladen werden.")}</p>
        ) : (list.data?.items ?? []).length === 0 ? (
          <p className="text-sm text-[var(--admin-text-muted)]" data-testid="mr-empty">Keine Belohnungen gefunden.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[820px] text-left text-sm" data-testid="mr-list">
              <thead className="text-[11px] uppercase tracking-wide text-[var(--admin-text-muted)]"><tr>{["Student", "Niveau", "Tests", "Quelle", "Vergeben", "Gültig bis", "Status", ""].map((h, i) => <th key={i} className="px-3 py-2">{h}</th>)}</tr></thead>
              <tbody>
                {list.data!.items.map((e) => (
                  <tr key={e.id} className="border-t border-[var(--admin-border)]" data-testid="mr-row" data-level={e.course_level} data-status={e.status}>
                    <td className="px-3 py-2"><button type="button" className="text-left hover:underline" onClick={() => setUserId(e.user_id)}><p className="text-[var(--admin-text-primary)]">{e.name}</p><p className="text-xs text-[var(--admin-text-muted)]">{e.email}</p></button></td>
                    <td className="px-3 py-2 font-semibold text-[var(--admin-text-primary)]">{e.course_level}</td>
                    <td className="px-3 py-2 text-xs text-[var(--admin-text-secondary)]">{e.product_label ?? "—"}</td>
                    <td className="px-3 py-2 text-xs text-[var(--admin-text-secondary)]">{SOURCE_LABEL[e.source] ?? e.source}</td>
                    <td className="px-3 py-2 text-xs text-[var(--admin-text-secondary)]">{dt(e.granted_at)}</td>
                    <td className="px-3 py-2 text-xs text-[var(--admin-text-secondary)]">{e.expires_at ? dt(e.expires_at) : "unbegrenzt"}</td>
                    <td className="px-3 py-2 text-xs"><span className={`rounded-full px-2 py-0.5 font-semibold ${e.effective ? "bg-[var(--admin-success)]/15 text-[var(--admin-success)]" : "bg-white/10 text-[var(--admin-text-muted)]"}`}>{e.status === "REVOKED" ? "widerrufen" : e.effective ? "aktiv" : "abgelaufen"}</span></td>
                    <td className="px-3 py-2">
                      <div className="flex gap-1.5">
                        <AdminButton size="sm" variant="secondary" onClick={() => setHistoryFor(e)} aria-label="Verlauf"><History size={13} /></AdminButton>
                        {e.status === "ACTIVE" && <AdminButton size="sm" variant="secondary" onClick={() => doRevoke(e)} disabled={reason.trim().length < 5} data-testid="mr-revoke">Widerrufen</AdminButton>}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="mt-3 flex items-center justify-between text-xs text-[var(--admin-text-secondary)]">
              <span>{list.data!.total} Einträge</span>
              <div className="flex gap-2">
                <AdminButton size="sm" variant="secondary" disabled={page <= 1} onClick={() => setPage(page - 1)}>Zurück</AdminButton>
                <AdminButton size="sm" variant="secondary" disabled={page * 25 >= list.data!.total} onClick={() => setPage(page + 1)}>Weiter</AdminButton>
              </div>
            </div>
          </div>
        )}
      </AdminCard>

      {historyFor && (
        <AdminCard data-testid="mr-history">
          <div className="mb-2 flex items-center justify-between">
            <h3 className="text-sm font-semibold text-[var(--admin-text-primary)]">Verlauf — {historyFor.name} · {historyFor.course_level}</h3>
            <button type="button" onClick={() => setHistoryFor(null)} aria-label="Schließen" className="rounded-lg p-1.5 text-[var(--admin-text-secondary)] hover:bg-white/5"><X size={16} /></button>
          </div>
          {history.isLoading ? <Loader2 className="animate-spin text-[var(--admin-text-muted)]" /> : (
            <ul className="space-y-1 text-xs text-[var(--admin-text-secondary)]">
              {(history.data ?? []).map((h, i) => <li key={i}><b>{h.action}</b> · {SOURCE_LABEL[h.source] ?? h.source} · {dt(h.at)}{h.reason ? ` · ${h.reason}` : ""}</li>)}
            </ul>
          )}
        </AdminCard>
      )}

      {userId && (
        <AdminCard data-testid="mr-user">
          <div className="mb-2 flex items-center justify-between">
            <h3 className="text-sm font-semibold text-[var(--admin-text-primary)]">{userView.data ? `${userView.data.user.name} (${userView.data.user.email ?? ""})` : "Student"}</h3>
            <button type="button" onClick={() => setUserId(null)} aria-label="Schließen" className="rounded-lg p-1.5 text-[var(--admin-text-secondary)] hover:bg-white/5"><X size={16} /></button>
          </div>
          {userView.isLoading ? <Loader2 className="animate-spin text-[var(--admin-text-muted)]" /> : userView.data && (
            <div className="space-y-2 text-xs text-[var(--admin-text-secondary)]">
              <p><b>Medaillen:</b> {userView.data.medals.length ? userView.data.medals.map((m) => `${m.name_de} (${dt(m.awarded_at)})`).join(", ") : "keine"}</p>
              <p><b>Freigeschaltete Niveaus:</b> {userView.data.unlocked_levels.length ? userView.data.unlocked_levels.join(", ") : "keine"}</p>
              <p><b>Belohnungen:</b> {userView.data.rewards.length ? userView.data.rewards.map((r) => `${r.course_level} ${r.status}${r.effective ? "" : " (nicht wirksam)"} seit ${dt(r.granted_at)}`).join(" · ") : "keine"}</p>
            </div>
          )}
        </AdminCard>
      )}

      <AdminCard>
        <h3 className="text-sm font-semibold text-[var(--admin-text-primary)]">Nachholung für frühere Absolventen</h3>
        <p className="mb-3 text-xs text-[var(--admin-text-secondary)]">Zuerst der Probelauf (schreibt nichts). Danach wird genau dieser Plan mit Plan-ID und Begründung ausgeführt. Zahlungen und bezahlter Zugang bleiben unberührt.</p>
        <AdminButton variant="secondary" onClick={() => plan.refetch()} disabled={plan.isFetching} data-testid="mr-plan">{plan.isFetching ? <Loader2 size={14} className="animate-spin" /> : null} Probelauf</AdminButton>
        {plan.isError && <p className="mt-2 text-sm text-[var(--admin-danger)]">{apiErrorMessage(plan.error, "Probelauf fehlgeschlagen.")}</p>}
        {plan.data && (
          <div className="mt-3 space-y-2" data-testid="mr-plan-result">
            <p className="text-sm text-[var(--admin-text-primary)]">Plan <code>{plan.data.plan_id}</code> · {plan.data.total_eligible} berechtigt</p>
            <ul className="text-xs text-[var(--admin-text-secondary)]">
              {plan.data.levels.map((l) => <li key={l.course_level}>{l.course_level}: {l.eligible} berechtigt · {l.medal_holders} Medaillen-Inhaber · {l.already_rewarded} bereits belohnt · {l.medal_but_course_incomplete} Kurs nicht abgeschlossen</li>)}
              {plan.data.levels.length === 0 && <li>Keine aktivierte Regel.</li>}
            </ul>
            <div className="flex flex-wrap items-end gap-2">
              <div className="min-w-[260px] flex-1"><AdminLabel>Begründung</AdminLabel><AdminInput value={backfillReason} placeholder={REASON_HINT} onChange={(e) => setBackfillReason(e.target.value)} data-testid="mr-backfill-reason" /></div>
              <AdminButton onClick={doBackfill} disabled={plan.data.total_eligible === 0 || backfillReason.trim().length < 5} data-testid="mr-backfill-apply">Plan ausführen</AdminButton>
            </div>
          </div>
        )}
      </AdminCard>
    </section>
  );
}
