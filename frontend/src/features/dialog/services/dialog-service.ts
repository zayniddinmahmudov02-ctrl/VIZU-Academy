import { api } from "@/services/api";
import type { AnswerResult, SessionView, TopicCard, VoiceStatus } from "@/features/dialog/lib/types";

const BASE = "/api/v1/dialog";

export async function fetchTopics(): Promise<{ topics: TopicCard[]; voice: VoiceStatus }> {
  const { data } = await api.get(`${BASE}/topics`);
  return data;
}

export async function startSession(slug: string, restart = false): Promise<SessionView> {
  const { data } = await api.post(`${BASE}/topics/${encodeURIComponent(slug)}/start`, { restart });
  return data;
}

export async function fetchSession(id: string): Promise<SessionView> {
  const { data } = await api.get(`${BASE}/sessions/${encodeURIComponent(id)}`);
  return data;
}

export async function abandonSession(id: string): Promise<void> {
  await api.post(`${BASE}/sessions/${encodeURIComponent(id)}/abandon`);
}

/** The student's recording. The same `requestId` may be sent again after a network error: the server returns the stored result instead of counting a second attempt. */
export async function submitVoiceAnswer(id: string, input: { wav: Blob; position: number; requestId: string; durationMs: number }): Promise<AnswerResult> {
  const form = new FormData();
  form.append("audio", input.wav, "answer.wav");
  form.append("position", String(input.position));
  form.append("request_id", input.requestId);
  form.append("duration_ms", String(Math.max(0, Math.round(input.durationMs))));
  // the shared axios instance defaults to `Content-Type: application/json`, and axios then turns a FormData body into JSON (`{"audio":{},...}`, HTTP 422 "audio required"):
  // the explicit multipart header makes axios send the real file (the browser adds the boundary)
  const { data } = await api.post(`${BASE}/sessions/${encodeURIComponent(id)}/answer`, form, { timeout: 60000, headers: { "Content-Type": "multipart/form-data" } });
  return data;
}

/** Keyboard fallback (the pronunciation is not assessed on the server). */
export async function submitTextAnswer(id: string, input: { text: string; position: number; requestId: string }): Promise<AnswerResult> {
  const { data } = await api.post(`${BASE}/sessions/${encodeURIComponent(id)}/text`, { text: input.text, position: input.position, request_id: input.requestId }, { timeout: 30000 });
  return data;
}

/** VIZU-Bot's voice for a server key (turn-N / target-N / phrase-x) as an audio Blob; rejects when the server voice is unavailable (the player then uses the browser voice). */
export async function fetchBotAudio(id: string, key: string): Promise<Blob> {
  const { data } = await api.get(`${BASE}/sessions/${encodeURIComponent(id)}/audio/${encodeURIComponent(key)}`, { responseType: "blob", timeout: 40000 });
  return data as Blob;
}

/** Readable error text of an API failure ({"message": "CODE: text"} or a code). */
export function dialogErrorCode(err: unknown): string {
  const e = err as { response?: { status?: number; data?: { message?: string; detail?: string } }; code?: string };
  const raw = e?.response?.data?.message ?? e?.response?.data?.detail;
  if (typeof raw === "string" && raw) return raw.split(":")[0].trim();
  if (e?.response?.status) return `HTTP_${e.response.status}`;
  return e?.code === "ECONNABORTED" ? "TIMEOUT" : "NETWORK";
}

/** True for failures worth repeating with the same request id. */
export function isTransient(err: unknown): boolean {
  const e = err as { response?: { status?: number } };
  const status = e?.response?.status;
  return !status || status === 408 || status === 429 || status >= 500;
}
