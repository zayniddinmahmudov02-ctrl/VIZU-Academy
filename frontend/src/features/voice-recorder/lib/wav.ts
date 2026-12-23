/** Encodes the recorded microphone samples as a 16 kHz, 16-bit mono WAV (the format the VIZU Dialog backend and every STT provider accepts). Pure functions, no browser APIs. */

export const TARGET_RATE = 16000;

/** Joins the recorded chunks into one buffer. */
export function concatChunks(chunks: Float32Array[]): Float32Array {
  let total = 0;
  for (const c of chunks) total += c.length;
  const out = new Float32Array(total);
  let at = 0;
  for (const c of chunks) {
    out.set(c, at);
    at += c.length;
  }
  return out;
}

/** Linear-interpolation resampler with a box low-pass when shrinking (good enough for speech recognition). */
export function resample(input: Float32Array, fromRate: number, toRate: number = TARGET_RATE): Float32Array {
  if (!input.length || fromRate <= 0) return new Float32Array(0);
  if (fromRate === toRate) return input;
  const ratio = fromRate / toRate;
  const length = Math.max(1, Math.floor(input.length / ratio));
  const out = new Float32Array(length);
  for (let i = 0; i < length; i++) {
    const start = i * ratio;
    if (ratio > 1) {
      const from = Math.floor(start);
      const to = Math.min(input.length, Math.max(from + 1, Math.floor(start + ratio)));
      let sum = 0;
      for (let j = from; j < to; j++) sum += input[j];
      out[i] = sum / (to - from);
    } else {
      const lo = Math.floor(start);
      const hi = Math.min(input.length - 1, lo + 1);
      const frac = start - lo;
      out[i] = input[lo] * (1 - frac) + input[hi] * frac;
    }
  }
  return out;
}

/** The WAV file bytes for `samples` (float -1..1) at `rate` Hz. */
export function encodeWav(samples: Float32Array, rate: number = TARGET_RATE): ArrayBuffer {
  const buffer = new ArrayBuffer(44 + samples.length * 2);
  const view = new DataView(buffer);
  const text = (offset: number, value: string) => {
    for (let i = 0; i < value.length; i++) view.setUint8(offset + i, value.charCodeAt(i));
  };
  text(0, "RIFF");
  view.setUint32(4, 36 + samples.length * 2, true);
  text(8, "WAVE");
  text(12, "fmt ");
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true); // PCM
  view.setUint16(22, 1, true); // mono
  view.setUint32(24, rate, true);
  view.setUint32(28, rate * 2, true);
  view.setUint16(32, 2, true);
  view.setUint16(34, 16, true);
  text(36, "data");
  view.setUint32(40, samples.length * 2, true);
  let at = 44;
  for (let i = 0; i < samples.length; i++, at += 2) {
    const s = Math.max(-1, Math.min(1, samples[i]));
    view.setInt16(at, s < 0 ? s * 0x8000 : s * 0x7fff, true);
  }
  return buffer;
}

/** Recorded chunks at the device rate -> a 16 kHz mono WAV and its duration in milliseconds. */
export function chunksToWav(chunks: Float32Array[], deviceRate: number): { wav: ArrayBuffer; durationMs: number } {
  const mono = resample(concatChunks(chunks), deviceRate, TARGET_RATE);
  return { wav: encodeWav(mono, TARGET_RATE), durationMs: Math.round((mono.length / TARGET_RATE) * 1000) };
}
