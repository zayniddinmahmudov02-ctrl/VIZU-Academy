"use client";

import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";

import { AdminButton, AdminCheckbox, AdminInput, AdminSelect, AdminTextarea } from "@/components/admin/admin-ui";
import * as api from "@/features/admin/services/economy-admin-service";
import { Badge, Col, DataTable, ErrorBox, Field, fmt, fmtDate, fromIso, MsgLine, Pager, ReasonAction, Section, statusTone, Tile, toInt, toIso, useRun } from "./ui";
import { tx } from "@/lib/i18n/tx";

const LEVELS = ["A1", "A2", "B1", "B2", "C1"];

// ───────────────────────────── Reward rules ─────────────────────────────

interface RuleForm { code: string; name: string; description: string; event_type: string; amount: string; level: string; min_score: string; daily_limit: string; weekly_limit: string; monthly_limit: string; max_total: string; priority: string; campaign: string; starts_at: string; ends_at: string; repeatable: boolean; is_active: boolean }
const EMPTY_RULE: RuleForm = { code: "", name: "", description: "", event_type: "lesson_completed", amount: "", level: "", min_score: "", daily_limit: "", weekly_limit: "", monthly_limit: "", max_total: "", priority: "0", campaign: "", starts_at: "", ends_at: "", repeatable: false, is_active: false };

function rulePayload(f: RuleForm): Partial<api.RewardRule> {
  return { code: f.code.trim(), name: f.name.trim(), description: f.description.trim() || null, event_type: f.event_type, amount: toInt(f.amount) ?? 0, level: f.level || null, min_score: toInt(f.min_score),
    daily_limit: toInt(f.daily_limit), weekly_limit: toInt(f.weekly_limit), monthly_limit: toInt(f.monthly_limit), max_total: toInt(f.max_total), priority: toInt(f.priority) ?? 0, campaign: f.campaign.trim() || null,
    starts_at: toIso(f.starts_at), ends_at: toIso(f.ends_at), repeatable: f.repeatable, is_active: f.is_active };
}

