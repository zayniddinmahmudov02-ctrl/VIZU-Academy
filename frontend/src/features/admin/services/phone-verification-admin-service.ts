import { api } from "@/services/api";

const BASE = "/api/v1/admin/phone-verification";

export interface VerificationAdminSettings {
  telegram_enabled: boolean;
  sms_enabled: boolean;
  default_channel: "telegram" | "sms";
  resend_cooldown_seconds: number;
  expiry_seconds: number;
  max_attempts: number;
  max_sms_per_phone_per_hour: number;
  max_starts_per_user_per_hour: number;
  max_starts_per_ip_per_hour: number;
  required_actions: string[];
}

export type VerificationIntSetting =
  | "resend_cooldown_seconds"
  | "expiry_seconds"
  | "max_attempts"
  | "max_sms_per_phone_per_hour"
  | "max_starts_per_user_per_hour"
  | "max_starts_per_ip_per_hour";

export interface VerificationOverview {
  period_days: number;
  /** server switch PHONE_VERIFICATION_REQUIRED: true = every account must verify */
  enforcement_enabled: boolean;
  users_total: number;
  users_unverified: number;
  users_without_phone: number;
  verified_total: number;
  verified_telegram: number;
  verified_sms: number;
  verified_override: number;
  pending: number;
  failed_challenges: number;
  wrong_attempts: number;
  sms_send_failures: number;
  rate_limit_events_24h: number;
  provider: {
    sms_provider: string | null;
    sms_configured: boolean;
    sms_delivery_reports?: DeliveryReports | null;
    telegram_configured: boolean;
    telegram_bot_username: string | null;
  };
  settings: VerificationAdminSettings;
  available_channels: string[];
  limits: {
    ranges: Record<VerificationIntSetting, [number, number]>;
    cooldown_range: [number, number];
    expiry_range: [number, number];
  };
  protectable_actions: string[];
}

export interface VerificationChallengeRow {
  id: string;
  user_id: string;
  phone_masked: string;
  channel: string;
  status: string;
  attempts: number;
  resend_count: number;
  failure_reason: string | null;
  delivery_status: string | null;
  created_at: string;
  expires_at: string;
  verified_at: string | null;
}

export interface VerificationAuditRow {
  id: string;
  action: string;
  actor_id: string | null;
  target_user_id: string | null;
  details: string | null;
  created_at: string;
}

export interface VerificationUserRow {
  id: string;
  username: string;
  name: string | null;
  role: string;
  verified: boolean;
  phone_masked: string | null;
  method: string | null;
  verified_at: string | null;
  created_at: string;
}

export interface VerificationUsersPage {
  total: number;
  items: VerificationUserRow[];
}

export type VerificationUserFilter = "all" | "verified" | "unverified" | "no_phone";

export interface VerificationOverrideRow {
  id: string;
  admin_id: string;
  user_id: string;
  phone_masked: string;
  reason: string;
  created_at: string;
}

/** How delivery results reach us: "query" (we ask the provider), "callback" (the provider pushes, set up), "unavailable" (no way yet). */
export type DeliveryReports = "query" | "callback" | "unavailable";

export interface VerificationHealth {
  sms: {
    configured: boolean;
    provider: string | null;
    ok: boolean;
    error: string | null;
    balance: number | string | null;
    /** Play Mobile only: the check is configuration readiness; false = the credentials were not tried against the provider. */
    credentials_checked?: boolean;
    credentials_configured?: boolean;
    originator_configured?: boolean;
    template_id_configured?: boolean;
    delivery_reports?: DeliveryReports | null;
    last_accepted_at?: string | null;
    last_error_at?: string | null;
    last_error?: string | null;
  };
  telegram: {
    configured: boolean;
    ok: boolean;
    error: string | null;
    bot_username: string | null;
    webhook_set: boolean;
    webhook_path_ok: boolean;
    pending_updates: number | null;
    last_error: string | null;
  };
  checked_at: string;
}

export async function getVerificationOverview(): Promise<VerificationOverview> {
  return (await api.get<VerificationOverview>(`${BASE}/overview`)).data;
}

export async function updateVerificationSettings(values: Partial<VerificationAdminSettings>): Promise<VerificationAdminSettings> {
  return (await api.put<VerificationAdminSettings>(`${BASE}/settings`, values)).data;
}

export async function getVerificationUsers(params: { status: VerificationUserFilter; q: string; limit: number; offset: number }): Promise<VerificationUsersPage> {
  return (await api.get<VerificationUsersPage>(`${BASE}/users`, { params: { ...params, q: params.q || undefined } })).data;
}

export async function getVerificationChallenges(limit = 50, onlyProblems = false): Promise<VerificationChallengeRow[]> {
  return (await api.get<VerificationChallengeRow[]>(`${BASE}/challenges`, { params: { limit, only_problems: onlyProblems } })).data;
}

export async function getVerificationAudit(limit = 100): Promise<VerificationAuditRow[]> {
  return (await api.get<VerificationAuditRow[]>(`${BASE}/audit`, { params: { limit } })).data;
}

export async function getVerificationOverrides(limit = 100): Promise<VerificationOverrideRow[]> {
  return (await api.get<VerificationOverrideRow[]>(`${BASE}/overrides`, { params: { limit } })).data;
}

/** Read-only provider checks: sends no SMS and no Telegram message, changes no webhook. */
export async function getVerificationHealth(): Promise<VerificationHealth> {
  return (await api.get<VerificationHealth>(`${BASE}/health`)).data;
}

export async function refreshVerificationDelivery(): Promise<{ checked: number; provider_errors: number; mode?: DeliveryReports }> {
  return (await api.post(`${BASE}/delivery/refresh`)).data;
}

export async function overrideVerification(userId: string, reason: string): Promise<{ status: string; phone_masked: string }> {
  return (await api.post(`${BASE}/users/${userId}/override`, { reason })).data;
}
