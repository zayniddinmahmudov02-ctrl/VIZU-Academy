import { api } from "@/services/api";
import { tx } from "@/lib/i18n/tx";

const BASE = "/api/v1/admin/economy";

export type Row = Record<string, unknown>;
export interface Page<T> {
  items: T[];
  page: number;
  page_size: number;
  total: number;
}

export interface Dashboard {
  period: string;
  issued: { EARNED: number; PURCHASED: number; PROMO: number; total: number };
  spent: number;
  redeemed: number;
  fees: number;
  outstanding: { earned: number; purchased: number; promotional: number; total: number };
  reserved: number;
  wallets: { active: number; restricted: number; frozen: number; closed: number; total: number };
  purchases: { revenue_uzs: number; successful: number; pending: number; failed: number; refunded: number };
  cashout: { pending_count: number; pending_vc: number; completed_count: number; completed_uzs: string; failed_count: number };
  transactions: { count: number; volume_vc: number };
}

export interface WalletRow {
  user_id: string;
  email: string | null;
  username: string | null;
  status: string;
  kyc_status: string;
  total: number;
  earned: number;
  purchased: number;
  promotional: number;
  reserved: number;
}

export interface LedgerRow {
  id: string;
  reference: string;
  type: string;
  amount: number;
  category: string | null;
  description: string;
  created_at: string;
  user_id: string | null;
  note: string | null;
  reversal_of: string | null;
}

export interface WalletDetail {
  user: { id: string; email: string | null; username: string | null };
  wallet: { status: string; kyc_status: string; total: number; available: number; earned: number; purchased: number; promotional: number; reserved: number };
  transactions: LedgerRow[];
  purchases: Row[];
  withdrawals: Row[];
}

export interface RewardRule {
  id: string;
  code: string;
  name: string;
  description: string | null;
  event_type: string;
  amount: number;
  level: string | null;
  min_score: number | null;
  daily_limit: number | null;
  weekly_limit: number | null;
  monthly_limit: number | null;
  max_total: number | null;
  repeatable: boolean;
  starts_at: string | null;
  ends_at: string | null;
  is_active: boolean;
  priority: number;
  campaign: string | null;
}

export interface PackageRow {
  id: string;
  code: string;
  name: string;
  description: string | null;
  vc_amount: number;
  bonus_vc: number;
  price_uzs: number;
  promo_label: string | null;
  sort_order: number;
  is_active: boolean;
  per_user_limit: number | null;
  starts_at: string | null;
  ends_at: string | null;
}

export interface OrderRow {
  id: string;
  user_id: string;
  package_name: string;
  vc_amount: number;
  bonus_vc: number;
  price_uzs: number;
  gateway: string;
  status: string;
  status_reason: string | null;
  payer_note: string | null;
  created_at: string;
}

export interface ProductRow {
  id: string;
  code: string;
  name: string;
  description: string | null;
  category: string;
  price_vc: number;
  stock: number | null;
  per_user_limit: number | null;
  is_active: boolean;
  delivery_method: string;
  delivery_payload: { style?: unknown } | null;
  image_url: string | null;
  sort_order: number;
}

export interface ShopOrderRow {
  id: string;
  user_id: string;
  product_name: string;
  quantity: number;
  price_vc: number;
  status: string;
  created_at: string;
  failure_reason: string | null;
}

export interface WithdrawalRow {
  id: string;
  user_id: string;
  status: string;
  vc_gross: number;
  vc_fee: number;
  vc_net: number;
  rate_uzs_per_vc: string;
  uzs_net: string;
  payout_method: string;
  payout_account: string | null;
  payout_reference: string | null;
  status_reason: string | null;
  created_at: string;
}

export interface WithdrawalDetail extends WithdrawalRow {
  items: { category: string; vc_amount: number }[];
  payouts: { attempt_no: number; provider: string; reference: string | null; status: string; detail: string | null }[];
  kyc_status: string;
  account_verified: boolean;
  account_holder: string | null;
  account_number: string | null;
}

export interface SettingItem {
  key: string;
  value: string | number | boolean | string[];
  default: string | number | boolean | string[];
  kind: "bool" | "int" | "str" | "strlist" | "iso";
  description: string;
  guarded: boolean;
  min?: number;
  max?: number;
}

export interface CashoutStatus {
  open: boolean;
  live_payout: boolean;
  reasons: string[];
  server_lock: boolean;
  live_server_lock: boolean;
}

