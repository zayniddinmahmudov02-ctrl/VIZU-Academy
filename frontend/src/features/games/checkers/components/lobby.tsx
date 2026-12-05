"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Crown, Loader2, Play, Swords, Users } from "lucide-react";

import { ErrorState, GlassPanel, LoadingState, ProgressBar, SectionTitle } from "@/features/battle/components/battle-ui";
import { CheckersAvatar } from "@/features/games/checkers/components/checkers-parts";
import { CHECKERS_HOME_KEY } from "@/features/games/checkers/hooks/use-checkers-match";
import { signed, winRatePct } from "@/features/games/checkers/lib/board";
import {
  checkersError, createRoom, getCheckersHome, joinQueue, joinRoom, leaveQueue, type HistoryItem, type MyStats, type QueuedState,
} from "@/features/games/checkers/services/checkers-service";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

const ROOM_ERRORS: Record<string, string> = { ROOM_NOT_FOUND: "games.errRoomNotFound", OWN_ROOM: "games.errOwnRoom", MATCH_ALREADY_OPEN: "games.errMatchOpen" };

export default function Lobby() {
  const { t, language } = useTranslation();
  const router = useRouter();
  const home = useQuery({ queryKey: CHECKERS_HOME_KEY, queryFn: getCheckersHome, staleTime: 10_000, retry: 1 });
  const [searching, setSearching] = useState(false);
  const [code, setCode] = useState("");

  // quick match: repeating the (idempotent) queue call is the heartbeat; the call that pairs us returns the match
  const queue = useQuery({
    queryKey: ["checkers-queue"],
    queryFn: joinQueue,
    enabled: searching,
    refetchInterval: 1200,
    refetchIntervalInBackground: true,
    gcTime: 0,
    retry: 2,
  });
  const q = queue.data;
  const matchedId = searching && q && q.status !== "queued" && "id" in q ? q.id : null;
  useEffect(() => {
    if (matchedId) router.push(`/spiele/dame/match/${matchedId}`);
  }, [matchedId, router]);

  // leaving the page (or going back) while searching takes the player out of the queue
  const searchingRef = useRef(false);
  useEffect(() => {
    searchingRef.current = searching;
  }, [searching]);
  useEffect(() => () => {
    if (searchingRef.current) void leaveQueue().catch(() => undefined);
  }, []);

  const stop = useMutation({ mutationFn: leaveQueue, onSettled: () => setSearching(false) });
  const room = useMutation({ mutationFn: createRoom, onSuccess: (m) => router.push(`/spiele/dame/match/${m.id}`) });
  const join = useMutation({ mutationFn: () => joinRoom(code.trim()), onSuccess: (m) => router.push(`/spiele/dame/match/${m.id}`) });

  if (home.isLoading) return <LoadingState />;
  if (home.isError || !home.data) return <ErrorState onRetry={() => home.refetch()} />;
  const d = home.data;
  const me = d.me;
  const waiting = q && q.status === "queued" ? (q as QueuedState) : null;
  const joinErr = join.error ? ROOM_ERRORS[checkersError(join.error)] : null;
  const rankName = language === "uz" ? me.rank.name_uz : me.rank.name;

  return (
    <div className="mx-auto max-w-6xl space-y-5" data-testid="checkers-lobby">
      <div>
        <h1 className="bt-display text-4xl sm:text-5xl">{t("games.dameTitle")}</h1>
        <p className="mt-2 text-sm text-white/70">{t("games.dameLead")}</p>
      </div>

      {d.open_match_id && (
        <Link href={`/spiele/dame/match/${d.open_match_id}`} prefetch={false} data-testid="resume-match"
              className="bt-glass-strong flex items-center justify-between gap-3 rounded-2xl p-4 shadow-[var(--bt-glow-gold)] hover:bg-white/10">
          <span className="flex items-center gap-2 font-black text-[var(--bt-gold)]"><Play size={18} aria-hidden="true" /> {t("games.resume")}</span>
        </Link>
      )}

      <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_22rem]">
        <div className="space-y-5">
          <div className="grid gap-4 sm:grid-cols-2">
            <GlassPanel strong className="space-y-3 p-5" data-testid="quick-match">
              <div className="flex items-center gap-2"><Swords className="text-[var(--bt-gold)]" size={20} aria-hidden="true" /><h2 className="text-lg font-black">{t("games.quickMatch")}</h2></div>
              <p className="text-sm text-white/70">{t("games.quickMatchDesc")}</p>
              {searching ? (
                <div className="space-y-2" data-testid="queue-searching">
                  <p className="flex items-center gap-2 font-bold text-[var(--bt-gold)]"><Loader2 className="animate-spin" size={16} aria-hidden="true" /> {t("games.searching")}</p>
                  {waiting && (
                    <p className="text-xs text-white/65" data-testid="queue-info">
                      {t("games.searchingInfo", { seconds: waiting.waited_s, size: waiting.queue_size ?? 1 })} · {waiting.window ? t("games.searchingWide", { window: waiting.window }) : t("games.searchingAny")}
                    </p>
                  )}
                  <button type="button" onClick={() => stop.mutate()} disabled={stop.isPending} data-testid="queue-cancel" className="w-full rounded-xl bg-white/10 px-4 py-2.5 text-sm font-bold ring-1 ring-white/15 hover:bg-white/15">{t("games.cancel")}</button>
                </div>
              ) : (
                <button type="button" onClick={() => setSearching(true)} data-testid="queue-start"
                        className="bt-btn-start inline-flex h-12 w-full items-center justify-center gap-2 rounded-2xl text-base font-black uppercase tracking-wider">
                  <Play size={18} aria-hidden="true" /> {t("games.findMatch")}
                </button>
              )}
              <p className="text-[11px] text-white/50">{t("games.clockRule", { minutes: d.rules.match_minutes, inc: d.rules.increment_seconds })}</p>
            </GlassPanel>

            <GlassPanel strong className="space-y-3 p-5" data-testid="friend-room">
              <div className="flex items-center gap-2"><Users className="text-[var(--bt-gold)]" size={20} aria-hidden="true" /><h2 className="text-lg font-black">{t("games.friendRoom")}</h2></div>
              <p className="text-sm text-white/70">{t("games.friendRoomDesc")}</p>
              <button type="button" onClick={() => room.mutate()} disabled={room.isPending || searching} data-testid="room-create"
                      className="w-full rounded-xl bg-[var(--bt-blue)] px-4 py-2.5 text-sm font-black text-white hover:brightness-110 disabled:opacity-50">{t("games.createRoom")}</button>
              <form className="flex gap-2" onSubmit={(e) => { e.preventDefault(); if (code.trim().length >= 4) join.mutate(); }}>
                <input value={code} onChange={(e) => setCode(e.target.value.toUpperCase().replace(/[^A-Z0-9]/g, "").slice(0, 8))} placeholder={t("games.roomCodePlaceholder")}
                       aria-label={t("games.roomCode")} data-testid="room-code-input" autoComplete="off" inputMode="text" maxLength={8}
                       className="min-w-0 flex-1 rounded-xl bg-white/10 px-3 py-2.5 text-center font-mono text-base font-black uppercase tracking-[0.25em] text-white placeholder:font-sans placeholder:text-xs placeholder:font-semibold placeholder:tracking-normal placeholder:text-white/40" />
                <button type="submit" disabled={code.trim().length < 4 || join.isPending || searching} data-testid="room-join"
                        className="rounded-xl bg-white/15 px-4 py-2.5 text-sm font-black hover:bg-white/20 disabled:opacity-45">{t("games.joinRoom")}</button>
              </form>
              {joinErr && <p className="text-xs font-bold text-amber-300" role="alert" data-testid="room-error">{t(joinErr)}</p>}
            </GlassPanel>
          </div>

          <GlassPanel className="p-5" data-testid="recent-games">
            <SectionTitle>{t("games.recent")}</SectionTitle>
            {me.recent.length === 0 ? <p className="text-sm text-white/65">{t("games.noGames")}</p> : (
              <ul className="divide-y divide-white/5">{me.recent.map((g) => <HistoryRow key={g.id} g={g} />)}</ul>
            )}
          </GlassPanel>
        </div>

        <aside className="space-y-5">
          <StatsCard me={me} rankName={rankName} />
          <GlassPanel className="p-5" data-testid="lobby-top">
            <SectionTitle action={<Link href="/spiele/dame/rangliste" prefetch={false} className="text-xs font-bold text-[var(--bt-gold)] hover:underline">{t("games.fullLeaderboard")}</Link>}>{t("games.topPlayers")}</SectionTitle>
            {d.leaderboard.items.length === 0 ? <p className="text-sm text-white/65">{t("games.lbEmpty")}</p> : (
              <ol className="space-y-1.5">
                {d.leaderboard.items.map((r) => (
                  <li key={r.position} className={cn("flex items-center gap-2 rounded-lg px-2 py-1.5 text-sm", r.me && "bg-[var(--bt-blue)]/20")}>
                    <span className={cn("w-5 text-center font-black", r.position <= 3 ? "text-[var(--bt-gold)]" : "text-white/55")}>{r.position}</span>
                    <CheckersAvatar name={r.name} photo={r.photo} size={26} />
                    <span className="min-w-0 flex-1 truncate font-bold">{r.name}</span>
                    <span className="font-black tabular-nums text-[var(--bt-gold)]">{r.rating}</span>
                  </li>
                ))}
              </ol>
            )}
          </GlassPanel>
          <GlassPanel className="p-5">
            <SectionTitle>{t("games.ranksTitle")}</SectionTitle>
            <ul className="space-y-1 text-sm">
              {d.ranks.map((r) => (
                <li key={r.floor} className={cn("flex justify-between rounded-md px-2 py-1", r.name === me.rank.name && "bg-[var(--bt-gold)]/15 font-black text-[var(--bt-gold)]")}>
                  <span>{language === "uz" ? r.name_uz : r.name}</span><span className="tabular-nums text-white/60">{r.floor}+</span>
                </li>
              ))}
            </ul>
            <p className="mt-3 text-xs leading-relaxed text-white/55">{t("games.rulesList")}</p>
          </GlassPanel>
        </aside>
      </div>
    </div>
  );
}

