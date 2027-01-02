import { apiErrorMessage } from "@/features/admin/services/lesson-skills-admin-service";
import { api } from "@/services/api";
import { tx } from "@/lib/i18n/tx";

const BASE = "/api/v1/admin/games/crossword";

export type SettingValue = string | number | boolean;

export interface AdminSetting {
  key: string;
  value: SettingValue;
  default: SettingValue;
  kind: "int" | "bool" | "str" | "choice";
  description: string;
  min?: number;
  max?: number;
  choices?: string[];
}

export interface AdminRoom {
  id: string;
  number: number;
  part: number;
  slug: string;
  city: string;
  title: string;
  theme: string | null;
  intro_de: string | null;
  intro_uz: string | null;
  background_key: string | null;
  background: string | null;
  music_track_id: string | null;
  unlock_after: number | null;
  status: "draft" | "published";
  is_enabled: boolean;
  published_at: string | null;
  words_active: number;
  words_total: number;
  words_needed: number;
  errors: string[];
  warnings: string[];
  publishable: boolean;
}

export interface AdminWord {
  id: string;
  room_id: string;
  position: number;
  answer: string;
  german: string;
  uz: string;
  level: string;
  kind: "noun" | "verb" | "adjective" | "phrase" | "adverb";
  clue_type: "definition" | "gap";
  clue: string | null;
  gap_sentence: string | null;
  example_de: string | null;
  example_uz: string | null;
  hint: string | null;
  audio: string | null;
  is_active: boolean;
}

export interface AdminGrid {
  rows: number;
  cols: number;
  components: number;
  cells: { row: number; col: number; letter: string }[];
  entries: { id: string; number: number; dir: "across" | "down"; row: number; col: number; length: number }[];
}

export interface AdminRoomDetail {
  room: AdminRoom;
  words: AdminWord[];
  grid: AdminGrid | null;
}

export interface AdminTrack {
  id: string;
  title: string;
  description: string | null;
  ext: string;
  mime: string;
  size_bytes: number;
  is_active: boolean;
  is_default: boolean;
  sort_order: number;
  url: string;
  created_at: string | null;
  rooms_using: number;
}

export interface AdminOverview {
  rooms: AdminRoom[];
  players: number;
  room_completions: number;
  tracks: number;
  settings: AdminSetting[];
  scenes: string[];
  parts?: { part: number; country: string; level: string; words_per_room: number }[];
  limits: { words_per_room: number; max_rooms: number };
}

export interface WordInput {
  german: string;
  uz: string;
  kind?: AdminWord["kind"];
  clue_type?: AdminWord["clue_type"];
  clue?: string | null;
  gap_sentence?: string | null;
  example_de?: string | null;
  example_uz?: string | null;
  hint?: string | null;
  is_active?: boolean;
}

export type RoomInput = Partial<Pick<AdminRoom, "city" | "title" | "theme" | "intro_de" | "intro_uz" | "background_key" | "unlock_after" | "is_enabled" | "number">> & { music_track_id?: string | null };

