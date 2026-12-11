"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Headphones, Play } from "lucide-react";

import { API_URL } from "@/constants/api";
import { useTranslation } from "@/lib/i18n/use-translation";

const SAVE_EVERY_MS = 2000;

function clock(ms: number): string {
  const s = Math.round(ms / 1000);
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}

interface Props {
  /** signed stream URL of the section's ONE audio (from the exam paper) */
  url: string;
  durationMs: number | null;
  /** where the playing position is kept while the page is open (a reload continues there, it does not start over) */
  storageKey: string;
  /** Goethe A2 Mock: the audio plays ONCE with the exam clock — no controls, no pause, no seeking; `elapsedSeconds` = how long the section has run (server clock) */
  once?: boolean;
  elapsedSeconds?: number;
}

/** The single audio of a shared-audio Hören section (Modelltest 1): one player for ALL Teile, docked on screen by the exam section, so scrolling from
 * Teil to Teil never touches it — no remount, no restart. The position is remembered for this browser tab, so a reload continues near where the audio was.
 * It never starts by itself; the audio length has nothing to do with the exam time (that is the section timer at the top).
 * With `once` (Goethe A2) it is the exam audio instead: it starts at once, follows the server's section clock and has no controls. */
export default function SharedAudioPlayer({ url, durationMs, storageKey, once = false, elapsedSeconds = 0 }: Props) {
  const { t } = useTranslation();
  const ref = useRef<HTMLAudioElement>(null);
  const lastSaved = useRef(0);
  const src = /^https?:\/\//i.test(url) ? url : `${API_URL.replace(/\/$/, "")}${url}`;

  const save = useCallback(() => {
    const audio = ref.current;
    if (!audio || once) return;
    try {
      window.sessionStorage.setItem(storageKey, String(audio.ended ? 0 : audio.currentTime));
    } catch {
      /* storage may be blocked: the audio simply starts at the beginning after a reload */
    }
  }, [storageKey, once]);

  useEffect(() => {
    const onHide = () => save();
    document.addEventListener("visibilitychange", onHide);
    window.addEventListener("pagehide", onHide);
    return () => {
      document.removeEventListener("visibilitychange", onHide);
      window.removeEventListener("pagehide", onHide);
      save();
    };
  }, [save]);

  function restore() {
    const audio = ref.current;
    if (!audio || once) return;
    try {
      const saved = Number(window.sessionStorage.getItem(storageKey));
      if (Number.isFinite(saved) && saved > 1 && (!Number.isFinite(audio.duration) || saved < audio.duration - 1)) audio.currentTime = saved;
    } catch {
      /* nothing saved */
    }
  }

  if (once) return <OnceAudio src={src} durationMs={durationMs} elapsedSeconds={elapsedSeconds} />;

  return (
    <div className="w-full rounded-xl bg-surface-card/95 px-3 py-2 shadow-[var(--shadow-md)] ring-1 ring-surface-border backdrop-blur" data-testid="shared-audio-box">
      <div className="mb-1 flex flex-wrap items-center justify-between gap-x-3 text-xs font-bold uppercase tracking-wide text-text-muted">
        <span className="flex items-center gap-1.5"><Headphones size={14} className="text-purple-500" /> {t("multilevelExam.sharedAudioTitle")}</span>
        {durationMs ? <span className="font-semibold normal-case" data-testid="shared-audio-length">{t("multilevelExam.sharedAudioLength", { time: clock(durationMs) })}</span> : null}
      </div>
      <audio ref={ref} key={src} controls preload="auto" controlsList="nodownload noplaybackrate" src={src} className="w-full" data-testid="shared-audio"
             onLoadedMetadata={restore} onPause={save} onEnded={save}
             onTimeUpdate={() => {
               const now = Date.now();
               if (now - lastSaved.current >= SAVE_EVERY_MS) {
                 lastSaved.current = now;
                 save();
               }
             }}>
        <track kind="captions" />
      </audio>
      <p className="mt-1 text-[11px] text-text-muted">{t("multilevelExam.sharedAudioNote")}</p>
    </div>
  );
}

