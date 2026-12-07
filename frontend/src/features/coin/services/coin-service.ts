import { api } from "@/services/api";

/** VIZU Coin student API. Everything is read from the server: the browser never sends a balance, a price, a score or a payment result. */
export type WalletStatus = "ACTIVE" | "RESTRICTED" | "FROZEN" | "CLOSED";
export type VcCategory = "EARNED" | "PURCHASED" | "PROMO";

export interface WalletSummary {
  status: WalletStatus;
  status_reason: string | null;
  kyc_status: string;
  total: number;
  available: number;
  earned: number;
  purchased: number;
  promotional: number;
  reserved: number;
  reserved_by_category: Record<VcCategory, number>;
  pending_cashout: number;
}

export interface WalletTransaction {
  id: string;
  reference: string;
  type: string;
  status: string;
  amount: number;
  effect: number;
  reserved_effect: number;
  category: VcCategory | null;
  description: string;
  created_at: string;
}

export interface Page<T> {
  items: T[];
  page: number;
  page_size: number;
  total: number;
}

export interface WalletHome {
  wallet: WalletSummary;
  recent: WalletTransaction[];
  cashout_available: boolean;
  purchases_enabled: boolean;
  shop_enabled: boolean;
}

export interface CoinPackage {
  id: string;
  code: string;
  name: string;
  description: string | null;
  vc_amount: number;
  bonus_vc: number;
  total_vc: number;
  price_uzs: number;
  image_url: string | null;
  promo_label: string | null;
  sort_order: number;
}

export interface PurchaseOrder {
  id: string;
  package_name: string;
  vc_amount: number;
  bonus_vc: number;
  price_uzs: number;
  currency: string;
  gateway: string;
  status: "PENDING" | "AWAITING_REVIEW" | "PAID" | "FAILED" | "CANCELLED" | "REFUNDED";
  status_reason: string | null;
  payer_note: string | null;
  created_at: string;
  paid_at: string | null;
}

export interface ShopProduct {
  id: string;
  code: string;
  name: string;
  description: string | null;
  image_url: string | null;
  category: string;
  price_vc: number;
  stock: number | null;
  per_user_limit: number | null;
  owned: number;
  sold_out: boolean;
  ends_at: string | null;
}

export interface ShopOrder {
  id: string;
  product_name: string;
  quantity: number;
  price_vc: number;
  status: "COMPLETED" | "AWAITING_FULFILLMENT" | "FAILED" | "REFUNDED";
  created_at: string;
  delivered_at: string | null;
  failure_reason: string | null;
}

export interface InventoryItem {
  product_id: string;
  name: string;
  category: string;
  image_url: string | null;
  quantity: number;
  equipped: boolean;
}

export type Eligibility =
  | { available: false; reason: string }
  | {
      available: true;
      reason: null;
      eligible_vc: number;
      ineligible_vc: number;
      eligible_categories: VcCategory[];
      rate_uzs_per_vc: string;
      min_vc: number;
      max_vc: number;
      daily_remaining_vc: number;
      monthly_remaining_vc: number;
      fee_percent_bp: number;
      fee_fixed_vc: number;
      payout_methods: string[];
      processing_time: string;
      terms: string;
      kyc_required: boolean;
      kyc_status: string;
      account_verification_required: boolean;
      wallet_status: WalletStatus;
      payout_accounts: { id: string; method: string; account: string; verified: boolean }[];
    };

export interface WithdrawalQuote {
  vc_gross: number;
  vc_fee: number;
  vc_net: number;
  rate_uzs_per_vc: string;
  uzs_net: string;
  allocation: Record<string, number>;
}

export interface Withdrawal {
  id: string;
  status: "PENDING" | "UNDER_REVIEW" | "APPROVED" | "PROCESSING" | "PAID" | "REJECTED" | "CANCELLED" | "FAILED";
  vc_gross: number;
  vc_fee: number;
  vc_net: number;
  rate_uzs_per_vc: string;
  uzs_net: string;
  payout_method: string;
  payout_account: string | null;
  status_reason: string | null;
  created_at: string;
  paid_at: string | null;
}