export const getOverview = () => api.get<AdminOverview>(`${BASE}/overview`).then((r) => r.data);
export const saveSettings = (values: Record<string, SettingValue>) => api.put<{ items: AdminSetting[] }>(`${BASE}/settings`, { values }).then((r) => r.data);
export const getRoomDetail = (id: string) => api.get<AdminRoomDetail>(`${BASE}/rooms/${id}`).then((r) => r.data);
export const createRoom = (data: RoomInput & { number: number; city: string; part?: number }) => api.post<AdminRoomDetail>(`${BASE}/rooms`, data).then((r) => r.data);
export const patchRoom = (id: string, data: RoomInput) => api.patch<AdminRoomDetail>(`${BASE}/rooms/${id}`, data).then((r) => r.data);
export const deleteRoom = (id: string) => api.delete<{ deleted: boolean }>(`${BASE}/rooms/${id}`).then((r) => r.data);
export const regenerateLayout = (id: string) => api.post<AdminRoomDetail>(`${BASE}/rooms/${id}/layout`).then((r) => r.data);
export const publishRoom = (id: string) => api.post<AdminRoomDetail>(`${BASE}/rooms/${id}/publish`).then((r) => r.data);
export const unpublishRoom = (id: string) => api.post<AdminRoomDetail>(`${BASE}/rooms/${id}/unpublish`).then((r) => r.data);
export const uploadBackground = (id: string, file: File) => {
  const form = new FormData();
  form.append("file", file);
  return api.post<AdminRoomDetail>(`${BASE}/rooms/${id}/background`, form, { headers: { "Content-Type": "multipart/form-data" } }).then((r) => r.data);
};
export const addWord = (roomId: string, data: WordInput) => api.post<AdminRoomDetail>(`${BASE}/rooms/${roomId}/words`, data).then((r) => r.data);
export const patchWord = (id: string, data: Partial<WordInput>) => api.patch<AdminRoomDetail>(`${BASE}/words/${id}`, data).then((r) => r.data);
export const deleteWord = (id: string) => api.delete<AdminRoomDetail>(`${BASE}/words/${id}`).then((r) => r.data);
export const uploadWordAudio = (id: string, file: File) => {
  const form = new FormData();
  form.append("file", file);
  return api.post<AdminRoomDetail>(`${BASE}/words/${id}/audio`, form, { headers: { "Content-Type": "multipart/form-data" } }).then((r) => r.data);
};
export const deleteWordAudio = (id: string) => api.delete<AdminRoomDetail>(`${BASE}/words/${id}/audio`).then((r) => r.data);

export const listTracks = () => api.get<{ items: AdminTrack[]; max_mb: number }>(`${BASE}/tracks`).then((r) => r.data);
export const uploadTrack = (file: File, title: string, description?: string) => {
  const form = new FormData();
  form.append("file", file);
  form.append("title", title);
  if (description) form.append("description", description);
  return api.post(`${BASE}/tracks`, form, { headers: { "Content-Type": "multipart/form-data" } }).then((r) => r.data);
};
export const replaceTrackFile = (id: string, file: File) => {
  const form = new FormData();
  form.append("file", file);
  return api.put(`${BASE}/tracks/${id}/file`, form, { headers: { "Content-Type": "multipart/form-data" } }).then((r) => r.data);
};
export const patchTrack = (id: string, data: Partial<Pick<AdminTrack, "title" | "description" | "is_active" | "is_default" | "sort_order">>) => api.patch(`${BASE}/tracks/${id}`, data).then((r) => r.data);
export const deleteTrack = (id: string) => api.delete(`${BASE}/tracks/${id}`).then((r) => r.data);
export const assignTrackToAll = (trackId: string | null) => api.post(`${BASE}/tracks/assign-all`, { track_id: trackId }).then((r) => r.data);

/** Readable German text for the server's blocker codes ("WORD_COUNT:5", "DUPLICATE_ANSWER:HAUS", ...). */
export function explainIssue(code: string): string {
  const at = code.indexOf(":");
  const name = at < 0 ? code : code.slice(0, at);
  const arg = at < 0 ? "" : code.slice(at + 1);
  const map: Record<string, string> = {
    WORD_COUNT: tx("Es sind {0} aktive Wörter – genau 6 sind nötig.", arg || "?"),
    ANSWER_FORMAT: tx("Die Lösung ist ungültig ({0}): nur Buchstaben, mindestens 2.", arg),
    DUPLICATE_ANSWER: tx("Das Wort „{0}“ kommt doppelt vor.", arg),
    CLUE_MISSING: tx("Hinweis fehlt ({0}); bei Lückensätzen muss „___“ vorkommen.", arg),
    TRANSLATION_MISSING: tx("Usbekische Übersetzung fehlt ({0}).", arg),
    EXAMPLE_MISSING: tx("Deutscher Beispielsatz fehlt ({0}).", arg),
    LEVEL_NOT_A1: tx("Wort ist nicht A1 ({0}).", arg),
    TITLE_MISSING: tx("Stadtname oder Titel fehlt."),
    BACKGROUND_MISSING: tx("Es ist kein (gültiges) Hintergrundbild gewählt."),
    LAYOUT_TOO_FEW_WORDS: tx("Für ein Gitter braucht es mindestens 2 aktive Wörter."),
    LAYOUT_NO_GRID: tx("Für diese Wörter ließ sich kein Gitter erzeugen."),
    LAYOUT_STALE: tx("Das Gitter passt nicht mehr zu den Wörtern – neu erzeugen."),
    LAYOUT_GROUPS: tx("Das Gitter besteht aus {0} getrennten Gruppen (Wörter ohne gemeinsamen Buchstaben) – spielbar, aber nicht verbunden.", arg || "mehreren"),
    ROOM_WOULD_BE_INVALID: tx("Die Stadt wäre danach nicht mehr veröffentlichbar."),
    ROOM_NOT_PUBLISHABLE: tx("Die Stadt kann noch nicht veröffentlicht werden."),
  };
  return map[name] ?? code;
}

