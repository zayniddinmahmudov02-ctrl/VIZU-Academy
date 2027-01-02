"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ChevronLeft, ChevronRight, Loader2 } from "lucide-react";

import { AdminButton, AdminInput, AdminSelect } from "@/components/admin/admin-ui";
import DataTable, { DataTableColumn } from "@/components/admin/data-table";
import { getDiscountStatistics, listOrders } from "@/features/admin/services/vizu-pay-service";
import type { AdminOrderItem } from "@/features/admin/types/vizu-pay.types";
import { tx } from "@/lib/i18n/tx";

const CATEGORY_LABEL: Record<string, string> = { MULTILEVEL: "Multilevel Premium", get GOETHE_A1() { return tx("Goethe A1 Modelltest"); }, get GOETHE_A2() { return tx("Goethe A2 Modelltest"); }, get GOETHE_B1() { return tx("Goethe B1 Modelltest"); }, get COURSES() { return tx("Kurs"); }, get PACKAGES() { return tx("Paket"); }, get LEGACY() { return tx("Premium (alt)"); }, get TEACHER_COURSES() { return tx("My Teacher Kurs"); } };

const money = (v: number) => `${new Intl.NumberFormat("de-DE").format(v)} UZS`;
const date = (v: string | null) => (v ? new Date(v).toLocaleString("de-DE", { dateStyle: "short", timeStyle: "short" }) : "—");
const STATUS_STYLE: Record<string, string> = {
  PENDING: "bg-[var(--admin-warning)]/15 text-[var(--admin-warning)]",
  APPROVED: "bg-[var(--admin-accent)]/15 text-[var(--admin-accent)]",
  REJECTED: "bg-[var(--admin-danger)]/15 text-[var(--admin-danger)]",
  EXPIRED: "bg-white/5 text-[var(--admin-text-muted)]",
  DISABLED: "bg-white/5 text-[var(--admin-text-muted)]",
  REFUNDED: "bg-white/5 text-[var(--admin-text-muted)]",
  CANCELLED: "bg-white/5 text-[var(--admin-text-muted)]",
  FAILED: "bg-[var(--admin-danger)]/15 text-[var(--admin-danger)]",
};
const Badge = ({ status }: { status: string }) => (
  <span className={`whitespace-nowrap rounded-full px-2.5 py-1 text-xs font-semibold ${STATUS_STYLE[status] ?? "bg-white/5 text-[var(--admin-text-muted)]"}`}>{status}</span>
);

function Pager({ page, totalPages, total, onPage }: { page: number; totalPages: number; total: number; onPage: (p: number) => void }) {
  if (totalPages <= 1) return <p className="mt-3 text-xs text-[var(--admin-text-muted)]">{tx("{0} Einträge", total)}</p>;
  return (
    <div className="mt-3 flex items-center justify-between text-sm text-[var(--admin-text-secondary)]">
      <span>{tx("{0} Einträge · {1} / {2}", total, page, totalPages)}</span>
      <div className="flex gap-2">
        <AdminButton variant="secondary" size="sm" disabled={page <= 1} onClick={() => onPage(page - 1)}><ChevronLeft size={14} /></AdminButton>
        <AdminButton variant="secondary" size="sm" disabled={page >= totalPages} onClick={() => onPage(page + 1)}><ChevronRight size={14} /></AdminButton>
      </div>
    </div>
  );
}

