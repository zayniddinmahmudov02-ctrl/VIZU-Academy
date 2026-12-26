"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useMutation } from "@tanstack/react-query";
import { Check, Copy, Flag, Handshake, Home, Loader2, RotateCcw, ShieldAlert, Swords, X } from "lucide-react";

import { useNow } from "@/features/battle/hooks/use-match";
import CheckersBoard from "@/features/games/checkers/components/checkers-board";
import { DailyLine, MoveList, PlayerBar } from "@/features/games/checkers/components/checkers-parts";
import { useCheckersMatch, type LiveMatch } from "@/features/games/checkers/hooks/use-checkers-match";
import { clockMs, mustCapture, signed } from "@/features/games/checkers/lib/board";
import { cancelRoom, checkersError, reportMatch } from "@/features/games/checkers/services/checkers-service";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

const REASONS: Record<string, string> = {
  no_moves: "games.reasonNoMoves", resign: "games.reasonResign", timeout: "games.reasonTimeout", abandon: "games.reasonAbandon",
  repetition: "games.reasonRepetition", kings_rule: "games.reasonKingsRule", agreement: "games.reasonAgreement",
};
const ERRORS: Record<string, string> = { ILLEGAL_MOVE: "games.moveError", NOT_YOUR_TURN: "games.notYourTurn", STALE_MOVE: "games.staleMove", MATCH_NOT_ACTIVE: "games.staleMove" };

