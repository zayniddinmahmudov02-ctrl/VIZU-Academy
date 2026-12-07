"use client";

import { useEffect } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";

import { dailyVisit, getWalletSummary } from "@/features/coin/services/coin-service";

/** The real balance from the server (header chip + dashboard widget share one query). `enabled: false` in `off` means the wallet is switched off for everybody. */
export function useWalletSummary() {
  const query = useQuery({ queryKey: ["coin-wallet", "summary"], queryFn: getWalletSummary, retry: false, staleTime: 60_000 });
  const off = (query.error as { response?: { status?: number } } | null)?.response?.status === 403;
  return { ...query, off };
}

/** Tells the server once per browser session that the student is here (the server decides the Tashkent day, the streak and the reward; a repeat changes nothing). */
export function useDailyVisit(): void {
  const qc = useQueryClient();
  useEffect(() => {
    let done = false;
    try { done = sessionStorage.getItem("vc-daily-visit") === new Date().toDateString(); } catch { /* storage blocked: the server ignores repeats anyway */ }
    if (done) return;
    dailyVisit()
      .then((r) => {
        try { sessionStorage.setItem("vc-daily-visit", new Date().toDateString()); } catch { /* ignore */ }
        if (r.new_day) { qc.invalidateQueries({ queryKey: ["coin-wallet"] }); qc.invalidateQueries({ queryKey: ["coin-history"] }); }
      })
      .catch(() => undefined);
  }, [qc]);
}