const ERROR_TEXT: Record<string, string> = {
  get ROOM_NUMBER_TAKEN() { return tx("Diese Nummer ist schon vergeben."); },
  get ROOM_SLUG_TAKEN() { return tx("Eine Stadt mit diesem Namen gibt es schon."); },
  get ROOM_SLUG_INVALID() { return tx("Der Stadtname enthält keine gültigen Zeichen."); },
  get ROOM_LIMIT() { return tx("Die Höchstzahl an Städten ist erreicht."); },
  get ROOM_HAS_HISTORY() { return tx("Lernende haben diese Stadt schon gespielt – sie lässt sich nicht löschen. Zurückziehen genügt."); },
  get ROOM_WOULD_BE_INVALID() { return tx("Diese Änderung würde die veröffentlichte Stadt unspielbar machen. Ziehe die Stadt zuerst zurück."); },
  get ROOM_NOT_PUBLISHABLE() { return tx("Die Stadt kann noch nicht veröffentlicht werden:"); },
  get BACKGROUND_INVALID() { return tx("Ungültiges Hintergrundbild."); },
  get TRACK_NOT_FOUND() { return tx("Dieser Musiktitel existiert nicht mehr."); },
  get UNLOCK_SELF() { return tx("Eine Stadt kann sich nicht selbst freischalten."); },
  get AUDIO_INVALID() { return tx("Das ist keine gültige MP3-, M4A-, OGG- oder WAV-Datei."); },
  get AUDIO_EMPTY() { return tx("Die Datei ist leer."); },
  get AUDIO_TOO_LARGE() { return tx("Die Datei ist zu groß."); },
  get AUDIO_EXTENSION() { return tx("Die Dateiendung passt nicht zum Inhalt."); },
  get AUDIO_TYPE() { return tx("Dieser Dateityp ist nicht erlaubt."); },
  get IMAGE_INVALID() { return tx("Das ist kein gültiges Bild (PNG, JPEG oder WEBP)."); },
  get TOO_MANY_REQUESTS() { return tx("Zu viele Anfragen – bitte kurz warten."); },
};

/** Admin error text: known game codes in German (publish blockers explained), everything else through the shared helper. */
export function cwErrorMessage(err: unknown, fallback: string): string {
  const data = (err as { response?: { data?: { message?: unknown; detail?: unknown } } })?.response?.data;
  const raw = data?.message ?? data?.detail;
  if (typeof raw === "string") {
    const at = raw.indexOf(":");
    const code = (at < 0 ? raw : raw.slice(0, at)).trim();
    if (ERROR_TEXT[code]) {
      const rest = at < 0 ? [] : raw.slice(at + 1).split(",").map((s) => s.trim()).filter(Boolean);
      return rest.length ? `${ERROR_TEXT[code]} ${rest.map(explainIssue).join(" · ")}` : ERROR_TEXT[code];
    }
  }
  return apiErrorMessage(err, fallback);
}