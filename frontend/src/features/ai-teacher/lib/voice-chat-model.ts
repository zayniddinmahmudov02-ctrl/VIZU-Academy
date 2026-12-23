/** Pure helpers of the VIZU-Teacher voice chat (no React, unit-tested in tests/unit/voice-chat-model.test.mjs). */

export const VOICE_MODES = ["talk", "exam", "coach", "role"] as const;
export type VoiceMode = (typeof VOICE_MODES)[number];

export const VOICE_SCENARIOS = ["restaurant", "doctor", "shop", "station", "hotel", "interview", "phone", "neighbour"] as const;
export type VoiceScenario = (typeof VOICE_SCENARIOS)[number];

export const TEACHER_EMOTIONS = ["neutral", "happy", "curious", "thinking", "surprised", "proud", "concerned", "encouraging"] as const;
export type TeacherEmotion = (typeof TEACHER_EMOTIONS)[number];

/** The language switch "DE / UZ": German = the teacher speaks German (Uzbek only as a subtitle); Uzbek = explanations are spoken in Uzbek, then the German phrase to repeat. */
export const REPLY_LANGS = ["de", "uz"] as const;
export type ReplyLang = (typeof REPLY_LANGS)[number];
export const REPLY_LANG_STORAGE_KEY = "vizu-teacher-reply-lang";

export function normalizeReplyLang(value: unknown): ReplyLang {
  return value === "uz" ? "uz" : "de";
}

/** BCP-47 tag for the browser voice that reads a clip when the server voice is down. */
export function speechTag(lang: string): string {
  return lang === "uz" ? "uz-UZ" : "de-DE";
}

/** What the robot is doing right now (the face shows `emotion`, the body language shows the phase). */
export type VoicePhase = "idle" | "starting" | "listening" | "thinking" | "speaking";

export interface VoiceTurn {
  role: "user" | "assistant";
  /** the German sentence (in the Uzbek switch: the phrase to repeat, may be empty) */
  text: string;
  uzbek?: string;
  correction?: string | null;
  emotion?: TeacherEmotion;
  replyLang?: ReplyLang;
}

export const HISTORY_TURNS = 8;
export const LOW_TIME_SECONDS = 120;

/** 83 -> "1:23", 1200 -> "20:00"; never negative, never NaN. */
export function formatClock(seconds: number): string {
  const s = Number.isFinite(seconds) ? Math.max(0, Math.floor(seconds)) : 0;
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}

/** Anything the server (or an old client) sends that is not a known emotion shows the neutral face. */
export function normalizeEmotion(value: unknown): TeacherEmotion {
  return typeof value === "string" && (TEACHER_EMOTIONS as readonly string[]).includes(value) ? (value as TeacherEmotion) : "neutral";
}

/** The face while the robot listens / thinks, otherwise the emotion of its last answer. */
export function faceFor(phase: VoicePhase, emotion: TeacherEmotion): TeacherEmotion {
  if (phase === "listening") return "curious";
  if (phase === "thinking") return "thinking";
  return emotion;
}

/** The last turns the server needs as context (it stores nothing): same bounds as the backend, a lone leading answer is dropped. */
export function historyPayload(turns: VoiceTurn[]): { role: "user" | "assistant"; text: string }[] {
  const tail = turns.slice(-HISTORY_TURNS).map((t) => ({ role: t.role, text: (t.text.trim() ? t.text : (t.uzbek ?? "")).slice(0, 400) }));
  return tail.filter((t) => t.text.trim().length > 0);
}

/** `ok` = a normal pace, `low` = under two minutes, `out` = nothing left today. */
export function timeState(remainingSeconds: number): "ok" | "low" | "out" {
  if (remainingSeconds <= 0) return "out";
  return remainingSeconds <= LOW_TIME_SECONDS ? "low" : "ok";
}

/** Share of the daily time that is already used, 0..1 (for the timer ring). */
export function usedShare(limitSeconds: number, remainingSeconds: number): number {
  if (!(limitSeconds > 0)) return 0;
  return Math.min(1, Math.max(0, 1 - remainingSeconds / limitSeconds));
}

/** Whisper sometimes returns the Cyrillic Uzbek script; the subtitle is only shown, so nothing is converted — this only tells the UI which flag to show. */
export function languageLabel(code: string | null | undefined): "de" | "uz" | "other" | null {
  if (!code) return null;
  if (code === "de" || code === "uz") return code;
  return "other";
}