/** Payment history (every order, all statuses) — or, with `courseOnly`, the package purchases. */
export function OrdersHistoryTab({ courseOnly = false, dateFilter }: { courseOnly?: boolean; dateFilter: { year?: number; month?: number; day?: number } }) {
  const [status, setStatus] = useState(courseOnly ? "APPROVED" : "");
  const [plan, setPlan] = useState("");
  const [search, setSearch] = useState("");
  const [kind, setKind] = useState<"" | "course" | "multilevel" | "goethe">(courseOnly ? "course" : "");
  const [page, setPage] = useState(1);
  const [level, setLevel] = useState("");
  const { data, isLoading } = useQuery({
    queryKey: ["admin-orders-history", courseOnly, kind, status, plan, level, search, page, dateFilter],
    queryFn: () => listOrders({ page, page_size: 25, status: status || undefined, plan: plan || undefined, search: search || undefined,
      kind: kind || undefined, level: level || undefined, ...dateFilter }),
  });
  const columns: DataTableColumn<AdminOrderItem>[] = [
    { key: "user", header: tx("Nutzer"), render: (o) => <div><p className="font-medium">{[o.user_first_name, o.user_last_name].filter(Boolean).join(" ") || o.user_username}</p><p className="text-xs text-[var(--admin-text-muted)]">{o.user_email}</p></div> },
    { key: "plan", header: tx("Produkt"), render: (o) => <div><span className="font-semibold">{o.plan_label}</span>{o.product_category && <p className="text-[11px] text-[var(--admin-text-muted)]">{CATEGORY_LABEL[o.product_category] ?? o.product_category}</p>}</div> },
    { key: "amount", header: tx("Betrag"), render: (o) => <div className="whitespace-nowrap"><p className="font-semibold">{money(o.final_amount)}</p>{o.discount_amount > 0 && <p className="text-xs text-[var(--admin-text-muted)]">−{money(o.discount_amount)}{o.promo_code ? ` · ${o.promo_code}` : ""}</p>}</div> },
    { key: "method", header: tx("Methode"), render: (o) => o.payment_method },
    { key: "status", header: tx("Status"), render: (o) => <Badge status={o.status} /> },
    { key: "created", header: tx("Erstellt"), render: (o) => <span className="whitespace-nowrap text-xs">{date(o.created_at)}</span> },
    { key: "access", header: tx("Zugang bis"), render: (o) => <span className="whitespace-nowrap text-xs">{o.access_end_date ? date(o.access_end_date) : o.status === "APPROVED" && o.product_category === "MULTILEVEL" ? tx("unbegrenzt") : "—"}</span> },
  ];
  return (
    <div data-testid={courseOnly ? "package-purchases-tab" : "payment-history-tab"}>
      <div className="mb-4 grid gap-2 sm:grid-cols-4">
        <AdminInput placeholder={tx("E-Mail / Benutzername")} value={search} onChange={(e) => { setSearch(e.target.value); setPage(1); }} />
        {!courseOnly && (
          <AdminSelect value={kind} onChange={(e) => { setKind(e.target.value as "" | "course" | "multilevel" | "goethe"); setPage(1); }} aria-label={tx("Produkt")} data-testid="history-kind">
            <option value="">{tx("Alle Produkte")}</option>
            <option value="course">{tx("Kurse und Pakete")}</option>
            <option value="multilevel">{tx("Multilevel Modelltest Premium")}</option>
            <option value="goethe">{tx("Goethe A1 + A2 Modelltest")}</option>
          </AdminSelect>
        )}
        <AdminSelect value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }} aria-label={tx("Status")}>
          <option value="">{tx("Alle Status")}</option>
          {["PENDING", "APPROVED", "REJECTED", "FAILED", "CANCELLED", "EXPIRED", "REFUNDED"].map((s) => <option key={s} value={s}>{s}</option>)}
        </AdminSelect>
        <AdminInput placeholder={tx("Paket-Code (z. B. A1_B1)")} value={plan} onChange={(e) => { setPlan(e.target.value.toUpperCase()); setPage(1); }} />
        <AdminSelect value={level} onChange={(e) => { setLevel(e.target.value); setPage(1); }} aria-label={tx("Kursniveau")} data-testid="history-level">
          <option value="">{tx("Alle Kurse")}</option>
          {["A1", "A2", "B1", "B2", "C1"].map((l) => <option key={l} value={l}>{tx("Kurs {0}", l)}</option>)}
        </AdminSelect>
      </div>
      <DataTable columns={columns} data={data?.items} isLoading={isLoading} getRowId={(o) => o.id} emptyMessage={tx("Keine Zahlungen gefunden.")} />
      {data && <Pager page={data.page} totalPages={data.total_pages} total={data.total} onPage={setPage} />}
    </div>
  );
}

/** Discounts granted on paid (APPROVED) orders: promo codes, medal rewards, per code and per package. */
export function DiscountStatsTab() {
  const { data, isLoading } = useQuery({ queryKey: ["admin-discount-stats"], queryFn: getDiscountStatistics });
  if (isLoading || !data) return <Loader2 className="animate-spin text-[var(--admin-text-muted)]" />;
  const tiles: [string, string | number][] = [
    [tx("Rabatte gesamt"), money(data.total_discount)],
    [tx("davon Promo-Codes"), money(data.promo_discount)],
    [tx("davon Medaillen"), money(data.reward_discount)],
    [tx("Bestellungen mit Promo"), data.orders_with_promo],
  ];
  return (
    <div className="space-y-5" data-testid="discount-stats-tab">
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        {tiles.map(([label, value]) => (
          <div key={label} className="rounded-2xl bg-[var(--admin-card)] p-3.5 ring-1 ring-[var(--admin-border)]">
            <p className="text-xs text-[var(--admin-text-muted)]">{label}</p>
            <p className="mt-1.5 truncate text-lg font-bold text-[var(--admin-text-primary)]">{value}</p>
          </div>
        ))}
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        {[
          { title: tx("Nach Promo-Code"), rows: data.by_code.map((r) => [r.code, r.orders, money(r.discount), money(r.revenue)]) },
          { title: tx("Nach Paket"), rows: data.by_package.map((r) => [r.label, r.orders, money(r.discount), money(r.revenue)]) },
        ].map(({ title, rows }) => (
          <div key={title} className="overflow-x-auto rounded-2xl bg-[var(--admin-card)] p-4 ring-1 ring-[var(--admin-border)]">
            <h3 className="mb-2 text-sm font-semibold text-[var(--admin-text-primary)]">{title}</h3>
            <table className="w-full min-w-[380px] text-left text-sm text-[var(--admin-text-primary)]">
              <thead className="text-xs text-[var(--admin-text-muted)]"><tr><th className="py-1.5">{tx("Name")}</th><th>{tx("Bestellungen")}</th><th>{tx("Rabatt")}</th><th>{tx("Umsatz")}</th></tr></thead>
              <tbody>
                {rows.length === 0 && <tr><td colSpan={4} className="py-3 text-xs text-[var(--admin-text-muted)]">{tx("Noch keine Daten.")}</td></tr>}
                {rows.map((r) => <tr key={String(r[0])} className="border-t border-[var(--admin-border)]">{r.map((c, i) => <td key={i} className="py-1.5">{c}</td>)}</tr>)}
              </tbody>
            </table>
          </div>
        ))}
      </div>
    </div>
  );
}
