/** Kreuzwortraetsel sound: ten synthesized effects (Web Audio, no files to download) and the saved on/off choices.
 * Rules: nothing plays before the player's first tap / key press (browsers refuse it and so do we); sound effects and music are switched independently and the
 * choice is remembered; every call is safe when Web Audio is missing or blocked (it silently does nothing, never throws). No imports: unit-tested with node --test. */

export type SfxName = "click" | "select" | "type" | "correct" | "wrong" | "word" | "hint" | "complete" | "unlock" | "reset";

export interface AudioPrefs {
  sfx: boolean;
  music: boolean;
}

export const DEFAULT_PREFS: AudioPrefs = { sfx: true, music: true };
export const PREFS_KEY = "vizu.crossword.audio.v1";

export function parsePrefs(raw: string | null | undefined): AudioPrefs {
  if (!raw) return { ...DEFAULT_PREFS };
  try {
    const data = JSON.parse(raw) as Partial<AudioPrefs> | null;
    return { sfx: typeof data?.sfx === "boolean" ? data.sfx : DEFAULT_PREFS.sfx, music: typeof data?.music === "boolean" ? data.music : DEFAULT_PREFS.music };
  } catch {
    return { ...DEFAULT_PREFS };
  }
}

export interface Tone {
  freq: number;
  /** seconds after the effect starts */
  at: number;
  dur: number;
  type?: OscillatorType;
  /** relative loudness 0-1 */
  gain?: number;
  /** glide to this frequency over the tone */
  to?: number;
}

const note = (semitones: number) => 440 * 2 ** ((semitones - 9) / 12); // C4 = 0

export const RECIPES: Record<SfxName, Tone[]> = {
  click: [{ freq: 520, at: 0, dur: 0.05, type: "triangle", gain: 0.5 }],
  select: [{ freq: 660, at: 0, dur: 0.06, type: "sine", gain: 0.4 }],
  type: [{ freq: 360, at: 0, dur: 0.04, type: "square", gain: 0.18 }],
  correct: [{ freq: note(7), at: 0, dur: 0.09, type: "sine", gain: 0.6 }, { freq: note(12), at: 0.08, dur: 0.14, type: "sine", gain: 0.6 }],
  wrong: [{ freq: 220, at: 0, dur: 0.22, type: "sawtooth", gain: 0.35, to: 150 }],
  word: [note(0), note(4), note(7), note(12)].map((freq, i) => ({ freq, at: i * 0.07, dur: 0.16, type: "triangle" as const, gain: 0.6 })),
  hint: [{ freq: 880, at: 0, dur: 0.1, type: "sine", gain: 0.45 }, { freq: 1175, at: 0.1, dur: 0.18, type: "sine", gain: 0.35 }],
  complete: [note(0), note(4), note(7), note(12), note(16), note(19), note(24)].map((freq, i) => ({ freq, at: i * 0.1, dur: i === 6 ? 0.6 : 0.2, type: "triangle" as const, gain: 0.65 })),
  unlock: [{ freq: note(7), at: 0, dur: 0.12, type: "sine", gain: 0.5 }, { freq: note(14), at: 0.11, dur: 0.12, type: "sine", gain: 0.5 }, { freq: note(19), at: 0.22, dur: 0.3, type: "sine", gain: 0.55 }],
  reset: [{ freq: 440, at: 0, dur: 0.18, type: "triangle", gain: 0.4, to: 220 }],
};

export const SFX_NAMES = Object.keys(RECIPES) as SfxName[];

let ctx: AudioContext | null = null;
let unlocked = false;
let prefs: AudioPrefs = { ...DEFAULT_PREFS };
let loaded = false;
const listeners = new Set<() => void>();

function storage(): Storage | null {
  try {
    return typeof window !== "undefined" ? window.localStorage : null;
  } catch {
    return null;
  }
}

function load() {
  if (loaded) return;
  loaded = true;
  prefs = parsePrefs(storage()?.getItem(PREFS_KEY));
}

export function getPrefs(): AudioPrefs {
  load();
  return prefs;
}

export function setPrefs(next: Partial<AudioPrefs>): void {
  load();
  prefs = { ...prefs, ...next };
  try {
    storage()?.setItem(PREFS_KEY, JSON.stringify(prefs));
  } catch {
    /* private mode: the choice just is not remembered */
  }
  listeners.forEach((fn) => fn());
}

export function subscribePrefs(fn: () => void): () => void {
  listeners.add(fn);
  return () => listeners.delete(fn);
}

/** True once the player touched the page: only then may sound start. */
export function audioUnlocked(): boolean {
  return unlocked;
}

/** Call from a real tap / key press handler (also resumes a suspended context). Returns whether sound is possible. */
export function unlockAudio(): boolean {
  unlocked = true;
  try {
    if (!ctx) {
      const Ctor = typeof window !== "undefined" ? (window.AudioContext ?? (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext) : undefined;
      if (!Ctor) return false;
      ctx = new Ctor();
    }
    if (ctx.state === "suspended") void ctx.resume().catch(() => undefined);
    return true;
  } catch {
    return false;
  }
}

/** Play one effect at `volume` (0-100, the admin's sound-effect volume). Does nothing when sound effects are off or the player has not interacted yet. */
export function playSfx(name: SfxName, volume = 70): void {
  load();
  if (!prefs.sfx || !unlocked || volume <= 0) return;
  if (!ctx && !unlockAudio()) return;
  const audio = ctx;
  if (!audio || audio.state === "closed") return;
  try {
    const master = audio.createGain();
    master.gain.value = Math.min(1, Math.max(0, volume / 100)) * 0.5;
    master.connect(audio.destination);
    const now = audio.currentTime;
    for (const tone of RECIPES[name]) {
      const osc = audio.createOscillator();
      const env = audio.createGain();
      osc.type = tone.type ?? "sine";
      const start = now + tone.at;
      osc.frequency.setValueAtTime(tone.freq, start);
      if (tone.to) osc.frequency.exponentialRampToValueAtTime(tone.to, start + tone.dur);
      env.gain.setValueAtTime(0.0001, start);
      env.gain.exponentialRampToValueAtTime(Math.max(0.0002, tone.gain ?? 0.5), start + 0.012);
      env.gain.exponentialRampToValueAtTime(0.0001, start + tone.dur);
      osc.connect(env).connect(master);
      osc.start(start);
      osc.stop(start + tone.dur + 0.03);
    }
  } catch {
    /* an audio hiccup must never break the game */
  }
}
