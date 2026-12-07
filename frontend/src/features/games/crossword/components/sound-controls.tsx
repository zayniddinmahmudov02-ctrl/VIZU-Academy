"use client";

import { Music, Volume2, VolumeX } from "lucide-react";

import type { AudioPrefs } from "@/features/games/crossword/lib/sound";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

/** The player's two independent switches: sound effects and background music (both remembered on this device). */
export default function SoundControls({ prefs, onToggleSfx, onToggleMusic, musicAvailable = true }: {
  prefs: AudioPrefs;
  onToggleSfx: () => void;
  onToggleMusic: () => void;
  musicAvailable?: boolean;
}) {
  const { t } = useTranslation();
  const btn = "relative grid h-10 w-10 place-items-center rounded-xl ring-1 transition";
  return (
    <div className="flex items-center gap-1.5" data-testid="cw-sound-controls">
      <button type="button" onClick={onToggleSfx} aria-pressed={prefs.sfx} data-testid="cw-toggle-sfx"
              aria-label={prefs.sfx ? t("games.cwSfxOff") : t("games.cwSfxOn")} title={prefs.sfx ? t("games.cwSfxOff") : t("games.cwSfxOn")}
              className={cn(btn, prefs.sfx ? "bg-[var(--bt-gold)]/15 text-[var(--bt-gold)] ring-[var(--bt-gold)]/40" : "bg-white/5 text-white/55 ring-white/15")}>
        {prefs.sfx ? <Volume2 size={18} aria-hidden="true" /> : <VolumeX size={18} aria-hidden="true" />}
      </button>
      {musicAvailable && (
        <button type="button" onClick={onToggleMusic} aria-pressed={prefs.music} data-testid="cw-toggle-music"
                aria-label={prefs.music ? t("games.cwMusicOff") : t("games.cwMusicOn")} title={prefs.music ? t("games.cwMusicOff") : t("games.cwMusicOn")}
                className={cn(btn, prefs.music ? "bg-[var(--bt-gold)]/15 text-[var(--bt-gold)] ring-[var(--bt-gold)]/40" : "bg-white/5 text-white/55 ring-white/15")}>
          <Music size={18} aria-hidden="true" />
          {!prefs.music && <span aria-hidden="true" className="absolute h-0.5 w-6 rotate-45 rounded bg-white/70" />}
        </button>
      )}
    </div>
  );
}
