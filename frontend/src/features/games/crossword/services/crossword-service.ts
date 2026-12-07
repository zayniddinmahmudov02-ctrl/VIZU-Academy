import { api } from "@/services/api";
import type { Puzzle } from "@/features/games/crossword/lib/grid";
import type { MusicConfig } from "@/features/games/crossword/lib/music";

const BASE = "/api/v1/games/crossword";

export type RoomState = "locked" | "available" | "current" | "completed";

export interface RoomCard {
  number: number;
  slug: string;
  city: string;
  title: string;
  theme: string | null;
  state: RoomState;
  part: number;
  index: number;
  part_total: number;
  level: string;
  background: string | null;
  words_total: number;
  best_score: number;
  completions: number;
  unlock_after: { number: number; city: string } | null;
}

export interface PublicSettings {
  title: string;
  subtitle: string;
  enabled: boolean;
  points_letter: number;
  points_word: number;
  points_complete: number;
  hint_penalty: number;
  max_hints: number;
  sfx_volume: number;
}

export interface Summary {
  rooms_total: number;
  rooms_completed: number;
  total_score: number;
  best_score: number;
  completion_percent: number;
  current_room: number | null;
}

/** One country of the journey: part 1 = Deutschland (A1, 6 words per city), part 2 = Frankreich (A2, 7 words per city). */
export interface PartSummary extends Summary {
  part: number;
  country: string;
  level: string;
  words_per_room: number;
  map: string;
}

export interface CrosswordHome {
  enabled: boolean;
  settings: PublicSettings;
  rooms: RoomCard[];
  summary: Summary;
  parts?: PartSummary[];
  music?: MusicConfig;
}

export interface RoomInfo extends RoomCard {
  intro_de: string | null;
  intro_uz: string | null;
}

export interface Attempt {
  id: string;
  score: number;
  mistakes: number;
  hints_used: number;
  hints_left: number;
  /** verified cells: "row,col" -> letter */
  solved: Record<string, string>;
  /** the verified cells that were revealed by a hint (they earn no letter points) */
  hinted: string[];
  solved_words: string[];
  started_at: string;
  status: string;
}

export interface StartResponse {
  room: RoomInfo;
  puzzle: Puzzle;
  attempt: Attempt;
  settings: PublicSettings;
  music: MusicConfig;
}

export interface ReviewWord {
  id: string;
  german: string;
  answer: string;
  uz: string;
  example_de: string | null;
  example_uz: string | null;
  audio: string | null;
}

export interface CheckResponse {
  correct: string[];
  wrong: string[];
  score: number;
  mistakes: number;
  hints_left: number;
  solved: Record<string, string>;
  solved_words: string[];
  completed_words: string[];
  completed: boolean;
  review?: ReviewWord[];
  best_score?: number;
  new_best?: boolean;
  reward?: { first_time: boolean; stamp: string; city: string; points: number };
  next_room?: { number: number; city: string } | null;
}

export interface HintResponse extends Omit<CheckResponse, "correct" | "wrong"> {
  cell: string;
  letter: string;
}

export const getHome = () => api.get<CrosswordHome>(`${BASE}/home`).then((r) => r.data);
export const getRoom = (number: number) => api.get<{ room: RoomInfo; settings: PublicSettings; music: MusicConfig }>(`${BASE}/rooms/${number}`).then((r) => r.data);
export const startRoom = (number: number) => api.post<StartResponse>(`${BASE}/rooms/${number}/start`).then((r) => r.data);
export const restartRoom = (number: number) => api.post<StartResponse>(`${BASE}/rooms/${number}/restart`).then((r) => r.data);
export const getReview = (number: number) => api.get<{ room: { number: number; city: string; title: string }; words: ReviewWord[] }>(`${BASE}/rooms/${number}/review`).then((r) => r.data);
export const checkCells = (attemptId: string, cells: Record<string, string>) => api.post<CheckResponse>(`${BASE}/attempts/${attemptId}/check`, { cells }).then((r) => r.data);
export const requestHint =(attemptId: string, row: number, col: number) => api.post<HintResponse>(`${BASE}/attempts/${attemptId}/hint`, { row, col }).then((r) => r.data);

/** The server's error code ("ROOM_LOCKED", "HINT_LIMIT", ...) from an axios error, or "". */
export function errorCode(err: unknown): string {
  const data = (err as { response?: { data?: { message?: unknown; detail?: unknown } } })?.response?.data;
  const raw = data?.message ?? data?.detail;
  return typeof raw === "string" ? raw.split(":")[0].trim() : "";
}
