import { isAxiosError } from "axios";

import { api } from "@/services/api";

/** Ustozga Savol (backend app/services/teacher_questions): 5 questions per student and Tashkent day — counted on the server. */

export const LEVELS = ["A1", "A2", "B1", "B2", "C1"] as const;
export const CATEGORIES = ["GRAMMATIK", "WORTSCHATZ", "SCHREIBEN", "SPRECHEN", "LESEN", "HOEREN", "PRUEFUNGSVORBEREITUNG", "SONSTIGES"] as const;
export const STATUSES = ["PENDING", "IN_REVIEW", "ANSWERED", "CLOSED"] as const;
export type QuestionStatus = (typeof STATUSES)[number];

export const MAX_ATTACHMENT_BYTES = 5 * 1024 * 1024;
export const ATTACHMENT_EXTENSIONS = [".png", ".jpg", ".jpeg", ".pdf"];

export interface QuestionUsage {
  limit: number;
  used: number;
  remaining: number;
  day: string;
  timezone: string;
}

export interface QuestionReply {
  id: string;
  author_role: "STUDENT" | "TEACHER";
  author_name: string;
  body: string;
  created_at: string;
}

export interface QuestionItem {
  id: string;
  title: string;
  level: string;
  category: string;
  status: QuestionStatus;
  created_at: string;
  updated_at: string;
  reply_count: number;
  first_answered_at: string | null;
  has_attachment: boolean;
  attachment_name: string | null;
  teacher_name: string | null;
  // staff views only
  student_id?: string;
  student_name?: string;
  assigned_teacher_id?: string | null;
  // detail only
  body?: string;
  replies?: QuestionReply[];
}

export interface QuestionPage {
  items: QuestionItem[];
  total: number;
  page: number;
  page_size: number;
}

export const questionKeys = {
  usage: ["teacher-questions", "usage"] as const,
  mine: ["teacher-questions", "mine"] as const,
  one: (id: string) => ["teacher-questions", "one", id] as const,
};

export async function getQuestionUsage(): Promise<QuestionUsage> {
  return (await api.get<QuestionUsage>("/api/v1/teacher-questions/usage")).data;
}

export async function getMyQuestions(page = 1): Promise<QuestionPage> {
  return (await api.get<QuestionPage>("/api/v1/teacher-questions/my-questions", { params: { page } })).data;
}

export async function getMyQuestion(id: string): Promise<QuestionItem> {
  return (await api.get<QuestionItem>(`/api/v1/teacher-questions/${encodeURIComponent(id)}`)).data;
}

export interface QuestionInput {
  title: string;
  body: string;
  level: string;
  category: string;
  file?: File | null;
}

export async function submitQuestion(input: QuestionInput): Promise<QuestionItem> {
  const form = new FormData();
  form.append("title", input.title.trim());
  form.append("body", input.body.trim());
  form.append("level", input.level);
  form.append("category", input.category);
  if (input.file) form.append("file", input.file);
  return (await api.post<QuestionItem>("/api/v1/teacher-questions", form, { headers: { "Content-Type": "multipart/form-data" } })).data;
}

export async function sendFollowUp(id: string, body: string): Promise<QuestionItem> {
  return (await api.post<QuestionItem>(`/api/v1/teacher-questions/${encodeURIComponent(id)}/follow-up`, { body: body.trim() })).data;
}

/** The attachment is behind the session — fetched with the token and opened as a temporary blob, never a public link. */
export async function openAttachment(path: string): Promise<void> {
  const res = await api.get<Blob>(path, { responseType: "blob" });
  const url = URL.createObjectURL(res.data);
  window.open(url, "_blank", "noopener");
  window.setTimeout(() => URL.revokeObjectURL(url), 60_000);
}

export const studentAttachmentPath = (id: string) => `/api/v1/teacher-questions/${encodeURIComponent(id)}/attachment`;

// ---------------------------------------------------------------- teacher panel (/teacher/questions) — teachers see unassigned + own, the Super Admin all
export interface QuestionStats {
  by_status: Record<QuestionStatus, number>;
  unanswered: number;
  oldest_unanswered_at: string | null;
  avg_first_response_hours: number | null;
  answered_by_teacher: { teacher_id: string; name: string; questions: number }[];
  per_day: { day: string; count: number }[];
  active_students_7d: number;
}

export interface StaffFilters { status?: string; level?: string; student?: string; unassigned?: boolean; page?: number }

export const staffKeys = {
  list: (f: StaffFilters) => ["teacher-questions", "staff", "list", f] as const,
  one: (id: string) => ["teacher-questions", "staff", "one", id] as const,
  stats: ["teacher-questions", "staff", "stats"] as const,
  teachers: ["teacher-questions", "staff", "teachers"] as const,
};

export async function getStaffQuestions(f: StaffFilters): Promise<QuestionPage> {
  const params: Record<string, string | number | boolean> = { page: f.page ?? 1 };
  if (f.status) params.status = f.status;
  if (f.level) params.level = f.level;
  if (f.student?.trim()) params.student = f.student.trim();
  if (f.unassigned) params.unassigned = true;
  return (await api.get<QuestionPage>("/api/v1/teacher/questions", { params })).data;
}

export async function getStaffQuestion(id: string): Promise<QuestionItem> {
  return (await api.get<QuestionItem>(`/api/v1/teacher/questions/${encodeURIComponent(id)}`)).data;
}

export async function replyToQuestion(id: string, body: string, status?: QuestionStatus): Promise<QuestionItem> {
  return (await api.post<QuestionItem>(`/api/v1/teacher/questions/${encodeURIComponent(id)}/reply`, { body: body.trim(), ...(status ? { status } : {}) })).data;
}

export async function setQuestionStatus(id: string, status: QuestionStatus): Promise<QuestionItem> {
  return (await api.post<QuestionItem>(`/api/v1/teacher/questions/${encodeURIComponent(id)}/status`, { status })).data;
}

export async function assignQuestion(id: string, teacherId: string | null): Promise<QuestionItem> {
  return (await api.post<QuestionItem>(`/api/v1/teacher/questions/${encodeURIComponent(id)}/assign`, { teacher_id: teacherId })).data;
}

export async function getQuestionTeachers(): Promise<{ id: string; name: string }[]> {
  return (await api.get<{ items: { id: string; name: string }[] }>("/api/v1/teacher/questions/teachers")).data.items;
}

export async function getQuestionStats(): Promise<QuestionStats> {
  return (await api.get<QuestionStats>("/api/v1/teacher/questions/statistics")).data;
}

export const staffAttachmentPath = (id: string) => `/api/v1/teacher/questions/${encodeURIComponent(id)}/attachment`;

/** The server's error code as an `askTeacher.*` translation key. */
export function questionErrorKey(err: unknown): string {
  if (!isAxiosError<{ message?: string; detail?: string }>(err)) return "askTeacher.generic";
  const raw = err.response?.data?.message ?? err.response?.data?.detail;
  const code = typeof raw === "string" ? raw.split(":")[0].trim() : "";
  if (code === "TEACHER_QUESTION_LIMIT") return "askTeacher.limitReached";
  if (code === "DUPLICATE") return "askTeacher.duplicate";
  if (code === "ATTACHMENT_TYPE" || code === "ATTACHMENT_CONTENT" || code === "ATTACHMENT_EMPTY") return "askTeacher.fileType";
  if (code === "ATTACHMENT_TOO_LARGE") return "askTeacher.fileSize";
  return "askTeacher.generic";
}
