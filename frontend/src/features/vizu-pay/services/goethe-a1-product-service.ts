import type { CheckoutVc } from "@/features/coin/lib/checkout-vc";
import { api } from "@/services/api";

import type { MlOrder } from "./multilevel-premium-service";

export { apiCode } from "./multilevel-premium-service";

/** Goethe A1 Modelltest product (backend services/vizu_pay/goethe_a1_product.py). The price, the free first test, the A1-course
 * entitlement and the unlock after approval are decided by the server; nothing here is a payment amount. */

export interface GoetheProduct {
  code: string;
  label: string;
  price: number;
  currency: string;
  status: "ACTIVE" | "DISABLED";
  purchasable: boolean;
}

export interface GoetheStatus {
  product: GoetheProduct;
  cards: { label: string; number: string; holder?: string }[];
  entitled: boolean;
  staff: boolean;
  /** the A1 course owner gets the Modelltests free */
  included_with_a1: boolean;
  has_access: boolean;
  pending_order: MlOrder | null;
  last_rejected: { reason: string | null; reviewed_at: string | null } | null;
  blocked: boolean;
  tests: { total: number; available: number; free: number; locked: number };
}

export const goetheKeys = { status: ["vizu-pay", "goethe-a1"] as const, statusA2: ["vizu-pay", "goethe-a2"] as const, statusB1: ["vizu-pay", "goethe-b1"] as const };

export async function getGoetheStatus(): Promise<GoetheStatus> {
  return (await api.get<GoetheStatus>("/api/v1/vizu-pay/goethe-a1")).data;
}

/** Goethe A2 Modelltest product (backend services/vizu_pay/goethe_a2_product.py): same shape, the A2 course owner gets it free. */
export type GoetheLevel = "A1" | "A2" | "B1";
export type GoetheA2Status = Omit<GoetheStatus, "included_with_a1"> & { included_with_a2: boolean };

export async function getGoetheA2Status(): Promise<GoetheA2Status> {
  return (await api.get<GoetheA2Status>("/api/v1/vizu-pay/goethe-a2")).data;
}

/** Goethe B1 Modelltest product (backend services/vizu_pay/goethe_b1_product.py): same shape, the B1 course owner gets it free. */
export type GoetheB1Status = Omit<GoetheStatus, "included_with_a1"> & { included_with_b1: boolean };

export async function getGoetheB1Status(): Promise<GoetheB1Status> {
  return (await api.get<GoetheB1Status>("/api/v1/vizu-pay/goethe-b1")).data;
}

const base = (level: GoetheLevel) => `/api/v1/vizu-pay/goethe-${level.toLowerCase()}`;

export interface GoetheQuote {
  base_amount: number;
  final_amount: number;
  /** VIZU Coin part payment (at most 50 % of the price) and the UZS still to pay after it */
  vc: CheckoutVc;
  payable_amount: number;
}

export async function getGoetheQuote(vcAmount?: number, level: GoetheLevel = "A1"): Promise<GoetheQuote> {
  return (await api.get<GoetheQuote>(`${base(level)}/quote`, { params: vcAmount && vcAmount > 0 ? { vc_amount: vcAmount } : {} })).data;
}

export interface GoetheOrderInput {
  /** VC the student wants to pay with (the server limits it to half of the price) */
  vcAmount?: number;
  noReceipt: boolean;
  receipt?: File | null;
  paidDate?: string;
  paidTime?: string;
  note?: string;
}

/** Multipart: no amount is ever sent — the server computes it. */
export async function createGoetheOrder(input: GoetheOrderInput, level: GoetheLevel = "A1"): Promise<MlOrder> {
  const form = new FormData();
  if (input.vcAmount && input.vcAmount > 0) form.append("vc_amount", String(Math.floor(input.vcAmount)));
  form.append("no_receipt", input.noReceipt ? "true" : "false");
  if (!input.noReceipt && input.receipt) form.append("proof", input.receipt);
  if (input.paidDate) form.append("paid_date", input.paidDate);
  if (input.paidTime) form.append("paid_time", input.paidTime);
  if (input.note?.trim()) form.append("note", input.note.trim());
  return (await api.post<MlOrder>(`${base(level)}/orders`, form, { headers: { "Content-Type": "multipart/form-data" } })).data;
}

/** The server's error code as a `buy.gErr*` translation key. */
export function goetheErrorKey(message: string | null | undefined): string {
  const code = (message ?? "").split(":")[0].trim();
  switch (code) {
    case "RECEIPT_REQUIRED": return "buy.gErrReceipt";
    case "PAID_AT_REQUIRED": case "PAID_AT_INCOMPLETE": case "PAID_AT_INVALID": return "buy.gErrPaidAt";
    case "PAYMENT_REQUEST_ALREADY_PENDING": return "buy.gErrPending";
    case "ALREADY_ENTITLED": return "buy.gErrEntitled";
    case "INCLUDED_WITH_A1": return "buy.gErrIncluded";
    case "INCLUDED_WITH_A2": return "buy.g2ErrIncluded";
    case "INCLUDED_WITH_B1": return "buy.g3ErrIncluded";
    case "PRODUCT_NOT_AVAILABLE": return "buy.gErrUnavailable";
    case "PAYMENT_REQUEST_BLOCKED": return "buy.gErrBlocked";
    default: {
      const text = (message ?? "").toLowerCase();
      if (text.includes("too large")) return "buy.gErrFileSize";
      if (text.includes("doesn't match") || text.includes("unsupported proof")) return "buy.gErrFileType";
      return "buy.gErrGeneric";
    }
  }
}
