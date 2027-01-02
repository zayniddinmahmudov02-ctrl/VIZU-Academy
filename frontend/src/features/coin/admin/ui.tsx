"use client";

import { ReactNode, useState } from "react";

import { AdminButton, AdminCard, AdminInput, AdminLabel } from "@/components/admin/admin-ui";
import { apiErrorMessage } from "@/features/admin/services/lesson-skills-admin-service";
import { tx } from "@/lib/i18n/tx";

export { fmt, fmtDate } from "@/features/coin/lib/format";

export type Msg = { kind: "ok" | "err"; text: string } | null;

/** Runs one admin action at a time: busy flag (no double submit), success / error line with the server's error code. */
export function useRun(onDone?: () => void) {
  const [msg, setMsg] = useState<Msg>(null);
  const [busy, setBusy] = useState(false);
  async function run(fn: () => Promise<unknown>, okText: string): Promise<boolean> {
    if (busy) return false;
    setBusy(true);
    setMsg(null);
    try {
      await fn();
      setMsg({ kind: "ok", text: okText });
      onDone?.();
      return true;
    } catch (e) {
      setMsg({ kind: "err", text: apiErrorMessage(e, tx("Aktion fehlgeschlagen.")) });
      return false;
    } finally {
      setBusy(false);
    }
  }
  return { run, busy, msg, clear: () => setMsg(null) };
}

export function MsgLine({ msg }: { msg: Msg }) {
  if (!msg) return null;
  return (
    <p
      data-testid={msg.kind === "ok" ? "eco-ok" : "eco-error"}
      role={msg.kind === "err" ? "alert" : "status"}
      className={`text-sm break-words ${msg.kind === "ok" ? "text-[var(--admin-success,#22c55e)]" : "text-[var(--admin-danger)]"}`}
    >
      {msg.text}
    </p>
  );
}

export function ErrorBox({ error }: { error: unknown }) {
  if (!error) return null;
  return (
    <p role="alert" data-testid="eco-load-error" className="rounded-lg px-3 py-2 text-sm text-[var(--admin-danger)] ring-1 ring-[var(--admin-danger)]">
      {apiErrorMessage(error, tx("Daten konnten nicht geladen werden."))}
    </p>
  );
}

export function Field({ label, children, hint }: { label: string; children: ReactNode; hint?: string }) {
  return (
    <div className="min-w-0">
      <AdminLabel>{label}</AdminLabel>
      {children}
      {hint && <p className="mt-1 text-xs text-[var(--admin-text-muted)]">{hint}</p>}
    </div>
  );
}

export function Tile({ label, value, sub, testId }: { label: string; value: ReactNode; sub?: string; testId?: string }) {
  return (
    <div data-testid={testId} className="min-w-0 rounded-xl bg-[var(--admin-card)] p-4 ring-1 ring-[var(--admin-border)]">
      <p className="text-xs text-[var(--admin-text-secondary)]">{label}</p>
      <p className="mt-1 truncate text-xl font-bold text-[var(--admin-text-primary)]">{value}</p>
      {sub && <p className="mt-0.5 text-xs text-[var(--admin-text-muted)]">{sub}</p>}
    </div>
  );
}

export function Badge({ children, tone = "neutral" }: { children: ReactNode; tone?: "neutral" | "good" | "warn" | "bad" }) {
  const color = { neutral: "var(--admin-text-secondary)", good: "#22c55e", warn: "#f59e0b", bad: "var(--admin-danger)" }[tone];
  return (
    <span className="inline-block rounded-md px-2 py-0.5 text-xs font-semibold ring-1" style={{ color, boxShadow: `inset 0 0 0 1px ${color}` }}>
      {children}
    </span>
  );
}

export function statusTone(status: string): "neutral" | "good" | "warn" | "bad" {
  if (["PAID", "ACTIVE", "VERIFIED", "OK", "DELIVERED", "COMPLETED", "RESOLVED", "CONFIRMED"].includes(status)) return "good";
  if (["PENDING", "AWAITING_REVIEW", "UNDER_REVIEW", "APPROVED", "PROCESSING", "RESTRICTED", "OPEN", "AWAITING_FULFILLMENT"].includes(status)) return "warn";
  if (["FAILED", "REJECTED", "FROZEN", "CLOSED", "MISMATCH", "REFUNDED", "CANCELLED"].includes(status)) return "bad";
  return "neutral";
}

