"use client";

import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";

import { AdminButton, AdminCheckbox, AdminInput, AdminSelect, AdminTextarea } from "@/components/admin/admin-ui";
import * as api from "@/features/admin/services/economy-admin-service";
import { Badge, Col, DataTable, ErrorBox, Field, fmt, fmtDate, fromIso, MsgLine, Pager, ReasonAction, Section, statusTone, Tile, toInt, toIso, useRun } from "./ui";

const WALLET_STATUSES = ["ACTIVE", "RESTRICTED", "FROZEN", "CLOSED"];
const KYC_STATUSES = ["NONE", "PENDING", "VERIFIED", "REJECTED"];

// ───────────────────────────── Dashboard ─────────────────────────────

export function DashboardTab() {
  const [period, setPeriod] = useState("30d");
  const q = useQuery({ queryKey: ["eco-dashboard", period], queryFn: () => api.getDashboard(period) });
  const d = q.data;
  return (
    <div className="space-y-4" data-testid="eco-dashboard">
      <div className="max-w-xs">
        <Field label="Zeitraum">
          <AdminSelect value={period} data-testid="eco-period" onChange={(e) => setPeriod(e.target.value)}>
            <option value="today">Heute</option>
            <option value="7d">7 Tage</option>
            <option value="30d">30 Tage</option>
            <option value="month">Dieser Monat</option>
            <option value="all">Gesamt</option>
          </AdminSelect>
        </Field>
      </div>
      <ErrorBox error={q.error} />
      {d && (
        <>
          <Section title="Münzen im Umlauf">
            <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
              <Tile testId="eco-tile-outstanding" label="Guthaben gesamt (VC)" value={fmt(d.outstanding.total)} />
              <Tile label="Verdient (Earned)" value={fmt(d.outstanding.earned)} />
              <Tile label="Gekauft (Purchased)" value={fmt(d.outstanding.purchased)} />
              <Tile label="Aktion (Promo)" value={fmt(d.outstanding.promotional)} />
              <Tile label="Reserviert" value={fmt(d.reserved)} />
              <Tile label="Ausgegeben im Shop" value={fmt(d.spent)} />
              <Tile label="Ausgezahlt (Cash-out)" value={fmt(d.redeemed)} />
              <Tile label="Gebühren" value={fmt(d.fees)} />
            </div>
          </Section>
          <Section title="Ausgabe (kumuliert)">
            <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
              <Tile label="Earned ausgegeben" value={fmt(d.issued.EARNED)} />
              <Tile label="Purchased ausgegeben" value={fmt(d.issued.PURCHASED)} />
              <Tile label="Promo ausgegeben" value={fmt(d.issued.PROMO)} />
              <Tile label="Transaktionen" value={fmt(d.transactions.count)} sub={`Volumen ${fmt(d.transactions.volume_vc)} VC`} />
            </div>
          </Section>
          <Section title="Wallets, Käufe und Cash-out">
            <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
              <Tile label="Wallets" value={fmt(d.wallets.total)} sub={`aktiv ${d.wallets.active} · eingeschränkt ${d.wallets.restricted} · gesperrt ${d.wallets.frozen}`} />
              <Tile label="Käufe bezahlt" value={fmt(d.purchases.successful)} sub={`Umsatz ${fmt(d.purchases.revenue_uzs)} UZS`} />
              <Tile label="Käufe offen" value={fmt(d.purchases.pending)} sub={`fehlgeschlagen ${d.purchases.failed} · erstattet ${d.purchases.refunded}`} />
              <Tile label="Cash-out offen" value={fmt(d.cashout.pending_count)} sub={`${fmt(d.cashout.pending_vc)} VC · bezahlt ${d.cashout.completed_count}`} />
            </div>
          </Section>
        </>
      )}
    </div>
  );
}

// ───────────────────────────── Wallets ─────────────────────────────

export function WalletsTab() {
  const [q, setQ] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState<string | null>(null);
  const list = useQuery({ queryKey: ["eco-wallets", q, status, page], queryFn: () => api.searchWallets(q, status, page) });
  const cols: Col<api.WalletRow>[] = [
    { head: "Nutzer", cell: (w) => <span className="break-all">{w.email ?? w.username ?? w.user_id}</span> },
    { head: "Status", cell: (w) => <Badge tone={statusTone(w.status)}>{w.status}</Badge> },
    { head: "KYC", cell: (w) => w.kyc_status },
    { head: "Gesamt", cell: (w) => fmt(w.total), className: "text-right" },
    { head: "Earned", cell: (w) => fmt(w.earned), className: "text-right" },
    { head: "Purchased", cell: (w) => fmt(w.purchased), className: "text-right" },
    { head: "Promo", cell: (w) => fmt(w.promotional), className: "text-right" },
    { head: "Reserviert", cell: (w) => fmt(w.reserved), className: "text-right" },
    { head: "", cell: (w) => <AdminButton size="sm" variant="secondary" data-testid="eco-wallet-open" onClick={() => setSelected(w.user_id)}>Öffnen</AdminButton> },
  ];
  return (
    <div className="space-y-4" data-testid="eco-wallets">
      <Section title="Wallets">
        <div className="mb-3 grid gap-3 sm:grid-cols-2">
          <Field label="Suche (E-Mail / Benutzername)">
            <AdminInput data-testid="eco-wallet-search" value={q} onChange={(e) => { setQ(e.target.value); setPage(1); }} />
          </Field>
          <Field label="Status">
            <AdminSelect value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }}>
              <option value="">Alle</option>
              {WALLET_STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
            </AdminSelect>
          </Field>
        </div>
        <ErrorBox error={list.error} />
        <DataTable cols={cols} rows={list.data?.items ?? []} />
        <Pager page={page} total={list.data?.total ?? 0} size={30} onPage={setPage} />
      </Section>
      {selected && <WalletDetailPanel userId={selected} onClose={() => setSelected(null)} />}
    </div>
  );
}

