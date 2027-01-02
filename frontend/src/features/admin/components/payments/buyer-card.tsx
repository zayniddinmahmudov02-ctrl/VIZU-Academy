"use client";

import { useState } from "react";
import { Check, Clock, CreditCard, FileText, MessageSquare, Phone, StickyNote, X } from "lucide-react";

import type { AdminOrderItem } from "@/features/admin/types/vizu-pay.types";
import { tx } from "@/lib/i18n/tx";

const CATEGORY_LABEL: Record<string, string> = {
  get MULTILEVEL() { return tx("Multilevel Modelltest Premium"); },
  get GOETHE_A1() { return tx("Goethe A1 Modelltest"); },
  get GOETHE_A2() { return tx("Goethe A2 Modelltest"); },
  get GOETHE_B1() { return tx("Goethe B1 Modelltest"); },
  get COURSES() { return tx("Kurs"); },
  get PACKAGES() { return tx("Paket"); },
  get LEGACY() { return tx("Premium (alt)"); },
  get TEACHER_COURSES() { return tx("My Teacher Kurs"); },
};

/** Only LMS course / package orders have an access period that can be extended (the backend refuses the rest). */
const extendable = (category: string) => category !== "MULTILEVEL" && category !== "TEACHER_COURSES";

const STATUS_STYLE: Record<string, string> = {
  PENDING: "bg-[var(--admin-warning)]/15 text-[var(--admin-warning)]",
  APPROVED: "bg-[var(--admin-accent)]/15 text-[var(--admin-accent)]",
  REJECTED: "bg-[var(--admin-danger)]/15 text-[var(--admin-danger)]",
  REFUNDED: "bg-white/5 text-[var(--admin-text-muted)]",
};

interface Props {
  order: AdminOrderItem;
  onOpenReceipt: (order: AdminOrderItem) => void;
  onApprove: (order: AdminOrderItem) => void;
  onReject: (order: AdminOrderItem) => void;
  onViewHistory: (order: AdminOrderItem) => void;
  onExtend: (order: AdminOrderItem, months: number, reason: string) => void;
  /** the admin's own note ("Izoh yozish"); omitted = no note button */
  onNote?: (order: AdminOrderItem, note: string) => void;
  approvePending: boolean;
  extendPending: boolean;
}

