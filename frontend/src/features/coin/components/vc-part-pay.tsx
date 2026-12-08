"use client";

import { Coins } from "lucide-react";

import { useTranslation } from "@/lib/i18n/use-translation";
import type { CheckoutVc } from "../lib/checkout-vc";
import { clampVc } from "../lib/checkout-vc";
import { fmt } from "../lib/format";

interface Props {
  /** the server's preview (quote.vc); nothing is shown while it is missing, disabled or the wallet is empty */
  vc: CheckoutVc | undefined;
  /** VC the student wants to use (0 = checkbox off) */
  value: number;
  onChange: (vc: number) => void;
  disabled?: boolean;
}

/** "VIZU Coin ishlatish": the shared part-payment box of every checkout (courses, Multilevel Premium, Goethe A1). At most half of the price can be paid with VC. */
export default function VcPartPay({ vc, value, onChange, disabled }: Props) {
  const { t } = useTranslation();
  if (!vc || !vc.enabled || vc.max_vc <= 0) return null;

  const on = value > 0;
  const chosen = clampVc(value, vc);
  const text = (key: string, vars: Record<string, string | number> = {}) => t(`coin.${key}`, vars);

  return (
    <div className="rounded-xl border border-surface-border bg-surface-hover p-3.5" data-testid="vc-part-pay">
      <label className="flex cursor-pointer items-center gap-2.5 text-sm font-semibold text-text-primary">
        <input
          type="checkbox"
          data-testid="vc-part-pay-toggle"
          checked={on}
          disabled={disabled}
          onChange={(e) => onChange(e.target.checked ? vc.max_vc : 0)}
          className="h-4 w-4 accent-[var(--color-accent-gold,#d9a521)]"
        />
        <Coins size={16} className="text-[#b27a00]" />
        {text("vcPayTitle")}
      </label>
      <p className="mt-1 text-[11px] text-text-muted">{text("vcPayRule", { pct: vc.percent })}</p>
      <p className="mt-0.5 text-[11px] text-text-secondary" data-testid="vc-part-pay-balance">{text("vcPayBalance", { vc: fmt(vc.balance), uzs: fmt(vc.balance_uzs) })}</p>

      {on && (
        <div className="mt-3 space-y-2">
          <div className="flex items-center gap-2">
            <input
              type="number"
              inputMode="numeric"
              min={0}
              max={vc.max_vc}
              step={1}
              aria-label={text("vcPayAmount")}
              data-testid="vc-part-pay-amount"
              value={chosen || ""}
              disabled={disabled}
              onChange={(e) => onChange(clampVc(Number(e.target.value), vc))}
              className="w-full rounded-xl border border-surface-border bg-surface-card p-2.5 text-sm text-text-primary outline-none focus:border-accent-blue/60"
            />
            <span className="shrink-0 text-xs font-semibold text-text-secondary">VC</span>
            <button
              type="button"
              data-testid="vc-part-pay-max"
              disabled={disabled}
              onClick={() => onChange(vc.max_vc)}
              className="shrink-0 rounded-xl border border-surface-border px-3 py-2 text-xs font-semibold text-text-secondary transition-colors hover:bg-surface-card disabled:opacity-40"
            >
              {text("vcPayMax")}
            </button>
          </div>
          <input
            type="range"
            min={0}
            max={vc.max_vc}
            step={1}
            aria-label={text("vcPayAmount")}
            value={chosen}
            disabled={disabled}
            onChange={(e) => onChange(Number(e.target.value))}
            className="w-full accent-[var(--color-accent-gold,#d9a521)]"
          />
          <p className="text-[11px] text-text-muted" data-testid="vc-part-pay-max-line">{text("vcPayMaxLine", { vc: fmt(vc.max_vc), uzs: fmt(vc.max_vc_uzs) })}</p>
          {vc.error && <p className="text-[11px] text-warning" role="status">{text("vcPayOver", { vc: fmt(vc.max_vc) })}</p>}
          <div className="flex items-center justify-between text-sm text-success" data-testid="vc-part-pay-discount">
            <span>{text("vcPayDiscount")}</span>
            <span>-{fmt(vc.discount_uzs)} UZS</span>
          </div>
          <div className="flex items-center justify-between text-sm font-bold text-text-primary" data-testid="vc-part-pay-payable">
            <span>{text("vcPayPayable")}</span>
            <span>{fmt(vc.payable_uzs)} UZS</span>
          </div>
          <p className="text-[11px] text-text-muted">{text("vcPayMinCash", { uzs: fmt(vc.min_cash_uzs) })}</p>
        </div>
      )}
    </div>
  );
}