function WalletDetailPanel({ userId, onClose }: { userId: string; onClose: () => void }) {
  const qc = useQueryClient();
  const detail = useQuery({ queryKey: ["eco-wallet", userId], queryFn: () => api.getWallet(userId) });
  const refresh = () => {
    qc.invalidateQueries({ queryKey: ["eco-wallet", userId] });
    qc.invalidateQueries({ queryKey: ["eco-wallets"] });
  };
  const { run, busy, msg } = useRun(refresh);
  const [status, setStatus] = useState("ACTIVE");
  const [statusReason, setStatusReason] = useState("");
  const [promo, setPromo] = useState("");
  const [promoReason, setPromoReason] = useState("");
  const [promoCampaign, setPromoCampaign] = useState("");
  const [promoKey, setPromoKey] = useState(api.actionKey);
  const [dir, setDir] = useState("credit");
  const [cat, setCat] = useState("EARNED");
  const [adj, setAdj] = useState("");
  const [adjReason, setAdjReason] = useState("");
  const [adjKey, setAdjKey] = useState(api.actionKey);
  const [kyc, setKyc] = useState("VERIFIED");
  const [kycNote, setKycNote] = useState("");
  const d = detail.data;
  const txCols: Col<api.LedgerRow>[] = [
    { head: "Datum", cell: (t) => fmtDate(t.created_at) },
    { head: "Typ", cell: (t) => t.type },
    { head: "Betrag", cell: (t) => fmt(t.amount), className: "text-right" },
    { head: "Kategorie", cell: (t) => t.category ?? "" },
    { head: "Referenz", cell: (t) => <span className="break-all font-mono text-xs">{t.reference}</span> },
    { head: "Notiz", cell: (t) => t.note ?? "" },
  ];
  return (
    <Section title="Wallet-Details" action={<AdminButton size="sm" variant="ghost" onClick={onClose}>Schließen</AdminButton>}>
      <div data-testid="eco-wallet-detail" className="space-y-4">
        {detail.error ? <ErrorBox error={detail.error} /> : null}
        {d && (
          <>
            <p className="break-all text-sm text-[var(--admin-text-primary)]">{d.user.email ?? d.user.username} · <Badge tone={statusTone(d.wallet.status)}>{d.wallet.status}</Badge> · KYC {d.wallet.kyc_status}</p>
            <div className="grid grid-cols-2 gap-3 md:grid-cols-5">
              <Tile label="Gesamt" value={fmt(d.wallet.total)} />
              <Tile label="Verfügbar" value={fmt(d.wallet.available)} />
              <Tile label="Earned" value={fmt(d.wallet.earned)} />
              <Tile label="Purchased" value={fmt(d.wallet.purchased)} />
              <Tile label="Promo" value={fmt(d.wallet.promotional)} sub={`reserviert ${fmt(d.wallet.reserved)}`} />
            </div>
            <MsgLine msg={msg} />
            <div className="grid gap-4 lg:grid-cols-2">
              <div className="space-y-2 rounded-xl p-3 ring-1 ring-[var(--admin-border)]">
                <h3 className="text-sm font-bold text-[var(--admin-text-primary)]">Wallet-Status</h3>
                <AdminSelect value={status} onChange={(e) => setStatus(e.target.value)}>{WALLET_STATUSES.map((s) => <option key={s}>{s}</option>)}</AdminSelect>
                <AdminInput placeholder="Begründung (min. 5 Zeichen)" data-testid="eco-status-reason" value={statusReason} onChange={(e) => setStatusReason(e.target.value)} />
                <AdminButton size="sm" data-testid="eco-status-save" disabled={busy || statusReason.trim().length < 5}
                  onClick={async () => { if (await run(() => api.setWalletStatus(userId, status, statusReason.trim()), "Status gespeichert.")) setStatusReason(""); }}>Status ändern</AdminButton>
              </div>
              <div className="space-y-2 rounded-xl p-3 ring-1 ring-[var(--admin-border)]">
                <h3 className="text-sm font-bold text-[var(--admin-text-primary)]">Promo-Gutschrift (nur PROMO, nicht auszahlbar)</h3>
                <AdminInput type="number" min={1} max={100000} placeholder="Betrag (VC)" data-testid="eco-promo-amount" value={promo} onChange={(e) => setPromo(e.target.value)} />
                <AdminInput placeholder="Begründung" data-testid="eco-promo-reason" value={promoReason} onChange={(e) => setPromoReason(e.target.value)} />
                <AdminInput placeholder="Kampagne (optional)" value={promoCampaign} onChange={(e) => setPromoCampaign(e.target.value)} />
                <AdminButton size="sm" data-testid="eco-promo-save" disabled={busy || !toInt(promo) || promoReason.trim().length < 5}
                  onClick={async () => { if (await run(() => api.grantPromo(userId, toInt(promo) ?? 0, promoReason.trim(), promoKey, promoCampaign.trim()), "Promo-VC gutgeschrieben.")) { setPromo(""); setPromoReason(""); setPromoKey(api.actionKey()); } }}>Gutschreiben</AdminButton>
              </div>
              <div className="space-y-2 rounded-xl p-3 ring-1 ring-[var(--admin-border)]">
                <h3 className="text-sm font-bold text-[var(--admin-text-primary)]">Manuelle Korrektur (Super-Admin + Berechtigung)</h3>
                <div className="grid grid-cols-2 gap-2">
                  <AdminSelect value={dir} onChange={(e) => setDir(e.target.value)}><option value="credit">Gutschrift</option><option value="debit">Abzug</option></AdminSelect>
                  <AdminSelect value={cat} onChange={(e) => setCat(e.target.value)}><option>EARNED</option><option>PURCHASED</option><option>PROMO</option></AdminSelect>
                </div>
                <AdminInput type="number" min={1} placeholder="Betrag (VC)" data-testid="eco-adjust-amount" value={adj} onChange={(e) => setAdj(e.target.value)} />
                <AdminInput placeholder="Begründung (min. 10 Zeichen)" data-testid="eco-adjust-reason" value={adjReason} onChange={(e) => setAdjReason(e.target.value)} />
                <AdminButton size="sm" variant="danger" data-testid="eco-adjust-save" disabled={busy || !toInt(adj) || adjReason.trim().length < 10}
                  onClick={async () => { if (await run(() => api.adjustWallet(userId, dir, cat, toInt(adj) ?? 0, adjReason.trim(), adjKey), "Korrektur gebucht.")) { setAdj(""); setAdjReason(""); setAdjKey(api.actionKey()); } }}>Korrektur buchen</AdminButton>
              </div>
              <div className="space-y-2 rounded-xl p-3 ring-1 ring-[var(--admin-border)]">
                <h3 className="text-sm font-bold text-[var(--admin-text-primary)]">KYC-Status (Super-Admin + Berechtigung)</h3>
                <AdminSelect value={kyc} onChange={(e) => setKyc(e.target.value)}>{KYC_STATUSES.map((s) => <option key={s}>{s}</option>)}</AdminSelect>
                <AdminInput placeholder="Notiz" value={kycNote} onChange={(e) => setKycNote(e.target.value)} />
                <AdminButton size="sm" data-testid="eco-kyc-save" disabled={busy || kycNote.trim().length < 3}
                  onClick={async () => { if (await run(() => api.setKyc(userId, kyc, kycNote.trim()), "KYC-Status gespeichert.")) setKycNote(""); }}>KYC speichern</AdminButton>
              </div>
            </div>
            <h3 className="text-sm font-bold text-[var(--admin-text-primary)]">Letzte Buchungen</h3>
            <DataTable cols={txCols} rows={d.transactions} />
          </>
        )}
      </div>
    </Section>
  );
}

