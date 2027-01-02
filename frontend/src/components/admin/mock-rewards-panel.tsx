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
import { tx } from "@/lib/i18n/tx";

const LEVELS = ["A1", "A2", "B1", "B2", "C1"];
const SOURCE_LABEL: Record<string, string> = { AUTO: "automatisch", get BACKFILL() { return tx("Nachholung"); }, ADMIN: "manuell" };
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
      setMsg({ ok: true, text: tx("Regel {0} gespeichert.", rule.course_level) });
      await refresh();
    } catch (err) {
      fail(err, tx("Regel konnte nicht gespeichert werden."));
    }
  }

  async function doGrant() {
    setMsg(null);
    try {
      await grantMockReward({ user_id: grant.user_id.trim(), course_level: grant.course_level, reason: grant.reason, expires_in_days: grant.days ? Number(grant.days) : null });
      setMsg({ ok: true, text: tx("Belohnung vergeben.") });
      setGrant({ ...grant, user_id: "", reason: "", days: "" });
      await refresh();
    } catch (err) {
      fail(err, tx("Vergabe fehlgeschlagen."));
    }
  }

  async function doRevoke(e: MockRewardEntitlementItem) {
    setMsg(null);
    try {
      await revokeMockReward(e.id, reason);
      setMsg({ ok: true, text: tx("Belohnung widerrufen.") });
      setReason("");
      await refresh();
    } catch (err) {
      fail(err, tx("Widerruf fehlgeschlagen."));
    }
  }

  async function doBackfill() {
    if (!plan.data) return;
    setMsg(null);
    try {
      const r = await applyMockRewardBackfill({ plan_id: plan.data.plan_id, reason: backfillReason });
      setMsg({ ok: true, text: tx("Nachholung abgeschlossen: {0} von {1} vergeben.", r.granted, r.eligible) });
      setBackfillReason("");
      await refresh();
    } catch (err) {
      fail(err, tx("Nachholung fehlgeschlagen."));
    }
  }

  const productOptions = rules.data?.products ?? [];

  return (
    <section className="space-y-4" data-testid="admin-mock-rewards">
      <div>
        <h2 className="text-lg font-semibold text-[var(--admin-text-primary)]">{tx("Mock-Belohnungen (Kursabschluss)")}</h2>
        <p className="text-sm text-[var(--admin-text-secondary)]">
          {tx("Wer einen Kurs vollständig abschließt und die passende Medaille besitzt, erhält kostenlosen Zugang zu den Mock Modelltests der Regel. Keine Zahlung, keine Bestellung. Nur Super Admin.")}
        </p>
      </div>
      {msg && <p className={`rounded-lg px-3 py-2 text-sm ${msg.ok ? "bg-[var(--admin-success)]/15 text-[var(--admin-success)]" : "bg-[var(--admin-danger)]/15 text-[var(--admin-danger)]"}`} role="status" data-testid="mr-msg">{msg.text}</p>}

      <AdminCard className="overflow-x-auto p-0">
        {rules.isLoading ? <div className="p-6"><Loader2 className="animate-spin text-[var(--admin-text-muted)]" /></div> : rules.isError ? (
          <p className="p-6 text-sm text-[var(--admin-danger)]">{apiErrorMessage(rules.error, tx("Nur für Super Admin."))}</p>
        ) : (
          <table className="w-full min-w-[900px] text-left text-sm" data-testid="mr-rules">
            <thead className="text-[11px] uppercase tracking-wide text-[var(--admin-text-muted)]">
              <tr className="border-b border-[var(--admin-border)]">{[tx("Niveau"), tx("Medaille"), tx("Freigeschaltete Tests"), tx("Gültigkeit (Tage)"), tx("Bestehende Absolventen"), tx("Vergeben"), tx("Aktiv")].map((h) => <th key={h} className="px-4 py-3">{h}</th>)}</tr>
            </thead>
            <tbody>
              {rules.data!.rules.map((r) => {
                const medals = rules.data!.medals.filter((m) => m.condition_params?.level === r.course_level);
                return (
                  <tr key={r.course_level} className="border-b border-[var(--admin-border)] align-top last:border-0" data-testid={`mr-rule-${r.course_level}`}>
                    <td className="px-4 py-3 font-semibold text-[var(--admin-text-primary)]">{r.course_level}</td>
                    <td className="px-4 py-3">
                      <AdminSelect value={r.medal?.id ?? ""} onChange={(e) => saveRule(r, { achievement_id: e.target.value || null })} aria-label={tx("Medaille {0}", r.course_level)} data-testid={`mr-medal-${r.course_level}`}>
                        <option value="">{tx("— keine —")}</option>
                        {medals.map((m) => <option key={m.id} value={m.id}>{m.name_de}{m.is_active ? "" : " " + tx("(inaktiv)")}</option>)}
                      </AdminSelect>
                      {r.medal && <p className="mt-1 text-xs text-[var(--admin-text-muted)]">{tx("{0} Inhaber{1}", r.medal.owners, r.medal.is_active ? "" : " " + tx("· Medaille inaktiv"))}</p>}
                    </td>
                    <td className="px-4 py-3">
                      <AdminSelect value={r.product ?? ""} onChange={(e) => saveRule(r, { product: e.target.value || null })} aria-label={tx("Produkt {0}", r.course_level)} data-testid={`mr-product-${r.course_level}`}>
                        <option value="">{tx("— keine Tests (vorgemerkt) —")}</option>
                        {productOptions.map((p) => <option key={p.code} value={p.code}>{p.label}</option>)}
                      </AdminSelect>
                      <p className="mt-1 text-xs text-[var(--admin-text-muted)]">{r.product ? tx("{0} veröffentlicht", r.published_tests) : tx("wird nur gespeichert")}</p>
                    </td>
                    <td className="px-4 py-3">
                      <AdminInput type="number" min={1} max={3650} placeholder={tx("unbegrenzt")} defaultValue={r.valid_days ?? ""} key={`${r.course_level}-${r.valid_days}`} className="w-28"
                                  onBlur={(e) => { const v = e.target.value.trim(); const n = v ? Number(v) : null; if (n !== r.valid_days) void saveRule(r, { valid_days: n }); }}
                                  aria-label={tx("Gültigkeit {0}", r.course_level)} data-testid={`mr-days-${r.course_level}`} />
                    </td>
                    <td className="px-4 py-3">
                      <label className="flex items-center gap-1.5 text-xs text-[var(--admin-text-secondary)]">
                        <AdminCheckbox checked={r.grant_existing} onCheckedChange={(v) => saveRule(r, { grant_existing: Boolean(v) })} />{" "}{tx("sofort vergeben")}
                      </label>
                    </td>
                    <td className="px-4 py-3 text-xs text-[var(--admin-text-secondary)]">{tx("{0} aktiv · {1} widerrufen", r.active, r.revoked)}</td>
                    <td className="px-4 py-3">
                      <label className="flex items-center gap-1.5 text-xs text-[var(--admin-text-primary)]">
                        <AdminCheckbox checked={r.is_enabled} onCheckedChange={(v) => saveRule(r, { is_enabled: Boolean(v) })} data-testid={`mr-enabled-${r.course_level}`} /> {r.is_enabled ? tx("an") : tx("aus")}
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
        <h3 className="mb-3 text-sm font-semibold text-[var(--admin-text-primary)]">{tx("Manuell vergeben")}</h3>
        <div className="grid gap-3 md:grid-cols-[2fr_1fr_1fr_3fr_auto]">
          <div><AdminLabel>{tx("Student-ID (UUID)")}</AdminLabel><AdminInput value={grant.user_id} onChange={(e) => setGrant({ ...grant, user_id: e.target.value })} data-testid="mr-grant-user" /></div>
          <div><AdminLabel>{tx("Niveau")}</AdminLabel>
            <AdminSelect value={grant.course_level} onChange={(e) => setGrant({ ...grant, course_level: e.target.value })} data-testid="mr-grant-level">{LEVELS.map((l) => <option key={l}>{l}</option>)}</AdminSelect></div>
          <div><AdminLabel>{tx("Tage (leer = Regel)")}</AdminLabel><AdminInput type="number" min={1} max={3650} value={grant.days} onChange={(e) => setGrant({ ...grant, days: e.target.value })} /></div>
          <div><AdminLabel>{tx("Begründung")}</AdminLabel><AdminInput value={grant.reason} placeholder={tx(REASON_HINT)} onChange={(e) => setGrant({ ...grant, reason: e.target.value })} data-testid="mr-grant-reason" /></div>
          <div className="flex items-end"><AdminButton onClick={doGrant} disabled={!grant.user_id.trim() || grant.reason.trim().length < 5} data-testid="mr-grant">{tx("Vergeben")}</AdminButton></div>
        </div>
      </AdminCard>

      <AdminCard>
        <div className="mb-3 flex flex-wrap items-end gap-3">
          <div className="w-60"><AdminLabel>{tx("Student suchen")}</AdminLabel>
            <div className="relative"><Search size={14} className="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 text-[var(--admin-text-muted)]" />
              <AdminInput className="pl-8" value={q} placeholder={tx("Name oder E-Mail")} onChange={(e) => { setQ(e.target.value); setPage(1); }} data-testid="mr-search" /></div></div>
          <div><AdminLabel>{tx("Niveau")}</AdminLabel>
            <AdminSelect value={level} onChange={(e) => { setLevel(e.target.value); setPage(1); }} data-testid="mr-filter-level"><option value="">{tx("Alle")}</option>{LEVELS.map((l) => <option key={l}>{l}</option>)}</AdminSelect></div>
          <div><AdminLabel>{tx("Status")}</AdminLabel>
            <AdminSelect value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }} data-testid="mr-filter-status"><option value="">{tx("Alle")}</option><option value="ACTIVE">{tx("Aktiv")}</option><option value="REVOKED">{tx("Widerrufen")}</option></AdminSelect></div>
          <div className="min-w-[220px] flex-1"><AdminLabel>{tx("Begründung für Widerruf")}</AdminLabel><AdminInput value={reason} placeholder={tx(REASON_HINT)} onChange={(e) => setReason(e.target.value)} data-testid="mr-revoke-reason" /></div>
        </div>
        {list.isLoading ? <Loader2 className="animate-spin text-[var(--admin-text-muted)]" /> : list.isError ? (
          <p className="text-sm text-[var(--admin-danger)]">{apiErrorMessage(list.error, tx("Konnte nicht geladen werden."))}</p>
        ) : (list.data?.items ?? []).length === 0 ? (
          <p className="text-sm text-[var(--admin-text-muted)]" data-testid="mr-empty">{tx("Keine Belohnungen gefunden.")}</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[820px] text-left text-sm" data-testid="mr-list">
              <thead className="text-[11px] uppercase tracking-wide text-[var(--admin-text-muted)]"><tr>{[tx("Student"), tx("Niveau"), tx("Tests"), tx("Quelle"), tx("Vergeben"), tx("Gültig bis"), tx("Status"), ""].map((h, i) => <th key={i} className="px-3 py-2">{h}</th>)}</tr></thead>
              <tbody>
                {list.data!.items.map((e) => (
                  <tr key={e.id} className="border-t border-[var(--admin-border)]" data-testid="mr-row" data-level={e.course_level} data-status={e.status}>
                    <td className="px-3 py-2"><button type="button" className="text-left hover:underline" onClick={() => setUserId(e.user_id)}><p className="text-[var(--admin-text-primary)]">{e.name}</p><p className="text-xs text-[var(--admin-text-muted)]">{e.email}</p></button></td>
                    <td className="px-3 py-2 font-semibold text-[var(--admin-text-primary)]">{e.course_level}</td>
                    <td className="px-3 py-2 text-xs text-[var(--admin-text-secondary)]">{e.product_label ?? "—"}</td>
                    <td className="px-3 py-2 text-xs text-[var(--admin-text-secondary)]">{SOURCE_LABEL[e.source] ?? e.source}</td>
                    <td className="px-3 py-2 text-xs text-[var(--admin-text-secondary)]">{dt(e.granted_at)}</td>
                    <td className="px-3 py-2 text-xs text-[var(--admin-text-secondary)]">{e.expires_at ? dt(e.expires_at) : tx("unbegrenzt")}</td>
                    <td className="px-3 py-2 text-xs"><span className={`rounded-full px-2 py-0.5 font-semibold ${e.effective ? "bg-[var(--admin-success)]/15 text-[var(--admin-success)]" : "bg-white/10 text-[var(--admin-text-muted)]"}`}>{e.status === "REVOKED" ? tx("widerrufen") : e.effective ? tx("aktiv") : tx("abgelaufen")}</span></td>
                    <td className="px-3 py-2">
                      <div className="flex gap-1.5">
                        <AdminButton size="sm" variant="secondary" onClick={() => setHistoryFor(e)} aria-label={tx("Verlauf")}><History size={13} /></AdminButton>
                        {e.status === "ACTIVE" && <AdminButton size="sm" variant="secondary" onClick={() => doRevoke(e)} disabled={reason.trim().length < 5} data-testid="mr-revoke">{tx("Widerrufen")}</AdminButton>}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="mt-3 flex items-center justify-between text-xs text-[var(--admin-text-secondary)]">
              <span>{tx("{0} Einträge", list.data!.total)}</span>
              <div className="flex gap-2">
                <AdminButton size="sm" variant="secondary" disabled={page <= 1} onClick={() => setPage(page - 1)}>{tx("Zurück")}</AdminButton>
                <AdminButton size="sm" variant="secondary" disabled={page * 25 >= list.data!.total} onClick={() => setPage(page + 1)}>{tx("Weiter")}</AdminButton>
              </div>
            </div>
          </div>
        )}
      </AdminCard>

      {historyFor && (
        <AdminCard data-testid="mr-history">
          <div className="mb-2 flex items-center justify-between">
            <h3 className="text-sm font-semibold text-[var(--admin-text-primary)]">{tx("Verlauf — {0} · {1}", historyFor.name, historyFor.course_level)}</h3>
            <button type="button" onClick={() => setHistoryFor(null)} aria-label={tx("Schließen")} className="rounded-lg p-1.5 text-[var(--admin-text-secondary)] hover:bg-white/5"><X size={16} /></button>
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
            <h3 className="text-sm font-semibold text-[var(--admin-text-primary)]">{userView.data ? `${userView.data.user.name} (${userView.data.user.email ?? ""})` : tx("Student")}</h3>
            <button type="button" onClick={() => setUserId(null)} aria-label={tx("Schließen")} className="rounded-lg p-1.5 text-[var(--admin-text-secondary)] hover:bg-white/5"><X size={16} /></button>
          </div>
          {userView.isLoading ? <Loader2 className="animate-spin text-[var(--admin-text-muted)]" /> : userView.data && (
            <div className="space-y-2 text-xs text-[var(--admin-text-secondary)]">
              <p><b>{tx("Medaillen:")}</b> {userView.data.medals.length ? userView.data.medals.map((m) => `${m.name_de} (${dt(m.awarded_at)})`).join(", ") : tx("keine")}</p>
              <p><b>{tx("Freigeschaltete Niveaus:")}</b> {userView.data.unlocked_levels.length ? userView.data.unlocked_levels.join(", ") : tx("keine")}</p>
              <p><b>{tx("Belohnungen:")}</b> {userView.data.rewards.length ? userView.data.rewards.map((r) => tx("{0} {1}{2} seit {3}", r.course_level, r.status, r.effective ? "" : " " + tx("(nicht wirksam)"), dt(r.granted_at))).join(" · ") : tx("keine")}</p>
            </div>
          )}
        </AdminCard>
      )}

      <AdminCard>
        <h3 className="text-sm font-semibold text-[var(--admin-text-primary)]">{tx("Nachholung für frühere Absolventen")}</h3>
        <p className="mb-3 text-xs text-[var(--admin-text-secondary)]">{tx("Zuerst der Probelauf (schreibt nichts). Danach wird genau dieser Plan mit Plan-ID und Begründung ausgeführt. Zahlungen und bezahlter Zugang bleiben unberührt.")}</p>
        <AdminButton variant="secondary" onClick={() => plan.refetch()} disabled={plan.isFetching} data-testid="mr-plan">{plan.isFetching ? <Loader2 size={14} className="animate-spin" /> : null}{" "}{tx("Probelauf")}</AdminButton>
        {plan.isError && <p className="mt-2 text-sm text-[var(--admin-danger)]">{apiErrorMessage(plan.error, tx("Probelauf fehlgeschlagen."))}</p>}
        {plan.data && (
          <div className="mt-3 space-y-2" data-testid="mr-plan-result">
            <p className="text-sm text-[var(--admin-text-primary)]">{tx("Plan {0} · {1} berechtigt", <code>{plan.data.plan_id}</code>, plan.data.total_eligible)}</p>
            <ul className="text-xs text-[var(--admin-text-secondary)]">
              {plan.data.levels.map((l) => <li key={l.course_level}>{tx("{0}: {1} berechtigt · {2} Medaillen-Inhaber · {3} bereits belohnt · {4} Kurs nicht abgeschlossen", l.course_level, l.eligible, l.medal_holders, l.already_rewarded, l.medal_but_course_incomplete)}</li>)}
              {plan.data.levels.length === 0 && <li>{tx("Keine aktivierte Regel.")}</li>}
            </ul>
            <div className="flex flex-wrap items-end gap-2">
              <div className="min-w-[260px] flex-1"><AdminLabel>{tx("Begründung")}</AdminLabel><AdminInput value={backfillReason} placeholder={tx(REASON_HINT)} onChange={(e) => setBackfillReason(e.target.value)} data-testid="mr-backfill-reason" /></div>
              <AdminButton onClick={doBackfill} disabled={plan.data.total_eligible === 0 || backfillReason.trim().length < 5} data-testid="mr-backfill-apply">{tx("Plan ausführen")}</AdminButton>
            </div>
          </div>
        )}
      </AdminCard>
    </section>
  );
}
