/** Shapes of the VIZU Dialog API (backend `app/services/dialog/engine.py`). The server decides outcomes, score and completion; the client only shows them. */

export type Outcome = "ACCEPT" | "RETRY_PRONUNCIATION" | "RETRY_ANSWER" | "RETRY_AUDIO" | "ASSISTED";
export type SceneKey = "intro" | "cafe" | "supermarket" | "city" | "day";

export interface TopicCard {
  slug: string;
  level: string;
  title_de: string;
  title_uz: string;
  description_de: string | null;
  description_uz: string | null;
  scene_key: SceneKey;
  estimated_minutes: number;
  student_turns: number;
  completions: number;
  best_score: number | null;
  active: { session_id: string; percent: number } | null;
}

export interface VoiceStatus {
  server_audio: boolean;
  provider: string;
  slow: boolean;
}

export interface BotLine {
  position: number;
  speaker: "bot";
  text_de: string;
  text_uz: string;
  audio: string;
}

export interface StudentTurn {
  position: number;
  speaker: "student";
  kind: "repeat" | "answer" | string;
  instruction_uz: string;
  target_de: string | null;
  audio: string | null;
  has_hint: boolean;
}

export interface Progress {
  student_turns: number;
  turns_done: number;
  percent: number;
  retries: number;
  position: number;
}

export interface SessionHead {
  id: string;
  status: "active" | "completed" | "abandoned" | string;
  topic: { slug: string; title_de: string; title_uz: string; scene_key: SceneKey; level: string };
  progress: Progress;
  started_at: string | null;
}

export interface Report {
  completion_percent: number;
  turns_total: number;
  turns_done: number;
  correct_first_try: number;
  retries: number;
  assisted: number;
  typed: number;
  score: number;
  attempts: number;
  pronunciation: { provider_avg: number | null; word_accuracy_avg: number | null; basis: "provider" | "recognition_match" | string; phoneme_level: boolean };
  common_mistakes: { code: string; count: number; tip_de?: string; tip_uz?: string; source?: string }[];
  words_to_practise: string[];
  words_learned: { de: string; uz: string }[];
  recommendations: { de: string[]; uz: string[] };
  duration_seconds: number | null;
}

export interface SessionView {
  session: SessionHead;
  voice: VoiceStatus;
  pending_bot: BotLine[];
  student_turn: StudentTurn | null;
  report?: Report | null;
}

export interface WordFeedback {
  expected: string | null;
  heard: string | null;
  status: "ok" | "close" | "wrong" | "missing" | "extra" | string;
}

export interface Feedback {
  de: string | null;
  uz: string | null;
  corrected: string | null;
  evaluated_by: string | null;
  word_accuracy: number | null;
  pronunciation: number | null;
  basis: string | null;
  phoneme_level: boolean;
  words: WordFeedback[];
  issues: { code: string; expected?: string; heard?: string; tip_de?: string; tip_uz?: string; source?: string }[];
  pronunciation_scored: boolean;
}

export interface AnswerResult {
  outcome: Outcome;
  accepted: boolean;
  advance: boolean;
  input_mode: "voice" | "text";
  transcript: string | null;
  feedback: Feedback;
  retry: { used: number; max: number; remaining: number };
  say: string[];
  say_after?: string[];
  show: { target_de: string | null; hint_de: string | null; hint_uz: string | null } | null;
  next: { bot_turns: BotLine[]; student_turn: StudentTurn | null };
  completed: boolean;
  progress: Progress;
  report?: Report | null;
  score?: number;
  reward_vc?: number; // VIZU Coin paid for finishing the topic (first completion of a topic only)
  replayed?: boolean;
}

/** Everything the avatar scenes can show. */
export type Mood = "idle" | "speaking" | "listening" | "thinking" | "happy" | "correct" | "incorrect" | "waiting" | "completed";