export function RulesTab() {
  const qc = useQueryClient();
  const rules = useQuery({ queryKey: ["eco-rules"], queryFn: api.getRules });
  const { run, busy, msg } = useRun(() => qc.invalidateQueries({ queryKey: ["eco-rules"] }));
  const [editing, setEditing] = useState<string | null>(null);
  const [form, setForm] = useState<RuleForm>(EMPTY_RULE);
  const set = (k: keyof RuleForm, v: string | boolean) => setForm((f) => ({ ...f, [k]: v }));
  const [pvEvent, setPvEvent] = useState("lesson_completed");
  const [pvScore, setPvScore] = useState("");
  const [pvLevel, setPvLevel] = useState("");
  const [pv, setPv] = useState<{ would_pay: number; rule: string | null; candidates: string[] } | null>(null);
  const preview = useRun();
  const cols: Col<api.RewardRule>[] = [
    { head: tx("Code"), cell: (r) => r.code }, { head: tx("Ereignis"), cell: (r) => r.event_type },
    { head: "VC", cell: (r) => fmt(r.amount), className: "text-right" },
    { head: tx("Level"), cell: (r) => r.level ?? "alle" },
    { head: tx("Limits (Tag/Woche/Monat/Gesamt)"), cell: (r) => [r.daily_limit, r.weekly_limit, r.monthly_limit, r.max_total].map((x) => x ?? "–").join(" / ") },
    { head: tx("Priorität"), cell: (r) => r.priority, className: "text-right" },
    { head: tx("Aktiv"), cell: (r) => <Badge tone={r.is_active ? "good" : "neutral"}>{r.is_active ? tx("aktiv") : tx("inaktiv")}</Badge> },
    { head: "", cell: (r) => (
      <span className="flex gap-2">
        <AdminButton size="sm" variant="secondary" data-testid="eco-rule-edit" onClick={() => { setEditing(r.id); setForm({ code: r.code, name: r.name, description: r.description ?? "", event_type: r.event_type, amount: String(r.amount), level: r.level ?? "",
          min_score: r.min_score == null ? "" : String(r.min_score), daily_limit: r.daily_limit == null ? "" : String(r.daily_limit), weekly_limit: r.weekly_limit == null ? "" : String(r.weekly_limit),
          monthly_limit: r.monthly_limit == null ? "" : String(r.monthly_limit), max_total: r.max_total == null ? "" : String(r.max_total), priority: String(r.priority), campaign: r.campaign ?? "",
          starts_at: fromIso(r.starts_at), ends_at: fromIso(r.ends_at), repeatable: r.repeatable, is_active: r.is_active }); }}>{tx("Bearbeiten")}</AdminButton>
        <AdminButton size="sm" variant="ghost" data-testid="eco-rule-toggle" disabled={busy} onClick={() => run(() => api.updateRule(r.id, { is_active: !r.is_active }), r.is_active ? tx("Regel deaktiviert.") : tx("Regel aktiviert."))}>{r.is_active ? tx("Deaktivieren") : tx("Aktivieren")}</AdminButton>
      </span>) },
  ];
  const events = rules.data?.event_types ?? ["lesson_completed"];
  return (
    <div className="space-y-4" data-testid="eco-rules">
      <Section title={tx("Offizielle Belohnungstabelle (14 Regeln)")}>
        <p className="mb-2 text-xs text-[var(--admin-text-muted)]">{tx("Lektion 10 · Tageslogin 2 · 7-Tage-Serie 20 · Kreuzworträtsel 5 · je 10 Wörter 1 · je 10 Min. Musik 5 · Film (95 %) 20 · Modelltest 10 · Buch (10 Seiten) 4 · Dame 3 · Battle 3 · Videolektion (90 %) 3 · Kurskauf 20 · Mock-Test-Kauf 20 VC. Die Regeln sind nach der Installation INAKTIV: Erst dieser Schalter startet die Auszahlung. Beträge und Limits bleiben einzeln änderbar.")}</p>
        <div className="flex flex-wrap gap-2">
          <AdminButton data-testid="eco-official-on" disabled={busy} onClick={() => run(() => api.setOfficialRules(true), tx("Offizielle Regeln eingeschaltet."))}>{tx("Alle offiziellen Regeln einschalten")}</AdminButton>
          <AdminButton variant="danger" data-testid="eco-official-off" disabled={busy} onClick={() => run(() => api.setOfficialRules(false), tx("Offizielle Regeln ausgeschaltet."))}>{tx("Alle ausschalten")}</AdminButton>
        </div>
      </Section>
      <Section title={tx("Belohnungsregeln (niemand erhält automatisch VC; neue Regeln sind zunächst inaktiv)")}>
        <p className="mb-2 text-xs text-[var(--admin-text-muted)]">{tx("Pro Nutzer und Ereignis wird höchstens einmal belohnt. Wiederholbare Tests / Multilevel-Versuche: bitte ein Tageslimit setzen.")}</p>
        <MsgLine msg={msg} />
        <ErrorBox error={rules.error} />
        <DataTable cols={cols} rows={rules.data?.items ?? []} />
      </Section>
      <Section title={editing ? tx("Regel bearbeiten") : tx("Neue Regel")}>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          <Field label={tx("Code")}><AdminInput data-testid="eco-rule-code" value={form.code} disabled={!!editing} onChange={(e) => set("code", e.target.value)} /></Field>
          <Field label={tx("Name")}><AdminInput data-testid="eco-rule-name" value={form.name} onChange={(e) => set("name", e.target.value)} /></Field>
          <Field label={tx("Ereignis")}><AdminSelect value={form.event_type} onChange={(e) => set("event_type", e.target.value)}>{events.map((x) => <option key={x}>{x}</option>)}</AdminSelect></Field>
          <Field label={tx("Belohnung (VC)")}><AdminInput type="number" data-testid="eco-rule-amount" value={form.amount} onChange={(e) => set("amount", e.target.value)} /></Field>
          <Field label={tx("Level")}><AdminSelect value={form.level} onChange={(e) => set("level", e.target.value)}><option value="">{tx("alle")}</option>{LEVELS.map((l) => <option key={l}>{l}</option>)}</AdminSelect></Field>
          <Field label={tx("Mindest-Ergebnis (%)")}><AdminInput type="number" value={form.min_score} onChange={(e) => set("min_score", e.target.value)} /></Field>
          <Field label={tx("Tageslimit")}><AdminInput type="number" value={form.daily_limit} onChange={(e) => set("daily_limit", e.target.value)} /></Field>
          <Field label={tx("Wochenlimit")}><AdminInput type="number" value={form.weekly_limit} onChange={(e) => set("weekly_limit", e.target.value)} /></Field>
          <Field label={tx("Monatslimit")}><AdminInput type="number" value={form.monthly_limit} onChange={(e) => set("monthly_limit", e.target.value)} /></Field>
          <Field label={tx("Gesamtlimit (VC)")}><AdminInput type="number" value={form.max_total} onChange={(e) => set("max_total", e.target.value)} /></Field>
          <Field label={tx("Priorität")}><AdminInput type="number" value={form.priority} onChange={(e) => set("priority", e.target.value)} /></Field>
          <Field label={tx("Kampagne")}><AdminInput value={form.campaign} onChange={(e) => set("campaign", e.target.value)} /></Field>
          <Field label={tx("Von")}><AdminInput type="datetime-local" value={form.starts_at} onChange={(e) => set("starts_at", e.target.value)} /></Field>
          <Field label={tx("Bis")}><AdminInput type="datetime-local" value={form.ends_at} onChange={(e) => set("ends_at", e.target.value)} /></Field>
        </div>
        <div className="mt-3"><Field label={tx("Beschreibung")}><AdminTextarea rows={2} value={form.description} onChange={(e) => set("description", e.target.value)} /></Field></div>
        <div className="mt-3 flex flex-wrap gap-6 text-sm text-[var(--admin-text-primary)]">
          <label className="flex items-center gap-2"><AdminCheckbox checked={form.repeatable} onCheckedChange={(v) => set("repeatable", v)} aria-label={tx("Wiederholbar")} />{" "}{tx("Wiederholbar (je Ereignis-Referenz)")}</label>
          <label className="flex items-center gap-2"><AdminCheckbox checked={form.is_active} onCheckedChange={(v) => set("is_active", v)} aria-label={tx("Aktiv")} />{" "}{tx("Aktiv")}</label>
        </div>
        <div className="mt-3 flex gap-2">
          <AdminButton data-testid="eco-rule-save" disabled={busy || !form.code.trim() || !form.name.trim() || !toInt(form.amount)}
            onClick={async () => { if (await run(() => (editing ? api.updateRule(editing, rulePayload(form)) : api.createRule(rulePayload(form))), tx("Regel gespeichert."))) { setEditing(null); setForm(EMPTY_RULE); } }}>{tx("Speichern")}</AdminButton>
          {editing && <AdminButton variant="ghost" onClick={() => { setEditing(null); setForm(EMPTY_RULE); }}>{tx("Abbrechen")}</AdminButton>}
        </div>
      </Section>
      <Section title={tx("Vorschau: Was würde ein Ereignis auszahlen? (ändert nichts)")}>
        <div className="grid gap-3 sm:grid-cols-3">
          <Field label={tx("Ereignis")}><AdminSelect value={pvEvent} onChange={(e) => setPvEvent(e.target.value)}>{events.map((x) => <option key={x}>{x}</option>)}</AdminSelect></Field>
          <Field label={tx("Ergebnis (%)")}><AdminInput type="number" value={pvScore} onChange={(e) => setPvScore(e.target.value)} /></Field>
          <Field label={tx("Level")}><AdminSelect value={pvLevel} onChange={(e) => setPvLevel(e.target.value)}><option value="">–</option>{LEVELS.map((l) => <option key={l}>{l}</option>)}</AdminSelect></Field>
        </div>
        <div className="mt-3 flex flex-wrap items-center gap-3">
          <AdminButton variant="secondary" data-testid="eco-rule-preview" disabled={preview.busy}
            onClick={() => preview.run(async () => setPv(await api.previewRule(pvEvent, toInt(pvScore) ?? undefined, pvLevel)), tx("Vorschau berechnet."))}>{tx("Vorschau")}</AdminButton>
          {pv && <span data-testid="eco-rule-preview-result" className="text-sm text-[var(--admin-text-primary)]">{tx("{0} VC · Regel: {1}{2}", pv.would_pay, pv.rule ?? tx("keine"), pv.candidates.length > 1 ? " " + tx("(weitere: {0})", pv.candidates.slice(1).join(", ")) : "")}</span>}
        </div>
        <div className="mt-2"><MsgLine msg={preview.msg} /></div>
      </Section>
      <RewardHistory events={events} />
    </div>
  );
}