export interface Readiness {
  items: { key: string; text: string; done: boolean }[];
  gaps: string[];
  enabled: boolean;
  live_payout_enabled: boolean;
  server_lock: boolean;
  live_server_lock: boolean;
}

export interface RiskFlag {
  id: string;
  user_id: string | null;
  kind: string;
  severity: string;
  detail: Row | null;
  status: string;
  created_at: string;
  resolved_note: string | null;
}

export interface Reconciliation {
  id: string;
  status: string;
  accounts_checked: number;
  transactions_checked: number;
  mismatch_count: number;
  created_at: string;
  mismatches?: Row[];
}

export interface AuditRow {
  id: string;
  created_at: string;
  actor_id: string | null;
  action: string;
  entity: string;
  entity_id: string | null;
  target_user_id: string | null;
  before: Row | null;
  after: Row | null;
  reason: string | null;
}

const get = <T>(path: string, params?: Record<string, unknown>) => api.get<T>(`${BASE}${path}`, { params }).then((r) => r.data);
const post = <T>(path: string, body?: unknown) => api.post<T>(`${BASE}${path}`, body ?? {}).then((r) => r.data);
const put = <T>(path: string, body?: unknown) => api.put<T>(`${BASE}${path}`, body ?? {}).then((r) => r.data);

export const getDashboard = (period: string) => get<Dashboard>("/dashboard", { period });
export const searchWallets = (q: string, status: string, page: number) => get<Page<WalletRow>>("/wallets", { q: q || undefined, status: status || undefined, page });
export const getWallet = (userId: string) => get<WalletDetail>(`/wallets/${userId}`);
export const setWalletStatus = (userId: string, status: string, reason: string) => post(`/wallets/${userId}/status`, { status, reason });
export const grantPromo = (userId: string, amount: number, reason: string, idempotency_key: string, campaign?: string) => post(`/wallets/${userId}/promo`, { amount, reason, idempotency_key, campaign: campaign || null });
export const adjustWallet = (userId: string, direction: string, category: string, amount: number, reason: string, idempotency_key: string) => post(`/wallets/${userId}/adjust`, { direction, category, amount, reason, idempotency_key });
export const setKyc = (userId: string, status: string, note: string) => post(`/wallets/${userId}/kyc`, { status, note });
export const getTransactions = (page: number, type: string, userId: string) => get<Page<LedgerRow>>("/transactions", { page, type: type || undefined, user_id: userId || undefined });
export const reverseTransaction = (id: string, reason: string) => post(`/transactions/${id}/reverse`, { reason });

export const getRules = () => get<{ items: RewardRule[]; event_types: string[] }>("/reward-rules");
export const createRule = (data: Partial<RewardRule>) => post<RewardRule>("/reward-rules", data);
export const updateRule = (id: string, data: Partial<RewardRule>) => put<RewardRule>(`/reward-rules/${id}`, data);
/** One switch for the 14 rules of the official reward table (audited on the server). */
/** Uploads a product picture (jpg / png / webp); the server re-encodes it and returns the `image_url` to save on the product. */
export const uploadShopImage = (file: File) => {
  const form = new FormData();
  form.append("file", file);
  return api.post<{ image_url: string }>(`${BASE}/shop/image`, form, { headers: { "Content-Type": "multipart/form-data" } }).then((r) => r.data);
};
export const setOfficialRules = (active: boolean) => post<{ active: boolean; rules: number; changed: string[] }>("/reward-rules/official", { active });
export interface RewardEventRow { id: string; created_at: string; event_type: string; rule: string; user_id: string; amount: number; amount_uzs: number; event_ref: string }
export const getRewardEvents = (event_type: string, page: number) => get<Page<RewardEventRow>>("/reward-events", { event_type: event_type || undefined, page });
export interface VcCourseRow { code: string; label: string | null; price_uzs: number | null; price_vc: number | null; vc_enabled: boolean; status: string | null }
export const getVcCourses = () => get<{ items: VcCourseRow[] }>("/vc-courses");
export const setVcCourse = (code: string, enabled: boolean) => put<{ code: string; vc_enabled: boolean }>(`/vc-courses/${encodeURIComponent(code)}`, { enabled });
export const previewRule = (event_type: string, score?: number, level?: string) => post<{ would_pay: number; rule: string | null; candidates: string[] }>("/reward-rules/preview", { event_type, score: score ?? null, level: level || null });

