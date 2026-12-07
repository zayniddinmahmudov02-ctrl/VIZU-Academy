"use client";

import { useRef } from "react";
import Link from "next/link";
import { ArrowRight, Map as MapIcon, RotateCcw, Trophy, Volume2 } from "lucide-react";

import { GlassPanel } from "@/features/battle/components/battle-ui";
import type { useCrosswordSound } from "@/features/games/crossword/hooks/use-crossword-sound";
import type { CheckResponse, RoomInfo } from "@/features/games/crossword/services/crossword-service";
import { useTranslation } from "@/lib/i18n/use-translation";

/** "Room completed": points, the city stamp, the six words with translation, example and (when the admin added it) pronunciation, and where to go next. */
export default function CompletionPanel({ result, room, attempt, onReplay, replaying, sound }: {
  result: CheckResponse;
  room: RoomInfo;
  attempt: { mistakes: number; hintsUsed: number };
  onReplay: () => void;
  replaying: boolean;
  sound: ReturnType<typeof useCrosswordSound>;
}) {
  const { t, language } = useTranslation();
  const player = useRef<HTMLAudioElement | null>(null);
  const reward = result.reward;

  function speak(url: string) {
    if (!sound.prefs.sfx) return; // the sound switch also mutes pronunciation
    player.current?.pause();
    const el = new Audio(url);
    player.current = el;
    void el.play().catch(() => undefined);
  }

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto bg-black/75 p-3 sm:p-6" role="dialog" aria-modal="true" aria-labelledby="cw-done-title" data-testid="cw-complete">
      <GlassPanel strong className="cw-pop mx-auto my-4 w-full max-w-2xl space-y-4 p-4 sm:p-6">
        <div className="text-center">
          <span className="mx-auto grid h-16 w-16 place-items-center rounded-full bg-[var(--bt-gold)]/15 ring-2 ring-[var(--bt-gold)]/60"><Trophy className="text-[var(--bt-gold)]" size={32} aria-hidden="true" /></span>
          <h2 id="cw-done-title" className="mt-2 text-2xl font-black sm:text-3xl">{t("games.cwDoneTitle", { city: room.city })}</h2>
          <p className="text-sm text-white/75">{reward?.first_time ? t("games.cwDoneFirst") : t("games.cwDoneAgain")}</p>
        </div>

        <dl className="grid grid-cols-3 gap-2 text-center text-xs">
          <Cell label={t("games.cwScore")} value={String(result.score)} testid="cw-done-score" />
          <Cell label={t("games.cwBestScore")} value={String(result.best_score ?? result.score)} testid="cw-done-best" />
          <Cell label={t("games.cwMistakesShort")} value={String(attempt.mistakes)} testid="cw-done-mistakes" />
        </dl>
        {result.new_best && !reward?.first_time && <p className="text-center text-sm font-bold text-emerald-300" data-testid="cw-done-newbest">{t("games.cwNewBest")}</p>}
        {!result.new_best && <p className="text-center text-xs text-white/60">{t("games.cwNoFarm")}</p>}

        <section aria-label={t("games.cwWordsLearned")}>
          <h3 className="mb-1.5 text-xs font-black uppercase tracking-wider text-[var(--bt-gold)]">{t("games.cwWordsLearned")}</h3>
          <ul className="space-y-1.5" data-testid="cw-review">
            {(result.review ?? []).map((w) => (
              <li key={w.id} className="rounded-xl bg-white/5 px-3 py-2 text-sm" data-testid="cw-review-word">
                <div className="flex items-center gap-2">
                  <span className="font-black text-white">{w.german}</span>
                  <span className="text-white/60">—</span>
                  <span className="min-w-0 flex-1 text-white/85">{w.uz}</span>
                  {w.audio && (
                    <button type="button" onClick={() => speak(w.audio!)} aria-label={`${t("games.cwListen")}: ${w.german}`}
                            className="grid h-8 w-8 shrink-0 place-items-center rounded-lg bg-white/10 text-[var(--bt-gold)] ring-1 ring-white/20 hover:bg-white/15"><Volume2 size={15} aria-hidden="true" /></button>
                  )}
                </div>
                {w.example_de && <p className="mt-0.5 text-xs italic text-white/70">„{w.example_de}“{language === "uz" && w.example_uz ? ` — ${w.example_uz}` : ""}</p>}
              </li>
            ))}
          </ul>
        </section>

        <div className="grid gap-2 sm:grid-cols-3">
          {result.next_room ? (
            <Link href={`/spiele/kreuzwortraetsel/${result.next_room.number}`} prefetch={false} data-testid="cw-next-room"
                  className="bt-btn-start inline-flex h-12 items-center justify-center gap-2 rounded-xl text-sm font-black uppercase tracking-wide sm:order-last">
              {t("games.cwNextRoom", { city: result.next_room.city })} <ArrowRight size={16} aria-hidden="true" />
            </Link>
          ) : (
            <p className="grid h-12 place-items-center rounded-xl bg-[var(--bt-gold)]/15 text-center text-sm font-black text-[var(--bt-gold)] sm:order-last" data-testid="cw-all-done">{t("games.cwAllDone")}</p>
          )}
          <Link href="/spiele/kreuzwortraetsel" prefetch={false} data-testid="cw-done-map"
                className="inline-flex h-12 items-center justify-center gap-2 rounded-xl bg-white/10 text-sm font-bold ring-1 ring-white/25 hover:bg-white/15">
            <MapIcon size={16} aria-hidden="true" /> {t("games.cwBackToMap")}
          </Link>
          <button type="button" onClick={onReplay} disabled={replaying} data-testid="cw-replay"
                  className="inline-flex h-12 items-center justify-center gap-2 rounded-xl bg-white/10 text-sm font-bold ring-1 ring-white/25 hover:bg-white/15 disabled:opacity-50">
            <RotateCcw size={16} aria-hidden="true" /> {t("games.cwReplay")}
          </button>
        </div>
      </GlassPanel>
    </div>
  );
}

function Cell({ label, value, testid }: { label: string; value: string; testid: string }) {
  return (
    <div className="rounded-xl bg-white/10 px-2 py-2 ring-1 ring-white/15">
      <dt className="text-[10px] font-bold uppercase tracking-wide text-white/60">{label}</dt>
      <dd className="text-2xl font-black text-white" data-testid={testid}>{value}</dd>
    </div>
  );
}