// ───────────────────────────── Transactions ─────────────────────────────

const TX_TYPES = ["EARN_REWARD", "PURCHASE", "PURCHASE_BONUS", "PROMOTIONAL_CREDIT", "ADMIN_CREDIT", "SPEND", "REFUND", "ADMIN_DEBIT", "REDEMPTION_REQUEST", "REDEMPTION_RESERVE", "REDEMPTION_RELEASE", "REDEMPTION_PAID", "REDEMPTION_FEE", "REVERSAL", "EXPIRATION"];

export function TransactionsTab() {
  const [type, setType] = useState("");
  const [user, setUser] = useState("");
  const [page, setPage] = useState(1);
  const qc = useQueryClient();
  const list = useQuery({ queryKey: ["eco-tx", type, user, page], queryFn: () => api.getTransactions(page, type, user.trim()) });
  const { run, busy, msg } = useRun(() => qc.invalidateQueries({ queryKey: ["eco-tx"] }));
  const cols: Col<api.LedgerRow>[] = [
    { head: "Datum", cell: (t) => fmtDate(t.created_at) },
    { head: "Typ", cell: (t) => t.type },
    { head: "Betrag", cell: (t) => fmt(t.amount), className: "text-right" },
    { head: "Kategorie", cell: (t) => t.category ?? "" },
    { head: "Nutzer", cell: (t) => <span className="break-all font-mono text-xs">{t.user_id ?? "System"}</span> },
    { head: "Referenz", cell: (t) => <span className="break-all font-mono text-xs">{t.reference}</span> },
    { head: "Notiz", cell: (t) => (t.reversal_of ? `Storno von ${t.reversal_of}` : t.note ?? "") },
    { head: "", cell: (t) => (t.reversal_of || t.type === "REVERSAL" ? null : (
      <ReasonAction label="Stornieren" testId="eco-reverse" minLength={5} busy={busy} onSubmit={(reason) => run(() => api.reverseTransaction(t.id, reason), "Buchung storniert (Gegenbuchung).")} />
    )) },
  ];
  return (
    <Section title="Hauptbuch (unveränderlich: Korrekturen nur per Gegenbuchung)">
      <div className="mb-3 grid gap-3 sm:grid-cols-2">
        <Field label="Typ">
          <AdminSelect value={type} onChange={(e) => { setType(e.target.value); setPage(1); }}>
            <option value="">Alle</option>
            {TX_TYPES.map((s) => <option key={s}>{s}</option>)}
          </AdminSelect>
        </Field>
        <Field label="Nutzer-ID">
          <AdminInput value={user} onChange={(e) => { setUser(e.target.value); setPage(1); }} placeholder="UUID" />
        </Field>
      </div>
      <MsgLine msg={msg} />
      <ErrorBox error={list.error} />
      <div data-testid="eco-transactions"><DataTable cols={cols} rows={list.data?.items ?? []} /></div>
      <Pager page={page} total={list.data?.total ?? 0} size={50} onPage={setPage} />
    </Section>
  );
}