/** The server's error code ("INSUFFICIENT_BALANCE", "CASHOUT_DISABLED", ...), or "" when the failure had none. Texts come from the `coin.err.*` translations. */
export function coinErrorCode(err: unknown): string {
  const data = (err as { response?: { data?: { message?: unknown; detail?: unknown } } })?.response?.data;
  const message = data?.message ?? data?.detail;
  return typeof message === "string" ? message.split(":")[0].trim() : "";
}

/** A fresh idempotency key per user intention (one per click flow, reused on a retry of the SAME request). */
export function newKey(): string {
  const bytes = new Uint8Array(12);
  crypto.getRandomValues(bytes);
  return Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
}

export const getWalletHome = () => api.get<WalletHome>("/api/v1/wallet").then((r) => r.data);
export const getTransactions = (page: number, kind?: string) =>
  api.get<Page<WalletTransaction>>("/api/v1/wallet/transactions", { params: { page, page_size: 15, ...(kind ? { kind } : {}) } }).then((r) => r.data);

export const getPackages = () => api.get<{ items: CoinPackage[]; gateways: string[]; enabled: boolean; instructions: string }>("/api/v1/coin/packages").then((r) => r.data);
export const createPurchaseOrder = (package_id: string) => api.post<PurchaseOrder>("/api/v1/coin/purchase-orders", { package_id, gateway: "manual" }).then((r) => r.data);
export const getPurchaseOrders = () => api.get<Page<PurchaseOrder>>("/api/v1/coin/purchase-orders", { params: { page: 1, page_size: 20 } }).then((r) => r.data);
export const submitPayment = (id: string, note: string) => api.post<PurchaseOrder>(`/api/v1/coin/purchase-orders/${id}/payment`, { note }).then((r) => r.data);
export const cancelPurchaseOrder = (id: string) => api.post<PurchaseOrder>(`/api/v1/coin/purchase-orders/${id}/cancel`).then((r) => r.data);

export const getShop = (category?: string) =>
  api.get<{ items: ShopProduct[]; categories: string[] }>("/api/v1/coin-shop", { params: category ? { category } : {} }).then((r) => r.data);
export const buyProduct = (product_id: string, idempotency_key: string, quantity = 1) =>
  api.post<{ order: ShopOrder; wallet: WalletSummary }>("/api/v1/coin-shop/purchase", { product_id, idempotency_key, quantity }).then((r) => r.data);
export const getShopOrders = () => api.get<Page<ShopOrder>>("/api/v1/coin-shop/my/orders", { params: { page: 1, page_size: 20 } }).then((r) => r.data);
export const getInventory = () => api.get<{ items: InventoryItem[] }>("/api/v1/coin-shop/my/inventory").then((r) => r.data);
export const setEquipped = (product_id: string, equipped: boolean) => api.post(`/api/v1/coin-shop/my/inventory/${product_id}/equip`, { equipped }).then((r) => r.data);

export const getEligibility = () => api.get<Eligibility>("/api/v1/wallet/withdrawal-eligibility").then((r) => r.data);
export const getQuote = (vc_amount: number) => api.post<WithdrawalQuote>("/api/v1/wallet/withdrawal-quote", { vc_amount }).then((r) => r.data);
export const addPayoutAccount = (method: string, account: string, holder_name?: string) =>
  api.post<{ id: string; method: string; account: string; verified: boolean }>("/api/v1/wallet/payout-accounts", { method, account, holder_name: holder_name || null }).then((r) => r.data);
export const requestWithdrawal = (body: { vc_amount: number; payout_method: string; payout_account_id: string; idempotency_key: string; accepted_terms: boolean }) =>
  api.post<Withdrawal>("/api/v1/wallet/withdrawals", body).then((r) => r.data);
export const getWithdrawals = () => api.get<Page<Withdrawal>>("/api/v1/wallet/withdrawals", { params: { page: 1, page_size: 20 } }).then((r) => r.data);
export const cancelWithdrawal = (id: string) => api.post<Withdrawal>(`/api/v1/wallet/withdrawals/${id}/cancel`).then((r) => r.data);
