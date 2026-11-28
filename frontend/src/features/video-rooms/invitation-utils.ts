// Pure helpers for video lesson invitation links (no imports: unit tests load this file directly).

export type InvitationStatus = "ACTIVE" | "EXPIRED" | "REVOKED" | "FULL" | "LESSON_ENDED" | "UNAVAILABLE";

export const EXPIRY_CHOICES_HOURS = [24, 72, 168, 720] as const;

/** The full shareable link of an invitation path the server returned ("/video-invite/<token>"). */
export function inviteUrl(path: string, origin: string): string {
  return `${origin.replace(/\/$/, "")}${path}`;
}

export function telegramShareUrl(url: string, text: string): string {
  return `https://t.me/share/url?url=${encodeURIComponent(url)}&text=${encodeURIComponent(text)}`;
}

export function whatsappShareUrl(url: string, text: string): string {
  return `https://wa.me/?text=${encodeURIComponent(`${text} ${url}`)}`;
}

const ERROR_CODES = ["INVITATION_NOT_FOUND", "INVITATION_REVOKED", "INVITATION_EXPIRED", "INVITATION_FULL", "INVITATION_LESSON_ENDED",
  "INVITATION_UNAVAILABLE", "VIDEO_ROOM_REMOVED", "VIDEO_TOO_MANY_REQUESTS", "INVITE_ROOM_CLOSED", "INVITE_ROOM_UNAVAILABLE",
  "VIDEO_ROOM_NOT_FOUND", "VIDEO_MODERATOR_REQUIRED"];

/** Translation key (namespace videoInvite) for a backend error of the invitation endpoints. */
export function inviteErrorKey(error: unknown): string {
  const data = (error as { response?: { data?: { message?: unknown; detail?: unknown } } })?.response?.data;
  const raw = data?.message ?? data?.detail;
  const code = typeof raw === "string" ? raw.split(":")[0].trim() : "";
  return ERROR_CODES.includes(code) ? `videoInvite.err_${code}` : "videoInvite.err_generic";
}

export const INVITE_ERROR_CODES = ERROR_CODES;
