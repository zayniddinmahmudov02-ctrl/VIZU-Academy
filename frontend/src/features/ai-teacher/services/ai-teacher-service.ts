import { isAxiosError } from "axios";

import { api } from "@/services/api";

/** Typed AI Teacher chat and its separate local-only voice tutor. Server-side limits and provider selection remain authoritative. */

export const LEVELS = ["A1", "A2", "B1", "B2", "C1"] as const;
export type Level = (typeof LEVELS)[number];

export interface AiUsage {
  limit: number;
  used: number;
  remaining: number;
  day: string;
  timezone: string;
}

export interface AiMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  level: string | null;
  created_at: string;
}

export interface AiHistoryPage {
  items: AiMessage[];
  has_more: boolean;
}

export interface AiAnswer {
  answer: string;
  in_scope: boolean;
  usage: AiUsage;
}

export type VoiceInputLanguage = "auto" | "de" | "uz";
export type VoiceOutputLanguage = "de" | "uz";
export type VoiceAnswerLanguage = "auto" | VoiceOutputLanguage;

export interface VoiceStatus {
  mode: "offline";
  external_ai: false;
  stt: {
    german: { available: boolean; provider: string | null };
    uzbek: { available: boolean; provider: string | null; verified: boolean };
    automatic_language_detection: boolean;
  };
  tts: {
    german: { available: boolean; provider: string | null };
    uzbek: { available: boolean; provider: string | null; verified: boolean };
  };
  limits: {
    max_audio_bytes: number;
    max_audio_seconds: number;
    max_concurrent_inference_per_worker: number;
    max_queued_inference_per_worker: number;
    memory_limit_mb: number;
    memory_limit_enforced: boolean;
    memory_monitoring_available: boolean;
    process_rss_mb: number | null;
    memory_admission_limit_mb: number;
  };
}

export interface VoiceTranscript {
  text: string;
  language: VoiceOutputLanguage;
  confidence: number | null;
}

export interface VoiceAnswer {
  answer: string;
  topic: string | null;
  confidence: number;
  language: VoiceOutputLanguage;
  answered_from_knowledge: boolean;
  usage: AiUsage;
}

export const aiTeacherKeys = { usage: ["ai-teacher", "usage"] as const, history: ["ai-teacher", "history"] as const };

export const aiTeacherVoiceKeys = { status: ["ai-teacher", "voice-status"] as const };

export async function getAiUsage(): Promise<AiUsage> {
  return (await api.get<AiUsage>("/api/v1/ai-teacher/usage")).data;
}

/** One page of the saved conversation (newest first page; `before` = created_at of the oldest message already shown, for the next older page). */
export async function getAiHistory(before?: string): Promise<AiHistoryPage> {
  const data = (await api.get<Partial<AiHistoryPage>>("/api/v1/ai-teacher/history", { params: before ? { before } : undefined })).data;
  return { items: Array.isArray(data?.items) ? data.items : [], has_more: !!data?.has_more };
}

export async function askAiTeacher(message: string, level: Level): Promise<AiAnswer> {
  return (await api.post<AiAnswer>("/api/v1/ai-teacher/chat", { message, level })).data;
}

export async function getAiTeacherVoiceStatus(): Promise<VoiceStatus> {
  return (await api.get<VoiceStatus>("/api/v1/ai-teacher/voice/status")).data;
}

export async function transcribeAiTeacherVoice(audio: Blob, language: VoiceInputLanguage): Promise<VoiceTranscript> {
  const form = new FormData();
  form.append("audio", audio, "recording.wav");
  form.append("language", language);
  return (await api.post<VoiceTranscript>("/api/v1/ai-teacher/voice/transcribe", form, {
    headers: { "Content-Type": "multipart/form-data" },
  })).data;
}

export async function askAiTeacherVoice(message: string, language: VoiceAnswerLanguage, previousTopic: string | null): Promise<VoiceAnswer> {
  return (await api.post<VoiceAnswer>("/api/v1/ai-teacher/voice/ask", { message, language, previous_topic: previousTopic })).data;
}