// ───────────────────────────── Packages + purchase orders ─────────────────────────────

interface PackageForm { code: string; name: string; description: string; vc_amount: string; bonus_vc: string; price_uzs: string; promo_label: string; sort_order: string; per_user_limit: string; starts_at: string; ends_at: string; is_active: boolean }
const EMPTY_PACKAGE: PackageForm = { code: "", name: "", description: "", vc_amount: "", bonus_vc: "0", price_uzs: "", promo_label: "", sort_order: "0", per_user_limit: "", starts_at: "", ends_at: "", is_active: false };

function packageToForm(p: api.PackageRow): PackageForm {
  return { code: p.code, name: p.name, description: p.description ?? "", vc_amount: String(p.vc_amount), bonus_vc: String(p.bonus_vc), price_uzs: String(p.price_uzs), promo_label: p.promo_label ?? "", sort_order: String(p.sort_order),
    per_user_limit: p.per_user_limit == null ? "" : String(p.per_user_limit), starts_at: fromIso(p.starts_at), ends_at: fromIso(p.ends_at), is_active: p.is_active };
}

function packagePayload(f: PackageForm): Partial<api.PackageRow> {
  return { code: f.code.trim(), name: f.name.trim(), description: f.description.trim() || null, vc_amount: toInt(f.vc_amount) ?? 0, bonus_vc: toInt(f.bonus_vc) ?? 0, price_uzs: toInt(f.price_uzs) ?? 0,
    promo_label: f.promo_label.trim() || null, sort_order: toInt(f.sort_order) ?? 0, per_user_limit: toInt(f.per_user_limit), starts_at: toIso(f.starts_at), ends_at: toIso(f.ends_at), is_active: f.is_active };
}

