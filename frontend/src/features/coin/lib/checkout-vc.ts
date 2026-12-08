/** VIZU Coin part payment at checkout (backend services/coin/checkout.py `preview`). Everything here is the server's answer: the limit (at most half of the price), the balance and the
 * UZS still to pay are only displayed; the order recomputes and enforces them again, so a wrong value in the browser changes nothing. */
export interface CheckoutVc {
  enabled: boolean;
  rate_uzs: number;
  /** highest share of the price payable in VC (50) */
  percent: number;
  balance: number;
  balance_uzs: number;
  due_uzs: number;
  /** most VC this student can use now: min(limit, balance) */
  max_vc: number;
  max_vc_uzs: number;
  limit_vc: number;
  min_cash_uzs: number;
  selected_vc: number;
  discount_uzs: number;
  payable_uzs: number;
  full_payment_allowed: false;
  error: string | null;
}

/** The amount to send with the order: only a whole number inside 0..max; the server refuses anything else. */
export function clampVc(value: number, vc: CheckoutVc | undefined | null): number {
  if (!vc || !vc.enabled || !Number.isFinite(value)) return 0;
  return Math.max(0, Math.min(Math.floor(value), vc.max_vc));
}
