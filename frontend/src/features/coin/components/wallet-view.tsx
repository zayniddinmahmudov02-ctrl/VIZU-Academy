"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import HowPanel from "@/features/coin/components/how-view";
import ShopPanel from "@/features/coin/components/shop-view";
import { coinMessage, fmt, fmtDate } from "@/features/coin/lib/format";
import {
  cancelPurchaseOrder, createPurchaseOrder, getPackages, getPurchaseOrders, getTransactions, getWalletHome, submitPayment,
  type CoinPackage, type PurchaseOrder, type WalletSummary,
} from "@/features/coin/services/coin-service";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

const card = "rounded-card bg-surface-card p-5 shadow-[var(--shadow-card)] ring-1 ring-surface-border";
const primary = "rounded-lg bg-accent-blue px-4 py-2 text-sm font-semibold text-white hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50";
const secondary = "rounded-lg px-4 py-2 text-sm font-semibold text-text-secondary ring-1 ring-surface-border hover:bg-surface-hover disabled:opacity-50";
const KINDS = ["", "reward", "purchase", "spend", "cashout", "admin"] as const;
const KIND_KEY: Record<string, string> = { "": "kindAll", reward: "kindReward", purchase: "kindPurchase", spend: "kindSpend", cashout: "kindCashout", admin: "kindAdmin" };

const TABS = [{ id: "balance", key: "coin.tabBalance" }, { id: "how", key: "coin.tabHow" }, { id: "shop", key: "coin.tabShop" }] as const;
type TabId = (typeof TABS)[number]["id"];

/** The server's transaction status as text (unknown values are shown as they are). */
function txStatus(t: (key: string) => string, status: string): string {
  const key = `coin.txst.${status}`;
  const text = t(key);
  return text === key ? status : text;
}

function Balances({ w }: { w: WalletSummary }) {
  const { t } = useTranslation();
  const items: [string, number, string][] = [
    ["coin.balanceAvailable", w.available, "available"], ["coin.balanceEarned", w.earned, "earned"], ["coin.balancePurchased", w.purchased, "purchased"],
    ["coin.balancePromo", w.promotional, "promo"], ["coin.balanceReserved", w.reserved, "reserved"],
  ];
  return (
    <section className={card} data-testid="wallet-balances">
      <p className="text-sm font-medium text-text-secondary">{t("coin.balanceTotal")}</p>
      <p className="mt-1 text-4xl font-extrabold tracking-tight text-text-primary" data-testid="wallet-total">{fmt(w.total)} <span className="text-lg font-bold text-accent-gold">VC</span></p>
      <p className="text-sm font-medium text-text-secondary" data-testid="wallet-total-uzs">{t("coin.inUzs", { uzs: fmt(w.total_uzs) })}</p>
      {w.last_reward && (
        <p className="mt-2 text-xs text-text-muted" data-testid="wallet-last-reward">{t("coin.lastRewardLine", { n: fmt(w.last_reward.amount), label: w.last_reward.label })}</p>
      )}
      <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-5">
        {items.map(([key, value, id]) => (
          <div key={id} className="rounded-xl bg-surface-hover p-3" data-testid={`wallet-${id}`}>
            <p className="text-xs text-text-muted">{t(key)}</p>
            <p className="text-lg font-bold text-text-primary">{fmt(value)}</p>
          </div>
        ))}
      </div>
      <p className="mt-3 text-xs text-text-muted">{t("coin.balanceHint")}</p>
      <p className="mt-1 text-xs text-text-muted" data-testid="wallet-rate-note">{t("coin.rateNote")}</p>
    </section>
  );
}

