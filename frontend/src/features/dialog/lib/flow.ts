/** Deterministic phases of a VIZU Dialog room. The client never decides progress or completion: it only maps what the server returned to what is shown / spoken next. */
import type { AnswerResult, Mood, Outcome } from "./types";

export type Phase =
  | "loading" // fetching the session
  | "intro" // microphone explanation, nothing recorded yet
  | "bot_speaking" // VIZU-Bot talks (audio playing)
  | "ready" // the student's turn without a running recording (manual mic button / typed answer)
  | "listening" // recording
  | "processing" // uploaded, waiting for the server
  | "accepted" // the answer was accepted (short praise)
  | "retry" // VIZU-Bot asks to repeat
  | "completed" // report
  | "error";

export type MicState = "unknown" | "granted" | "denied" | "unsupported";

/** The local phrases VIZU-Bot may say when the server voice is unavailable (the same texts as the backend `PHRASES`, used only for the browser-voice fallback). */
export const PHRASE_TEXT: Record<string, { de: string; uz: string }> = {
  retry: { de: "Bitte wiederhole den Satz.", uz: "Iltimos, jumlani takrorlang." },
  listen: { de: "Hör gut zu.", uz: "Yaxshilab quloq soling." },
  try_again: { de: "Versuch es noch einmal.", uz: "Yana bir bor urinib koʻring." },
  good: { de: "Sehr gut!", uz: "Juda yaxshi!" },
  correct: { de: "Das ist richtig!", uz: "Bu toʻgʻri!" },
  great: { de: "Prima! Weiter geht's!", uz: "Zoʻr! Davom etamiz!" },
  speak_again: { de: "Bitte sprich noch einmal. Ich habe dich nicht gut verstanden.", uz: "Iltimos, yana gapiring. Sizni yaxshi tushunmadim." },
  answer_again: { de: "Antworte bitte noch einmal.", uz: "Iltimos, yana bir bor javob bering." },
  no_problem: { de: "Kein Problem. Machen wir weiter.", uz: "Hechqisi yoʻq. Davom etamiz." },
  done: { de: "Super! Du hast den Dialog geschafft!", uz: "Ajoyib! Siz dialogni tugatdingiz!" },
};

/** One thing VIZU-Bot says: `key` is fetched from the server voice (`/audio/{key}`), `text` is what the browser voice speaks if that fails. */
export interface Clip {
  key: string;
  text: string;
  uz?: string;
}

export function isRetry(outcome: Outcome): boolean {
  return outcome === "RETRY_PRONUNCIATION" || outcome === "RETRY_ANSWER" || outcome === "RETRY_AUDIO";
}

/** Text of a server audio key (`phrase-x`, `target-N`, `turn-N`) for the browser-voice fallback. */
export function clipText(key: string, result: Pick<AnswerResult, "show" | "next">): { text: string; uz?: string } {
  if (key.startsWith("phrase-")) {
    const phrase = PHRASE_TEXT[key.slice(7)];
    return phrase ? { text: phrase.de, uz: phrase.uz } : { text: "" };
  }
  if (key.startsWith("target-")) return { text: result.show?.target_de ?? "" };
  const bot = result.next.bot_turns.find((b) => b.audio === key);
  return bot ? { text: bot.text_de, uz: bot.text_uz } : { text: "" };
}

/** What VIZU-Bot says after an answer, in order: the reaction (`say`), then — when the turn is finished — the next bot lines, then the closing phrase of a completed dialogue.
 * A retry only says the reaction; the same student turn then goes on. */
export function clipsAfterAnswer(result: AnswerResult): Clip[] {
  const clips: Clip[] = result.say.map((key) => ({ key, ...clipText(key, result) }));
  if (result.advance) {
    for (const bot of result.next.bot_turns) clips.push({ key: bot.audio, text: bot.text_de, uz: bot.text_uz });
  }
  for (const key of result.say_after ?? []) clips.push({ key, ...clipText(key, result) });
  return clips.filter((c) => c.text || c.key);
}

/** The phase shown while the reaction is spoken. */
export function phaseAfterAnswer(result: AnswerResult): Phase {
  // a finished dialogue keeps the scene (praise + closing phrase are spoken) and only then switches to the report
  if (result.outcome === "ACCEPT") return "accepted";
  if (result.outcome === "ASSISTED") return "accepted";
  return "retry";
}

/** Where the room goes once every queued clip was spoken. */
export function phaseAfterSpeech(opts: { completed: boolean; hasStudentTurn: boolean; mic: MicState; typedMode: boolean }): Phase {
  if (opts.completed) return "completed";
  if (!opts.hasStudentTurn) return "ready";
  // the microphone starts by itself only when the permission was granted and the student did not switch to typing
  if (opts.mic === "granted" && !opts.typedMode) return "listening";
  return "ready";
}

/** Avatar animation state of VIZU-Bot / the student for the current phase. */
export function moods(phase: Phase, outcome: Outcome | null): { bot: Mood; student: Mood } {
  switch (phase) {
    case "bot_speaking":
      return { bot: "speaking", student: "waiting" };
    case "listening":
      return { bot: "listening", student: "speaking" };
    case "processing":
      return { bot: "thinking", student: "waiting" };
    case "accepted":
      return { bot: outcome === "ASSISTED" ? "idle" : "correct", student: outcome === "ASSISTED" ? "idle" : "happy" };
    case "retry":
      return { bot: "incorrect", student: "waiting" };
    case "completed":
      return { bot: "completed", student: "happy" };
    case "ready":
      return { bot: "waiting", student: "idle" };
    default:
      return { bot: "idle", student: "idle" };
  }
}

/** A fresh idempotency key for one answer (the same key is re-sent when the upload is repeated after a network error). */
export function newRequestId(): string {
  const c = globalThis.crypto as Crypto | undefined;
  if (c && typeof c.randomUUID === "function") return c.randomUUID();
  return `r${Date.now().toString(36)}${Math.random().toString(36).slice(2, 12)}`;
}
