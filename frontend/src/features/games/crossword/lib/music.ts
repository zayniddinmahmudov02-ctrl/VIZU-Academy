/** Kreuzwortraetsel background music: ONE <audio> element shared by the map and every room (so "continue between rooms" is real), a playlist chosen by the
 * admin (order / random / single track, loop, volume) and a pure `nextIndex` for the track order. Nothing starts before the player's first tap / key press. */

export type MusicMode = "single" | "order" | "random";

export interface MusicTrack {
  id: string;
  title: string;
  url: string;
}

export interface MusicConfig {
  tracks: MusicTrack[];
  /** 0-100 */
  volume: number;
  loop: boolean;
  mode: MusicMode;
  continue_between_rooms: boolean;
}

/** The index of the next track, or null when the playlist ends (order without loop). `rand` is injectable for tests. */
export function nextIndex(count: number, current: number, mode: MusicMode, loop: boolean, rand: () => number = Math.random): number | null {
  if (count <= 0) return null;
  if (count === 1) return loop ? 0 : null;
  if (mode === "random") {
    let pick = Math.floor(rand() * (count - 1));
    if (pick >= current) pick += 1; // never the track that just played
    return pick;
  }
  const next = current + 1;
  if (next < count) return next;
  return loop ? 0 : null;
}

export function sameTracks(a: MusicTrack[], b: MusicTrack[]): boolean {
  return a.length === b.length && a.every((t, i) => t.id === b[i].id && t.url === b[i].url);
}

export interface MusicState {
  playing: boolean;
  title: string | null;
}

type Listener = () => void;

/** Browser-side controller. Created lazily; every method is a no-op on the server. */
class MusicPlayer {
  private el: HTMLAudioElement | null = null;
  private config: MusicConfig | null = null;
  private index = 0;
  private enabled = false;
  private state: MusicState = { playing: false, title: null };
  private listeners = new Set<Listener>();

  subscribe = (fn: Listener) => {
    this.listeners.add(fn);
    return () => this.listeners.delete(fn);
  };

  getState = (): MusicState => this.state;

  private set(next: Partial<MusicState>) {
    this.state = { ...this.state, ...next };
    this.listeners.forEach((fn) => fn());
  }

  private element(): HTMLAudioElement | null {
    if (typeof window === "undefined") return null;
    if (!this.el) {
      const el = new Audio();
      el.preload = "none";
      el.addEventListener("ended", () => this.advance());
      el.addEventListener("error", () => this.advance(true));
      el.addEventListener("playing", () => this.set({ playing: true }));
      el.addEventListener("pause", () => this.set({ playing: false }));
      this.el = el;
    }
    return this.el;
  }

  /** Use this playlist. When music is meant to continue and the same tracks are already loaded, nothing restarts. */
  configure(config: MusicConfig | null) {
    const el = this.element();
    if (!el) return;
    const keep = !!config && !!this.config && config.continue_between_rooms && this.config.continue_between_rooms && sameTracks(config.tracks, this.config.tracks);
    this.config = config;
    if (!config || config.tracks.length === 0) {
      el.pause();
      el.removeAttribute("src");
      this.set({ playing: false, title: null });
      return;
    }
    el.volume = Math.min(1, Math.max(0, config.volume / 100));
    el.loop = false; // looping is handled by the playlist (a single track loops through nextIndex)
    if (!keep) {
      this.index = config.mode === "random" ? Math.floor(Math.random() * config.tracks.length) : 0;
      this.load();
    }
    if (this.enabled) void this.play();
  }

  private load() {
    const el = this.el;
    const track = this.config?.tracks[this.index];
    if (!el || !track) return;
    el.src = track.url;
    this.set({ title: track.title });
  }

  private advance(failed = false) {
    const config = this.config;
    if (!config || !this.el) return;
    const next = nextIndex(config.tracks.length, this.index, config.mode, config.loop);
    if (next === null || (failed && config.tracks.length === 1)) {
      this.set({ playing: false });
      return;
    }
    this.index = next;
    this.load();
    if (this.enabled) void this.play();
  }

  /** Start (after the player's first interaction). Browsers that still refuse just leave the music off. */
  async play() {
    this.enabled = true;
    const el = this.el;
    if (!el || !this.config?.tracks.length) return;
    if (!el.src) this.load();
    try {
      await el.play();
    } catch {
      /* blocked or not decodable: stay silent, never an error */
    }
  }

  stop() {
    this.enabled = false;
    this.el?.pause();
  }

  setVolume(volume: number) {
    if (this.el) this.el.volume = Math.min(1, Math.max(0, volume / 100));
  }

  /** Leaving the game for good: free the element. */
  dispose() {
    this.enabled = false;
    if (this.el) {
      this.el.pause();
      this.el.removeAttribute("src");
      this.el.load();
    }
    this.config = null;
    this.set({ playing: false, title: null });
  }
}

export const musicPlayer = new MusicPlayer();