export const getPackages = () => get<{ items: PackageRow[] }>("/packages");
export const createPackage = (data: Partial<PackageRow>) => post<PackageRow>("/packages", data);
export const updatePackage = (id: string, data: Partial<PackageRow>) => put<PackageRow>(`/packages/${id}`, data);
export const getPurchases = (status: string, page: number) => get<Page<OrderRow>>("/purchases", { status: status || undefined, page });
export const approvePurchase = (id: string) => post(`/purchases/${id}/approve`);
export const rejectPurchase = (id: string, reason: string) => post(`/purchases/${id}/reject`, { reason });
export const refundPurchase = (id: string, reason: string) => post(`/purchases/${id}/refund`, { reason });

export const getProducts = () => get<{ items: ProductRow[]; categories: string[] }>("/shop");
export const createProduct = (data: Partial<ProductRow>) => post<ProductRow>("/shop", data);
export const updateProduct = (id: string, data: Partial<ProductRow>) => put<ProductRow>(`/shop/${id}`, data);
export const getShopOrders = (status: string, page: number) => get<Page<ShopOrderRow>>("/shop-orders", { status: status || undefined, page });
export const refundShopOrder = (id: string, reason: string) => post(`/shop-orders/${id}/refund`, { reason });
export const fulfillShopOrder = (id: string) => post(`/shop-orders/${id}/fulfill`);

export const getWithdrawals = (status: string, page: number) => get<Page<WithdrawalRow>>("/withdrawals", { status: status || undefined, page });
export const getWithdrawal = (id: string) => get<WithdrawalDetail>(`/withdrawals/${id}`);
export const reviewWithdrawal = (id: string, action: string, reason?: string) => post(`/withdrawals/${id}/review`, { action, reason: reason || null });
export const startPayout = (id: string) => post(`/withdrawals/${id}/payout/start`);
export const confirmPayout = (id: string, bank_reference: string, amount_uzs: string, reason: string) => post(`/withdrawals/${id}/payout/confirm`, { bank_reference, amount_uzs, reason });

export const getSettings = () => get<{ items: SettingItem[]; cashout: CashoutStatus; readiness: Readiness; rate: string | null }>("/settings");
export const saveSettings = (values: Record<string, unknown>) => put<{ items: SettingItem[]; cashout: CashoutStatus }>("/settings", { values });
export const activateCashout = (confirm: string, reason: string) => post<CashoutStatus>("/cashout/activate", { confirm, reason });
export const activateLivePayout = (confirm: string, reason: string) => post<CashoutStatus>("/cashout/live/activate", { confirm, reason });
export const deactivateCashout = (reason: string) => post<CashoutStatus>("/cashout/deactivate", { reason });
export const getRates = () => get<{ items: { id: string; uzs_per_vc: string; effective_from: string; note: string | null }[] }>("/exchange-rates");
export const setRate = (uzs_per_vc: string, note: string) => post("/exchange-rates", { uzs_per_vc, note: note || null });

export const getFlags = (status: string) => get<{ items: RiskFlag[] }>("/risk-flags", { status });
export const scanFlags = () => post<{ opened: number }>("/risk-flags/scan");
export const resolveFlag = (id: string, status: string, note: string) => post(`/risk-flags/${id}/resolve`, { status, note });
export const getReconciliations = () => get<{ items: Reconciliation[] }>("/reconciliation");
export const runReconciliation = () => post<Reconciliation>("/reconciliation/run");
export const getAuditLogs = (entity: string, page: number) => get<{ items: AuditRow[]; page: number; page_size: number }>("/audit-logs", { entity: entity || undefined, page });

/** CSV export through the authenticated client (a plain link cannot carry the Bearer token); the browser saves the file. */
export async function downloadCsv(kind: "transactions" | "withdrawals" | "rewards"): Promise<void> {
  const res = await api.get<Blob>(`${BASE}/reports/${kind}.csv`, { responseType: "blob" });
  const url = URL.createObjectURL(res.data);
  const a = document.createElement("a");
  a.href = url;
  a.download = tx("vc-{0}.csv", kind);
  a.click();
  URL.revokeObjectURL(url);
}

/** A fresh idempotency key for one admin action (a double click or a retry of the same action never applies twice). */
export function actionKey(): string {
  const bytes = new Uint8Array(12);
  crypto.getRandomValues(bytes);
  return Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
}