export default function BuyerCard({ order, onOpenReceipt, onApprove, onReject, onViewHistory, onExtend, onNote, approvePending, extendPending }: Props) {
  const [extendOpen, setExtendOpen] = useState(false);
  const [months, setMonths] = useState(1);
  const [reason, setReason] = useState("");
  const [noteOpen, setNoteOpen] = useState(false);
  const [note, setNote] = useState(order.admin_note ?? "");
  const name = [order.user_first_name, order.user_last_name].filter(Boolean).join(" ") || order.user_username;
  const category = order.product_category ?? "";

  return (
    <div className="flex flex-col gap-3 rounded-2xl bg-[var(--admin-card)] p-4 shadow-[var(--admin-shadow-card)] ring-1 ring-[var(--admin-border)]" data-testid="buyer-card"
      data-category={category} data-order-id={order.id}>
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="truncate font-semibold text-[var(--admin-text-primary)]">{name}</p>
          <p className="text-xs text-[var(--admin-text-muted)]">{order.user_email}</p>
          {order.user_phone_number && (
            <p className="mt-1 flex items-center gap-1.5 text-xs text-[var(--admin-text-secondary)]">
              <Phone size={11} />
              {order.user_phone_number}
            </p>
          )}
        </div>
        <span className={`shrink-0 rounded-full px-2.5 py-1 text-xs font-semibold ${STATUS_STYLE[order.status] ?? "bg-white/5 text-[var(--admin-text-muted)]"}`}>
          {order.status}
        </span>
      </div>

      {category && (
        <span className={`w-fit rounded-full px-2.5 py-0.5 text-[11px] font-bold ${category === "MULTILEVEL" ? "bg-amber-500/15 text-amber-600" : "bg-[var(--admin-primary)]/10 text-[var(--admin-primary)]"}`}
          data-testid="buyer-category">
          {CATEGORY_LABEL[category] ?? category}
        </span>
      )}

      <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-[var(--admin-text-secondary)]">
        <span className="flex items-center gap-1.5">
          <CreditCard size={12} />
          {order.payment_method} · {order.plan_label}
        </span>
        <span data-testid="buyer-amount">{order.final_amount.toLocaleString()} {order.currency}</span>
        {order.discount_amount > 0 && <span>−{order.discount_amount.toLocaleString()}{order.promo_code ? ` · ${order.promo_code}` : ""}</span>}
        <span>{tx("Eingereicht: {0}", new Date(order.created_at).toLocaleString("de-DE", { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit" }))}</span>
        {order.paid_at && (
          <span data-testid="buyer-paid-at">{tx("Bezahlt laut Student: {0}", new Date(order.paid_at).toLocaleString("de-DE", { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit" }))}</span>
        )}
      </div>

      {order.no_receipt && (
        <p className="rounded-lg bg-[var(--admin-warning)]/10 px-3 py-2 text-xs font-semibold text-[var(--admin-warning)]" data-testid="buyer-no-receipt">
          {tx("Kein Beleg („Chek mavjud emas“) — Zahlung über Datum und Uhrzeit prüfen.")}
        </p>
      )}
      {order.student_note && (
        <p className="flex items-start gap-1.5 text-xs text-[var(--admin-text-secondary)]" data-testid="buyer-student-note">
          <MessageSquare size={12} className="mt-0.5 shrink-0" />{order.student_note}
        </p>
      )}
      {order.admin_note && !noteOpen && (
        <p className="flex items-start gap-1.5 rounded-lg bg-[var(--admin-primary)]/10 px-3 py-2 text-xs text-[var(--admin-text-primary)]" data-testid="buyer-admin-note">
          <StickyNote size={12} className="mt-0.5 shrink-0" />{order.admin_note}
        </p>
      )}

      {order.status === "APPROVED" && order.access_start_date && order.access_end_date && (
        <p className="text-xs text-[var(--admin-text-secondary)]">
          {tx("Zugang: {0} UTC – {1} UTC", new Date(order.access_start_date).toLocaleString("de-DE", { timeZone: "UTC" }), new Date(order.access_end_date).toLocaleString("de-DE", { timeZone: "UTC" }))}
        </p>
      )}

      {order.rejection_count > 0 && (
        <p className="text-xs font-medium text-[var(--admin-warning)]">
          {tx("Ablehnungen: {0}/3", order.rejection_count)}
        </p>
      )}

      {order.status === "REJECTED" && (order.rejection_reason || order.previous_status === "APPROVED") && (
        <div className="grid gap-0.5 rounded-lg bg-[var(--admin-danger)]/10 px-3 py-2 text-xs text-[var(--admin-danger)]" data-testid="buyer-rejected-info">
          {order.rejection_reason && <p>{tx("Grund: {0}", order.rejection_reason)}</p>}
          {order.previous_status === "APPROVED" && (
            <>
              <p data-testid="buyer-previous-status">{tx("Vorheriger Status: APPROVED (nachträglich abgelehnt, Zugang beendet)")}</p>
              <p>
                {tx("Abgelehnt von: {0}{1}", order.reviewed_by_email ?? "—", order.reviewed_at ? ` · ${new Date(/(Z|[+-]\d\d:\d\d)$/.test(order.reviewed_at) ? order.reviewed_at : `${order.reviewed_at}Z`).toLocaleString("de-DE", { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit" })}` : "")}
              </p>
            </>
          )}
        </div>
      )}

      <div className="flex flex-wrap items-center gap-2 border-t border-[var(--admin-border)] pt-3">
        {order.has_proof && (
          <button
            onClick={() => onOpenReceipt(order)}
            className="flex items-center gap-1.5 rounded-lg ring-1 ring-[var(--admin-border-strong)] px-3 py-1.5 text-xs font-semibold text-[var(--admin-text-secondary)] transition hover:bg-[var(--admin-hover)]"
          >
            <FileText size={13} />
            {tx("Beleg öffnen")}
          </button>
        )}

        <button
          onClick={() => onViewHistory(order)}
          className="flex items-center gap-1.5 rounded-lg ring-1 ring-[var(--admin-border-strong)] px-3 py-1.5 text-xs font-semibold text-[var(--admin-text-secondary)] transition hover:bg-[var(--admin-hover)]"
        >
          <Clock size={13} />
          {tx("Verlauf")}
        </button>

        {onNote && (
          <button
            type="button"
            onClick={() => setNoteOpen((open) => !open)}
            data-testid="buyer-note-toggle"
            className="flex items-center gap-1.5 rounded-lg ring-1 ring-[var(--admin-border-strong)] px-3 py-1.5 text-xs font-semibold text-[var(--admin-text-secondary)] transition hover:bg-[var(--admin-hover)]"
          >
            <StickyNote size={13} />
            {tx("Notiz")}
          </button>
        )}

        {order.status === "PENDING" && (
          <>
            <button
              onClick={() => onApprove(order)}
              disabled={approvePending}
              className="ml-auto flex items-center gap-1.5 rounded-lg bg-[var(--admin-accent)]/15 px-3 py-1.5 text-xs font-semibold text-[var(--admin-accent)] transition hover:brightness-110 disabled:opacity-50"
            >
              <Check size={13} />
              {tx("Genehmigen")}
            </button>
            <button
              onClick={() => onReject(order)}
              className="flex items-center gap-1.5 rounded-lg bg-[var(--admin-danger)]/15 px-3 py-1.5 text-xs font-semibold text-[var(--admin-danger)] transition hover:brightness-110"
            >
              <X size={13} />
              {tx("Ablehnen")}
            </button>
          </>
        )}
        {order.status === "APPROVED" && extendable(category) && (
          <button
            type="button"
            onClick={() => setExtendOpen((open) => !open)}
            className="rounded-lg bg-[var(--admin-primary)]/10 px-3 py-1.5 text-xs font-semibold text-[var(--admin-primary)]"
          >
            {tx("Zugang verlängern")}
          </button>
        )}
        {order.status === "APPROVED" && (
          <button
            type="button"
            onClick={() => onReject(order)}
            data-testid="buyer-reject-approved"
            className="ml-auto flex items-center gap-1.5 rounded-lg bg-[var(--admin-danger)]/15 px-3 py-1.5 text-xs font-semibold text-[var(--admin-danger)] transition hover:brightness-110"
          >
            <X size={13} />
            {tx("Rad etish")}
          </button>
        )}
      </div>

      {noteOpen && onNote && (
        <form
          className="grid gap-2 border-t border-[var(--admin-border)] pt-3"
          onSubmit={(event) => {
            event.preventDefault();
            onNote(order, note);
            setNoteOpen(false);
          }}
        >
          <label className="text-xs text-[var(--admin-text-secondary)]">
            {tx("Interne Notiz (nur für Admins, im Audit-Log vermerkt)")}
            <textarea
              value={note}
              onChange={(event) => setNote(event.target.value)}
              maxLength={1000}
              rows={2}
              data-testid="buyer-note-input"
              className="mt-1 w-full rounded-lg bg-[var(--admin-card)] px-2 py-1.5 ring-1 ring-[var(--admin-border)]"
            />
          </label>
          <button type="submit" data-testid="buyer-note-save" className="justify-self-end rounded-lg bg-[var(--admin-primary)] px-3 py-1.5 text-xs font-semibold text-white">
            {tx("Notiz speichern")}
          </button>
        </form>
      )}

      {extendOpen && order.status === "APPROVED" && extendable(category) && (
        <form
          className="grid gap-2 border-t border-[var(--admin-border)] pt-3 sm:grid-cols-[100px_1fr_auto]"
          onSubmit={(event) => {
            event.preventDefault();
            onExtend(order, months, reason);
            setExtendOpen(false);
          }}
        >
          <label className="text-xs text-[var(--admin-text-secondary)]">
            {tx("Monate")}
            <input
              type="number"
              min={1}
              max={120}
              value={months}
              onChange={(event) => setMonths(Number(event.target.value))}
              className="mt-1 w-full rounded-lg bg-[var(--admin-card)] px-2 py-1.5 ring-1 ring-[var(--admin-border)]"
            />
          </label>
          <label className="text-xs text-[var(--admin-text-secondary)]">
            {tx("Grund (audit jurnalida saqlanadi)")}
            <input
              value={reason}
              onChange={(event) => setReason(event.target.value)}
              minLength={3}
              maxLength={500}
              required
              className="mt-1 w-full rounded-lg bg-[var(--admin-card)] px-2 py-1.5 ring-1 ring-[var(--admin-border)]"
            />
          </label>
          <button
            type="submit"
            disabled={extendPending || months < 1 || months > 120 || reason.trim().length < 3}
            className="self-end rounded-lg bg-[var(--admin-primary)] px-3 py-1.5 text-xs font-semibold text-white disabled:opacity-50"
          >
            {tx("Tasdiqlash")}
          </button>
        </form>
      )}
    </div>
  );
}