export function PackagesTab() {
  const qc = useQueryClient();
  const pk = useQuery({ queryKey: ["eco-packages"], queryFn: api.getPackages });
  const { run, busy, msg } = useRun(() => qc.invalidateQueries({ queryKey: ["eco-packages"] }));
  const [editing, setEditing] = useState<string | null>(null);
  const [form, setForm] = useState<PackageForm>(EMPTY_PACKAGE);
  const set = (k: keyof PackageForm, v: string | boolean) => setForm((f) => ({ ...f, [k]: v }));
  const cols: Col<api.PackageRow>[] = [
    { head: "Code", cell: (p) => p.code }, { head: "Name", cell: (p) => p.name },
    { head: "VC", cell: (p) => fmt(p.vc_amount), className: "text-right" }, { head: "Bonus", cell: (p) => fmt(p.bonus_vc), className: "text-right" },
    { head: "Preis (UZS)", cell: (p) => fmt(p.price_uzs), className: "text-right" },
    { head: "Aktiv", cell: (p) => <Badge tone={p.is_active ? "good" : "neutral"}>{p.is_active ? "aktiv" : "inaktiv"}</Badge> },
    { head: "", cell: (p) => (
      <span className="flex gap-2">
        <AdminButton size="sm" variant="secondary" data-testid="eco-package-edit" onClick={() => { setEditing(p.id); setForm(packageToForm(p)); }}>Bearbeiten</AdminButton>
        <AdminButton size="sm" variant="ghost" disabled={busy} onClick={() => run(() => api.updatePackage(p.id, { is_active: !p.is_active }), p.is_active ? "Paket deaktiviert." : "Paket aktiviert.")}>{p.is_active ? "Deaktivieren" : "Aktivieren"}</AdminButton>
      </span>) },
  ];
  return (
    <div className="space-y-4" data-testid="eco-packages">
      <Section title="VC-Pakete (Preise werden nur hier gepflegt, nie vom Browser übernommen)">
        <MsgLine msg={msg} />
        <ErrorBox error={pk.error} />
        <DataTable cols={cols} rows={pk.data?.items ?? []} />
      </Section>
      <Section title={editing ? "Paket bearbeiten" : "Neues Paket"}>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          <Field label="Code"><AdminInput data-testid="eco-package-code" value={form.code} disabled={!!editing} onChange={(e) => set("code", e.target.value)} /></Field>
          <Field label="Name"><AdminInput data-testid="eco-package-name" value={form.name} onChange={(e) => set("name", e.target.value)} /></Field>
          <Field label="Aktions-Label"><AdminInput value={form.promo_label} onChange={(e) => set("promo_label", e.target.value)} /></Field>
          <Field label="VC-Menge"><AdminInput type="number" data-testid="eco-package-vc" value={form.vc_amount} onChange={(e) => set("vc_amount", e.target.value)} /></Field>
          <Field label="Bonus-VC (Promo)"><AdminInput type="number" value={form.bonus_vc} onChange={(e) => set("bonus_vc", e.target.value)} /></Field>
          <Field label="Preis (UZS)"><AdminInput type="number" data-testid="eco-package-price" value={form.price_uzs} onChange={(e) => set("price_uzs", e.target.value)} /></Field>
          <Field label="Limit pro Nutzer"><AdminInput type="number" value={form.per_user_limit} onChange={(e) => set("per_user_limit", e.target.value)} /></Field>
          <Field label="Von"><AdminInput type="datetime-local" value={form.starts_at} onChange={(e) => set("starts_at", e.target.value)} /></Field>
          <Field label="Bis"><AdminInput type="datetime-local" value={form.ends_at} onChange={(e) => set("ends_at", e.target.value)} /></Field>
          <Field label="Reihenfolge"><AdminInput type="number" value={form.sort_order} onChange={(e) => set("sort_order", e.target.value)} /></Field>
        </div>
        <div className="mt-3"><Field label="Beschreibung"><AdminTextarea rows={2} value={form.description} onChange={(e) => set("description", e.target.value)} /></Field></div>
        <label className="mt-3 flex items-center gap-2 text-sm text-[var(--admin-text-primary)]"><AdminCheckbox checked={form.is_active} onCheckedChange={(v) => set("is_active", v)} aria-label="Aktiv" /> Aktiv (für Nutzer sichtbar)</label>
        <div className="mt-3 flex gap-2">
          <AdminButton data-testid="eco-package-save" disabled={busy || !form.code.trim() || !form.name.trim()}
            onClick={async () => {
              const ok = await run(() => (editing ? api.updatePackage(editing, packagePayload(form)) : api.createPackage(packagePayload(form))), "Paket gespeichert.");
              if (ok) { setEditing(null); setForm(EMPTY_PACKAGE); }
            }}>Speichern</AdminButton>
          {editing && <AdminButton variant="ghost" onClick={() => { setEditing(null); setForm(EMPTY_PACKAGE); }}>Abbrechen</AdminButton>}
        </div>
      </Section>
    </div>
  );
}

export function PurchasesTab() {
  const qc = useQueryClient();
  const [status, setStatus] = useState("AWAITING_REVIEW");
  const [page, setPage] = useState(1);
  const list = useQuery({ queryKey: ["eco-purchases", status, page], queryFn: () => api.getPurchases(status, page) });
  const { run, busy, msg } = useRun(() => qc.invalidateQueries({ queryKey: ["eco-purchases"] }));
  const cols: Col<api.OrderRow>[] = [
    { head: "Datum", cell: (o) => fmtDate(o.created_at) },
    { head: "Nutzer", cell: (o) => <span className="break-all font-mono text-xs">{o.user_id}</span> },
    { head: "Paket", cell: (o) => o.package_name },
    { head: "VC (+Bonus)", cell: (o) => `${fmt(o.vc_amount)} (+${fmt(o.bonus_vc)})`, className: "text-right" },
    { head: "Preis (UZS)", cell: (o) => fmt(o.price_uzs), className: "text-right" },
    { head: "Zahlung", cell: (o) => o.gateway },
    { head: "Status", cell: (o) => <Badge tone={statusTone(o.status)}>{o.status}</Badge> },
    { head: "Hinweis", cell: (o) => <span className="break-words">{o.payer_note ?? o.status_reason ?? ""}</span> },
    { head: "", cell: (o) => (
      <span className="flex flex-wrap gap-2">
        {o.status === "AWAITING_REVIEW" && (
          <>
            <AdminButton size="sm" data-testid="eco-purchase-approve" disabled={busy} onClick={() => run(() => api.approvePurchase(o.id), "Kauf bestätigt, VC gutgeschrieben.")}>Bestätigen</AdminButton>
            <ReasonAction label="Ablehnen" variant="danger" testId="eco-purchase-reject" minLength={3} busy={busy} onSubmit={(r) => run(() => api.rejectPurchase(o.id, r), "Kauf abgelehnt.")} />
          </>
        )}
        {o.status === "PAID" && <ReasonAction label="Erstatten" variant="danger" testId="eco-purchase-refund" minLength={3} busy={busy} onSubmit={(r) => run(() => api.refundPurchase(o.id, r), "Kauf erstattet.")} />}
      </span>) },
  ];
  return (
    <Section title="Zahlungsaufträge">
      <div className="mb-3 max-w-xs">
        <Field label="Status">
          <AdminSelect value={status} data-testid="eco-purchase-filter" onChange={(e) => { setStatus(e.target.value); setPage(1); }}>
            <option value="">Alle</option>
            {["PENDING", "AWAITING_REVIEW", "PAID", "FAILED", "CANCELLED", "REFUNDED"].map((s) => <option key={s}>{s}</option>)}
          </AdminSelect>
        </Field>
      </div>
      <p className="mb-2 text-xs text-[var(--admin-text-muted)]">Bestätigen, Ablehnen und Erstatten sind nur für Super-Admins möglich. Keine echten Zahlungen werden hier ausgelöst.</p>
      <MsgLine msg={msg} />
      <ErrorBox error={list.error} />
      <div data-testid="eco-purchases"><DataTable cols={cols} rows={list.data?.items ?? []} /></div>
      <Pager page={page} total={list.data?.total ?? 0} size={30} onPage={setPage} />
    </Section>
  );
}