function HistoryRow({ g }: { g: HistoryItem }) {
  const { t } = useTranslation();
  const tone = g.outcome === "win" ? "text-emerald-300" : g.outcome === "loss" ? "text-red-300" : "text-white/75";
  const label = g.outcome === "win" ? t("games.victory") : g.outcome === "loss" ? t("games.defeat") : t("games.drawResult");
  return (
    <li className="flex items-center gap-3 py-2.5">
      <CheckersAvatar name={g.opponent} photo={g.opponent_photo} size={34} />
      <div className="min-w-0 flex-1">
        <p className="truncate text-sm font-black">{t("games.against", { name: g.opponent ?? "…" })}</p>
        <p className="text-[11px] text-white/55">{g.moves} {t("games.moves")} · {g.rated ? t("games.ratedBadge") : t("games.friendlyBadge")}</p>
      </div>
      <div className="text-right">
        <p className={cn("text-sm font-black", tone)}>{label}</p>
        {g.rating_delta !== null && <p className="text-[11px] font-bold text-white/60">{signed(g.rating_delta)} {t("games.elo")}</p>}
      </div>
      <Link href={`/spiele/dame/verlauf/${g.id}`} prefetch={false} className="rounded-lg bg-white/10 px-2.5 py-1.5 text-xs font-bold hover:bg-white/15" data-testid="history-replay">{t("games.watchReplay")}</Link>
    </li>
  );
}

