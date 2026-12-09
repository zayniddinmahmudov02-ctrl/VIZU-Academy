"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import type { Clip } from "@/features/dialog/lib/flow";
import { fetchBotAudio } from "@/features/dialog/services/dialog-service";

export type VoiceMode = "server" | "browser" | "silent";

/** How long a line stays on screen when nothing can be spoken (sound off or no voice at all). */
export function readingTimeMs(text: string): number {
  return Math.min(9000, Math.max(1400, text.length * 60));
}

function pickGermanVoice(): SpeechSynthesisVoice | null {
  if (typeof window === "undefined" || !("speechSynthesis" in window)) return null;
  const voices = window.speechSynthesis.getVoices();
  return voices.find((v) => v.lang.toLowerCase().startsWith("de-de")) ?? voices.find((v) => v.lang.toLowerCase().startsWith("de")) ?? null;
}

/** Plays VIZU-Bot's lines one after another and resolves when the LAST one has ended (the room then opens the microphone).
 * Order of voices: the server voice (`/audio/{key}`, cached on the server) -> the browser's German voice -> silent (the text is shown for a reading time). */
export function useBotVoice(serverAudio: boolean, sound: boolean) {
  const [speaking, setSpeaking] = useState(false);
  const [mode, setMode] = useState<VoiceMode>(serverAudio ? "server" : "browser");
  const generation = useRef(0);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const urls = useRef(new Map<string, string>());
  const failures = useRef(0);
  const wake = useRef<(() => void) | null>(null);

  const releaseAudio = useCallback(() => {
    const a = audioRef.current;
    audioRef.current = null;
    if (a) {
      a.onended = null;
      a.onerror = null;
      a.pause();
    }
    if (typeof window !== "undefined" && "speechSynthesis" in window) window.speechSynthesis.cancel();
    const resolve = wake.current;
    wake.current = null;
    resolve?.();
  }, []);

  /** Stops whatever is playing; the running `speak()` resolves with `false`. */
  const cancel = useCallback(() => {
    generation.current += 1;
    releaseAudio();
    setSpeaking(false);
  }, [releaseAudio]);

  const waitFor = useCallback(
    (ms: number, gen: number) =>
      new Promise<void>((resolve) => {
        const timer = window.setTimeout(() => {
          wake.current = null;
          resolve();
        }, ms);
        wake.current = () => {
          window.clearTimeout(timer);
          resolve();
        };
        if (gen !== generation.current) wake.current();
      }),
    [],
  );

  const playUrl = useCallback(
    (url: string, gen: number) =>
      new Promise<boolean>((resolve) => {
        const audio = new Audio(url);
        audioRef.current = audio;
        let settled = false;
        const done = (ok: boolean) => {
          if (settled) return;
          settled = true;
          if (audioRef.current === audio) audioRef.current = null;
          wake.current = null;
          resolve(ok);
        };
        audio.onended = () => done(true);
        audio.onerror = () => done(false);
        wake.current = () => done(gen !== generation.current ? true : false);
        audio.play().catch(() => done(false));
      }),
    [],
  );

  const speakBrowser = useCallback(
    (text: string, gen: number) =>
      new Promise<boolean>((resolve) => {
        if (typeof window === "undefined" || !("speechSynthesis" in window) || !text) {
          resolve(false);
          return;
        }
        const synth = window.speechSynthesis;
        const utter = new SpeechSynthesisUtterance(text);
        utter.lang = "de-DE";
        utter.rate = 0.85;
        const voice = pickGermanVoice();
        if (voice) utter.voice = voice;
        let settled = false;
        const timer = window.setTimeout(() => done(false), text.length * 140 + 4000);
        const done = (ok: boolean) => {
          if (settled) return;
          settled = true;
          window.clearTimeout(timer);
          wake.current = null;
          resolve(ok);
        };
        utter.onend = () => done(true);
        utter.onerror = () => done(false);
        wake.current = () => done(gen !== generation.current);
        synth.cancel();
        synth.speak(utter);
      }),
    [],
  );

  const blobUrl = useCallback(
    async (sessionId: string, key: string): Promise<string> => {
      const id = `${sessionId}:${key}`;
      const known = urls.current.get(id);
      if (known) return known;
      const blob = await fetchBotAudio(sessionId, key);
      const url = URL.createObjectURL(blob);
      urls.current.set(id, url);
      return url;
    },
    [],
  );

  /** Warms the audio of the lines that will be spoken next (errors are ignored: the line is then spoken by the browser). */
  const prefetch = useCallback(
    (sessionId: string, keys: string[]) => {
      if (!serverAudio || !sound) return;
      for (const key of keys.slice(0, 4)) void blobUrl(sessionId, key).catch(() => undefined);
    },
    [blobUrl, serverAudio, sound],
  );

  /** Speaks the clips in order. Resolves `true` when all were spoken, `false` when cancelled meanwhile. */
  const speak = useCallback(
    async (sessionId: string, clips: Clip[], onClip?: (clip: Clip, index: number) => void): Promise<boolean> => {
      releaseAudio();
      generation.current += 1;
      const gen = generation.current;
      setSpeaking(true);
      try {
        for (const [index, clip] of clips.entries()) {
          if (gen !== generation.current) return false;
          onClip?.(clip, index);
          if (!sound) {
            setMode("silent");
            await waitFor(readingTimeMs(clip.text), gen);
            continue;
          }
          let spoken = false;
          if (serverAudio && failures.current < 2 && clip.key) {
            try {
              const url = await blobUrl(sessionId, clip.key);
              if (gen !== generation.current) return false;
              setMode("server");
              spoken = await playUrl(url, gen);
              failures.current = spoken ? 0 : failures.current + 1;
            } catch {
              failures.current += 1;
            }
          }
          if (gen !== generation.current) return false;
          if (!spoken) {
            setMode("browser");
            spoken = await speakBrowser(clip.text, gen);
          }
          if (gen !== generation.current) return false;
          if (!spoken) {
            setMode("silent");
            await waitFor(readingTimeMs(clip.text), gen);
          }
        }
        return gen === generation.current;
      } finally {
        if (gen === generation.current) setSpeaking(false);
      }
    },
    [blobUrl, playUrl, releaseAudio, serverAudio, sound, speakBrowser, waitFor],
  );

  useEffect(() => {
    const cache = urls.current;
    return () => {
      generation.current += 1;
      releaseAudio();
      cache.forEach((u) => URL.revokeObjectURL(u));
      cache.clear();
    };
  }, [releaseAudio]);

  return { speaking, mode, speak, cancel, prefetch };
}
