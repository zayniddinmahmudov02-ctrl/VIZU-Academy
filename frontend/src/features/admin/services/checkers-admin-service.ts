import { api } from "@/services/api";
import type { MoveRow } from "@/features/games/checkers/services/checkers-service";

const BASE = "/api/v1/admin/games/checkers";

export interface CheckersOverview {
  active: number;
  waiting_rooms: number;
  queue: number;
  started_today: number;
  finished_today: number;
  rated_total: number;
  players: number;
  active_players_7d: number;
  avg_plies: number;
  open_reports: number;
  per_day: { day: string; matches: number }[];
  reasons: Record<string, number>;
}

export interface AdminMatchRow {
  id: string;
  mode: "rated" | "friendly";
  status: "waiting" | "active" | "finished" | "cancelled";
  ply: number;
  result: string | null;
  reason: string | null;
  rated: boolean;
  white: string;
  black: string | null;
  white_rating: [number | null, number | null];
  black_rating: [number | null, number | null];
  created_at: string;
  finished_at: string | null;
}

export interface AdminMatchDetail extends AdminMatchRow {
  board: string;
  turn: "w" | "b";
  moves: MoveRow[];
  boards: string[];
  clock: { white_ms: number; black_ms: number };
  reports: { id: string; reason: string; note: string | null; status: string; created_at: string }[];
}

export interface AdminPlayerRow {
  name: string;
  username: string;
  rating: number;
  peak: number;
  games: number;
  wins: number;
  losses: number;
  draws: number;
  rank: string;
  banned: boolean;
}

export interface Suspicious {
  short_rated: AdminMatchRow[];
  repeated_pairs: { a: string; b: string; games: number }[];
  events: { action: string; details: Record<string, unknown> | null; at: string }[];
}

export interface AdminReport {
  id: string;
  match_id: string;
  reporter: string;
  reason: string;
  note: string | null;
  status: "open" | "resolved" | "dismissed";
  created_at: string;
  resolution_note: string | null;
}

export interface AdminWord {
  id: string;
  german: string;
  uzbek: string;
  sentence_de: string | null;
  sentence_uz: string | null;
  level: "A1" | "A2" | "B1" | "B2" | "C1";
  kind: "noun" | "verb" | "adjective" | "phrase" | "adverb";
  is_active: boolean;
}

export interface AdminSetting {
  key: string;
  value: number;
  default: number;
  min: number;
  max: number;
  description: string;
}

interface Paged<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

export const getOverview = async () => (await api.get<CheckersOverview>(`${BASE}/overview`)).data;
export const listMatches = async (params: { status?: string; mode?: string; q?: string; page?: number }) =>
  (await api.get<Paged<AdminMatchRow>>(`${BASE}/matches`, { params })).data;
export const getMatchDetail = async (id: string) => (await api.get<AdminMatchDetail>(`${BASE}/matches/${encodeURIComponent(id)}`)).data;
export const listPlayers = async (params: { q?: string; page?: number }) => (await api.get<Paged<AdminPlayerRow>>(`${BASE}/players`, { params })).data;
export const getSuspicious = async () => (await api.get<Suspicious>(`${BASE}/suspicious`)).data;
export const listReports = async (status?: string) => (await api.get<{ items: AdminReport[] }>(`${BASE}/reports`, { params: status ? { status } : {} })).data.items;
export const resolveReport = async (id: string, status: "resolved" | "dismissed", note?: string) =>
  (await api.patch(`${BASE}/reports/${encodeURIComponent(id)}`, { status, ...(note ? { note } : {}) })).data;
export const listWords = async (params: { q?: string; active?: boolean; level?: string }) =>
  (await api.get<{ items: AdminWord[]; total: number; active: number }>(`${BASE}/words`, { params })).data;
export const addWord = async (body: Omit<AdminWord, "id">) => (await api.post<AdminWord>(`${BASE}/words`, body)).data;
export const patchWord = async (id: string, body: Partial<Omit<AdminWord, "id">>) => (await api.patch<AdminWord>(`${BASE}/words/${encodeURIComponent(id)}`, body)).data;
export const getSettings = async () => (await api.get<{ items: AdminSetting[] }>(`${BASE}/settings`)).data.items;
export const saveSettings = async (values: Record<string, number>) => (await api.put<{ items: AdminSetting[] }>(`${BASE}/settings`, { values })).data.items;
