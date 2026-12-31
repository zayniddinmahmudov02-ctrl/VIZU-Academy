"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { cardQueue, freshMoves, lastPly, mergeMoves, pollMs } from "@/features/games/checkers/lib/board";
import { drawAction, getMatch, resign, sendMove, type MatchState, type MoveRow } from "@/features/games/checkers/services/checkers-service";

export const CHECKERS_HOME_KEY = ["checkers-home"] as const;

/** A match state as the screen uses it: all moves seen so far (merged by ply) and the time the state was received (for the running clock). */
export type LiveMatch = MatchState & { received_at: number };

/** Polls one match (the server is the judge and the clock). Moves arrive with `since=<last ply known>`, so a poll carries only new moves with their cards.
 * The word card of a move (every 3rd ply) is queued exactly once, when its ply is first seen;the first load only records the current ply, so a refresh or a
 * reconnect never replays old cards. Responses of the player's own actions go through the same path, so both players see the same cards. */
export function useCheckersMatch(id: string) {
  const qc = useQueryClient();
  const key = ["checkers-match", id] as const;
  const movesRef = useRef<MoveRow[]>([]);
  const shownRef = useRef<number | null>(null);
  const [cards, setCards] = useState<MoveRow[]>([]);
  const [hidden, setHidden] = useState(false);

  useEffect(() => {
    const on = () => setHidden(document.hidden);
    document.addEventListener("visibilitychange", on);
    return () => document.removeEventListener("visibilitychange", on);
  }, []);

  /** Merge a server state into the cache, never going back in time (a slow poll that started before a move must not undo it). */
  const absorb = useCallback((s: MatchState): LiveMatch => {
    const prev = qc.getQueryData<LiveMatch>(key);
    if (prev && prev.ply > s.ply) return prev;
    movesRef.current = mergeMoves(movesRef.current, s.moves);
    if (shownRef.current === null) {
      shownRef.current = s.ply;
    } else {
      const fresh = cardQueue(freshMoves(movesRef.current, shownRef.current));
      shownRef.current = Math.max(shownRef.current, lastPly(movesRef.current));
      if (fresh.length) setCards((q) => [...q, ...fresh].slice(-2));
    }
    return { ...s, moves: movesRef.current, received_at: Date.now() };
    // eslint-disable-next-line react-hooks/exhaustive-deps -- `key` is rebuilt from `id` on every render
  }, [qc, id]);

  const query = useQuery({
    queryKey: key,
    queryFn: async ({ signal }) => absorb(await getMatch(id, lastPly(movesRef.current), signal)),
    refetchInterval: (q) => pollMs(q.state.data?.status === "queued" ? "waiting" : q.state.data?.status, hidden),
    refetchIntervalInBackground: true,
    retry: 3,
    retryDelay: 800,
  });

  const store = useCallback((s: MatchState) => qc.setQueryData(key, absorb(s)),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [qc, absorb]);

  const move = useMutation({
    mutationFn: ({ ply, path }: { ply: number; path: number[] }) => sendMove(id, ply, path),
    onSuccess: store,
    onError: () => query.refetch(), // a refused move (stale, not your turn) → show the real position
  });
  const giveUp = useMutation({ mutationFn: () => resign(id), onSuccess: store, onError: () => query.refetch() });
  const draw = useMutation({ mutationFn: (action: "offer" | "accept" | "decline") => drawAction(id, action), onSuccess: store, onError: () => query.refetch() });

  const status = query.data?.status;
  useEffect(() => {
    if (status === "finished" || status === "cancelled") qc.invalidateQueries({ queryKey: CHECKERS_HOME_KEY });
  }, [status, qc]);

  const nextCard = useCallback(() => setCards((q) => q.slice(1)), []);

  return { ...query, match: query.data as LiveMatch | undefined, move, giveUp, draw, card: cards[0] ?? null, nextCard };
}
