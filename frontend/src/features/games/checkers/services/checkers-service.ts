import { api } from "@/services/api";

const BASE = "/api/v1/games/checkers";

export type Color = "w" | "b";
export type MatchStatus = "waiting" | "active" | "finished" | "cancelled";
export type Period = "all" | "week" | "month";

export interface RankInfo {
  index: number;
  name: string;
  name_uz: string;
  floor: number;
  next_at: number | null;
  next_name: string | null;
  next_name_uz?: string | null;
}

export type GameMinutes = 3 | 5 | 7;
export type BotLevel = 1 | 2 | 3;
export const MINUTE_OPTIONS: GameMinutes[] = [3, 5, 7];
export const BOT_LEVELS: BotLevel[] = [1, 2, 3];

/** The student's Shashka time today (own thinking time, Asia/Tashkent day) against the daily limit. */
export interface DailyUsage {
  used_s: number;
  limit_s: number;
  remaining_s: number;
  limit_minutes: number;
  reached: boolean;
}

export interface VocabCard {
  id: string | null;
  german: string;
  uzbek: string;
  sentence_de?: string | null;
  sentence_uz?: string | null;
  level?: string;
}

export interface LegalMove {
  path: number[];
  captured: number[];
}

export interface MoveRow {
  ply: number;
  color: Color;
  path: number[];
  captured: number[];
  notation: string;
  card: VocabCard | null;
}

export interface PlayerView {
  name: string | null;
  photo: string | null;
  color: Color;
  ms: number;
  rating: number | null;
  rank: string | null;
  rank_uz?: string | null;
  is_bot?: boolean;
  bot_level?: number | null;
}

export interface MatchResult {
  outcome: "win" | "loss" | "draw" | "cancelled";
  reason: string | null;
  rated: boolean;
  rating_before: number | null;
  rating_after: number | null;
  rating_delta: number | null;
}

export interface MatchState {
  status: MatchStatus | "queued" | "none";
  id: string;
  mode: "rated" | "friendly" | "bot";
  /** 8 = Shashka (32 squares), 10 = a game of the first edition */
  size: 8 | 10;
  time_minutes: number | null;
  bot_level: number | null;
  daily: DailyUsage;
  server_time: string;
  room_code: string | null;
  my_color: Color;
  turn: Color;
  ply: number;
  board: string;
  rated: boolean;
  me: PlayerView;
  opponent: PlayerView | null;
  clock: { white_ms: number; black_ms: number; running: Color | null; increment_s: number };
  draw_offer: "me" | "opponent" | null;
  last_move: { path: number[]; captured: number[] } | null;
  moves: MoveRow[];
  moves_since: number;
  legal: LegalMove[];
  opponent_connected: boolean | null;
  settings: { vocab_card_ms: number; reconnect_seconds: number; draw_min_ply: number };
  result: MatchResult | null;
}

export interface QueuedState {
  status: "queued";
  waited_s: number;
  queue_size?: number;
  rating: number;
  minutes?: number;
  window?: number | null;
}

export type QueueResponse = MatchState | QueuedState;

export interface HistoryItem {
  id: string;
  mode: "rated" | "friendly";
  color: Color;
  outcome: "win" | "loss" | "draw";
  reason: string | null;
  moves: number;
  opponent: string | null;
  opponent_photo: string | null;
  rated: boolean;
  rating_delta: number | null;
  finished_at: string | null;
}

export interface PlayerStats {
  rating: number;
  peak_rating: number;
  rank: RankInfo;
  games: number;
  wins: number;
  losses: number;
  draws: number;
  win_rate: number;
  rated_games: number;
}

export interface MyStats extends PlayerStats {
  position: number | null;
  history: { at: string; rating: number; delta: number; outcome: string }[];
  recent: HistoryItem[];
}

export interface LeaderRow {
  position: number;
  name: string;
  photo: string | null;
  rating: number;
  rank: string;
  rank_uz?: string;
  games: number;
  wins: number;
  win_rate: number;
  period_gain: number | null;
  me: boolean;
}

