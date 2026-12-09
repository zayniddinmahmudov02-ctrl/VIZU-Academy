/** Voice-activity detector for one answer: tells the recorder when the student has finished speaking, so nobody has to press "stop".
 * Pure: it is fed the loudness (RMS, 0..1) of consecutive audio blocks together with a clock value in milliseconds. */

export interface VadOptions {
  /** RMS above this counts as speech (calibrated against the noise floor of the first blocks). */
  speechRms: number;
  /** Silence after speech that ends the answer. */
  endSilenceMs: number;
  /** No speech at all within this time -> give up (the student probably did not speak). */
  noSpeechMs: number;
  /** Hard limit of one recording (the backend accepts at most 30 s). */
  maxMs: number;
  /** Speech shorter than this is treated as a click / cough, not an answer. */
  minSpeechMs: number;
}

export const DEFAULT_VAD: VadOptions = { speechRms: 0.015, endSilenceMs: 1400, noSpeechMs: 7000, maxMs: 28000, minSpeechMs: 250 };

export type VadVerdict = "wait" | "speech" | "end" | "no_speech" | "max";

export class VoiceActivity {
  private readonly opt: VadOptions;
  private startedAt: number | null = null;
  private speechMs = 0;
  private lastSpeechAt: number | null = null;
  private lastTick: number | null = null;
  private floor = 0;
  private calibrated = 0;
  private done: VadVerdict | null = null;

  constructor(options: Partial<VadOptions> = {}) {
    this.opt = { ...DEFAULT_VAD, ...options };
  }

  /** Threshold in use: the configured level, raised when the room is noisy. */
  get threshold(): number {
    return Math.max(this.opt.speechRms, this.floor * 3);
  }

  get heardSpeech(): boolean {
    return this.speechMs >= this.opt.minSpeechMs;
  }

  push(rms: number, nowMs: number): VadVerdict {
    if (this.done) return this.done;
    if (this.startedAt === null) this.startedAt = nowMs;
    const dt = this.lastTick === null ? 0 : Math.max(0, nowMs - this.lastTick);
    this.lastTick = nowMs;
    const elapsed = nowMs - this.startedAt;

    // the first ~300 ms (before any speech) measure the noise floor
    if (this.lastSpeechAt === null && elapsed < 300) {
      this.floor = (this.floor * this.calibrated + rms) / (this.calibrated + 1);
      this.calibrated += 1;
    }
    if (rms >= this.threshold) {
      this.speechMs += dt;
      this.lastSpeechAt = nowMs;
    }
    if (elapsed >= this.opt.maxMs) return (this.done = "max");
    if (this.heardSpeech && this.lastSpeechAt !== null && nowMs - this.lastSpeechAt >= this.opt.endSilenceMs) return (this.done = "end");
    if (!this.heardSpeech && elapsed >= this.opt.noSpeechMs) return (this.done = "no_speech");
    return this.heardSpeech ? "speech" : "wait";
  }
}

/** RMS loudness of one audio block. */
export function rmsOf(block: Float32Array): number {
  if (!block.length) return 0;
  let sum = 0;
  for (let i = 0; i < block.length; i++) sum += block[i] * block[i];
  return Math.sqrt(sum / block.length);
}
