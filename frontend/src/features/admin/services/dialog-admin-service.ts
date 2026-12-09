import { apiErrorMessage } from "@/features/admin/services/lesson-skills-admin-service";
import { api } from "@/services/api";

const BASE = "/api/v1/admin/dialog";

export interface AdminTurn {
  id: string;
  position: number;
  speaker: "bot" | "student";
  kind: "say" | "repeat" | "answer";
  text_de: string;
  text_uz: string;
  intent: string | null;
  slot: string | null;
  accepted: string[];
  pron: Record<string, number> | null;
  hint_de: string | null;
  hint_uz: string | null;
  vocab: { de: string; uz: string }[];
  next_position: number | null;
}

export interface AdminTopic {
  id: string;
  slug: string;
  level: string;
  title_de: string;
  title_uz: string;
  description_de: string | null;
  description_uz: string | null;
  scene_key: string;
  sort_order: number;
  estimated_minutes: number;
  status: "draft" | "published" | string;
  pron_config: Record<string, number> | null;
  published_at: string | null;
  turns: number;
  student_turns: number;
}

export interface AdminTopicDetail extends AdminTopic {
  turn_list: AdminTurn[];
  problems: string[];
}

export interface TopicInput {
  slug: string;
  level: string;
  title_de: string;
  title_uz: string;
  description_de?: string | null;
  description_uz?: string | null;
  scene_key: string;
  sort_order: number;
  estimated_minutes: number;
}

export interface TurnInput {
  position: number;
  speaker: "bot" | "student";
  kind: "say" | "repeat" | "answer";
  text_de: string;
  text_uz: string;
  intent?: string | null;
  slot?: string | null;
  accepted?: string[] | null;
  hint_de?: string | null;
  hint_uz?: string | null;
  next_position?: number | null;
}

export interface AdminSetting {
  key: string;
  value: string | number;
  default: string | number;
  kind: "int" | "choice";
  description: string;
  min?: number;
  max?: number;
  choices?: string[];
}

export interface ProvidersStatus {
  tts: { selected: string; configured: Record<string, boolean>; chain: string[]; browser_fallback: boolean };
  stt: { selected: string; configured: Record<string, boolean> };
  pronunciation: { selected: string; azure_configured: boolean; phoneme_level: boolean };
  tutor: { configured: boolean };
  voice: { server_audio: boolean; provider: string; slow: boolean };
}

export interface DialogStats {
  topics: { slug: string; title_de: string; level: string; status: string; students_completed: number; started: number; completed: number; abandoned: number; active: number; avg_score: number | null; avg_retries: number | null }[];
  hardest_turns: { slug: string; position: number; attempts: number; failed: number; fail_rate: number }[];
  common_issues: { code: string; count: number }[];
  attempts_total: number;
}

export async function listTopics(): Promise<{ topics: AdminTopic[]; scenes: string[]; levels: string[] }> {
  return (await api.get(`${BASE}/topics`)).data;
}
export async function getTopic(id: string): Promise<AdminTopicDetail> {
  return (await api.get(`${BASE}/topics/${id}`)).data;
}
export async function createTopic(body: TopicInput): Promise<AdminTopicDetail> {
  return (await api.post(`${BASE}/topics`, body)).data;
}
export async function updateTopic(id: string, body: Partial<TopicInput>): Promise<AdminTopicDetail> {
  return (await api.patch(`${BASE}/topics/${id}`, body)).data;
}
export async function setTopicStatus(id: string, status: "draft" | "published"): Promise<AdminTopicDetail> {
  return (await api.post(`${BASE}/topics/${id}/status`, { status })).data;
}
export async function saveTurn(topicId: string, body: TurnInput, turnId?: string): Promise<AdminTopicDetail> {
  const res = turnId ? await api.put(`${BASE}/topics/${topicId}/turns/${turnId}`, body) : await api.post(`${BASE}/topics/${topicId}/turns`, body);
  return res.data;
}
export async function deleteTurn(topicId: string, turnId: string): Promise<AdminTopicDetail> {
  return (await api.delete(`${BASE}/topics/${topicId}/turns/${turnId}`)).data;
}
export async function getProviders(): Promise<ProvidersStatus> {
  return (await api.get(`${BASE}/providers`)).data;
}
export async function getStats(): Promise<DialogStats> {
  return (await api.get(`${BASE}/stats`)).data;
}
export async function getSettings(): Promise<{ settings: AdminSetting[] }> {
  return (await api.get(`${BASE}/settings`)).data;
}
export async function saveSettings(values: Record<string, string | number>): Promise<{ settings: AdminSetting[] }> {
  return (await api.put(`${BASE}/settings`, { values })).data;
}

/** "CODE: text" errors of the dialog API as German admin text. */
export function dialogAdminError(err: unknown, fallback: string): string {
  const data = (err as { response?: { data?: { message?: unknown; detail?: unknown } } })?.response?.data;
  const raw = data?.message ?? data?.detail;
  if (typeof raw === "string" && raw) return raw;
  return apiErrorMessage(err, fallback);
}
