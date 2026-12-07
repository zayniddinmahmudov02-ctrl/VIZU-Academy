"use client";

import { useCallback, useEffect, useRef, useSyncExternalStore } from "react";

import { musicPlayer, type MusicConfig } from "@/features/games/crossword/lib/music";
import { audioUnlocked, DEFAULT_PREFS, getPrefs, playSfx, setPrefs, subscribePrefs, unlockAudio, type SfxName } from "@/features/games/crossword/lib/sound";

let mounted = 0;

/** Sound for the map and the rooms: effects (admin volume), the shared music player and the player's two independent switches.
 * Nothing plays before the first tap / key press anywhere on the page; leaving the game stops the music (moving between its pages does not). */
export function useCrosswordSound(music: MusicConfig | null | undefined, sfxVolume: number) {
  const prefs = useSyncExternalStore(subscribePrefs, getPrefs, () => DEFAULT_PREFS);
  const musicOn = useRef(prefs.music);

  useEffect(() => {
    musicOn.current = prefs.music;
    if (!prefs.music) musicPlayer.stop();
    else if (audioUnlocked()) void musicPlayer.play();
  }, [prefs.music]);

  useEffect(() => {
    mounted += 1;
    const unlock = () => {
      unlockAudio();
      if (musicOn.current) void musicPlayer.play();
    };
    window.addEventListener("pointerdown", unlock, { once: true });
    window.addEventListener("keydown", unlock, { once: true });
    return () => {
      window.removeEventListener("pointerdown", unlock);
      window.removeEventListener("keydown", unlock);
      mounted -= 1;
      window.setTimeout(() => {
        if (mounted === 0) musicPlayer.stop();
      }, 400);
    };
  }, []);

  useEffect(() => {
    musicPlayer.configure(music ?? null);
    if (music) musicPlayer.setVolume(music.volume);
  }, [music]);

  const play = useCallback((name: SfxName) => playSfx(name, sfxVolume), [sfxVolume]);
  const toggleSfx = useCallback(() => {
    unlockAudio();
    setPrefs({ sfx: !getPrefs().sfx });
  }, []);
  const toggleMusic = useCallback(() => {
    unlockAudio();
    setPrefs({ music: !getPrefs().music });
  }, []);
  return { prefs, play, toggleSfx, toggleMusic };
}
