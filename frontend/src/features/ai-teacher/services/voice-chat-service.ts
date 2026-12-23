import { isAxiosError } from "axios";

import { api } from "@/services/api";
import type { Level } from "./ai-teacher-service";
import type { ReplyLang, TeacherEmotion, VoiceMode, VoiceScenario } from "../lib/voice-chat-model";

/** VIZU-Teacher voice chat API (`/api/v1/ai-teacher/voice-chat/*`): 20 minutes of conversation per student and day, enforced by the server. */

export interface VoiceChatUsage {
  limit_seconds: number;
  used_seconds: number;
  remaining_seconds: number;
  turns: number;
  day: string;
  timezone: string;
}

export interface VoiceChatStatus extends VoiceChatUsage {
  modes: VoiceMode[];
  scenarios: VoiceScenario[];
  emotions: TeacherEmotion[];
  levels: Level[];
  stt: boolean;
  tts: boolean;
  /** the Uzbek voice of the local worker; without it the browser voice (or the text alone) is used in the Uzbek switch */
  tts_uz?: boolean;
  llm: boolean;
}

/** One piece of what the teacher says aloud: the Uzbek explanation, then the German phrase (German switch: only the German sentence). */
export interface VoiceClip {
  lang: "de" | "uz";
  text: string;
  /** base64 WAV; null = the local voice is down and the browser voice reads `text` */
  audio: string | null;
  mime: string;
}

export interface VoiceChatReply {
  german: string;
  uzbek: string;
  correction: string | null;
  emotion: TeacherEmotion;
  transcript: string | null;
  language: string | null;
  reply_lang: ReplyLang;
  clips: VoiceClip[];
  speech_seconds: number;
  charged_seconds: number;
  usage: VoiceChatUsage;
}

export interface VoiceChatSettings {
  mode: VoiceMode;
  level: Level;
  scenario: VoiceScenario;
  replyLang: ReplyLang;
}

export const voiceChatKeys = { status: ["ai-teacher", "voice-chat", "status"] as const };

function settingsForm(settings: VoiceChatSettings): FormData {
  const form = new FormData();
  form.append("mode", settings.mode);
  form.append("level", settings.level);
  if (settings.mode === "role") form.append("scenario", settings.scenario);
  form.append("reply_lang", settings.replyLang);
  return form;
}

export async function getVoiceChatStatus(): Promise<VoiceChatStatus> {
  return (await api.get<VoiceChatStatus>("/api/v1/ai-teacher/voice-chat/status")).data;
}

/** The teacher greets first (no recording); only the teacher's spoken greeting counts against the daily time. */
export async function startVoiceChat(settings: VoiceChatSettings): Promise<VoiceChatReply> {
  return (await api.post<VoiceChatReply>("/api/v1/ai-teacher/voice-chat/start", settingsForm(settings), { headers: { "Content-Type": "multipart/form-data" } })).data;
}

/** One learner answer (16 kHz mono WAV) + the last turns as context. */
export async function sendVoiceChatTurn(audio: Blob, settings: VoiceChatSettings, history: { role: string; text: string }[]): Promise<VoiceChatReply> {
  const form = settingsForm(settings);
  form.append("audio", audio, "turn.wav");
  form.append("history", JSON.stringify(history));
  return (await api.post<VoiceChatReply>("/api/v1/ai-teacher/voice-chat/turn", form, { headers: { "Content-Type": "multipart/form-data" }, timeout: 90_000 })).data;
}

/** The server's error code as an `aiTeacher.voiceChat.*` translation key. */
export function voiceChatErrorKey(err: unknown): string {
  if (!isAxiosError<{ message?: string; detail?: string }>(err)) return "aiTeacher.voiceChat.errGeneric";
  const raw = err.response?.data?.message ?? err.response?.data?.detail;
  const code = typeof raw === "string" ? raw.split(":")[0].trim() : "";
  if (code === "VOICE_TIME_LIMIT") return "aiTeacher.voiceChat.errLimit";
  if (code === "VOICE_NOT_UNDERSTOOD") return "aiTeacher.voiceChat.errNotUnderstood";
  if (code === "AUDIO_TOO_LONG" || code === "AUDIO_TOO_LARGE") return "aiTeacher.voiceChat.errTooLong";
  if (code === "VOICE_AI_UNAVAILABLE" || code === "VOICE_STT_UNAVAILABLE") return "aiTeacher.voiceChat.errUnavailable";
  if (code === "AI_TEACHER_BUSY") return "aiTeacher.voiceChat.errBusy";
  if (code === "VOICE_AUDIO_INVALID") return "aiTeacher.voiceChat.errAudio";
  return "aiTeacher.voiceChat.errGeneric";
}

/** True when the 20 minutes of today are used up (the 429 of the server). */
export function isVoiceTimeLimit(err: unknown): boolean {
  return voiceChatErrorKey(err) === "aiTeacher.voiceChat.errLimit";
}