export default function MatchView({ id }: { id: string }) {
  const { t } = useTranslation();
  const router = useRouter();
  const live = useCheckersMatch(id);
  const m = live.match;
  const active = m?.status === "active";
  const now = useNow(active, 250);
  const [confirmResign, setConfirmResign] = useState(false);
  const cancel = useMutation({ mutationFn: () => cancelRoom(id), onSuccess: () => router.replace("/spiele/shashka") });

  if (live.isLoading) return <Centered><Loader2 className="animate-spin text-[var(--bt-gold)]" size={32} aria-hidden="true" /><p>{t("games.loading")}</p></Centered>;
  if (live.isError || !m) {
    return (
      <Centered testid="match-error">
        <p className="font-bold">{t("games.loadError")}</p>
        <Link href="/spiele/shashka" className="bt-glass mt-3 inline-flex items-center gap-2 rounded-xl px-4 py-2 text-sm font-bold hover:bg-white/10"><Home size={15} aria-hidden="true" /> {t("games.toLobby")}</Link>
      </Centered>
    );
  }

  if (m.status === "waiting") return <WaitingRoom m={m} onCancel={() => cancel.mutate()} busy={cancel.isPending} />;

  const mine = m.my_color;
  const theirs = mine === "w" ? "b" : "w";
  const clock = (c: "w" | "b") => clockMs(c === "w" ? m.clock.white_ms : m.clock.black_ms, active && m.clock.running === c, m.received_at, now);
  const myTurn = active && m.turn === mine;
  const busy = live.move.isPending || live.giveUp.isPending || live.draw.isPending;
  const err = live.move.error ?? live.draw.error ?? live.giveUp.error;
  const errKey = err ? ERRORS[checkersError(err)] : null;
  const over = m.status === "finished" || m.status === "cancelled";
  const forced = myTurn && mustCapture(m.legal);
  const offline = active && m.opponent_connected === false;

  return (
    <div className="mx-auto grid w-full max-w-6xl gap-4 lg:grid-cols-[minmax(0,1fr)_21rem] lg:items-start" data-testid="checkers-match" data-status={m.status} data-ply={m.ply} data-turn={m.turn}>
      <div className="mx-auto w-full max-w-[min(100%,calc(100dvh-16rem))] space-y-2 lg:max-w-[min(100%,calc(100dvh-12rem))]">
        <PlayerBar player={m.opponent} ms={clock(theirs)} running={active && m.turn === theirs} isMe={false} connected={active ? m.opponent_connected : null} testid="opponent-bar" />
        <CheckersBoard board={m.board} ply={m.ply} myColor={mine} legal={m.legal} lastMove={m.last_move} interactive={myTurn} busy={busy}
                       onMove={(path) => live.move.mutate({ ply: m.ply, path })} label={t("games.shashkaTitle")} />
        <PlayerBar player={m.me} ms={clock(mine)} running={active && m.turn === mine} isMe connected={null} testid="my-bar" />
      </div>

      <aside className="space-y-3">
        <div className="bt-glass space-y-2 rounded-2xl p-4" data-testid="match-status">
          <div className="flex flex-wrap items-center gap-2 text-xs font-bold">
            <span className={cn("rounded-full px-2.5 py-1 ring-1", m.rated ? "bg-[var(--bt-gold)]/15 text-[var(--bt-gold)] ring-[var(--bt-gold)]/40" : "bg-white/10 text-white/80 ring-white/20")} data-testid="match-mode">
              {m.mode === "bot" ? t("games.botBadge") : m.rated ? t("games.ratedBadge") : t("games.friendlyBadge")}
            </span>
            {m.time_minutes && <span className="rounded-full bg-white/10 px-2.5 py-1 text-white/80 ring-1 ring-white/20" data-testid="match-minutes">{t("games.minutesBadge", { n: m.time_minutes })}</span>}
            <span className="text-white/65">{t("games.youPlay", { color: mine === "w" ? t("games.white") : t("games.black") })}</span>
          </div>
          {active && (
            <p className={cn("text-lg font-black", myTurn ? "text-[var(--bt-gold)]" : "text-white/80")} data-testid="turn-banner" data-my-turn={myTurn ? "1" : "0"}>
              {myTurn ? t("games.yourTurn") : t("games.opponentTurn")}
            </p>
          )}
          {forced && <p className="rounded-lg bg-[var(--bt-red)]/20 px-3 py-1.5 text-sm font-bold text-red-200" data-testid="must-capture">{t("games.mustCapture")}</p>}
          {myTurn && !forced && <p className="text-xs text-white/60">{t("games.legalHint")}</p>}
          {offline && <p className="rounded-lg bg-[var(--bt-red)]/15 px-3 py-1.5 text-xs font-bold text-red-200" data-testid="opponent-offline">{t("games.opponentOffline", { seconds: m.settings.reconnect_seconds })}</p>}
          {live.isRefetchError && <p className="text-xs font-bold text-amber-300" data-testid="connection-lost">{t("games.reconnecting")}</p>}
          {errKey && <p className="text-xs font-bold text-amber-300" role="alert" data-testid="move-error">{t(errKey)}</p>}
          <DailyLine daily={m.daily} notice={over} />
        </div>

        {over && m.result && <ResultPanel m={m} />}

        {active && (
          <div className="bt-glass space-y-2 rounded-2xl p-4" data-testid="match-actions">
            {m.draw_offer === "opponent" && (
              <div className="rounded-xl bg-[var(--bt-blue)]/20 p-3" data-testid="draw-incoming">
                <p className="text-sm font-bold">{t("games.drawIncoming")}</p>
                <div className="mt-2 flex gap-2">
                  <button type="button" disabled={busy} onClick={() => live.draw.mutate("accept")} data-testid="draw-accept" className="bt-on-color flex-1 rounded-lg bg-emerald-500/90 px-3 py-2 text-sm font-black text-white disabled:opacity-50">
                    <Check size={14} className="mr-1 inline" aria-hidden="true" />{t("games.accept")}
                  </button>
                  <button type="button" disabled={busy} onClick={() => live.draw.mutate("decline")} data-testid="draw-decline" className="flex-1 rounded-lg bg-white/15 px-3 py-2 text-sm font-bold disabled:opacity-50">
                    <X size={14} className="mr-1 inline" aria-hidden="true" />{t("games.decline")}
                  </button>
                </div>
              </div>
            )}
            {m.mode !== "bot" && (
              <button type="button" onClick={() => live.draw.mutate("offer")} data-testid="draw-offer"
                      disabled={busy || m.draw_offer !== null || m.ply < m.settings.draw_min_ply}
                      title={m.ply < m.settings.draw_min_ply ? t("games.drawTooEarly", { n: m.settings.draw_min_ply }) : undefined}
                      className="flex w-full items-center justify-center gap-2 rounded-xl bg-white/10 px-4 py-2.5 text-sm font-bold ring-1 ring-white/15 hover:bg-white/15 disabled:opacity-45">
                <Handshake size={16} aria-hidden="true" /> {m.draw_offer === "me" ? t("games.drawOffered") : t("games.offerDraw")}
              </button>
            )}
            {confirmResign ? (
              <div className="flex gap-2">
                <button type="button" disabled={busy} onClick={() => { setConfirmResign(false); live.giveUp.mutate(); }} data-testid="resign-confirm"
                        className="bt-on-color flex-1 rounded-xl bg-[var(--bt-red)] px-3 py-2.5 text-sm font-black text-white disabled:opacity-50">{t("games.resignYes")}</button>
                <button type="button" onClick={() => setConfirmResign(false)} className="rounded-xl bg-white/10 px-3 py-2.5 text-sm font-bold">{t("games.cancel")}</button>
              </div>
            ) : (
              <button type="button" onClick={() => setConfirmResign(true)} data-testid="resign"
                      className="flex w-full items-center justify-center gap-2 rounded-xl bg-white/10 px-4 py-2.5 text-sm font-bold ring-1 ring-white/15 hover:bg-[var(--bt-red)]/30">
                <Flag size={16} aria-hidden="true" /> {t("games.resign")}
              </button>
            )}
          </div>
        )}

        <div className="bt-glass rounded-2xl p-4">
          <h2 className="mb-2 text-xs font-extrabold uppercase tracking-[0.18em] text-white/80">{t("games.moves")}</h2>
          <MoveList moves={m.moves} />
        </div>

        {over && m.mode !== "bot" && <ReportBox id={id} />}
      </aside>
    </div>
  );
}

function Centered({ children, testid }: { children: React.ReactNode; testid?: string }) {
  return <div className="flex min-h-[50vh] flex-col items-center justify-center gap-3 text-center text-white/85" data-testid={testid}>{children}</div>;
}