/** Own rating, rank and counters (also used on the profile page). */
export function StatsCard({ me, rankName }: { me: MyStats; rankName: string }) {
  const { t } = useTranslation();
  const span = me.rank.next_at ? me.rank.next_at - me.rank.floor : 1;
  const progress = me.rank.next_at ? Math.min(1, Math.max(0, (me.rating - me.rank.floor) / span)) : 1;
  return (
    <GlassPanel strong className="space-y-4 p-5" data-testid="checkers-stats">
      <SectionTitle>{t("games.yourCard")}</SectionTitle>
      <div className="flex items-center gap-3">
        <span className="grid h-14 w-14 place-items-center rounded-2xl bg-[var(--bt-gold)]/15 text-[var(--bt-gold)] ring-1 ring-[var(--bt-gold)]/40"><Crown size={28} aria-hidden="true" /></span>
        <div>
          <p className="text-3xl font-black tabular-nums text-[var(--bt-gold)]" data-testid="stats-rating">{me.rating}</p>
          <p className="text-sm font-bold" data-testid="stats-rank">{rankName}</p>
        </div>
        <div className="ml-auto text-right text-xs text-white/65">
          <p>{t("games.peak")}: <b className="text-white">{me.peak_rating}</b></p>
          <p data-testid="stats-position">{me.position ? `${t("games.position")} #${me.position}` : t("games.noPosition")}</p>
        </div>
      </div>
      <div>
        <ProgressBar value={progress} label={rankName} />
        <p className="mt-1 text-[11px] text-white/60">{me.rank.next_at && me.rank.next_name ? t("games.nextRank", { name: me.rank.next_name, at: me.rank.next_at }) : t("games.topRank")}</p>
      </div>
      <dl className="grid grid-cols-4 gap-2 text-center">
        {([["games.games", me.games], ["games.wins", me.wins], ["games.losses", me.losses], ["games.draws", me.draws]] as const).map(([k, v]) => (
          <div key={k} className="rounded-xl bg-white/5 py-2"><dd className="text-lg font-black tabular-nums">{v}</dd><dt className="text-[10px] font-bold uppercase tracking-wide text-white/55">{t(k)}</dt></div>
        ))}
      </dl>
      <p className="text-xs text-white/65">{t("games.winRate")}: <b className="text-white">{winRatePct(me.win_rate)}</b></p>
      <RatingChart points={me.history} />
    </GlassPanel>
  );
}

function RatingChart({ points }: { points: MyStats["history"] }) {
  const { t } = useTranslation();
  if (points.length < 2) return null;
  const values = points.map((p) => p.rating);
  const lo = Math.min(...values);
  const hi = Math.max(...values);
  const span = Math.max(1, hi - lo);
  const path = values.map((v, i) => `${i === 0 ? "M" : "L"}${((i / (values.length - 1)) * 100).toFixed(1)} ${(36 - ((v - lo) / span) * 32 - 2).toFixed(1)}`).join(" ");
  return (
    <div data-testid="rating-chart">
      <p className="mb-1 text-[11px] font-bold uppercase tracking-wide text-white/55">{t("games.ratingChart")}</p>
      <svg viewBox="0 0 100 40" className="h-16 w-full" preserveAspectRatio="none" role="img" aria-label={t("games.ratingChart")}>
        <path d={path} fill="none" stroke="#f2c45b" strokeWidth="1.6" vectorEffect="non-scaling-stroke" strokeLinejoin="round" strokeLinecap="round" />
      </svg>
    </div>
  );
}