/** The exam audio of Goethe A2: it starts by itself (a phone may ask for one tap), runs on the section clock — pausing or reloading cannot give extra time —
 * and cannot be sought or replayed. The server only streams it while the student's own Hören section is open. */
function OnceAudio({ src, durationMs, elapsedSeconds }: { src: string; durationMs: number | null; elapsedSeconds: number }) {
  const { t } = useTranslation();
  const ref = useRef<HTMLAudioElement>(null);
  const loadedAt = useRef(0);
  const [state, setState] = useState<"loading" | "playing" | "tap" | "ended">("loading");
  const [position, setPosition] = useState(0);

  // seconds the section has run now: the server's value at load + the time since
  const expected = useCallback(() => elapsedSeconds + (Date.now() - loadedAt.current) / 1000, [elapsedSeconds]);

  const begin = useCallback(async () => {
    const audio = ref.current;
    if (!audio) return;
    const at = expected();
    if (Number.isFinite(audio.duration) && at >= audio.duration - 0.5) {
      setState("ended");
      return;
    }
    audio.currentTime = Math.max(0, at);
    try {
      await audio.play();
      setState("playing");
    } catch {
      setState("tap"); // the browser wants a tap before it plays sound
    }
  }, [expected]);

  useEffect(() => {
    loadedAt.current = Date.now();
  }, [src, elapsedSeconds]);

  return (
    <div className="w-full rounded-xl bg-surface-card/95 px-3 py-2 shadow-[var(--shadow-md)] ring-1 ring-surface-border backdrop-blur" data-testid="shared-audio-box" data-once="1" data-state={state}>
      <div className="mb-1 flex flex-wrap items-center justify-between gap-x-3 text-xs font-bold uppercase tracking-wide text-text-muted">
        <span className="flex items-center gap-1.5"><Headphones size={14} className="text-purple-500" /> {t("goetheA2.audioTitle")}</span>
        {durationMs ? <span className="font-semibold normal-case" data-testid="shared-audio-length">{clock(position * 1000)} / {clock(durationMs)}</span> : null}
      </div>
      {/* no controls: the exam audio cannot be paused, sought or replayed */}
      <audio ref={ref} key={src} preload="auto" playsInline src={src} className="hidden" data-testid="shared-audio"
             onLoadedMetadata={() => void begin()}
             onTimeUpdate={(e) => {
               const audio = e.currentTarget;
               setPosition(audio.currentTime);
               // a seek (developer tools, a media key) snaps back to the exam clock
               if (!audio.paused && Math.abs(audio.currentTime - expected()) > 3 && audio.currentTime < (audio.duration || Infinity) - 1) audio.currentTime = Math.max(0, expected());
             }}
             onPause={(e) => {
               const audio = e.currentTarget;
               if (audio.ended) return;
               setState("tap"); // paused from outside (call, lock screen): continue on the exam clock, the pause is lost
             }}
             onEnded={() => setState("ended")}>
        <track kind="captions" />
      </audio>
      <div className="h-1.5 w-full overflow-hidden rounded-full bg-surface-hover" aria-hidden="true">
        <div className="h-full bg-purple-500 transition-[width]" style={{ width: durationMs ? `${Math.min(100, (position * 1000 * 100) / durationMs)}%` : "0%" }} />
      </div>
      {state === "tap" && (
        <button type="button" onClick={() => void begin()} data-testid="shared-audio-start"
          className="mt-2 flex w-full items-center justify-center gap-2 rounded-xl bg-accent-blue px-4 py-2.5 text-sm font-bold text-white">
          <Play size={16} /> {t("goetheA2.audioContinue")}
        </button>
      )}
      <p className="mt-1 text-[11px] text-text-muted" data-testid="shared-audio-note">{state === "ended" ? t("goetheA2.audioEnded") : t("goetheA2.audioNote")}</p>
    </div>
  );
}
