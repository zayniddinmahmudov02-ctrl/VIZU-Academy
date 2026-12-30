import { api } from "@/services/api";

const BASE = "/api/v1/auth/phone-verification";

export type VerificationChannel = "telegram" | "sms";

export interface PendingChallenge {
  channel: VerificationChannel;
  phone_masked: string;
  expires_at: string;
  attempts_left: number;
  resend_available_at: string | null;
  telegram_state: "waiting_start" | "waiting_contact" | null;
}

export interface VerificationStatus {
  /** the server switch: false = verification is not part of the site */
  required: boolean;
  verified: boolean;
  phone_masked: string | null;
  method: string | null;
  verified_at: string | null;
  login_phone_masked: string | null;
  channels: VerificationChannel[];
  default_channel: VerificationChannel | null;
  resend_cooldown_seconds: number;
  expiry_seconds: number;
  pending: PendingChallenge | null;
}

export interface StartResult {
  channel: VerificationChannel;
  phone_masked: string;
  expires_at: string;
  resend_available_at?: string;
  /** SMS only: the provider did not confirm the hand-over (e.g. a timeout); the code may still arrive and stays valid. */
  delivery_uncertain?: boolean;
  deep_link?: string;
  bot_username?: string;
}

export async function getVerificationStatus(): Promise<VerificationStatus> {
  return (await api.get<VerificationStatus>(`${BASE}/status`)).data;
}

export async function startVerification(channel: VerificationChannel, phone: string): Promise<StartResult> {
  return (await api.post<StartResult>(`${BASE}/${channel}/start`, { phone })).data;
}

export async function resendVerification(): Promise<StartResult> {
  return (await api.post<StartResult>(`${BASE}/resend`)).data;
}

export async function verifyCode(code: string): Promise<{ status: "verified"; phone_masked: string; method: string }> {
  return (await api.post(`${BASE}/verify`, { code })).data;
}