function OrderRow({ order }: { order: PurchaseOrder }) {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const [note, setNote] = useState("");
  const [error, setError] = useState("");
  const refresh = () => { qc.invalidateQueries({ queryKey: ["coin-orders"] }); qc.invalidateQueries({ queryKey: ["coin-wallet"] }); };
  const pay = useMutation({ mutationFn: () => submitPayment(order.id, note.trim()), onSuccess: () => { setError(""); refresh(); }, onError: (e) => setError(coinMessage(t, e)) });
  const cancel = useMutation({ mutationFn: () => cancelPurchaseOrder(order.id), onSuccess: refresh, onError: (e) => setError(coinMessage(t, e)) });
  return (
    <li className="rounded-xl bg-surface-hover p-3 text-sm" data-testid="coin-order" data-status={order.status}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="font-semibold text-text-primary">{order.package_name} · {fmt(order.vc_amount)}{order.bonus_vc ? ` +${fmt(order.bonus_vc)}` : ""} VC</span>
        <span className="text-xs font-semibold text-text-secondary">{t(`coin.order${order.status}`)}</span>
      </div>
      <p className="mt-0.5 text-xs text-text-muted">{fmt(order.price_uzs)} {t("coin.uzs")} · {fmtDate(order.created_at)}</p>
      {order.status === "PENDING" && (
        <div className="mt-3 space-y-2">
          <label className="block text-xs text-text-secondary" htmlFor={`note-${order.id}`}>{t("coin.orderPayNote")}</label>
          <input id={`note-${order.id}`} value={note} onChange={(e) => setNote(e.target.value)} maxLength={300} data-testid="coin-order-note"
                 className="w-full rounded-lg bg-surface-card px-3 py-2 text-sm text-text-primary ring-1 ring-surface-border outline-none focus:ring-2 focus:ring-accent-blue" />
          <div className="flex flex-wrap gap-2">
            <button type="button" className={primary} disabled={note.trim().length < 5 || pay.isPending} onClick={() => pay.mutate()} data-testid="coin-order-send">{t("coin.orderSendNote")}</button>
            <button type="button" className={secondary} disabled={cancel.isPending} onClick={() => cancel.mutate()}>{t("coin.orderCancel")}</button>
          </div>
        </div>
      )}
      {order.status_reason && order.status !== "PAID" && <p className="mt-2 text-xs text-text-secondary">{order.status_reason}</p>}
      {error && <p className="mt-2 text-xs font-medium text-danger" role="alert">{error}</p>}
    </li>
  );
}

function Packages({ enabled }: { enabled: boolean }) {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const [error, setError] = useState("");
  const packages = useQuery({ queryKey: ["coin-packages"], queryFn: getPackages, enabled });
  const orders = useQuery({ queryKey: ["coin-orders"], queryFn: getPurchaseOrders });
  const order = useMutation({
    mutationFn: (p: CoinPackage) => createPurchaseOrder(p.id),
    onSuccess: () => { setError(""); qc.invalidateQueries({ queryKey: ["coin-orders"] }); },
    onError: (e) => setError(coinMessage(t, e)),
  });
  const open = orders.data?.items.filter((o) => o.status === "PENDING" || o.status === "AWAITING_REVIEW") ?? [];
  const past = orders.data?.items.filter((o) => o.status !== "PENDING" && o.status !== "AWAITING_REVIEW") ?? [];

  return (
    <section className={card} data-testid="coin-packages">
      <h2 className="text-lg font-bold text-text-primary">{t("coin.packagesTitle")}</h2>
      {!enabled && <p className="mt-2 text-sm text-text-secondary">{t("coin.packagesOff")}</p>}
      {enabled && packages.isLoading && <p className="mt-2 text-sm text-text-secondary">{t("coin.loading")}</p>}
      {enabled && packages.data && packages.data.items.length === 0 && <p className="mt-2 text-sm text-text-secondary">{t("coin.packagesEmpty")}</p>}
      {enabled && packages.data && packages.data.items.length > 0 && (
        <>
          <ul className="mt-3 grid gap-3 sm:grid-cols-2">
            {packages.data.items.map((p) => (
              <li key={p.id} className="relative rounded-xl bg-surface-hover p-4" data-testid="coin-package">
                {p.promo_label && <span className="absolute right-3 top-3 rounded-full bg-accent-gold-soft px-2 py-0.5 text-[10px] font-bold text-accent-gold">{p.promo_label}</span>}
                <p className="font-semibold text-text-primary">{p.name}</p>
                <p className="text-2xl font-extrabold text-text-primary">{fmt(p.vc_amount)} <span className="text-sm text-accent-gold">VC</span></p>
                {p.bonus_vc > 0 && <p className="text-xs font-semibold text-success">{t("coin.bonus", { bonus: fmt(p.bonus_vc) })}</p>}
                {p.description && <p className="mt-1 text-xs text-text-muted">{p.description}</p>}
                <div className="mt-3 flex items-center justify-between gap-2">
                  <span className="text-sm font-bold text-text-primary">{fmt(p.price_uzs)} {t("coin.uzs")}</span>
                  <button type="button" className={primary} disabled={order.isPending} onClick={() => order.mutate(p)} data-testid="coin-package-buy">{t("coin.buyPackage")}</button>
                </div>
              </li>
            ))}
          </ul>
          {packages.data.instructions && (
            <div className="mt-4 rounded-xl bg-surface-hover p-3 text-sm text-text-secondary" data-testid="coin-instructions">
              <p className="font-semibold text-text-primary">{t("coin.orderHow")}</p>
              <p className="mt-1 whitespace-pre-line">{packages.data.instructions}</p>
              <p className="mt-2 text-xs text-text-muted">{t("coin.orderManualHint")}</p>
            </div>
          )}
        </>
      )}
      {error && <p className="mt-3 text-sm font-medium text-danger" role="alert">{error}</p>}
      {(open.length > 0 || past.length > 0) && (
        <div className="mt-5">
          <h3 className="text-sm font-bold text-text-primary">{t("coin.ordersTitle")}</h3>
          <ul className="mt-2 space-y-2">{[...open, ...past.slice(0, 5)].map((o) => <OrderRow key={o.id} order={o} />)}</ul>
        </div>
      )}
    </section>
  );
}

