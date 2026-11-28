"use client";

import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";

import { AdminButton, AdminInput, AdminLabel, AdminSelect } from "@/components/admin/admin-ui";
import DataTable, { DataTableColumn } from "@/components/admin/data-table";
import { apiErrorMessage } from "@/features/admin/services/lesson-skills-admin-service";
import { grantCourseAccess, listOrders, listOrderTransactions, openOrderProof, revokeCourseAccess } from "@/features/admin/services/vizu-pay-service";
import type { AdminOrderItem } from "@/features/admin/types/vizu-pay.types";

const LEVELS = ["A1", "A2", "B1", "B2", "C1"];
const OFFERS = [["A1", "A1"], ["A2", "A2"], ["B1", "B1"], ["B2", "B2"], ["C1", "C1"], ["A1_B1", "Paket A1–B1"], ["A1_C1", "Paket A1–C1"]];
const date = (v: string | null) => (v ? new Date(v).toLocaleDateString("de-DE") : "—");
const money = (v: number) => `${new Intl.NumberFormat("de-DE").format(v)} UZS`;

/** Course enrollment records: the access of every approved course order (filter by course and state), with provider events, and the
 * Super Admin's manual grant / revoke (both audited). A paid order is refunded in "Purchase History", not revoked here. */
export default function EnrollmentsTab() {
  const queryClient = useQueryClient();
  const [level, setLevel] = useState("");
  const [access, setAccess] = useState<"active" | "expired">("active");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [login, setLogin] = useState("");
  const [offer, setOffer] = useState("A1");
  const [days, setDays] = useState("");
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null);
  const [detail, setDetail] = useState<AdminOrderItem | null>(null);
  const { data, isLoading } = useQuery({
    queryKey: ["admin-enrollments", level, access, search, page],
    queryFn: () => listOrders({ page, page_size: 25, kind: "course", level: level || undefined, access, search: search || undefined }),
  });
  const transactions = useQuery({
    queryKey: ["admin-order-transactions", detail?.id], queryFn: () => listOrderTransactions(detail!.id), enabled: Boolean(detail),
  });
  const refresh = () => queryClient.invalidateQueries({ queryKey: ["admin-enrollments"] });

  async function grant() {
    setBusy(true);
    setMessage(null);
    try {
      const order = await grantCourseAccess({ login: login.trim(), offer_code: offer, days: days ? Number(days) : undefined, reason: reason.trim() });
      setMessage({ ok: true, text: `Zugang eröffnet: ${order.user_email} · ${order.plan_label} bis ${date(order.access_end_date)}.` });
      setLogin("");
      setReason("");
      await refresh();
    } catch (err) {
      setMessage({ ok: false, text: apiErrorMessage(err, "Zugang konnte nicht eröffnet werden.") });
    } finally {
      setBusy(false);
    }
  }

  async function revoke(order: AdminOrderItem) {
    const why = window.prompt(`Grund für das Entziehen (${order.user_email}, ${order.plan_label}):`);
    if (!why || why.trim().length < 3) return;
    setMessage(null);
    try {
      await revokeCourseAccess(order.id, why.trim());
      await refresh();
    } catch (err) {
      setMessage({ ok: false, text: apiErrorMessage(err, "Zugang konnte nicht entzogen werden.") });
    }
  }

  const columns: DataTableColumn<AdminOrderItem>[] = [
    { key: "user", header: "Student", render: (o) => <div><p className="font-medium">{[o.user_first_name, o.user_last_name].filter(Boolean).join(" ") || o.user_username}</p><p className="text-xs text-[var(--admin-text-muted)]">{o.user_email}</p></div> },
    { key: "plan", header: "Kurs", render: (o) => <span className="font-semibold">{o.plan_label}</span> },
    { key: "amount", header: "Zahlung", render: (o) => <span className="whitespace-nowrap">{o.payment_method === "ADMIN" ? "manuell vergeben" : `${money(o.final_amount)} · ${o.payment_method}`}</span> },
    { key: "from", header: "Zugang ab", render: (o) => <span className="text-xs">{date(o.access_start_date)}</span> },
    { key: "until", header: "Zugang bis", render: (o) => <span className="text-xs">{date(o.access_end_date)}</span> },
    {
      key: "actions", header: "", render: (o) => (
        <div className="flex justify-end gap-2">
          <AdminButton size="sm" variant="secondary" onClick={() => setDetail(o)} data-testid="enrollment-details">Details</AdminButton>
          {o.payment_method === "ADMIN" && access === "active" && (
            <AdminButton size="sm" variant="danger" onClick={() => revoke(o)} data-testid="enrollment-revoke">Entziehen</AdminButton>
          )}
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-5" data-testid="enrollments-tab">
      <div className="rounded-lg p-4 ring-1 ring-[var(--admin-border)]">
        <p className="mb-3 text-sm font-semibold text-[var(--admin-text-primary)]">Zugang manuell eröffnen</p>
        <div className="grid gap-3 sm:grid-cols-5">
          <div className="sm:col-span-2">
            <AdminLabel>E-Mail, Benutzername oder Telefon</AdminLabel>
            <AdminInput value={login} onChange={(e) => setLogin(e.target.value)} data-testid="grant-login" />
          </div>
          <div>
            <AdminLabel>Kurs / Paket</AdminLabel>
            <AdminSelect value={offer} onChange={(e) => setOffer(e.target.value)} data-testid="grant-offer">
              {OFFERS.map(([code, label]) => <option key={code} value={code}>{label}</option>)}
            </AdminSelect>
          </div>
          <div>
            <AdminLabel>Tage (leer = Paketdauer)</AdminLabel>
            <AdminInput type="number" min={1} max={730} value={days} onChange={(e) => setDays(e.target.value)} data-testid="grant-days" />
          </div>
          <div>
            <AdminLabel>Grund</AdminLabel>
            <AdminInput value={reason} onChange={(e) => setReason(e.target.value)} data-testid="grant-reason" />
          </div>
        </div>
        <AdminButton className="mt-3" onClick={grant} disabled={busy || !login.trim() || reason.trim().length < 3} data-testid="grant-submit">
          Zugang eröffnen
        </AdminButton>
        {message && <p role="status" className={`mt-2 text-sm ${message.ok ? "text-[var(--admin-accent)]" : "text-[var(--admin-danger)]"}`} data-testid="grant-message">{message.text}</p>}
      </div>

      <div className="grid gap-2 sm:grid-cols-3">
        <AdminInput placeholder="E-Mail / Benutzername" value={search} onChange={(e) => { setSearch(e.target.value); setPage(1); }} data-testid="enrollments-search" />
        <AdminSelect value={level} onChange={(e) => { setLevel(e.target.value); setPage(1); }} aria-label="Kursniveau" data-testid="enrollments-level">
          <option value="">Alle Kurse</option>
          {LEVELS.map((l) => <option key={l} value={l}>{l}</option>)}
        </AdminSelect>
        <AdminSelect value={access} onChange={(e) => { setAccess(e.target.value as "active" | "expired"); setPage(1); }} aria-label="Zugang" data-testid="enrollments-access">
          <option value="active">Aktive Zugänge</option>
          <option value="expired">Abgelaufene Zugänge</option>
        </AdminSelect>
      </div>

      <DataTable columns={columns} data={data?.items} isLoading={isLoading} getRowId={(o) => o.id} emptyMessage="Keine Zugänge gefunden." />
      {data && data.total_pages > 1 && (
        <div className="flex items-center justify-between text-sm text-[var(--admin-text-secondary)]">
          <span>{data.total} Einträge · {data.page} / {data.total_pages}</span>
          <div className="flex gap-2">
            <AdminButton variant="secondary" size="sm" disabled={page <= 1} onClick={() => setPage(page - 1)}>Zurück</AdminButton>
            <AdminButton variant="secondary" size="sm" disabled={page >= data.total_pages} onClick={() => setPage(page + 1)}>Weiter</AdminButton>
          </div>
        </div>
      )}

      {detail && (
        <div className="rounded-lg p-4 text-sm ring-1 ring-[var(--admin-border)]" data-testid="enrollment-detail">
          <div className="flex items-start justify-between gap-3">
            <p className="font-semibold text-[var(--admin-text-primary)]">{detail.user_email} · {detail.plan_label}</p>
            <AdminButton size="sm" variant="ghost" onClick={() => setDetail(null)}>Schließen</AdminButton>
          </div>
          <p className="mt-1 text-xs text-[var(--admin-text-muted)]">Bestellung {detail.id} · Status {detail.status} · {money(detail.final_amount)}</p>
          {detail.admin_note && <p className="mt-1 text-xs text-[var(--admin-text-secondary)]">Notiz: {detail.admin_note}</p>}
          {detail.proof_download_url && <AdminButton className="mt-2" size="sm" variant="secondary" onClick={() => openOrderProof(detail)}>Beleg öffnen</AdminButton>}
          <p className="mt-3 text-xs font-semibold text-[var(--admin-text-primary)]">Zahlungsanbieter-Ereignisse</p>
          {transactions.data?.length ? (
            <ul className="mt-1 space-y-1 text-xs text-[var(--admin-text-secondary)]">
              {transactions.data.map((tx) => <li key={tx.id}>{new Date(tx.created_at).toLocaleString("de-DE")} · {tx.provider} · {tx.transaction_id} · {tx.event_status} → {tx.result}</li>)}
            </ul>
          ) : <p className="mt-1 text-xs text-[var(--admin-text-muted)]">Keine (Kartenzahlung wird manuell geprüft).</p>}
        </div>
      )}
    </div>
  );
}
