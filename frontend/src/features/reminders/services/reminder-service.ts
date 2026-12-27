import { api } from "@/services/api";

import type { ReminderChange, ReminderPlan, ReminderState } from "../types";

const BASE = "/api/v1/reminders";

export async function getReminders(): Promise<ReminderState> {
  return (await api.get(BASE)).data;
}

export async function saveReminderSettings(change: ReminderChange): Promise<ReminderState> {
  return (await api.put(`${BASE}/settings`, change)).data;
}

export async function saveSubscription(subscription: PushSubscriptionJSON, userAction: boolean, timezone: string): Promise<ReminderState> {
  return (await api.post(`${BASE}/subscriptions`, {
    endpoint: subscription.endpoint,
    p256dh: subscription.keys?.p256dh,
    auth: subscription.keys?.auth,
    user_action: userAction,
    timezone,
  })).data;
}

/** `token`: on logout the session is already cleared on this device when this request goes out. */
export async function deleteSubscription(endpoint: string, token?: string | null): Promise<void> {
  await api.delete(`${BASE}/subscriptions`, { data: { endpoint }, headers: token ? { Authorization: `Bearer ${token}` } : undefined });
}

export async function sendTestReminder(endpoint: string): Promise<{ sent: number; failed: number }> {
  return (await api.post(`${BASE}/test`, { endpoint })).data;
}

export async function syncAppPlan(permission: boolean, token?: string | null): Promise<ReminderPlan> {
  return (await api.post(`${BASE}/app-sync`, { permission }, { headers: token ? { Authorization: `Bearer ${token}` } : undefined })).data;
}

export async function getResumePath(): Promise<string> {
  return (await api.get(`${BASE}/resume`)).data.path;
}