export async function speakAiTeacherVoice(text: string, language: VoiceOutputLanguage): Promise<Blob> {
  return (await api.post<Blob>("/api/v1/ai-teacher/voice/speak", { text, language }, { responseType: "blob" })).data;
}

export async function sendAiTeacherVoiceFeedback(topic: string, helpful: boolean, reason?: string): Promise<void> {
  await api.post("/api/v1/ai-teacher/voice/feedback", { topic, helpful, reason });
}

export async function clearAiHistory(): Promise<void> {
  await api.delete("/api/v1/ai-teacher/history");
}

/** The server's error code (`AI_TEACHER_LIMIT`, `AI_TEACHER_UNAVAILABLE`, …) as a `aiTeacher.*` translation key. */
export function aiErrorKey(err: unknown): string {
  if (!isAxiosError<{ message?: string; detail?: string }>(err)) return "aiTeacher.generic";
  const raw = err.response?.data?.message ?? err.response?.data?.detail;
  const code = typeof raw === "string" ? raw.split(":")[0].trim() : "";
  if (code === "AI_TEACHER_LIMIT") return "aiTeacher.limitReached";
  if (code === "AI_TEACHER_MESSAGE") return "aiTeacher.tooLong";
  if (code === "AI_TEACHER_LIMIT") return "aiTeacher.limitReached";
  if (code === "AI_TEACHER_UNAVAILABLE") return "aiTeacher.unavailable";
  if (code === "AI_TEACHER_RATE") return "aiTeacher.rate";
  if (code === "AI_TEACHER_BUSY") return "aiTeacher.busy";
  if (code === "AI_TEACHER_MESSAGE") return "aiTeacher.tooLong";
  return "aiTeacher.generic";
}

/** True when the voice worker is not installed / configured on the server (the panel is then hidden, not shown as an error). */
export function isVoiceWorkerUnavailable(err: unknown): boolean {
  if (!isAxiosError<{ message?: string; detail?: string }>(err)) return false;
  const raw = err.response?.data?.message ?? err.response?.data?.detail;
  return typeof raw === "string" && raw.split(":")[0].trim() === "VOICE_WORKER_UNAVAILABLE";
}

export function aiVoiceErrorKey(err: unknown): string {
  if (!isAxiosError<{ message?: string; detail?: string }>(err)) return "aiTeacher.voice.errorGeneric";
  const raw = err.response?.data?.message ?? err.response?.data?.detail;
  const code = typeof raw === "string" ? raw.split(":")[0].trim() : "";
  if (code === "VOICE_LANGUAGE_UNAVAILABLE") return "aiTeacher.voice.languageUnavailable";
  if (code === "VOICE_TTS_UNAVAILABLE") return "aiTeacher.voice.ttsUnavailable";
  if (code === "VOICE_BUSY") return "aiTeacher.voice.busy";
  if (code === "VOICE_RATE_LIMIT") return "aiTeacher.voice.rateLimit";
  if (code === "VOICE_NOT_UNDERSTOOD") return "aiTeacher.voice.notUnderstood";
  if (code === "VOICE_STT_TIMEOUT") return "aiTeacher.voice.sttTimeout";
  if (code === "VOICE_MEMORY_PRESSURE" || code === "VOICE_MEMORY_MONITOR_UNAVAILABLE") return "aiTeacher.voice.memoryGuard";
  if (code === "VOICE_AUDIO_CONVERSION_TIMEOUT" || code === "VOICE_AUDIO_CONVERSION_UNAVAILABLE") return "aiTeacher.voice.audioConversionFailed";
  if (code === "AUDIO_TOO_LARGE" || code === "AUDIO_TOO_LONG") return "aiTeacher.voice.audioTooLong";
  if (code === "VOICE_LANGUAGE_INVALID") return "aiTeacher.voice.languageUnavailable";
  return "aiTeacher.voice.errorGeneric";
}
