"use client";

import { useEffect, useRef, useState, type CSSProperties } from "react";
import { Clock3, Wifi, WifiOff } from "lucide-react";

import { API_URL } from "@/constants/api";
import { apiAsset } from "@/features/battle/lib/battle-utils";
import { formatClock, movePairs } from "@/features/games/checkers/lib/board";
import type { MoveRow, PlayerView, VocabCard } from "@/features/games/checkers/services/checkers-service";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

/** Round profile photo, or the initial of the name on a navy disc. */
export function CheckersAvatar({ name, photo, size = 44, className }: { name: string | null | undefined; photo?: string | null; size?: number; className?: string }) {
  const [failed, setFailed] = useState<string | null>(null);
  const src = photo ? apiAsset(photo, API_URL) : null;
  const letter = (name ?? "?").trim().charAt(0).toUpperCase() || "?";
  return (
    <span className={cn("grid shrink-0 place-items-center overflow-hidden rounded-full bg-[var(--bt-dark)] font-black text-[var(--bt-gold)] ring-2 ring-[var(--bt-blue)]", className)}
          style={{ width: size, height: size, fontSize: size * 0.42 }} data-testid="checkers-avatar">
      {src && failed !== src ? (
        // eslint-disable-next-line @next/next/no-img-element -- user photo from /uploads, already 512×512 WebP
        <img src={src} alt={name ?? ""} loading="lazy" decoding="async" onError={() => setFailed(src)} className="h-full w-full object-cover" />
      ) : letter}
    </span>
  );
}

/** One player: avatar, name, rating and rank, the clock (running when it is this player's turn) and the connection state. */
export function PlayerBar({ player, ms, running, isMe, connected, testid }: {
  player: PlayerView | null;
  ms: number;
  running: boolean;
  isMe: boolean;
  connected: boolean | null;
  testid: string;
}) {
  const { t } = useTranslation();
  const low = ms < 30_000;
  return (
    <div className={cn("bt-glass flex items-center gap-3 rounded-2xl px-3 py-2", running && "ring-2 ring-[var(--bt-gold)]/70 shadow-[var(--bt-glow-gold)]")} data-testid={testid} data-turn={running ? "1" : "0"}>
      <CheckersAvatar name={player?.name} photo={player?.photo} size={44} />
      <div className="min-w-0 flex-1">
        <p className="flex items-center gap-1.5 truncate text-sm font-black">
          <span className={cn("inline-block h-3 w-3 shrink-0 rounded-full ring-1 ring-white/40", player?.color === "w" ? "bg-[#f1ead8]" : "bg-[#262d3d]")} aria-hidden="true" />
          <span className="truncate" data-testid={`${testid}-name`}>{isMe ? t("games.you") : (player?.name ?? "…")}</span>
        </p>
        <p className="truncate text-[11px] font-semibold text-white/65">
          {player?.rating != null ? `${t("games.elo")} ${player.rating}` : ""}{player?.rank ? ` · ${player.rank}` : ""}
        </p>
      </div>
      {!isMe && connected !== null && (
        <span className={cn("hidden items-center gap-1 text-[11px] font-bold sm:inline-flex", connected ? "text-emerald-300" : "text-[var(--bt-red)]")} data-testid="opponent-connection" data-connected={connected ? "1" : "0"}>
          {connected ? <Wifi size={13} aria-hidden="true" /> : <WifiOff size={13} aria-hidden="true" />}
        </span>
      )}
      <span className={cn("inline-flex min-w-[4.5rem] items-center justify-center gap-1 rounded-xl px-2.5 py-1.5 font-mono text-lg font-black tabular-nums",
        running ? (low ? "bg-[var(--bt-red)] text-white" : "bg-[var(--bt-gold)] text-[var(--bt-navy)]") : "bg-white/10 text-white/80")} data-testid={`${testid}-clock`} aria-label={t("games.moves")}>
        <Clock3 size={14} aria-hidden="true" /> {formatClock(ms)}
      </span>
    </div>
  );
}

/** The German–Uzbek motivation card shown for ~2.5 s after every valid move. It never blocks the board (pointer events off) and is announced politely. */
export function VocabCardLayer({ card, ms, onDone }: { card: MoveRow | null; ms: number; onDone: () => void }) {
  const [leavingPly, setLeavingPly] = useState(-1);
  const done = useRef(onDone);
  useEffect(() => {
    done.current = onDone;
  });
  const ply = card?.ply ?? -1;
  useEffect(() => {
    if (ply < 0) return;
    const leave = window.setTimeout(() => setLeavingPly(ply), Math.max(0, ms - 250));
    const end = window.setTimeout(() => done.current(), ms);
    return () => {
      window.clearTimeout(leave);
      window.clearTimeout(end);
    };
  }, [ply, ms]);

  const word: VocabCard | null = card?.card ?? null;
  return (
    <div className="pointer-events-none fixed inset-x-0 bottom-20 z-50 flex justify-center px-4 md:bottom-8" aria-live="polite" data-testid="vocab-card-layer">
      {card && word && (
        <div key={card.ply} className="ck-card bt-glass-strong relative w-full max-w-sm overflow-hidden rounded-2xl px-5 py-3 text-center shadow-[var(--bt-glow-gold)]"
             data-leaving={leavingPly === card.ply ? "1" : undefined} data-testid="vocab-card" data-ply={card.ply} style={{ "--ck-card-ms": `${ms}ms` } as CSSProperties}>
          <p className="text-2xl font-black leading-tight text-[var(--bt-gold)]" data-testid="vocab-card-de">{word.german}</p>
          <p className="mt-0.5 text-base font-bold text-white" data-testid="vocab-card-uz">{word.uzbek}</p>
          <span className="ck-card-bar absolute inset-x-0 bottom-0 block h-1 bg-[var(--bt-gold)]" aria-hidden="true" />
        </div>
      )}
    </div>
  );
}

/** Numbered move list in FMJD notation; the newest move is highlighted and scrolled into view. */
export function MoveList({ moves }: { moves: MoveRow[] }) {
  const { t } = useTranslation();
  const end = useRef<HTMLLIElement | null>(null);
  const pairs = movePairs(moves);
  const count = moves.length;
  useEffect(() => {
    end.current?.scrollIntoView?.({ block: "nearest" });
  }, [count]);
  if (pairs.length === 0) return <p className="px-1 py-2 text-xs text-white/55" data-testid="move-list-empty">{t("games.noMoves")}</p>;
  return (
    <ol className="max-h-56 space-y-0.5 overflow-y-auto pr-1 text-sm lg:max-h-72" data-testid="move-list">
      {pairs.map((p, i) => (
        <li key={p.no} ref={i === pairs.length - 1 ? end : undefined} className="grid grid-cols-[2rem_1fr_1fr] gap-2 rounded-md px-1 py-0.5 odd:bg-white/5" data-testid="move-row">
          <span className="text-white/45">{p.no}.</span>
          <span className="font-mono font-bold">{p.white?.notation ?? ""}</span>
          <span className="font-mono font-bold text-white/85">{p.black?.notation ?? ""}</span>
        </li>
      ))}
    </ol>
  );
}