// ───────────────────────────── Shop ─────────────────────────────

interface ProductForm { code: string; name: string; description: string; category: string; price_vc: string; stock: string; per_user_limit: string; delivery_method: string; sort_order: string; is_active: boolean;
  image_url: string; styleKind: string; styleColors: string; styleAngle: string; styleTone: string; styleWidth: string; styleGlow: boolean; styleEffect: string }
const EMPTY_PRODUCT: ProductForm = { code: "", name: "", description: "", category: "AVATAR", price_vc: "", stock: "", per_user_limit: "", delivery_method: "INVENTORY", sort_order: "0", is_active: false,
  image_url: "", styleKind: "gradient", styleColors: "#0b1f4d, #1e3a8a", styleAngle: "135", styleTone: "dark", styleWidth: "4", styleGlow: false, styleEffect: "" };
const COSMETIC = ["BACKGROUND", "FRAME", "MENU_BACKGROUND"];

/** Frames / profile and menu backgrounds carry STYLE TOKENS (no raw CSS): the server validates them again (hex colours, bounded numbers). */
function stylePayload(f: ProductForm): Record<string, unknown> {
  const colors = f.styleColors.split(",").map((c) => c.trim()).filter(Boolean);
  const effect = f.styleEffect ? { effect: f.styleEffect } : {};
  if (f.category === "FRAME") return { kind: "ring", colors, width: toInt(f.styleWidth) ?? 4, glow: f.styleGlow, ...effect };
  return { kind: f.styleKind === "solid" ? "solid" : "gradient", colors, angle: toInt(f.styleAngle) ?? 135, tone: f.styleTone, ...effect };
}

function productToForm(p: api.ProductRow): ProductForm {
  const st = (p.delivery_payload?.style ?? {}) as { kind?: string; colors?: string[]; angle?: number; tone?: string; width?: number; glow?: boolean; effect?: string };
  return { code: p.code, name: p.name, description: p.description ?? "", category: p.category, price_vc: String(p.price_vc), stock: p.stock == null ? "" : String(p.stock),
    per_user_limit: p.per_user_limit == null ? "" : String(p.per_user_limit), delivery_method: p.delivery_method, sort_order: String(p.sort_order), is_active: p.is_active, image_url: p.image_url ?? "",
    styleKind: st.kind === "solid" ? "solid" : "gradient", styleColors: (st.colors ?? []).join(", "), styleAngle: String(st.angle ?? 135), styleTone: st.tone === "light" ? "light" : "dark",
    styleWidth: String(st.width ?? 4), styleGlow: !!st.glow, styleEffect: st.effect ?? "" };
}

function productPayload(f: ProductForm): Partial<api.ProductRow> {
  return { code: f.code.trim(), name: f.name.trim(), description: f.description.trim() || null, category: f.category, price_vc: toInt(f.price_vc) ?? 0, stock: toInt(f.stock), per_user_limit: toInt(f.per_user_limit),
    delivery_method: f.delivery_method, sort_order: toInt(f.sort_order) ?? 0, is_active: f.is_active, image_url: f.image_url.trim() || null,
    ...(COSMETIC.includes(f.category) ? { delivery_payload: { style: stylePayload(f) } } : {}) };
}

/** Which course packages (Angebote) may be paid with VC. Everything else (online lessons, teacher courses, Mock tests) is refused by the server regardless of this list. */
function VcCoursesSection() {
  const qc = useQueryClient();
  const courses = useQuery({ queryKey: ["eco-vc-courses"], queryFn: api.getVcCourses });
  const { run, busy, msg } = useRun(() => qc.invalidateQueries({ queryKey: ["eco-vc-courses"] }));
  const cols: Col<api.VcCourseRow>[] = [
    { head: "Code", cell: (c) => c.code }, { head: "Kurs", cell: (c) => c.label ?? "" },
    { head: "Preis (UZS)", cell: (c) => (c.price_uzs == null ? "–" : fmt(c.price_uzs)), className: "text-right" },
    { head: "Preis (VC)", cell: (c) => (c.price_vc == null ? "–" : fmt(c.price_vc)), className: "text-right" },
    { head: "Verkauf", cell: (c) => c.status ?? "" },
    { head: "Mit VC zahlbar", cell: (c) => <Badge tone={c.vc_enabled ? "good" : "neutral"}>{c.vc_enabled ? "ja" : "nein"}</Badge> },
    { head: "", cell: (c) => <AdminButton size="sm" variant="secondary" data-testid="eco-vc-course-toggle" disabled={busy} onClick={() => run(() => api.setVcCourse(c.code, !c.vc_enabled), c.vc_enabled ? "VC-Zahlung ausgeschaltet." : "VC-Zahlung eingeschaltet.")}>{c.vc_enabled ? "Ausschalten" : "Einschalten"}</AdminButton> },
  ];
  return (
    <Section title="Kurse mit VC bezahlen (1 VC = 100 UZS; nur freigegebene Angebote)">
      <MsgLine msg={msg} />
      <ErrorBox error={courses.error} />
      <div data-testid="eco-vc-courses"><DataTable cols={cols} rows={courses.data?.items ?? []} /></div>
    </Section>
  );
}

