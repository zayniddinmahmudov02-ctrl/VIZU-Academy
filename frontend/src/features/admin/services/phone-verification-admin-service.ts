import { api } from "@/services/api";

const BASE = "/api/v1/admin/phone-verification";

export interface VerificationAdminSettings {
  telegram_enabled: boolean;
  sms_enabled: boolean;
  default_channel: "telegram" | "sms";
  resend_cooldown_seconds: number;
  expiry_seconds: number;
  required_actions: string[];
}

export interface VerificationOverview {
  period_days: number;
  verified_total: number;
  verified_telegram: number;
  verified_sms: number;
  verified_override: number;
  pending: number;
  failed_challenges: number;
  wrong_attempts: number;
  sms_send_failures: number;
  rate_limit_events_24h: number;
  provider: { sms_provider: string | null; sms_configured: boolean; telegram_configured: boolean; telegram_bot_username: string | null };
  settings: VerificationAdminSettings;
  available_channels: string[];
  limits: {
    max_attempts: number;
    max_sms_per_phone_per_hour: number;
    max_starts_per_user_per_hour: number;
    max_starts_per_ip_per_hour: number;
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

export async function getVerificationOverview(): Promise<VerificationOverview> {
  return (await api.get<VerificationOverview>(`${BASE}/overview`)).data;
}

export async function updateVerificationSettings(values: Partial<VerificationAdminSettings>): Promise<VerificationAdminSettings> {
  return (await api.put<VerificationAdminSettings>(`${BASE}/settings`, values)).data;
}

export async function getVerificationChallenges(limit = 50): Promise<VerificationChallengeRow[]> {
  return (await api.get<VerificationChallengeRow[]>(`${BASE}/challenges`, { params: { limit } })).data;
}

export async function getVerificationAudit(limit = 100): Promise<VerificationAuditRow[]> {
  return (await api.get<VerificationAuditRow[]>(`${BASE}/audit`, { params: { limit } })).data;
}

export async function overrideVerification(userId: string, reason: string): Promise<{ status: string; phone_masked: string }> {
  return (await api.post(`${BASE}/users/${userId}/override`, { reason })).data;
}
