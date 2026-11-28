import { api } from "@/services/api";

import type { InvitationStatus } from "./invitation-utils";

export interface InvitableRoom {
  id: string;
  title: string;
  status: "scheduled" | "live" | "ended" | "cancelled";
  scheduled_at: string | null;
  group_name: string | null;
  special_lesson: boolean;
}

export interface Invitation {
  id: string;
  status: InvitationStatus;
  created_at: string;
  expires_at: string;
  max_participants: number | null;
  accepted_count: number;
  created_by: string;
  revoked_at: string | null;
  /** "/video-invite/<token>" — only hosts receive it */
  path: string;
  room: InvitableRoom;
}

export interface InvitedParticipant {
  user_id: string;
  name: string;
  accepted_at: string;
  connection_status: string | null;
  joined_at: string | null;
}

export interface InvitationPreview {
  status: InvitationStatus;
  title: string;
  description: string | null;
  teacher: string;
  room_status: InvitableRoom["status"];
  scheduled_at: string | null;
  expires_at: string;
  already_joined: boolean;
  room_id: string | null;
}

const BASE = "/api/v1/video-invitations";

export const listInvitableRooms = () => api.get<InvitableRoom[]>(`${BASE}/rooms`).then((r) => r.data);
export const listInvitations = (roomId?: string) => api.get<Invitation[]>(BASE, { params: roomId ? { room_id: roomId } : undefined }).then((r) => r.data);
export const createInvitation = (roomId: string, body: { expires_in_hours: number; max_participants: number | null }) =>
  api.post<Invitation>(`/api/v1/video-rooms/${roomId}/invitations`, body).then((r) => r.data);
export const listInvitedParticipants = (id: string) => api.get<InvitedParticipant[]>(`${BASE}/${id}/participants`).then((r) => r.data);
export const revokeInvitation = (id: string) => api.post<Invitation>(`${BASE}/${id}/revoke`).then((r) => r.data);
export const previewInvitation = (token: string) => api.post<InvitationPreview>(`${BASE}/preview`, { token }).then((r) => r.data);
export const acceptInvitation = (token: string) => api.post<{ room_id: string; room_status: string }>(`${BASE}/accept`, { token }).then((r) => r.data);
