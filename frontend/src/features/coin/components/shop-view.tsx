"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import CoinNav from "@/features/coin/components/coin-nav";
import { coinMessage, fmt, fmtDate } from "@/features/coin/lib/format";
import { buyProduct, getInventory, getShop, getShopOrders, getWalletHome, newKey, setEquipped, type ShopProduct } from "@/features/coin/services/coin-service";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

const card = "rounded-card bg-surface-card p-5 shadow-[var(--shadow-card)] ring-1 ring-surface-border";
const primary = "rounded-lg bg-accent-blue px-4 py-2 text-sm font-semibold text-white hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50";
const secondary = "rounded-lg px-4 py-2 text-sm font-semibold text-text-secondary ring-1 ring-surface-border hover:bg-surface-hover disabled:opacity-50";

function ProductCard({ p, balance, onBought }: { p: ShopProduct; balance: number; onBought: (name: string) => void }) {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const [confirming, setConfirming] = useState(false);
  const [key, setKey] = useState(newKey); // one key per purchase intention: a retry of the SAME click can never charge twice
  const [error, setError] = useState("");
  const buy = useMutation({
    mutationFn: () => buyProduct(p.id, key),
    onSuccess: () => {
      setConfirming(false); setError(""); setKey(newKey());
      for (const k of ["coin-shop", "coin-wallet", "coin-inventory", "coin-shop-orders", "coin-history"]) qc.invalidateQueries({ queryKey: [k] });
      onBought(p.name);
    },
    onError: (e) => { setError(coinMessage(t, e)); setConfirming(false); },
  });
  const cannot = p.sold_out || balance < p.price_vc;
  return (
    <li className="flex flex-col rounded-xl bg-surface-hover p-4" data-testid="shop-product">
      <p className="font-semibold text-text-primary">{p.name}</p>
      {p.description && <p className="mt-0.5 text-xs text-text-muted">{p.description}</p>}
      <p className="mt-2 text-xl font-extrabold text-text-primary">{fmt(p.price_vc)} <span className="text-sm text-accent-gold">VC</span></p>
      <p className="text-xs text-text-muted">
        {p.sold_out ? t("coin.soldOut") : p.stock !== null ? t("coin.stockLeft", { n: p.stock }) : ""}{p.owned > 0 ? ` ${t("coin.owned", { n: p.owned })}` : ""}
      </p>
      <div className="mt-3 flex-1" />
      {!confirming ? (
        <button type="button" className={primary} disabled={cannot || buy.isPending} onClick={() => setConfirming(true)} data-testid="shop-buy">{p.sold_out ? t("coin.soldOut") : t("coin.buy")}</button>
      ) : (
        <div className="space-y-2" data-testid="shop-confirm">
          <p className="text-sm text-text-primary">{t("coin.confirmBuy", { name: p.name, price: fmt(p.price_vc) })}</p>
          <div className="flex gap-2">
            <button type="button" className={primary} disabled={buy.isPending} onClick={() => buy.mutate()} data-testid="shop-confirm-yes">{t("coin.confirm")}</button>
            <button type="button" className={secondary} disabled={buy.isPending} onClick={() => setConfirming(false)}>{t("coin.cancel")}</button>
          </div>
        </div>
      )}
      {error && <p className="mt-2 text-xs font-medium text-danger" role="alert" data-testid="shop-error">{error}</p>}
    </li>
  );
}

