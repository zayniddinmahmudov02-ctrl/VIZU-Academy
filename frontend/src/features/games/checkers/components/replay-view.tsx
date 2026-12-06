"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ChevronFirst, ChevronLast, ChevronLeft, ChevronRight, Pause, Play } from "lucide-react";

import { ErrorState, GlassPanel, LoadingState } from "@/features/battle/components/battle-ui";
import CheckersBoard from "@/features/games/checkers/components/checkers-board";
import { CheckersAvatar, MoveList } from "@/features/games/checkers/components/checkers-parts";
import { getReplay } from "@/features/games/checkers/services/checkers-service";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

/** Review of one finished game of the caller: step through the stored moves. Only players' public data (name, photo, rating) is shown. */
export default function ReplayView({ id }: { id: string }) {
  const { t } = useTranslation();
  const q = useQuery({ queryKey: ["checkers-replay", id], queryFn: () => getReplay(id), retry: 1, staleTime: Infinity });
  const [step, setStep] = useState<number | null>(null);
  const [auto, setAuto] = useState(false);
  const total = q.data?.moves.length ?? 0;
  const at = step ?? total; // opens on the final position

  useEffect(() => {
    if (!auto || total === 0) return;
    const timer = window.setInterval(() => setStep((s) => {
      const cur = s ?? total;
      if (cur >= total) {
        setAuto(false);
        return cur;
      }
      return cur + 1;
    }), 900);
    return () => window.clearInterval(timer);
  }, [auto, total]);

  if (q.isLoading) return <LoadingState />;
  if (q.isError || !q.data) return <ErrorState onRetry={() => q.refetch()} />;
  const r = q.data;
  const last = at > 0 ? r.moves[at - 1] : null;
  const go = (n: number) => { setAuto(false); setStep(Math.max(0, Math.min(total, n))); };
  const side = (p: typeof r.white) => (
    <div className="bt-glass flex items-center gap-3 rounded-2xl px-3 py-2">
      <CheckersAvatar name={p.name} photo={p.photo} size={40} />
      <div className="min-w-0"><p className="truncate text-sm font-black">{p.name}</p><p className="text-[11px] text-white/60">{p.rating_before != null ? `${t("games.elo")} ${p.rating_before}${p.rating_after != null ? ` → ${p.rating_after}` : ""}` : ""}</p></div>
    </div>
  );

  return (
    <div className="mx-auto grid w-full max-w-6xl gap-4 lg:grid-cols-[minmax(0,1fr)_21rem] lg:items-start" data-testid="checkers-replay">
      <div className="mx-auto w-full max-w-[min(100%,calc(100dvh-16rem))] space-y-2 lg:max-w-[min(100%,calc(100dvh-10rem))]">
        {side(r.my_color === "w" ? r.black : r.white)}
        <CheckersBoard board={r.boards[at]} ply={at} myColor={r.my_color} legal={[]} lastMove={last ? { path: last.path, captured: last.captured } : null}
                       interactive={false} busy={false} onMove={() => undefined} label={t("games.replayTitle")} />
        {side(r.my_color === "w" ? r.white : r.black)}
      </div>
      <aside className="space-y-3">
        <GlassPanel strong className="space-y-3 p-4">
          <h1 className="text-lg font-black">{t("games.replayTitle")}</h1>
          <p className="text-sm text-white/70" data-testid="replay-step">{t("games.replayMove", { n: at, total })}</p>
          <div className="flex items-center justify-center gap-1.5">
            {([
              [ChevronFirst, "games.replayStart", () => go(0), at === 0, "replay-first"],
              [ChevronLeft, "games.replayPrev", () => go(at - 1), at === 0, "replay-prev"],
              [ChevronRight, "games.replayNext", () => go(at + 1), at >= total, "replay-next"],
              [ChevronLast, "games.replayEnd", () => go(total), at >= total, "replay-last"],
            ] as const).map(([Icon, label, fn, off, tid]) => (
              <button key={tid} type="button" onClick={fn} disabled={off} aria-label={t(label)} data-testid={tid}
                      className="grid h-11 w-11 place-items-center rounded-xl bg-white/10 ring-1 ring-white/15 hover:bg-white/15 disabled:opacity-35"><Icon size={20} aria-hidden="true" /></button>
            ))}
            <button type="button" onClick={() => { if (at >= total) setStep(0); setAuto((a) => !a); }} aria-label={auto ? t("games.replayPause") : t("games.replayAuto")} data-testid="replay-auto"
                    className={cn("grid h-11 w-11 place-items-center rounded-xl ring-1", auto ? "bg-[var(--bt-gold)] text-[var(--bt-navy)] ring-[var(--bt-gold)]" : "bg-white/10 ring-white/15 hover:bg-white/15")}>
              {auto ? <Pause size={20} aria-hidden="true" /> : <Play size={20} aria-hidden="true" />}
            </button>
          </div>
        </GlassPanel>
        <GlassPanel className="p-4"><MoveList moves={r.moves.slice(0, at)} /></GlassPanel>
        <Link href="/spiele/shashka" prefetch={false} className="block rounded-xl bg-white/10 px-4 py-2.5 text-center text-sm font-bold ring-1 ring-white/15 hover:bg-white/15">{t("games.toLobby")}</Link>
      </aside>
    </div>
  );
}