function RewardHistory({ events }: { events: string[] }) {
  const [type, setType] = useState("");
  const [page, setPage] = useState(1);
  const list = useQuery({ queryKey: ["eco-reward-events", type, page], queryFn: () => api.getRewardEvents(type, page) });
  const cols: Col<api.RewardEventRow>[] = [
    { head: tx("Datum"), cell: (e) => fmtDate(e.created_at) }, { head: tx("Ereignis"), cell: (e) => e.event_type }, { head: tx("Regel"), cell: (e) => e.rule },
    { head: tx("Nutzer"), cell: (e) => <span className="break-all font-mono text-xs">{e.user_id}</span> },
    { head: "VC", cell: (e) => fmt(e.amount), className: "text-right" }, { head: "UZS", cell: (e) => fmt(e.amount_uzs), className: "text-right" },
    { head: tx("Referenz"), cell: (e) => <span className="break-all font-mono text-xs">{e.event_ref}</span> },
  ];
  const size = list.data?.page_size ?? 50;
  return (
    <Section title={tx("Belohnungsverlauf (wer hat was für welches Ereignis erhalten)")}>
      <div className="mb-3 max-w-xs"><Field label={tx("Ereignis")}><AdminSelect data-testid="eco-events-filter" value={type} onChange={(e) => { setType(e.target.value); setPage(1); }}><option value="">{tx("alle")}</option>{events.map((x) => <option key={x}>{x}</option>)}</AdminSelect></Field></div>
      <ErrorBox error={list.error} />
      <div data-testid="eco-reward-events"><DataTable cols={cols} rows={list.data?.items ?? []} /></div>
      <Pager page={page} total={list.data?.total ?? 0} size={size} onPage={setPage} />
    </Section>
  );
}

// ───────────────────────────── Cash-out requests ─────────────────────────────

const WITHDRAWAL_STATUSES = ["PENDING", "UNDER_REVIEW", "APPROVED", "PROCESSING", "PAID", "REJECTED", "CANCELLED", "FAILED"];

