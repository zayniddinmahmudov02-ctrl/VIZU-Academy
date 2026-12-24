import { api } from "@/services/api";

const BASE = "/api/v1/account";

export interface DeletionStatus {
  pending: boolean;
  requested_at: string | null;
  needs_password: boolean;
}

export const deletionKeys = { status: ["account-deletion-status"] as const };

export async function getDeletionStatus(): Promise<DeletionStatus> {
  return (await api.get<DeletionStatus>(`${BASE}/deletion-status`)).data;
}

/** The signed-in person asks for the deletion of their own account (nothing is deleted at once: the team processes the request). */
export async function requestOwnDeletion(body: { confirm: boolean; password?: string; message?: string }) {
  return (await api.post<{ pending: boolean; requested_at: string }>(`${BASE}/deletion-request/me`, body)).data;
}

/** The public form of /delete-account (no login): the answer never says whether the account exists. */
export async function requestPublicDeletion(body: { identifier: string; message?: string }) {
  return (await api.post<{ status: string }>(`${BASE}/deletion-request`, body)).data;
}
