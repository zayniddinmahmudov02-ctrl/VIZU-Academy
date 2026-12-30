"use client";

import { useRef, useState } from "react";
import { Loader2, Lock, Pause, Play } from "lucide-react";

import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

import { errorCode, mediaUrl, playBookTrack } from "../services/medien-service";
import type { BookTrack } from "../types";

const clock = (ms: number | null) => (ms ? `${Math.floor(ms / 60000)}:${String(Math.floor(ms / 1000) % 60).padStart(2, "0")}` : "");

/** The audio of a book (listening CD / audio book): the track list and one player. Every track gets its own short-lived URL when it is started; after a
 * track the next one starts by itself. A locked book shows the titles only. */
export default function BookAudio({ bookId, tracks, locked }: { bookId: string; tracks: BookTrack[]; locked: boolean }) {
  const { t } = useTranslation();
  const audio = useRef<HTMLAudioElement>(null);
  const [current, setCurrent] = useState<string | null>(null);
  const [playing, setPlaying] = useState(false);
  const [loading, setLoading] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function play(track: BookTrack) {
    const el = audio.current;
    if (!el || locked) return;
    setError(null);
    if (current === track.id && el.src) {
      if (el.paused) void el.play().catch(() => undefined);
      else el.pause();
      return;
    }
    setLoading(track.id);
    try {
      const { url } = await playBookTrack(bookId, track.id);
      el.src = mediaUrl(url);
      setCurrent(track.id);
      await el.play();
    } catch (err) {
      const code = errorCode(err);
      setError(t(code && ["PURCHASE_REQUIRED", "FILE_MISSING", "NOT_FOUND"].includes(code) ? `medien.err.${code}` : "medien.err.PLAYBACK_FAILED"));
    } finally {
      setLoading(null);
    }
  }

  const next = () => {
    const i = tracks.findIndex((tr) => tr.id === current);
    if (i >= 0 && i + 1 < tracks.length) void play(tracks[i + 1]);
  };

  return (
    <section className="rounded-3xl bg-surface-card p-4 shadow-[var(--shadow-sm)] ring-1 ring-surface-border sm:p-6" data-testid="book-audio">
      <h2 className="mb-3 text-lg font-bold text-text-primary">{t("medien.audioTitle")} <span className="text-sm font-medium text-text-muted">({tracks.length})</span></h2>
      {locked && <p className="mb-3 flex items-center gap-2 text-sm text-text-muted"><Lock size={15} /> {t("medien.audioLocked")}</p>}
      <audio ref={audio} controls className={cn("mb-3 w-full", !current && "hidden")} onPlay={() => setPlaying(true)} onPause={() => setPlaying(false)} onEnded={next} data-testid="book-audio-player" />
      {error && <p role="alert" className="mb-2 text-sm text-danger">{error}</p>}
      <ol className="max-h-80 space-y-1 overflow-y-auto">
        {tracks.map((track, i) => (
          <li key={track.id}>
            <button type="button" disabled={locked} onClick={() => void play(track)} data-testid="book-audio-track"
                    className={cn("flex w-full items-center gap-3 rounded-xl px-3 py-2 text-left text-sm transition disabled:opacity-60", current === track.id ? "bg-accent-blue/10 text-text-primary" : "text-text-secondary hover:bg-surface-hover")}>
              <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-surface-hover">
                {loading === track.id ? <Loader2 size={14} className="animate-spin" /> : current === track.id && playing ? <Pause size={14} /> : <Play size={14} />}
              </span>
              <span className="min-w-0 flex-1 truncate font-medium">{i + 1}. {track.title}</span>
              <span className="shrink-0 text-xs text-text-muted">{clock(track.duration_ms)}</span>
            </button>
          </li>
        ))}
      </ol>
    </section>
  );
}