export interface Col<T> {
  head: string;
  cell: (row: T) => ReactNode;
  className?: string;
}

/** Horizontal scroll stays inside the table box, never on the page (phone width). */
export function DataTable<T>({ cols, rows, empty = tx("Keine Einträge."), testId }: { cols: Col<T>[]; rows: T[]; empty?: string; testId?: string }) {
  if (!rows.length) return <p className="py-4 text-sm text-[var(--admin-text-muted)]">{empty}</p>;
  return (
    <div className="max-w-full overflow-x-auto" data-testid={testId}>
      <table className="w-full min-w-max text-left text-sm">
        <thead>
          <tr className="border-b border-[var(--admin-border)] text-xs text-[var(--admin-text-secondary)]">
            {cols.map((c) => (
              <th key={c.head} className={`px-2 py-2 font-semibold ${c.className ?? ""}`}>{c.head}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={i} className="border-b border-[var(--admin-border)] align-top text-[var(--admin-text-primary)]">
              {cols.map((c) => (
                <td key={c.head} className={`px-2 py-2 ${c.className ?? ""}`}>{c.cell(row)}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function Pager({ page, total, size, onPage }: { page: number; total: number; size: number; onPage: (p: number) => void }) {
  const pages = Math.max(1, Math.ceil(total / size));
  return (
    <div className="mt-3 flex items-center justify-between gap-2 text-sm text-[var(--admin-text-secondary)]">
      <span data-testid="eco-pager-info">{tx("Seite {0} / {1} · {2} Einträge", page, pages, total)}</span>
      <span className="flex gap-2">
        <AdminButton size="sm" variant="secondary" disabled={page <= 1} onClick={() => onPage(page - 1)}>{tx("Zurück")}</AdminButton>
        <AdminButton size="sm" variant="secondary" disabled={page >= pages} onClick={() => onPage(page + 1)}>{tx("Weiter")}</AdminButton>
      </span>
    </div>
  );
}

/**
 * A button that needs a written reason before it acts (reject, refund, reverse, freeze…). The reason is what the audit log keeps.
 * `minLength` mirrors the server's minimum so the button is only enabled for a request the server will accept.
 */
export function ReasonAction({
  label,
  placeholder = tx("Begründung"),
  minLength = 5,
  variant = "secondary",
  testId,
  onSubmit,
  busy,
}: {
  label: string;
  placeholder?: string;
  minLength?: number;
  variant?: "primary" | "secondary" | "danger";
  testId: string;
  onSubmit: (reason: string) => Promise<boolean>;
  busy?: boolean;
}) {
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState("");
  if (!open) {
    return <AdminButton size="sm" variant={variant} data-testid={testId} onClick={() => setOpen(true)}>{label}</AdminButton>;
  }
  return (
    <span className="flex flex-wrap items-center gap-2">
      <AdminInput className="h-8 w-56" data-testid={`${testId}-reason`} value={reason} placeholder={placeholder} onChange={(e) => setReason(e.target.value)} />
      <AdminButton
        size="sm"
        variant={variant}
        data-testid={`${testId}-submit`}
        disabled={busy || reason.trim().length < minLength}
        onClick={async () => {
          if (await onSubmit(reason.trim())) {
            setOpen(false);
            setReason("");
          }
        }}
      >
        {label}
      </AdminButton>
      <AdminButton size="sm" variant="ghost" onClick={() => setOpen(false)}>{tx("Abbrechen")}</AdminButton>
    </span>
  );
}

export function Section({ title, children, action }: { title: string; children: ReactNode; action?: ReactNode }) {
  return (
    <AdminCard className="min-w-0">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-base font-bold text-[var(--admin-text-primary)]">{title}</h2>
        {action}
      </div>
      {children}
    </AdminCard>
  );
}

/** "" -> null, otherwise a whole number (limits are optional integers on the server). */
export function toInt(value: string): number | null {
  const v = value.trim();
  if (!v) return null;
  const n = Number(v);
  return Number.isFinite(n) ? Math.trunc(n) : null;
}

/** datetime-local value <-> ISO (the server stores UTC). */
export function toIso(local: string): string | null {
  if (!local) return null;
  const d = new Date(local);
  return Number.isNaN(d.getTime()) ? null : d.toISOString();
}

export function fromIso(iso: string | null | undefined): string {
  if (!iso) return "";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "";
  const p = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}`;
}