export function WithdrawalsTab() {
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState<string | null>(null);
  const list = useQuery({ queryKey: ["eco-withdrawals", status, page], queryFn: () => api.getWithdrawals(status, page) });
  const cols: Col<api.WithdrawalRow>[] = [
    { head: tx("Datum"), cell: (w) => fmtDate(w.created_at) },
    { head: tx("Nutzer"), cell: (w) => <span className="break-all font-mono text-xs">{w.user_id}</span> },
    { head: tx("VC brutto"), cell: (w) => fmt(w.vc_gross), className: "text-right" },
    { head: tx("Gebühr"), cell: (w) => fmt(w.vc_fee), className: "text-right" },
    { head: tx("UZS netto"), cell: (w) => fmt(w.uzs_net), className: "text-right" },
    { head: tx("Methode"), cell: (w) => w.payout_method },
    { head: tx("Status"), cell: (w) => <Badge tone={statusTone(w.status)}>{w.status}</Badge> },
    { head: "", cell: (w) => <AdminButton size="sm" variant="secondary" data-testid="eco-withdrawal-open" onClick={() => setSelected(w.id)}>{tx("Öffnen")}</AdminButton> },
  ];
  return (
    <div className="space-y-4" data-testid="eco-withdrawals">
      <Section title={tx("Auszahlungsanträge (nur Super-Admin)")}>
        <p className="mb-2 text-xs text-[var(--admin-text-muted)]">{tx("Solange Cash-out gesperrt ist, können Nutzer keine Anträge stellen und es wird kein VC reserviert.")}</p>
        <div className="mb-3 max-w-xs">
          <Field label={tx("Status")}>
            <AdminSelect value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }}>
              <option value="">{tx("Alle")}</option>
              {WITHDRAWAL_STATUSES.map((s) => <option key={s}>{s}</option>)}
            </AdminSelect>
          </Field>
        </div>
        <ErrorBox error={list.error} />
        <DataTable cols={cols} rows={list.data?.items ?? []} empty={tx("Keine Auszahlungsanträge.")} />
        <Pager page={page} total={list.data?.total ?? 0} size={30} onPage={setPage} />
      </Section>
      {selected && <WithdrawalPanel id={selected} onClose={() => setSelected(null)} />}
    </div>
  );
}

function WithdrawalPanel({ id, onClose }: { id: string; onClose: () => void }) {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["eco-withdrawal", id], queryFn: () => api.getWithdrawal(id) });
  const { run, busy, msg } = useRun(() => { qc.invalidateQueries({ queryKey: ["eco-withdrawal", id] }); qc.invalidateQueries({ queryKey: ["eco-withdrawals"] }); });
  const [ref, setRef] = useState("");
  const [amount, setAmount] = useState("");
  const [reason, setReason] = useState("");
  const w = q.data;
  return (
    <Section title={tx("Auszahlungsantrag")} action={<AdminButton size="sm" variant="ghost" onClick={onClose}>{tx("Schließen")}</AdminButton>}>
      <div data-testid="eco-withdrawal-detail" className="space-y-3">
        <ErrorBox error={q.error} />
        {w && (
          <>
            <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
              <Tile label={tx("Status")} value={<Badge tone={statusTone(w.status)}>{w.status}</Badge>} />
              <Tile label={tx("VC brutto / Gebühr / netto")} value={`${fmt(w.vc_gross)} / ${fmt(w.vc_fee)} / ${fmt(w.vc_net)}`} />
              <Tile label={tx("Kurs → UZS netto")} value={`${w.rate_uzs_per_vc} → ${fmt(w.uzs_net)}`} />
              <Tile label={tx("KYC / Konto")} value={`${w.kyc_status} / ${w.account_verified ? "verifiziert" : "nicht verifiziert"}`} />
            </div>
            <p className="break-all text-sm text-[var(--admin-text-primary)]">{tx("Kontoinhaber: {0} · Konto: {1}", w.account_holder ?? "–", w.account_number ?? w.payout_account ?? "–")}</p>
            <p className="text-sm text-[var(--admin-text-secondary)]">{tx("Herkunft:")}{" "}{w.items.map((i) => `${i.category} ${fmt(i.vc_amount)}`).join(", ") || "–"}</p>
            {w.payouts.length > 0 && <DataTable cols={[
              { head: tx("Versuch"), cell: (p: (typeof w.payouts)[number]) => p.attempt_no }, { head: tx("Anbieter"), cell: (p) => p.provider }, { head: tx("Status"), cell: (p) => p.status },
              { head: tx("Referenz"), cell: (p) => p.reference ?? "" }, { head: tx("Detail"), cell: (p) => p.detail ?? "" }]} rows={w.payouts} />}
            <MsgLine msg={msg} />
            <div className="flex flex-wrap gap-2">
              {w.status === "PENDING" && <AdminButton size="sm" variant="secondary" data-testid="eco-wd-review" disabled={busy} onClick={() => run(() => api.reviewWithdrawal(id, "start_review"), tx("Prüfung gestartet."))}>{tx("Prüfung starten")}</AdminButton>}
              {["PENDING", "UNDER_REVIEW"].includes(w.status) && <AdminButton size="sm" data-testid="eco-wd-approve" disabled={busy} onClick={() => run(() => api.reviewWithdrawal(id, "approve"), tx("Antrag genehmigt."))}>{tx("Genehmigen")}</AdminButton>}
              {["PENDING", "UNDER_REVIEW", "APPROVED", "FAILED"].includes(w.status) && <ReasonAction label={tx("Ablehnen")} variant="danger" testId="eco-wd-reject" minLength={5} busy={busy} onSubmit={(r) => run(() => api.reviewWithdrawal(id, "reject", r), tx("Antrag abgelehnt, VC freigegeben."))} />}
              {["APPROVED", "FAILED"].includes(w.status) && <AdminButton size="sm" variant="secondary" data-testid="eco-wd-payout-start" disabled={busy} onClick={() => run(() => api.startPayout(id), tx("Auszahlung gestartet."))}>{tx("Auszahlung starten")}</AdminButton>}
            </div>
            {w.status === "PROCESSING" && (
              <div className="grid gap-2 rounded-xl p-3 ring-1 ring-[var(--admin-border)] sm:grid-cols-3">
                <Field label={tx("Bankreferenz")}><AdminInput data-testid="eco-wd-bankref" value={ref} onChange={(e) => setRef(e.target.value)} /></Field>
                <Field label={tx("Betrag (UZS, exakt)")}><AdminInput data-testid="eco-wd-amount" value={amount} onChange={(e) => setAmount(e.target.value)} /></Field>
                <Field label={tx("Begründung")}><AdminInput value={reason} onChange={(e) => setReason(e.target.value)} /></Field>
                <AdminButton size="sm" data-testid="eco-wd-confirm" disabled={busy || ref.trim().length < 6 || !amount.trim() || reason.trim().length < 5}
                  onClick={() => run(() => api.confirmPayout(id, ref.trim(), amount.trim(), reason.trim()), tx("Auszahlung bestätigt."))}>{tx("Auszahlung bestätigen")}</AdminButton>
              </div>
            )}
          </>
        )}
      </div>
    </Section>
  );
}

