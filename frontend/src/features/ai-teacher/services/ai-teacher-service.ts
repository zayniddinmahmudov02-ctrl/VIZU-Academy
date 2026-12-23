import { isAxiosError } from "axios";

import { api } from "@/services/api";

/** Typed AI Teacher chat (the voice chat lives in voice-chat-service.ts). Server-side limits and provider selection remain authoritative. */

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

export const aiTeacherKeys = { usage: ["ai-teacher", "usage"] as const, history: ["ai-teacher", "history"] as const };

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