export interface Leaderboard {
  items: LeaderRow[];
  total: number;
  page: number;
  page_size: number;
  period: Period;
  top_limit: number;
  me: PlayerStats & { position: number | null; name: string; photo: string | null; period_gain: number | null };
}

export interface CheckersHome {
  me: MyStats;
  open_match_id: string | null;
  leaderboard: { items: LeaderRow[]; me: Leaderboard["me"] };
  ranks: { floor: number; name: string; name_uz: string }[];
  daily: DailyUsage;
  rules: { board: string; match_minutes: number; minutes_options: number[]; bot_levels: number[]; increment_seconds: number; start_rating: number };
}

export interface Replay {
  id: string;
  mode: "rated" | "friendly";
  my_color: Color;
  result: "w" | "b" | "draw" | null;
  reason: string | null;
  rated: boolean;
  plies: number;
  size?: 8 | 10;
  time_minutes?: number | null;
  white: { name: string | null; photo: string | null; color: Color; rating_before: number | null; rating_after: number | null };
  black: { name: string | null; photo: string | null; color: Color; rating_before: number | null; rating_after: number | null };
  started_at: string | null;
  finished_at: string | null;
  moves: MoveRow[];
  boards: string[];
}

const id = (v: string) => encodeURIComponent(v);

export const getCheckersHome = async () => (await api.get<CheckersHome>(`${BASE}/home`)).data;
export const getMyStats = async () => (await api.get<MyStats>(`${BASE}/me`)).data;
export const getHistory = async (page = 1) =>
  (await api.get<{ items: HistoryItem[]; total: number; page: number; page_size: number }>(`${BASE}/me/history`, { params: { page } })).data;
export const getLeaderboard = async (period: Period, page = 1) => (await api.get<Leaderboard>(`${BASE}/leaderboard`, { params: { period, page } })).data;

export const joinQueue = async (minutes?: number) => (await api.post<QueueResponse>(`${BASE}/queue`, minutes ? { minutes } : {})).data;
export const leaveQueue = async () => (await api.delete(`${BASE}/queue`)).data;
export const createRoom = async (minutes?: number) => (await api.post<MatchState>(`${BASE}/rooms`, minutes ? { minutes } : {})).data;
export const startBotMatch = async (level: number, minutes?: number) => (await api.post<MatchState>(`${BASE}/bot`, { level, ...(minutes ? { minutes } : {}) })).data;
export const joinRoom = async (code: string) => (await api.post<MatchState>(`${BASE}/rooms/join`, { code })).data;
export const cancelRoom = async (matchId: string) => (await api.delete(`${BASE}/rooms/${id(matchId)}`)).data;
export const getCurrent = async () => (await api.get<MatchState | { status: "none" } | QueuedState>(`${BASE}/matches/current`)).data;

export const getMatch = async (matchId: string, since: number, signal?: AbortSignal) =>
  (await api.get<MatchState>(`${BASE}/matches/${id(matchId)}`, { params: { since }, signal })).data;
export const sendMove = async (matchId: string, ply: number, path: number[]) => (await api.post<MatchState>(`${BASE}/matches/${id(matchId)}/move`, { ply, path })).data;
export const resign = async (matchId: string) => (await api.post<MatchState>(`${BASE}/matches/${id(matchId)}/resign`)).data;
export const drawAction = async (matchId: string, action: "offer" | "accept" | "decline") =>
  (await api.post<MatchState>(`${BASE}/matches/${id(matchId)}/draw/${action}`)).data;
export const reportMatch = async (matchId: string, reason: "cheating" | "abuse" | "other", note?: string) =>
  (await api.post<{ status: string }>(`${BASE}/matches/${id(matchId)}/report`, { reason, ...(note ? { note } : {}) })).data;
export const getReplay = async (matchId: string) => (await api.get<Replay>(`${BASE}/matches/${id(matchId)}/replay`)).data;

/** The error code of an API failure (`{"message": "CODE: text"}` → `CODE`). */
export function checkersError(err: unknown): string {
  const data = (err as { response?: { data?: { message?: unknown } } })?.response?.data;
  return typeof data?.message === "string" ? data.message.split(":")[0] : "UNKNOWN";
}