function History() {
  const { t } = useTranslation();
  const [page, setPage] = useState(1);
  const [kind, setKind] = useState<string>("");
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const history = useQuery({ queryKey: ["coin-history", page, kind, from, to], queryFn: () => getTransactions(page, kind || undefined, from || undefined, to || undefined), placeholderData: (prev) => prev });
  const pages = history.data ? Math.max(1, Math.ceil(history.data.total / history.data.page_size)) : 1;
  return (
    <section className={card} data-testid="coin-history">
      <h2 className="text-lg font-bold text-text-primary">{t("coin.historyTitle")}</h2>
      <div className="mt-3 flex gap-1 overflow-x-auto" role="tablist">
        {KINDS.map((k) => (
          <button key={k} type="button" role="tab" aria-selected={kind === k} onClick={() => { setKind(k); setPage(1); }} data-testid={`coin-kind-${k || "all"}`}
                  className={cn("shrink-0 rounded-full px-3 py-1 text-xs font-semibold", kind === k ? "bg-accent-blue text-white" : "bg-surface-hover text-text-secondary")}>{t(`coin.${KIND_KEY[k]}`)}</button>
        ))}
      </div>
      <div className="mt-3 flex flex-wrap items-end gap-2" data-testid="coin-history-dates">
        <label className="text-xs text-text-secondary">{t("coin.filterFrom")}
          <input type="date" value={from} max={to || undefined} onChange={(e) => { setFrom(e.target.value); setPage(1); }} data-testid="coin-date-from"
                 className="mt-0.5 block rounded-lg bg-surface-hover px-2 py-1.5 text-sm text-text-primary ring-1 ring-surface-border" />
        </label>
        <label className="text-xs text-text-secondary">{t("coin.filterTo")}
          <input type="date" value={to} min={from || undefined} onChange={(e) => { setTo(e.target.value); setPage(1); }} data-testid="coin-date-to"
                 className="mt-0.5 block rounded-lg bg-surface-hover px-2 py-1.5 text-sm text-text-primary ring-1 ring-surface-border" />
        </label>
        {(from || to) && <button type="button" className={secondary} onClick={() => { setFrom(""); setTo(""); setPage(1); }} data-testid="coin-date-reset">{t("coin.filterReset")}</button>}
      </div>
      {history.isLoading && <p className="mt-3 text-sm text-text-secondary">{t("coin.loading")}</p>}
      {history.isError && <p className="mt-3 text-sm text-danger">{t("coin.loadError")}</p>}
      {history.data && history.data.items.length === 0 && <p className="mt-3 text-sm text-text-secondary" data-testid="coin-history-empty">{t("coin.historyEmpty")}</p>}
      {history.data && history.data.items.length > 0 && (
        <ul className="mt-3 divide-y divide-surface-border">
          {history.data.items.map((tx) => (
            <li key={tx.id} className="flex items-center justify-between gap-3 py-2.5" data-testid="coin-tx">
              <div className="min-w-0">
                <p className="truncate text-sm font-medium text-text-primary">{tx.description}</p>
                <p className="text-xs text-text-muted">{fmtDate(tx.created_at)}{tx.category ? ` · ${t(`coin.cat${tx.category}`)}` : ""} · {txStatus(t, tx.status)}</p>
                <p className="truncate text-[11px] text-text-muted" data-testid="coin-tx-ref">{t("coin.txRef")}: {tx.reference}</p>
              </div>
              <div className="shrink-0 text-right">
                {tx.effect !== 0 ? (
                  <p className={cn("text-sm font-bold", tx.effect > 0 ? "text-success" : "text-danger")}>{tx.effect > 0 ? "+" : "−"}{fmt(Math.abs(tx.effect))} VC</p>
                ) : (
                  <p className="text-sm font-bold text-text-secondary">{fmt(tx.amount)} VC</p>
                )}
                {tx.reserved_effect !== 0 && <p className="text-xs text-text-muted">{t("coin.reserved")}: {tx.reserved_effect > 0 ? "+" : "−"}{fmt(Math.abs(tx.reserved_effect))}</p>}
              </div>
            </li>
          ))}
        </ul>
      )}
      {pages > 1 && (
        <div className="mt-3 flex items-center justify-between">
          <button type="button" className={secondary} disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>{t("coin.prev")}</button>
          <span className="text-xs text-text-muted">{page} / {pages}</span>
          <button type="button" className={secondary} disabled={page >= pages} onClick={() => setPage((p) => p + 1)}>{t("coin.next")}</button>
        </div>
      )}
    </section>
  );
}

