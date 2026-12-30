// The intro's sounds: the penguin's line (a file made with the project's offline Uzbek voice, pitched up like a cartoon) and the noises
// of a hop, made here: a springy "boing" and a crunch in the snow. A browser keeps a page silent until it has been
// touched: until then the line waits and the first tap anywhere says it. The Android app needs no tap.

const VOICE_SRC = "/intro/penguin-hello-2.mp3"; // a new recording takes a new name (the CDN keeps the old one)
const MUTE_KEY = "vizu-intro-sound";

export interface IntroSound {
  /** The penguin says its line: now, or as soon as the browser allows sound. */
  say: () => void;
  jump: () => void;
  land: () => void;
  /** The speaker button: sound off, or on again with the line. */
  toggle: () => void;
  /** The site is being opened: no more talking, the last hop is still heard. Call from inside the press. */
  leave: () => void;
  close: () => void;
}

interface IntroSoundEvents {
  /** Whether sound can be heard now (allowed by the browser and not switched off). */
  onAudible: (audible: boolean) => void;
  onSpeak: (ms: number) => void;
}

const readMuted = () => {
  try {
    return localStorage.getItem(MUTE_KEY) === "off";
  } catch {
    return false;
  }
};

export function createIntroSound({ onAudible, onSpeak }: IntroSoundEvents): IntroSound {
  let ctx: AudioContext | null = null;
  try {
    ctx = new AudioContext();
  } catch {
    ctx = null; // no sound on this device: the intro works without it
  }
  let muted = readMuted();
  let voice: AudioBuffer | null = null;
  let source: AudioBufferSourceNode | null = null;
  let waiting = false;
  let left = false;
  let closed = false;

  const audible = () => !muted && ctx?.state === "running";
  const report = () => {
    if (!closed) onAudible(audible());
  };
  const hush = () => {
    source?.stop();
    source = null;
  };
  const speak = () => {
    if (!ctx || !waiting || !voice || !audible() || left || closed) return;
    waiting = false;
    hush();
    source = ctx.createBufferSource();
    source.buffer = voice;
    source.connect(ctx.destination);
    source.start();
    onSpeak(voice.duration * 1000);
  };
  const wake = () => {
    void ctx?.resume().then(() => {
      report();
      speak();
    }).catch(() => undefined);
  };

  // any tap or key lets the sound through (the intro's own two buttons see to it themselves)
  const unlock = (e: Event) => {
    if ((e.target as Element | null)?.closest?.("[data-intro-button]")) return;
    if (!muted && ctx && ctx.state !== "running") wake();
  };
  const UNLOCKERS = ["pointerup", "touchend", "keydown"] as const;
  UNLOCKERS.forEach((type) => document.addEventListener(type, unlock, true));

  if (ctx) {
    ctx.onstatechange = () => {
      report();
      speak();
    };
    fetch(VOICE_SRC)
      .then((r) => (r.ok ? r.arrayBuffer() : Promise.reject(new Error("no voice"))))
      .then((bytes) => ctx.decodeAudioData(bytes))
      .then((decoded) => {
        voice = decoded;
        speak();
      })
      .catch(() => undefined);
    if (!muted) wake();
  }
  report();

  /** A tone sliding from one pitch to another, fading out. */
  function tone(type: OscillatorType, from: number, to: number, seconds: number, loud: number) {
    if (!ctx || !audible()) return;
    const t = ctx.currentTime;
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = type;
    osc.frequency.setValueAtTime(from, t);
    osc.frequency.exponentialRampToValueAtTime(to, t + seconds * 0.7);
    gain.gain.setValueAtTime(0.0001, t);
    gain.gain.exponentialRampToValueAtTime(loud, t + 0.015);
    gain.gain.exponentialRampToValueAtTime(0.0001, t + seconds);
    osc.connect(gain).connect(ctx.destination);
    osc.start(t);
    osc.stop(t + seconds);
  }

  /** Feet in snow: noise broken into tiny grains, dying away. */
  function crunch() {
    if (!ctx || !audible()) return;
    const seconds = 0.32, grain = Math.round(ctx.sampleRate * 0.003);
    const buffer = ctx.createBuffer(1, Math.round(ctx.sampleRate * seconds), ctx.sampleRate);
    const data = buffer.getChannelData(0);
    let level = 0;
    for (let i = 0; i < data.length; i++) {
      if (i % grain === 0) level = Math.random() ** 3;
      data[i] = (Math.random() * 2 - 1) * level * Math.exp((-11 * i) / ctx.sampleRate);
    }
    const noise = ctx.createBufferSource();
    const filter = ctx.createBiquadFilter();
    const gain = ctx.createGain();
    noise.buffer = buffer;
    filter.type = "bandpass";
    filter.frequency.value = 2400;
    filter.Q.value = 0.6;
    gain.gain.value = 0.85;
    noise.connect(filter).connect(gain).connect(ctx.destination);
    noise.start();
  }

  return {
    say: () => {
      waiting = true;
      speak();
    },
    jump: () => {
      tone("sine", 250, 720, 0.24, 0.2);
      tone("triangle", 500, 1440, 0.18, 0.05);
    },
    land: () => {
      crunch();
      tone("sine", 140, 55, 0.18, 0.28); // the weight
    },
    toggle: () => {
      muted = audible();
      try {
        if (muted) localStorage.setItem(MUTE_KEY, "off");
        else localStorage.removeItem(MUTE_KEY);
      } catch {
        // storage is closed (private window): the choice lasts for this visit
      }
      if (muted) {
        waiting = false;
        hush();
        onSpeak(0); // the beak stops with the voice
      } else {
        waiting = true;
        wake();
        speak();
      }
      report();
    },
    leave: () => {
      left = true;
      waiting = false;
      hush();
      if (!muted) wake();
    },
    close: () => {
      closed = true;
      UNLOCKERS.forEach((type) => document.removeEventListener(type, unlock, true));
      hush();
      void ctx?.close().catch(() => undefined);
    },
  };
}
