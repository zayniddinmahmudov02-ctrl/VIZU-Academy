import { useState } from "react";

import { PAYMENT_TONE, paymentState } from "@/features/lms/level-status";
import { useTranslation } from "@/lib/i18n/use-translation";
import type { OrderItem } from "../types";

function formatDate(value: string): string {
  return new Intl.DateTimeFormat("de-DE", { day: "2-digit", month: "short", year: "numeric" }).format(new Date(value));
}

/** The student's payment history: Pending / Paid / Failed / Cancelled / Refunded, "cancel" for a pending request and "try again" after a
 * failed or cancelled one (`onRetry` opens the checkout for the same offer). */
export default function OrderHistoryList({ orders, onCancel, onRetry }: {
  orders: OrderItem[];
  onCancel?: (orderId: string) => Promise<void>;
  onRetry?: (plan: string) => void;
}) {
  const { t } = useTranslation();
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState(false);

  if (orders.length === 0) {
    return (
      <div className="rounded-card bg-surface-card p-6 text-center text-sm text-text-muted shadow-[var(--shadow-md)] ring-1 ring-surface-border">
        {t("vizuPay.historyEmpty")}
      </div>
    );
  }

  async function cancel(order: OrderItem) {
    if (!onCancel || !window.confirm(t("vizuPay.cancelConfirm"))) return;
    setBusy(order.id);
    setError(false);
    try {
      await onCancel(order.id);
    } catch {
      setError(true);
    } finally {
      setBusy(null);
    }
  }

  return (
    <div className="space-y-2">
      {error && <p role="alert" className="rounded-xl bg-danger/10 p-3 text-sm text-danger">{t("vizuPay.cancelError")}</p>}
      {orders.map((order) => {
        const state = paymentState(order.status);
        return (
          <div
            key={order.id}
            className="flex flex-wrap items-center justify-between gap-3 rounded-card bg-surface-card p-4 shadow-[var(--shadow-md)] ring-1 ring-surface-border"
            data-testid="order-row"
            data-state={state}
          >
            <div className="min-w-0">
              <p className="text-sm font-semibold text-text-primary">{order.planLabel}</p>
              <p className="text-xs text-text-muted">
                {formatDate(order.createdAt)} · {order.finalAmount} {order.currency} · {order.paymentMethod}
              </p>
              {state === "FAILED" && order.rejectionReason && (
                <p className="mt-1 text-xs text-danger">{order.rejectionReason}</p>
              )}
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <span className={`rounded-full px-2.5 py-1 text-xs font-bold ${PAYMENT_TONE[state]}`} data-testid="order-state">{t(`vizuPay.state${state}`)}</span>
              {state === "PENDING" && onCancel && (
                <button type="button" onClick={() => cancel(order)} disabled={busy === order.id} data-testid="order-cancel"
                        className="rounded-full px-3 py-1.5 text-xs font-semibold text-text-secondary ring-1 ring-surface-border hover:text-danger disabled:opacity-50">
                  {t("vizuPay.cancelOrder")}
                </button>
              )}
              {(state === "FAILED" || state === "CANCELLED") && onRetry && (
                <button type="button" onClick={() => onRetry(order.plan)} data-testid="order-retry"
                        className="rounded-full bg-accent-blue px-3 py-1.5 text-xs font-bold text-white hover:opacity-90">
                  {t("vizuPay.retry")}
                </button>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}