/** /wallet — three tabs: Balans (balances by origin, VC packages, history), Qanday ishlaydi? (rules + reward table) and Shop. All numbers come from the server; the tab is in the URL (?tab=how|shop). */
export default function WalletView() {
  const { t } = useTranslation();
  const router = useRouter();
  const raw = useSearchParams().get("tab");
  const tab: TabId = TABS.some((x) => x.id === raw) ? (raw as TabId) : "balance";
  const home = useQuery({ queryKey: ["coin-wallet"], queryFn: getWalletHome, retry: false });
  const off = (home.error as { response?: { status?: number } } | null)?.response?.status === 403;
  const w = home.data?.wallet;
  const statusKey = w && w.status !== "ACTIVE" ? `coin.status${w.status[0] + w.status.slice(1).toLowerCase()}` : null;

  return (
    <div className="mx-auto w-full max-w-4xl space-y-5" data-testid="wallet-page" data-tab={tab}>
      <nav className="mx-auto flex w-full max-w-xl gap-1 rounded-xl bg-surface-card p-1 ring-1 ring-surface-border" role="tablist" aria-label="VIZU Coin" data-testid="wallet-tabs">
        {TABS.map(({ id, key }) => (
          <button key={id} type="button" role="tab" aria-selected={tab === id} data-testid={`wallet-tab-${id}`} onClick={() => router.replace(id === "balance" ? "/wallet" : `/wallet?tab=${id}`, { scroll: false })}
                  className={cn("min-h-[44px] flex-1 rounded-lg px-2 py-2 text-sm font-semibold transition-colors", tab === id ? "bg-accent-blue text-white" : "text-text-secondary hover:bg-surface-hover")}>{t(key)}</button>
        ))}
      </nav>
      {tab === "how" && <HowPanel />}
      {tab === "shop" && <ShopPanel />}
      {tab === "balance" && (
        <>
          <p className="text-center text-sm text-text-secondary">{t("coin.walletLead")}</p>
          {home.isLoading && <div className="h-40 animate-pulse rounded-card bg-surface-hover" aria-busy="true" />}
          {off && <p className={cn(card, "text-sm text-text-secondary")} data-testid="wallet-disabled">{t("coin.walletDisabled")}</p>}
          {home.isError && !off && <p className={cn(card, "text-sm text-danger")}>{t("coin.loadError")} <button type="button" className="font-semibold underline" onClick={() => home.refetch()}>{t("coin.retry")}</button></p>}
          {w && (
            <>
              {statusKey && (
                <p className="rounded-xl bg-warning/15 p-3 text-sm font-medium text-text-primary" role="status" data-testid="wallet-status-banner">
                  {t(statusKey)}{w.status_reason ? ` ${t("coin.statusReason", { reason: w.status_reason })}` : ""}
                </p>
              )}
              <Balances w={w} />
              <Packages enabled={home.data!.purchases_enabled} />
              <History />
              <p className="text-center text-xs text-text-muted"><Link href="/wallet/withdraw" className="font-semibold underline" data-testid="wallet-withdraw-link">{t("coin.navWithdraw")}</Link></p>
            </>
          )}
        </>
      )}
    </div>
  );
}