// ───────────────────────────── Cash-out configuration ─────────────────────────────

function groupOf(key: string): string {
  if (key.startsWith("readiness_")) return tx("Bereitschaft (rechtlich / operativ)");
  if (key.startsWith("cashout_")) return tx("Cash-out");
  if (key.startsWith("purchase")) return tx("Käufe");
  return tx("Allgemein");
}

function asText(item: api.SettingItem): string {
  return Array.isArray(item.value) ? item.value.join(", ") : String(item.value ?? "");
}

export function ConfigTab() {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["eco-settings"], queryFn: api.getSettings });
  const rates = useQuery({ queryKey: ["eco-rates"], queryFn: api.getRates });
  const refresh = () => { qc.invalidateQueries({ queryKey: ["eco-settings"] }); qc.invalidateQueries({ queryKey: ["eco-rates"] }); };
  const save = useRun(refresh);
  const gate = useRun(refresh);
  const rate = useRun(refresh);
  const [edits, setEdits] = useState<Record<string, string | boolean>>({});
  const [phrase, setPhrase] = useState("");
  const [reason, setReason] = useState("");
  const [livePhrase, setLivePhrase] = useState("");
  const [liveReason, setLiveReason] = useState("");
  const [offReason, setOffReason] = useState("");
  const [newRate, setNewRate] = useState("");
  const [rateNote, setRateNote] = useState("");
  const items = q.data?.items ?? [];
  const status = q.data?.cashout;
  const readiness = q.data?.readiness;

  function value(item: api.SettingItem): string | boolean {
    return item.key in edits ? edits[item.key] : item.kind === "bool" ? Boolean(item.value) : asText(item);
  }
  function payload(): Record<string, unknown> {
    const out: Record<string, unknown> = {};
    for (const item of items) {
      if (item.guarded || !(item.key in edits)) continue;
      const v = edits[item.key];
      if (item.kind === "bool") out[item.key] = Boolean(v);
      else if (item.kind === "int") out[item.key] = Number(v);
      else if (item.kind === "strlist") out[item.key] = String(v).split(",").map((x) => x.trim()).filter(Boolean);
      else out[item.key] = String(v);
    }
    return out;
  }
  const groups = Array.from(new Set(items.map((i) => groupOf(i.key))));
  return (
    <div className="space-y-4" data-testid="eco-config">
      <ErrorBox error={q.error} />
      <Section title={tx("Cash-out-Status")}>
        {status && (
          <div className="space-y-3">
            <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
              <Tile testId="eco-cashout-state" label={tx("Cash-out")} value={<Badge tone={status.open ? "good" : "bad"}>{status.open ? "OFFEN" : "GESCHLOSSEN"}</Badge>} />
              <Tile label={tx("Live-Auszahlung")} value={<Badge tone={status.live_payout ? "good" : "bad"}>{status.live_payout ? "AKTIV" : "AUS"}</Badge>} />
              <Tile label={tx("Server-Sperre COIN_CASHOUT_ALLOWED")} value={status.server_lock ? "offen" : "zu"} />
              <Tile label={tx("Server-Sperre COIN_LIVE_PAYOUT_ALLOWED")} value={status.live_server_lock ? "offen" : "zu"} />
            </div>
            {status.reasons.length > 0 && <p data-testid="eco-cashout-reasons" className="break-words text-sm text-[var(--admin-text-secondary)]">{tx("Gründe für „geschlossen“: {0}", status.reasons.join(", "))}</p>}
          </div>
        )}
        <p className="mt-3 text-xs text-[var(--admin-text-muted)]">{tx("Aktuell wird nichts ausgezahlt. Die Server-Sperren sind Umgebungsvariablen und nur auf dem Server änderbar; die Aktivierung braucht zusätzlich eine eigene Hochrisiko-Berechtigung.")}</p>
      </Section>

      <Section title={tx("Bereitschafts-Checkliste (rechtlich / operativ)")}>
        {readiness && (
          <ul className="space-y-1.5" data-testid="eco-readiness">
            {readiness.items.map((i) => (
              <li key={i.key} className="flex items-start gap-2 text-sm text-[var(--admin-text-primary)]">
                <Badge tone={i.done ? "good" : "warn"}>{i.done ? tx("erledigt") : tx("offen")}</Badge><span className="min-w-0 break-words">{i.text}</span>
              </li>
            ))}
          </ul>
        )}
        {readiness && readiness.gaps.length > 0 && <p className="mt-3 break-words text-sm text-[var(--admin-text-secondary)]">{tx("Fehlende Konfiguration: {0}", readiness.gaps.join(", "))}</p>}
      </Section>

      <Section title={tx("Aktivierung (Hochrisiko)")}>
        <div className="space-y-4">
          <MsgLine msg={gate.msg} />
          <div className="grid gap-2 rounded-xl p-3 ring-1 ring-[var(--admin-border)] sm:grid-cols-2">
            <Field label={tx("Bestätigung: \"ENABLE CASHOUT\" eintippen")}><AdminInput data-testid="eco-activate-phrase" value={phrase} onChange={(e) => setPhrase(e.target.value)} /></Field>
            <Field label={tx("Begründung (min. 10 Zeichen)")}><AdminInput data-testid="eco-activate-reason" value={reason} onChange={(e) => setReason(e.target.value)} /></Field>
            <AdminButton variant="danger" data-testid="eco-activate" disabled={gate.busy || phrase !== "ENABLE CASHOUT" || reason.trim().length < 10}
              onClick={async () => { if (await gate.run(() => api.activateCashout(phrase, reason.trim()), tx("Cash-out aktiviert."))) { setPhrase(""); setReason(""); } }}>{tx("Cash-out aktivieren")}</AdminButton>
          </div>
          <div className="grid gap-2 rounded-xl p-3 ring-1 ring-[var(--admin-border)] sm:grid-cols-2">
            <Field label={tx("Bestätigung: \"ENABLE LIVE PAYOUT\" eintippen")}><AdminInput data-testid="eco-live-phrase" value={livePhrase} onChange={(e) => setLivePhrase(e.target.value)} /></Field>
            <Field label={tx("Begründung (min. 10 Zeichen)")}><AdminInput value={liveReason} onChange={(e) => setLiveReason(e.target.value)} /></Field>
            <AdminButton variant="danger" data-testid="eco-live-activate" disabled={gate.busy || livePhrase !== "ENABLE LIVE PAYOUT" || liveReason.trim().length < 10}
              onClick={async () => { if (await gate.run(() => api.activateLivePayout(livePhrase, liveReason.trim()), tx("Live-Auszahlung aktiviert."))) { setLivePhrase(""); setLiveReason(""); } }}>{tx("Live-Auszahlung aktivieren")}</AdminButton>
          </div>
          <div className="flex flex-wrap items-end gap-2">
            <Field label={tx("Cash-out sofort schließen (Begründung)")}><AdminInput data-testid="eco-deactivate-reason" value={offReason} onChange={(e) => setOffReason(e.target.value)} /></Field>
            <AdminButton variant="secondary" data-testid="eco-deactivate" disabled={gate.busy || offReason.trim().length < 3}
              onClick={async () => { if (await gate.run(() => api.deactivateCashout(offReason.trim()), tx("Cash-out geschlossen."))) setOffReason(""); }}>{tx("Schließen")}</AdminButton>
          </div>
        </div>
      </Section>

      <Section title={tx("Wechselkurs (UZS pro VC)")}>
        <p className="mb-2 text-sm text-[var(--admin-text-secondary)]">{tx("Aktueller Kurs: {0}", <strong data-testid="eco-rate-current">{q.data?.rate ?? tx("nicht gesetzt")}</strong>)}</p>
        <div className="grid gap-2 sm:grid-cols-3">
          <Field label={tx("Neuer Kurs")}><AdminInput data-testid="eco-rate-input" value={newRate} onChange={(e) => setNewRate(e.target.value)} placeholder="z. B. 100" /></Field>
          <Field label={tx("Notiz")}><AdminInput value={rateNote} onChange={(e) => setRateNote(e.target.value)} /></Field>
          <div className="flex items-end"><AdminButton data-testid="eco-rate-save" disabled={rate.busy || !newRate.trim()}
            onClick={async () => { if (await rate.run(() => api.setRate(newRate.trim(), rateNote.trim()), tx("Kurs gespeichert (gilt ab jetzt für neue Anträge)."))) { setNewRate(""); setRateNote(""); } }}>{tx("Kurs setzen")}</AdminButton></div>
        </div>
        <div className="mt-2"><MsgLine msg={rate.msg} /></div>
        <DataTable cols={[{ head: tx("Gültig ab"), cell: (r: { effective_from: string }) => fmtDate(r.effective_from) }, { head: "UZS / VC", cell: (r) => (r as { uzs_per_vc: string }).uzs_per_vc }, { head: tx("Notiz"), cell: (r) => (r as { note: string | null }).note ?? "" }]} rows={rates.data?.items ?? []} empty={tx("Noch kein Kurs gesetzt.")} />
      </Section>

      <Section title={tx("Einstellungen")}>
        <MsgLine msg={save.msg} />
        <div className="space-y-5">
          {groups.map((g) => (
            <div key={g}>
              <h3 className="mb-2 text-sm font-bold text-[var(--admin-text-primary)]">{g}</h3>
              <div className="grid gap-3 md:grid-cols-2">
                {items.filter((i) => groupOf(i.key) === g).map((item) => (
                  <div key={item.key} className="min-w-0 rounded-lg p-3 ring-1 ring-[var(--admin-border)]">
                    <p className="break-all font-mono text-xs text-[var(--admin-text-secondary)]">{item.key}{item.guarded ? " " + tx("· geschützt (nur über Aktivierung)") : ""}</p>
                    <p className="mb-2 mt-1 text-xs text-[var(--admin-text-muted)]">{item.description}</p>
                    {item.kind === "bool" ? (
                      <label className="flex items-center gap-2 text-sm text-[var(--admin-text-primary)]">
                        <AdminCheckbox checked={Boolean(value(item))} disabled={item.guarded} aria-label={item.key} onCheckedChange={(v) => setEdits((e) => ({ ...e, [item.key]: v }))} /> {Boolean(value(item)) ? tx("an") : tx("aus")}
                      </label>
                    ) : item.key === "purchase_instructions" ? (
                      <AdminTextarea rows={3} data-testid={`eco-set-${item.key}`} value={String(value(item))} onChange={(e) => setEdits((x) => ({ ...x, [item.key]: e.target.value }))} />
                    ) : (
                      <AdminInput type={item.kind === "int" ? "number" : "text"} min={item.min} max={item.max} data-testid={`eco-set-${item.key}`} value={String(value(item))}
                        onChange={(e) => setEdits((x) => ({ ...x, [item.key]: e.target.value }))} />
                    )}
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
        <div className="mt-4">
          <AdminButton data-testid="eco-settings-save" disabled={save.busy || Object.keys(payload()).length === 0}
            onClick={async () => { if (await save.run(() => api.saveSettings(payload()), tx("Einstellungen gespeichert."))) setEdits({}); }}>{tx("Einstellungen speichern")}</AdminButton>
        </div>
      </Section>
    </div>
  );
}

// ───────────────────────────── Fraud / reconciliation / reports / audit ─────────────────────────────

export function RiskTab() {
  const qc = useQueryClient();
  const [status, setStatus] = useState("OPEN");
  const flags = useQuery({ queryKey: ["eco-flags", status], queryFn: () => api.getFlags(status) });
  const { run, busy, msg } = useRun(() => qc.invalidateQueries({ queryKey: ["eco-flags"] }));
  const cols: Col<api.RiskFlag>[] = [
    { head: tx("Datum"), cell: (f) => fmtDate(f.created_at) }, { head: tx("Art"), cell: (f) => f.kind },
    { head: tx("Schwere"), cell: (f) => <Badge tone={f.severity === "HIGH" ? "bad" : f.severity === "MEDIUM" ? "warn" : "neutral"}>{f.severity}</Badge> },
    { head: tx("Nutzer"), cell: (f) => <span className="break-all font-mono text-xs">{f.user_id ?? ""}</span> },
    { head: tx("Details"), cell: (f) => <span className="break-all font-mono text-xs">{f.detail ? JSON.stringify(f.detail) : ""}</span> },
    { head: tx("Status"), cell: (f) => f.status },
    { head: "", cell: (f) => f.status === "OPEN" && (
      <span className="flex flex-wrap gap-2">
        <ReasonAction label={tx("Bestätigt")} variant="danger" testId="eco-flag-confirm" minLength={3} busy={busy} onSubmit={(n) => run(() => api.resolveFlag(f.id, "CONFIRMED", n), tx("Signal als bestätigt markiert."))} />
        <ReasonAction label={tx("Verwerfen")} testId="eco-flag-dismiss" minLength={3} busy={busy} onSubmit={(n) => run(() => api.resolveFlag(f.id, "DISMISSED", n), tx("Signal verworfen."))} />
      </span>) },
  ];
  return (
    <Section title={tx("Betrugs- und Missbrauchssignale (nur Hinweise, keine automatische Sperre)")}
      action={<AdminButton size="sm" variant="secondary" data-testid="eco-flags-scan" disabled={busy} onClick={() => run(async () => { await api.scanFlags(); }, tx("Scan abgeschlossen."))}>{tx("Jetzt scannen")}</AdminButton>}>
      <div className="mb-3 max-w-xs"><Field label={tx("Status")}><AdminSelect value={status} onChange={(e) => setStatus(e.target.value)}><option value="OPEN">{tx("OPEN")}</option><option value="CONFIRMED">{tx("CONFIRMED")}</option><option value="DISMISSED">{tx("DISMISSED")}</option><option value="">{tx("Alle")}</option></AdminSelect></Field></div>
      <MsgLine msg={msg} />
      <ErrorBox error={flags.error} />
      <div data-testid="eco-flags"><DataTable cols={cols} rows={flags.data?.items ?? []} empty={tx("Keine Signale.")} /></div>
    </Section>
  );
}

export function ReconciliationTab() {
  const qc = useQueryClient();
  const list = useQuery({ queryKey: ["eco-recon"], queryFn: api.getReconciliations });
  const { run, busy, msg } = useRun(() => qc.invalidateQueries({ queryKey: ["eco-recon"] }));
  const cols: Col<api.Reconciliation>[] = [
    { head: tx("Datum"), cell: (r) => fmtDate(r.created_at) },
    { head: tx("Ergebnis"), cell: (r) => <Badge tone={statusTone(r.status)}>{r.status}</Badge> },
    { head: tx("Konten"), cell: (r) => fmt(r.accounts_checked), className: "text-right" },
    { head: tx("Buchungen"), cell: (r) => fmt(r.transactions_checked), className: "text-right" },
    { head: tx("Abweichungen"), cell: (r) => fmt(r.mismatch_count), className: "text-right" },
  ];
  return (
    <Section title={tx("Abstimmung (Hauptbuch ↔ Salden)")} action={<AdminButton size="sm" data-testid="eco-recon-run" disabled={busy} onClick={() => run(() => api.runReconciliation(), tx("Abstimmung ausgeführt."))}>{tx("Abstimmung starten")}</AdminButton>}>
      <p className="mb-2 text-xs text-[var(--admin-text-muted)]">{tx("Prüft, dass jede Buchung ausgeglichen ist und jeder Saldo der Summe seiner Buchungen entspricht. Nur Super-Admin.")}</p>
      <MsgLine msg={msg} />
      <ErrorBox error={list.error} />
      <div data-testid="eco-recon"><DataTable cols={cols} rows={list.data?.items ?? []} empty={tx("Noch keine Abstimmung.")} /></div>
    </Section>
  );
}

export function ReportsTab() {
  const { run, busy, msg } = useRun();
  return (
    <Section title={tx("Berichte (CSV)")}>
      <p className="mb-3 text-sm text-[var(--admin-text-secondary)]">{tx("Die Dateien werden direkt aus dem Hauptbuch erzeugt. Zellen, die als Formel gelesen werden könnten, sind entschärft.")}</p>
      <div className="flex flex-wrap gap-2">
        <AdminButton variant="secondary" data-testid="eco-csv-transactions" disabled={busy} onClick={() => run(() => api.downloadCsv("transactions"), tx("Transaktionen exportiert."))}>{tx("Transaktionen (CSV)")}</AdminButton>
        <AdminButton variant="secondary" data-testid="eco-csv-rewards" disabled={busy} onClick={() => run(() => api.downloadCsv("rewards"), tx("Belohnungen exportiert."))}>{tx("Belohnungen (CSV)")}</AdminButton>
        <AdminButton variant="secondary" data-testid="eco-csv-withdrawals" disabled={busy} onClick={() => run(() => api.downloadCsv("withdrawals"), tx("Auszahlungen exportiert."))}>{tx("Auszahlungen (CSV, Super-Admin)")}</AdminButton>
      </div>
      <div className="mt-3"><MsgLine msg={msg} /></div>
    </Section>
  );
}

export function AuditTab() {
  const [entity, setEntity] = useState("");
  const [page, setPage] = useState(1);
  const list = useQuery({ queryKey: ["eco-audit", entity, page], queryFn: () => api.getAuditLogs(entity.trim(), page) });
  const cols: Col<api.AuditRow>[] = [
    { head: tx("Datum"), cell: (a) => fmtDate(a.created_at) }, { head: tx("Aktion"), cell: (a) => a.action }, { head: tx("Objekt"), cell: (a) => a.entity },
    { head: tx("Akteur"), cell: (a) => <span className="break-all font-mono text-xs">{a.actor_id ?? tx("System")}</span> },
    { head: tx("Ziel-Nutzer"), cell: (a) => <span className="break-all font-mono text-xs">{a.target_user_id ?? ""}</span> },
    { head: tx("Begründung"), cell: (a) => <span className="break-words">{a.reason ?? ""}</span> },
    { head: tx("Vorher → Nachher"), cell: (a) => <span className="break-all font-mono text-xs">{a.before || a.after ? `${JSON.stringify(a.before ?? {})} → ${JSON.stringify(a.after ?? {})}` : ""}</span> },
  ];
  const size = list.data?.page_size ?? 50;
  return (
    <Section title={tx("Audit-Log (unveränderlich, nur Super-Admin)")}>
      <div className="mb-3 max-w-xs"><Field label={tx("Objekt (z. B. wallet, settings)")}><AdminInput value={entity} onChange={(e) => { setEntity(e.target.value); setPage(1); }} /></Field></div>
      <ErrorBox error={list.error} />
      <div data-testid="eco-audit"><DataTable cols={cols} rows={list.data?.items ?? []} /></div>
      <div className="mt-3 flex gap-2">
        <AdminButton size="sm" variant="secondary" disabled={page <= 1} onClick={() => setPage(page - 1)}>{tx("Zurück")}</AdminButton>
        <AdminButton size="sm" variant="secondary" disabled={(list.data?.items.length ?? 0) < size} onClick={() => setPage(page + 1)}>{tx("Weiter")}</AdminButton>
      </div>
    </Section>
  );
}