export function ShopTab() {
  const qc = useQueryClient();
  const products = useQuery({ queryKey: ["eco-products"], queryFn: api.getProducts });
  const [orderPage, setOrderPage] = useState(1);
  const orders = useQuery({ queryKey: ["eco-shop-orders", orderPage], queryFn: () => api.getShopOrders("", orderPage) });
  const { run, busy, msg } = useRun(() => { qc.invalidateQueries({ queryKey: ["eco-products"] }); qc.invalidateQueries({ queryKey: ["eco-shop-orders"] }); });
  const [editing, setEditing] = useState<string | null>(null);
  const [form, setForm] = useState<ProductForm>(EMPTY_PRODUCT);
  const set = (k: keyof ProductForm, v: string | boolean) => setForm((f) => ({ ...f, [k]: v }));
  const cols: Col<api.ProductRow>[] = [
    { head: "Code", cell: (p) => p.code }, { head: "Name", cell: (p) => p.name }, { head: "Kategorie", cell: (p) => p.category },
    { head: "Preis (VC)", cell: (p) => fmt(p.price_vc), className: "text-right" },
    { head: "Bestand", cell: (p) => (p.stock == null ? "∞" : fmt(p.stock)), className: "text-right" },
    { head: "Aktiv", cell: (p) => <Badge tone={p.is_active ? "good" : "neutral"}>{p.is_active ? "aktiv" : "inaktiv"}</Badge> },
    { head: "", cell: (p) => (
      <span className="flex gap-2">
        <AdminButton size="sm" variant="secondary" data-testid="eco-product-edit" onClick={() => { setEditing(p.id); setForm(productToForm(p)); }}>Bearbeiten</AdminButton>
        <AdminButton size="sm" variant="ghost" disabled={busy} onClick={() => run(() => api.updateProduct(p.id, { is_active: !p.is_active }), p.is_active ? "Produkt deaktiviert." : "Produkt aktiviert.")}>{p.is_active ? "Deaktivieren" : "Aktivieren"}</AdminButton>
      </span>) },
  ];
  const orderCols: Col<api.ShopOrderRow>[] = [
    { head: "Datum", cell: (o) => fmtDate(o.created_at) },
    { head: "Nutzer", cell: (o) => <span className="break-all font-mono text-xs">{o.user_id}</span> },
    { head: "Produkt", cell: (o) => o.product_name }, { head: "Anz.", cell: (o) => o.quantity, className: "text-right" },
    { head: "Preis (VC)", cell: (o) => fmt(o.price_vc), className: "text-right" },
    { head: "Status", cell: (o) => <Badge tone={statusTone(o.status)}>{o.status}</Badge> },
    { head: "Fehler", cell: (o) => o.failure_reason ?? "" },
    { head: "", cell: (o) => (
      <span className="flex flex-wrap gap-2">
        {o.status === "AWAITING_FULFILLMENT" && <AdminButton size="sm" variant="secondary" data-testid="eco-shoporder-fulfill" disabled={busy} onClick={() => run(() => api.fulfillShopOrder(o.id), "Bestellung ausgeliefert.")}>Ausliefern</AdminButton>}
        {["COMPLETED", "AWAITING_FULFILLMENT"].includes(o.status) &&<ReasonAction label="Erstatten" variant="danger" testId="eco-shoporder-refund" minLength={3} busy={busy} onSubmit={(r) => run(() => api.refundShopOrder(o.id, r), "Bestellung erstattet.")} />}
      </span>) },
  ];
  return (
    <div className="space-y-4" data-testid="eco-shop">
      <VcCoursesSection />
      <Section title="Shop-Produkte (bezahlt wird nur mit VC; keine Kurse, kein Goethe A1, kein Multilevel)">
        <MsgLine msg={msg} />
        <ErrorBox error={products.error} />
        <DataTable cols={cols} rows={products.data?.items ?? []} />
      </Section>
      <Section title={editing ? "Produkt bearbeiten" : "Neues Produkt"}>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          <Field label="Code"><AdminInput data-testid="eco-product-code" value={form.code} disabled={!!editing} onChange={(e) => set("code", e.target.value)} /></Field>
          <Field label="Name"><AdminInput data-testid="eco-product-name" value={form.name} onChange={(e) => set("name", e.target.value)} /></Field>
          <Field label="Kategorie"><AdminSelect value={form.category} onChange={(e) => set("category", e.target.value)}>{(products.data?.categories ?? ["AVATAR"]).map((c) => <option key={c}>{c}</option>)}</AdminSelect></Field>
          <Field label="Preis (VC)"><AdminInput type="number" data-testid="eco-product-price" value={form.price_vc} onChange={(e) => set("price_vc", e.target.value)} /></Field>
          <Field label="Bestand (leer = unbegrenzt)"><AdminInput type="number" value={form.stock} onChange={(e) => set("stock", e.target.value)} /></Field>
          <Field label="Limit pro Nutzer"><AdminInput type="number" value={form.per_user_limit} onChange={(e) => set("per_user_limit", e.target.value)} /></Field>
          <Field label="Auslieferung"><AdminSelect value={form.delivery_method} onChange={(e) => set("delivery_method", e.target.value)}><option value="INVENTORY">INVENTORY (automatisch)</option><option value="MANUAL">MANUAL (Admin)</option></AdminSelect></Field>
          <Field label="Reihenfolge"><AdminInput type="number" value={form.sort_order} onChange={(e) => set("sort_order", e.target.value)} /></Field>
        </div>
        <div className="mt-3 grid gap-3 sm:grid-cols-2">
          <Field label="Bild-URL (optional)"><AdminInput data-testid="eco-product-image" value={form.image_url} onChange={(e) => set("image_url", e.target.value)} /></Field>
          <Field label="Bild hochladen (JPG / PNG / WebP)">
            <input type="file" accept="image/jpeg,image/png,image/webp" data-testid="eco-product-image-file" disabled={busy}
              onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ""; if (f) void run(async () => { set("image_url", (await api.uploadShopImage(f)).image_url); }, "Bild hochgeladen. Mit „Speichern“ am Produkt sichern."); }}
              className="block w-full text-sm text-[var(--admin-text-primary)] file:mr-3 file:rounded-lg file:border-0 file:bg-[var(--admin-primary)] file:px-3 file:py-1.5 file:text-sm file:font-semibold file:text-white" />
          </Field>
        </div>
        {COSMETIC.includes(form.category) && (
          <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-4" data-testid="eco-product-style">
            {form.category !== "FRAME" ? (
              <>
                <Field label="Art"><AdminSelect value={form.styleKind} onChange={(e) => set("styleKind", e.target.value)}><option value="solid">solid (einfarbig)</option><option value="gradient">gradient (Verlauf)</option></AdminSelect></Field>
                <Field label="Farben (Hex, 1–3, Komma)"><AdminInput data-testid="eco-product-colors" value={form.styleColors} onChange={(e) => set("styleColors", e.target.value)} /></Field>
                <Field label="Winkel (0–360)"><AdminInput type="number" value={form.styleAngle} onChange={(e) => set("styleAngle", e.target.value)} /></Field>
                <Field label="Ton (Textfarbe)"><AdminSelect value={form.styleTone} onChange={(e) => set("styleTone", e.target.value)}><option value="dark">dunkel (weißer Text)</option><option value="light">hell (dunkler Text)</option></AdminSelect></Field>
              </>
            ) : (
              <>
                <Field label="Farben (Hex, 2–3, Komma)"><AdminInput data-testid="eco-product-colors" value={form.styleColors} onChange={(e) => set("styleColors", e.target.value)} /></Field>
                <Field label="Breite (2–8 px)"><AdminInput type="number" value={form.styleWidth} onChange={(e) => set("styleWidth", e.target.value)} /></Field>
                <label className="mt-6 flex items-center gap-2 text-sm text-[var(--admin-text-primary)]"><AdminCheckbox checked={form.styleGlow} onCheckedChange={(v) => set("styleGlow", v)} aria-label="Leuchten" /> Leuchten</label>
              </>
            )}
            <Field label="Effekt"><AdminSelect value={form.styleEffect} onChange={(e) => set("styleEffect", e.target.value)}><option value="">keiner</option>{form.category !== "FRAME" && <option value="shine">shine (Lichtstreifen)</option>}<option value="diamond">diamond (Funkeln)</option></AdminSelect></Field>
          </div>
        )}
        <div className="mt-3"><Field label="Beschreibung"><AdminTextarea rows={2} value={form.description} onChange={(e) => set("description", e.target.value)} /></Field></div>
        <label className="mt-3 flex items-center gap-2 text-sm text-[var(--admin-text-primary)]"><AdminCheckbox checked={form.is_active} onCheckedChange={(v) => set("is_active", v)} aria-label="Aktiv" /> Aktiv (im Shop sichtbar)</label>
        <div className="mt-3 flex gap-2">
          <AdminButton data-testid="eco-product-save" disabled={busy || !form.code.trim() || !form.name.trim()}
            onClick={async () => {
              const ok = await run(() => (editing ? api.updateProduct(editing, productPayload(form)) : api.createProduct(productPayload(form))), "Produkt gespeichert.");
              if (ok) { setEditing(null); setForm(EMPTY_PRODUCT); }
            }}>Speichern</AdminButton>
          {editing && <AdminButton variant="ghost" onClick={() => { setEditing(null); setForm(EMPTY_PRODUCT); }}>Abbrechen</AdminButton>}
        </div>
      </Section>
      <Section title="Shop-Bestellungen">
        <ErrorBox error={orders.error} />
        <div data-testid="eco-shop-orders"><DataTable cols={orderCols} rows={orders.data?.items ?? []} /></div>
        <Pager page={orderPage} total={orders.data?.total ?? 0} size={30} onPage={setOrderPage} />
      </Section>
    </div>
  );
}
