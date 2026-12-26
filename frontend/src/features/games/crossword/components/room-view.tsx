"use client";

import { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery } from "@tanstack/react-query";
import { ArrowLeft, BookOpen, Lock, Play } from "lucide-react";

import { GlassPanel } from "@/features/battle/components/battle-ui";
import RoomPlay from "@/features/games/crossword/components/room-play";
import SoundControls from "@/features/games/crossword/components/sound-controls";
import { useCrosswordSound } from "@/features/games/crossword/hooks/use-crossword-sound";
import { errorCode, getReview, getRoom, restartRoom, startRoom, type StartResponse } from "@/features/games/crossword/services/crossword-service";
import { useTranslation } from "@/lib/i18n/use-translation";

import "@/features/games/crossword/crossword.css";

/** A room: first the city intro (nothing is created by merely opening it), then the running crossword. */
export default function RoomView({ number }: { number: number }) {
  const { t, language } = useTranslation();
  const [session, setSession] = useState<StartResponse | null>(null);
  const [showReview, setShowReview] = useState(false);

  const room = useQuery({ queryKey: ["crossword-room", number], queryFn: () => getRoom(number), retry: false, staleTime: 15_000 });
  const start = useMutation({ mutationFn: () => startRoom(number), onSuccess: setSession });
  const restart = useMutation({ mutationFn: () => restartRoom(number), onSuccess: setSession });
  const info = room.data?.room;
  const review = useQuery({ queryKey: ["crossword-review", number], queryFn: () => getReview(number), enabled: showReview && info?.state === "completed", retry: false });

  const sound = useCrosswordSound(session?.music ?? room.data?.music, session?.settings.sfx_volume ?? room.data?.settings.sfx_volume ?? 70);

  if (room.isLoading) return <p className="py-16 text-center text-white/70" data-testid="cw-loading">{t("games.loading")}</p>;
  if (room.isError || !info || !room.data) {
    const code = errorCode(room.error);
    const locked = code === "ROOM_LOCKED";
    return (
      <GlassPanel strong className="mx-auto max-w-md space-y-3 p-6 text-center" data-testid={locked ? "cw-locked" : "cw-error"}>
        {locked && <Lock className="mx-auto text-[var(--bt-gold)]" size={32} aria-hidden="true" />}
        <p className="font-bold">{locked ? t("games.cwLockedBody") : code === "GAME_DISABLED" ? t("games.cwErr_GAME_DISABLED") : t("games.loadError")}</p>
        <Link href="/spiele/kreuzwortraetsel" prefetch={false} className="bt-btn-start inline-flex h-11 items-center justify-center gap-2 rounded-xl px-5 text-sm font-black uppercase">
          <ArrowLeft size={16} aria-hidden="true" /> {t("games.cwBackToMap")}
        </Link>
      </GlassPanel>
    );
  }

  if (session) {
    return <RoomPlay key={session.attempt.id} data={session} sound={sound} onRestart={() => restart.mutate()} restarting={restart.isPending} />;
  }

  const intro = (language === "uz" ? info.intro_uz : info.intro_de) || info.intro_de || info.intro_uz;
  const s = room.data.settings;
  return (
    <div className="mx-auto max-w-3xl space-y-4" data-testid="cw-room-intro" data-room={info.number}>
      <div className="flex items-center gap-3">
        <Link href="/spiele/kreuzwortraetsel" prefetch={false} data-testid="cw-back-map"
              className="inline-flex h-10 items-center gap-1.5 rounded-xl bg-white/10 px-3 text-sm font-bold ring-1 ring-white/20 hover:bg-white/15">
          <ArrowLeft size={16} aria-hidden="true" /> {t("games.cwBackToMap")}
        </Link>
        <span className="flex-1" />
        <SoundControls prefs={sound.prefs} onToggleSfx={sound.toggleSfx} onToggleMusic={sound.toggleMusic} musicAvailable={(room.data.music.tracks.length ?? 0) > 0} />
      </div>

      <div className="cw-scene bt-on-color flex min-h-[22rem] flex-col justify-end p-5 sm:min-h-[26rem] sm:p-8">
        {/* eslint-disable-next-line @next/next/no-img-element -- admin uploads and SVG scenes: decoration, served as is */}
        {info.background && <img src={info.background} alt="" className="cw-scene-img" fetchPriority="high" decoding="async" data-testid="cw-scene" />}
        <p className="text-xs font-black uppercase tracking-[0.2em] text-[var(--bt-gold)]">{t("games.cwRoomNo", { n: info.index, total: info.part_total })}</p>
        <h1 className="bt-display text-4xl sm:text-6xl" data-testid="cw-room-title">{info.city}</h1>
        <p className="text-sm font-bold text-white/85">{info.title}{info.theme ? ` · ${info.theme}` : ""}</p>
        {intro && <p className="mt-3 max-w-xl text-sm leading-relaxed text-white/90 sm:text-base" data-testid="cw-intro">{intro}</p>}
      </div>

      <GlassPanel strong className="space-y-3 p-4 sm:p-5">
        <ul className="grid gap-1 text-sm text-white/85 sm:grid-cols-2" data-testid="cw-rules">
          <li>• {t("games.cwRuleLetter", { n: s.points_letter })}</li>
          <li>• {t("games.cwRuleWord", { n: s.points_word })}</li>
          <li>• {t("games.cwRuleComplete", { n: s.points_complete })}</li>
          <li>• {t("games.cwRuleHint", { n: s.hint_penalty, max: s.max_hints })}</li>
        </ul>
        {info.state === "completed" && <p className="text-sm font-bold text-emerald-300" data-testid="cw-best-line">{t("games.cwBestLine", { n: info.best_score })}</p>}
        {start.isError && <p className="text-sm font-bold text-red-300" role="alert" data-testid="cw-start-error">{errorCode(start.error) === "ROOM_LOCKED" ? t("games.cwLockedBody") : t("games.cwErrGeneric")}</p>}
        <div className="flex flex-wrap gap-2">
          <button type="button" onClick={() => start.mutate()} disabled={start.isPending} data-testid="cw-start"
                  className="bt-btn-start inline-flex h-12 flex-1 items-center justify-center gap-2 rounded-2xl px-6 text-base font-black uppercase tracking-wider disabled:opacity-60">
            <Play size={18} aria-hidden="true" /> {info.state === "completed" ? t("games.cwPlayAgain") : t("games.cwStart")}
          </button>
          {info.state === "completed" && (
            <button type="button" onClick={() => setShowReview((v) => !v)} data-testid="cw-show-review"
                    className="inline-flex h-12 items-center justify-center gap-2 rounded-2xl bg-white/10 px-5 text-sm font-bold ring-1 ring-white/25 hover:bg-white/15">
              <BookOpen size={16} aria-hidden="true" /> {t("games.cwWordsLearned")}
            </button>
          )}
        </div>
        {showReview && review.data && (
          <ul className="space-y-1.5" data-testid="cw-review">
            {review.data.words.map((w) => (
              <li key={w.id} className="rounded-xl bg-white/5 px-3 py-2 text-sm" data-testid="cw-review-word">
                <span className="font-black">{w.german}</span> <span className="text-white/60">—</span> {w.uz}
                {w.example_de && <p className="mt-0.5 text-xs italic text-white/70">„{w.example_de}“{language === "uz" && w.example_uz ? ` — ${w.example_uz}` : ""}</p>}
              </li>
            ))}
          </ul>
        )}
      </GlassPanel>
    </div>
  );
}