function WaitingRoom({ m, onCancel, busy }: { m: LiveMatch; onCancel: () => void; busy: boolean }) {
  const { t } = useTranslation();
  const [copied, setCopied] = useState(false);
  const code = m.room_code ?? "";
  return (
    <div className="mx-auto mt-10 max-w-md" data-testid="room-waiting">
      <div className="bt-glass-strong space-y-4 rounded-3xl p-6 text-center">
        <Swords className="mx-auto text-[var(--bt-gold)]" size={36} aria-hidden="true" />
        <p className="font-bold text-white/85">{t("games.roomShare")}</p>
        <p className="bt-gold-text select-all text-5xl font-black tracking-[0.3em]" data-testid="room-code">{code}</p>
        <button type="button" onClick={() => { void navigator.clipboard?.writeText(code); setCopied(true); }} data-testid="room-copy"
                className="inline-flex items-center gap-2 rounded-xl bg-white/10 px-4 py-2 text-sm font-bold ring-1 ring-white/15 hover:bg-white/15">
          {copied ? <Check size={15} aria-hidden="true" /> : <Copy size={15} aria-hidden="true" />} {copied ? t("games.roomCopied") : t("games.roomCopy")}
        </button>
        <p className="flex items-center justify-center gap-2 text-sm text-white/70"><Loader2 className="animate-spin" size={15} aria-hidden="true" /> {t("games.roomWaiting")}</p>
        <button type="button" onClick={onCancel} disabled={busy} data-testid="room-cancel" className="text-sm font-bold text-white/70 underline-offset-4 hover:underline">{t("games.cancel")}</button>
      </div>
    </div>
  );
}

function ResultPanel({ m }: { m: LiveMatch }) {
  const { t } = useTranslation();
  const r = m.result!;
  const title = r.outcome === "win" ? t("games.victory") : r.outcome === "loss" ? t("games.defeat") : r.outcome === "draw" ? t("games.drawResult") : t("games.cancelled");
  return (
    <div className="bt-glass-strong space-y-3 rounded-2xl p-4 text-center shadow-[var(--bt-glow-gold)]" data-testid="match-result" data-outcome={r.outcome}>
      <p className={cn("bt-display text-4xl", r.outcome === "win" ? "bt-gold-text" : r.outcome === "loss" ? "text-[var(--bt-red)]" : "text-white")}>{title}</p>
      {r.reason && REASONS[r.reason] && <p className="text-sm text-white/70">{t(REASONS[r.reason])}</p>}
      {r.outcome !== "cancelled" && (r.rated && r.rating_after !== null ? (
        <p className="text-2xl font-black text-[var(--bt-gold)]" data-testid="rating-change">
          {t("games.elo")} {r.rating_before} → {r.rating_after} <span className={cn("text-base", (r.rating_delta ?? 0) >= 0 ? "text-emerald-300" : "text-red-300")}>({signed(r.rating_delta)})</span>
        </p>
      ) : <p className="text-sm text-white/65" data-testid="unrated-note">{t("games.unrated")}</p>)}
      <div className="flex flex-col gap-2 sm:flex-row">
        {!m.daily.reached && (
          <Link href="/spiele/shashka" prefetch={false} data-testid="result-again" className="bt-btn-start inline-flex flex-1 items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-sm font-black">
            <RotateCcw size={15} aria-hidden="true" /> {t("games.playAgain")}
          </Link>
        )}
        {m.status === "finished" && m.mode !== "bot" && (
          <Link href={`/spiele/shashka/verlauf/${m.id}`} prefetch={false} data-testid="result-replay" className="inline-flex flex-1 items-center justify-center rounded-xl bg-white/10 px-4 py-2.5 text-sm font-bold ring-1 ring-white/15 hover:bg-white/15">
            {t("games.watchReplay")}
          </Link>
        )}
      </div>
    </div>
  );
}

function ReportBox({ id }: { id: string }) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const send = useMutation({ mutationFn: (reason: "cheating" | "abuse" | "other") => reportMatch(id, reason) });
  if (send.isSuccess) return <p className="px-1 text-xs text-white/60" data-testid="report-done">{t("games.reportDone")}</p>;
  return (
    <div className="px-1">
      {!open ? (
        <button type="button" onClick={() => setOpen(true)} data-testid="report-open" className="inline-flex items-center gap-1.5 text-xs font-bold text-white/55 hover:text-white">
          <ShieldAlert size={13} aria-hidden="true" /> {t("games.report")}
        </button>
      ) : (
        <div className="flex flex-wrap gap-2" data-testid="report-options">
          {(["cheating", "abuse", "other"] as const).map((r) => (
            <button key={r} type="button" disabled={send.isPending} onClick={() => send.mutate(r)} className="rounded-lg bg-white/10 px-3 py-1.5 text-xs font-bold hover:bg-white/15">
              {t(r === "cheating" ? "games.reportCheating" : r === "abuse" ? "games.reportAbuse" : "games.reportOther")}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