function Inventory() {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const inventory = useQuery({ queryKey: ["coin-inventory"], queryFn: getInventory });
  const orders = useQuery({ queryKey: ["coin-shop-orders"], queryFn: getShopOrders });
  const equip = useMutation({ mutationFn: (v: { id: string; on: boolean }) => setEquipped(v.id, v.on), onSuccess: () => qc.invalidateQueries({ queryKey: ["coin-inventory"] }) });
  return (
    <div className="grid gap-5 md:grid-cols-2">
      <section className={card} data-testid="shop-inventory">
        <h2 className="text-lg font-bold text-text-primary">{t("coin.inventoryTitle")}</h2>
        {inventory.data && inventory.data.items.length === 0 && <p className="mt-2 text-sm text-text-secondary">{t("coin.inventoryEmpty")}</p>}
        <ul className="mt-2 divide-y divide-surface-border">
          {inventory.data?.items.map((i) => (
            <li key={i.product_id} className="flex items-center justify-between gap-2 py-2">
              <div className="min-w-0"><p className="truncate text-sm font-medium text-text-primary">{i.name}</p><p className="text-xs text-text-muted">×{i.quantity}{i.equipped ? ` · ${t("coin.equipped")}` : ""}</p></div>
              <button type="button" className={secondary} onClick={() => equip.mutate({ id: i.product_id, on: !i.equipped })}>{i.equipped ? t("coin.unequip") : t("coin.equip")}</button>
            </li>
          ))}
        </ul>
      </section>
      <section className={card} data-testid="shop-orders">
        <h2 className="text-lg font-bold text-text-primary">{t("coin.shopOrdersTitle")}</h2>
        {orders.data && orders.data.items.length === 0 && <p className="mt-2 text-sm text-text-secondary">{t("coin.inventoryEmpty")}</p>}
        <ul className="mt-2 divide-y divide-surface-border">
          {orders.data?.items.map((o) => (
            <li key={o.id} className="py-2">
              <div className="flex justify-between gap-2 text-sm"><span className="font-medium text-text-primary">{o.product_name}{o.quantity > 1 ? ` ×${o.quantity}` : ""}</span><span className="text-text-secondary">−{fmt(o.price_vc)} VC</span></div>
              <p className="text-xs text-text-muted">{t(`coin.shopORDER_${o.status}`)} · {fmtDate(o.created_at)}</p>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}

/** /coin-shop — products bought with VC. Prices, stock and the debit are decided by the server; the browser only confirms the purchase with a fresh idempotency key. */
export default function ShopView() {
  const { t } = useTranslation();
  const [category, setCategory] = useState("");
  const [notice, setNotice] = useState("");
  const wallet = useQuery({ queryKey: ["coin-wallet"], queryFn: getWalletHome, retry: false });
  const shop = useQuery({ queryKey: ["coin-shop", category], queryFn: () => getShop(category || undefined), retry: false });
  const off = (shop.error as { response?: { status?: number } } | null)?.response?.status === 403;
  const balance = wallet.data?.wallet.available ?? 0;

  return (
    <div className="mx-auto w-full max-w-4xl space-y-5" data-testid="shop-page">
      <CoinNav />
      <div className="text-center">
        <h2 className="text-xl font-bold text-text-primary">{t("coin.shopTitle")}</h2>
        <p className="mt-1 text-sm text-text-secondary">{t("coin.shopLead")}</p>
        {wallet.data && <p className="mt-2 inline-block rounded-full bg-surface-card px-4 py-1 text-sm font-bold text-text-primary ring-1 ring-surface-border" data-testid="shop-balance">{fmt(balance)} VC</p>}
      </div>
      {notice && <p className="rounded-xl bg-success/15 p-3 text-center text-sm font-semibold text-text-primary" role="status" data-testid="shop-notice">{t("coin.bought")} {notice}</p>}
      {off && <p className={cn(card, "text-sm text-text-secondary")} data-testid="shop-disabled">{t("coin.shopOff")}</p>}
      {shop.isLoading && <div className="h-32 animate-pulse rounded-card bg-surface-hover" aria-busy="true" />}
      {shop.isError && !off && <p className={cn(card, "text-sm text-danger")}>{t("coin.loadError")}</p>}
      {shop.data && (
        <>
          <div className="flex gap-1 overflow-x-auto" role="tablist">
            {["", ...shop.data.categories].map((c) => (
              <button key={c || "all"} type="button" role="tab" aria-selected={category === c} onClick={() => setCategory(c)} data-testid={`shop-cat-${c || "all"}`}
                      className={cn("shrink-0 rounded-full px-3 py-1 text-xs font-semibold", category === c ? "bg-accent-blue text-white" : "bg-surface-card text-text-secondary ring-1 ring-surface-border")}>{t(`coin.cat${c || "All"}`)}</button>
            ))}
          </div>
          {shop.data.items.length === 0 ? (
            <p className={cn(card, "text-sm text-text-secondary")} data-testid="shop-empty">{t("coin.shopEmpty")}</p>
          ) : (
            <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {shop.data.items.map((p) => <ProductCard key={p.id} p={p} balance={balance} onBought={setNotice} />)}
            </ul>
          )}
        </>
      )}
      {shop.data && <Inventory />}
    </div>
  );
}
