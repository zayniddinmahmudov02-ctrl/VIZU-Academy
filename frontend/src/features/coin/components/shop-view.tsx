"use client";

/* eslint-disable @next/next/no-img-element -- product pictures come from the API (re-encoded WebP, random names) */

import { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import CatalogView from "@/features/coin/components/catalog-view";
import { CosmeticPreview } from "@/features/coin/components/cosmetics";
import { coinMessage, fmt, fmtDate } from "@/features/coin/lib/format";
import {
  buyCourseWithVc, buyProduct, getInventory, getMyPromoCodes, getShop, getShopOrders, getVcCourses, getWalletHome, newKey, setEquipped, type ShopProduct, type VcCourse,
} from "@/features/coin/services/coin-service";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

const card = "rounded-card bg-surface-card p-5 shadow-[var(--shadow-card)] ring-1 ring-surface-border";
const primary = "rounded-lg bg-accent-blue px-4 py-2 text-sm font-semibold text-white hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50";
const secondary = "rounded-lg px-4 py-2 text-sm font-semibold text-text-secondary ring-1 ring-surface-border hover:bg-surface-hover disabled:opacity-50";
const WALLET_KEYS = ["coin-shop", "coin-wallet", "coin-inventory", "coin-shop-orders", "coin-history", "coin-equipped", "coin-vc-courses", "coin-promo-codes"];

function ProductCard({ p, balance, onBought }: { p: ShopProduct; balance: number; onBought: (name: string) => void }) {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const [confirming, setConfirming] = useState(false);
  const [preview, setPreview] = useState(false);
  const [key, setKey] = useState(newKey); // one key per purchase intention: a retry of the SAME click can never charge twice
  const [error, setError] = useState("");
  const buy = useMutation({
    mutationFn: () => buyProduct(p.id, key),
    onSuccess: () => {
      setConfirming(false); setError(""); setKey(newKey());
      for (const k of WALLET_KEYS) qc.invalidateQueries({ queryKey: [k] });
      onBought(p.name);
    },
    onError: (e) => { setError(coinMessage(t, e)); setConfirming(false); },
  });
  const cosmetic = p.category === "BACKGROUND" || p.category === "FRAME";
  const limitReached = p.per_user_limit !== null && p.owned >= p.per_user_limit;
  const missing = Math.max(0, p.price_vc - balance);
  const cannot = p.sold_out || limitReached || missing > 0;
  return (
    <li className="flex flex-col rounded-xl bg-surface-hover p-4" data-testid="shop-product" data-owned={limitReached ? "1" : "0"}>
      {cosmetic && preview && <div className="mb-3"><CosmeticPreview category={p.category} style={p.style} name={p.name} /></div>}
      {p.image_url && !cosmetic && <img src={p.image_url} alt={p.name} loading="lazy" className="mb-3 h-32 w-full rounded-lg object-cover" data-testid="shop-product-image" />}
      <p className="font-semibold text-text-primary">{p.name}</p>
      {p.category === "PROMO" && p.discount_percent ? (
        <>
          <p className="mt-1 inline-block self-start rounded-full bg-accent-gold/20 px-2 py-0.5 text-xs font-bold text-text-primary" data-testid="shop-promo-badge">{t("coin.promoBadge", { n: p.discount_percent })}</p>
          <p className="mt-1 text-xs text-text-muted">{t("coin.promoNote", { n: p.discount_percent })}</p>
        </>
      ) : p.description && <p className="mt-0.5 text-xs text-text-muted">{p.description}</p>}
      <p className="mt-2 text-xl font-extrabold text-text-primary">{fmt(p.price_vc)} <span className="text-sm text-accent-gold">VC</span></p>
      <p className="text-xs text-text-muted" data-testid="shop-price-uzs">{t("coin.inUzs", { uzs: fmt(p.price_uzs) })}</p>
      <p className="text-xs text-text-muted">
        {p.sold_out ? t("coin.soldOut") : p.stock !== null ? t("coin.stockLeft", { n: p.stock }) : ""}{p.owned > 0 ? ` ${t("coin.owned", { n: p.owned })}` : ""}
      </p>
      {missing > 0 && !limitReached && (
        <p className="mt-1 text-xs font-medium text-danger" data-testid="shop-insufficient">
          {t("coin.shopNeedMore", { n: fmt(missing) })} · <Link href="/wallet?tab=how" className="underline">{t("coin.shopHowLink")}</Link>
        </p>
      )}
      <div className="mt-3 flex-1" />
      {cosmetic && (
        <button type="button" className={cn(secondary, "mb-2")} onClick={() => setPreview((v) => !v)} data-testid="shop-preview-toggle">{preview ? t("coin.shopPreviewClose") : t("coin.shopPreview")}</button>
      )}
      {!confirming ? (
        <button type="button" className={primary} disabled={cannot || buy.isPending} onClick={() => setConfirming(true)} data-testid="shop-buy">
          {limitReached ? t("coin.shopOwned") : p.sold_out ? t("coin.soldOut") : t("coin.buy")}
        </button>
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

function CourseCard({ c, balance, onBought }: { c: VcCourse; balance: number; onBought: (name: string) => void }) {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const [confirming, setConfirming] = useState(false);
  const [key, setKey] = useState(newKey);
  const [error, setError] = useState("");
  const name = c.label ?? c.code;
  const buy = useMutation({
    mutationFn: () => buyCourseWithVc(c.code, key),
    onSuccess: () => { setConfirming(false); setError(""); setKey(newKey()); for (const k of [...WALLET_KEYS, "lms-levels", "purchases"]) qc.invalidateQueries({ queryKey: [k] }); onBought(name); },
    onError: (e) => { setError(coinMessage(t, e)); setConfirming(false); },
  });
  const missing = Math.max(0, c.price_vc - balance);
  return (
    <li className="flex flex-col rounded-xl bg-surface-hover p-4" data-testid="vc-course" data-code={c.code}>
      <p className="font-semibold text-text-primary">{name}</p>
      <p className="text-xs text-text-muted">{t("coin.courseDays", { n: c.duration_days })}</p>
      <p className="mt-2 text-xl font-extrabold text-text-primary" data-testid="vc-course-price">{fmt(c.price_vc)} <span className="text-sm text-accent-gold">VC</span></p>
      <p className="text-xs text-text-muted">{t("coin.inUzs", { uzs: fmt(c.price_uzs) })}</p>
      <p className="mt-1 text-xs text-text-secondary">{t("coin.courseBalance", { vc: fmt(balance) })}</p>
      {!c.owned && missing === 0 && <p className="text-xs text-text-secondary" data-testid="vc-course-after">{t("coin.courseAfter", { vc: fmt(c.balance_after) })}</p>}
      {!c.owned && missing > 0 && (
        <p className="mt-1 text-xs font-medium text-danger" data-testid="vc-course-insufficient">
          {t("coin.shopNeedMore", { n: fmt(missing) })} · <Link href="/wallet?tab=how" className="underline">{t("coin.shopHowLink")}</Link>
        </p>
      )}
      <div className="mt-3 flex-1" />
      {c.owned ? (
        <p className="rounded-lg bg-success/15 px-3 py-2 text-center text-sm font-semibold text-text-primary">{t("coin.courseOwned")}</p>
      ) : !confirming ? (
        <button type="button" className={primary} disabled={missing > 0 || buy.isPending} onClick={() => setConfirming(true)} data-testid="vc-course-buy">{t("coin.courseBuy")}</button>
      ) : (
        <div className="space-y-2" data-testid="vc-course-confirm">
          <p className="text-sm text-text-primary">{t("coin.courseConfirm", { name, vc: fmt(c.price_vc), uzs: fmt(c.price_uzs) })}</p>
          <div className="flex gap-2">
            <button type="button" className={primary} disabled={buy.isPending} onClick={() => buy.mutate()} data-testid="vc-course-confirm-yes">{t("coin.confirm")}</button>
            <button type="button" className={secondary} disabled={buy.isPending} onClick={() => setConfirming(false)}>{t("coin.cancel")}</button>
          </div>
        </div>
      )}
      {error && <p className="mt-2 text-xs font-medium text-danger" role="alert" data-testid="vc-course-error">{error}</p>}
    </li>
  );
}

/** Courses an administrator allowed to be paid with VC: UZS price, VC price, balance, balance after the purchase, and an explicit confirmation. Hidden when there are none. */
function VcCourses({ onBought }: { onBought: (name: string) => void }) {
  const { t } = useTranslation();
  const courses = useQuery({ queryKey: ["coin-vc-courses"], queryFn: getVcCourses, retry: false });
  if (!courses.data || !courses.data.enabled) return null;
  return (
    <section className={card} data-testid="vc-courses">
      <h2 className="text-lg font-bold text-text-primary">{t("coin.coursesTitle")}</h2>
      <p className="text-sm text-text-secondary">{t("coin.coursesLead")}</p>
      {courses.data.items.length === 0 ? (
        <p className="mt-3 text-sm text-text-secondary" data-testid="vc-courses-empty">{t("coin.coursesEmpty")}</p>
      ) : (
        <ul className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {courses.data.items.map((c) => <CourseCard key={c.code} c={c} balance={courses.data.balance} onBought={onBought} />)}
        </ul>
      )}
    </section>
  );
}

/** The student's own discount codes bought with VC: copy one and enter it at the VIZU Pay checkout of a course. Hidden until the first code exists. */
function PromoCodes() {
  const { t } = useTranslation();
  const [copied, setCopied] = useState("");
  const codes = useQuery({ queryKey: ["coin-promo-codes"], queryFn: getMyPromoCodes, retry: false });
  if (!codes.data || codes.data.items.length === 0) return null;
  const copy = (code: string) => { navigator.clipboard?.writeText(code).then(() => { setCopied(code); setTimeout(() => setCopied(""), 2000); }).catch(() => undefined); };
  return (
    <section className={card} data-testid="shop-promo-codes">
      <h2 className="text-lg font-bold text-text-primary">{t("coin.promoTitle")}</h2>
      <p className="text-sm text-text-secondary">{t("coin.promoLead")}</p>
      <ul className="mt-2 divide-y divide-surface-border">
        {codes.data.items.map((c) => (
          <li key={c.code} className="flex flex-wrap items-center justify-between gap-2 py-2" data-testid="shop-promo-code" data-status={c.status}>
            <div className="min-w-0">
              <p className="font-mono text-sm font-bold tracking-wide text-text-primary">{c.code}</p>
              <p className="text-xs text-text-muted">−{c.discount_percent}% · {t(`coin.promoStatus_${c.status}`)} · {fmtDate(c.created_at)}</p>
            </div>
            {c.status === "available" && <button type="button" className={secondary} onClick={() => copy(c.code)} data-testid="shop-promo-copy">{copied === c.code ? t("coin.promoCopied") : t("coin.promoCopy")}</button>}
          </li>
        ))}
      </ul>
    </section>
  );
}

function Inventory() {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const inventory = useQuery({ queryKey: ["coin-inventory"], queryFn: getInventory });
  const orders = useQuery({ queryKey: ["coin-shop-orders"], queryFn: getShopOrders });
  const equip = useMutation({
    mutationFn: (v: { id: string; on: boolean }) => setEquipped(v.id, v.on),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["coin-inventory"] }); qc.invalidateQueries({ queryKey: ["coin-equipped"] }); },
  });
  const hasItems = (inventory.data?.items.length ?? 0) > 0; // the Shop sells no profile decorations any more: the inventory card only shows for items bought earlier
  return (
    <div className={cn("grid gap-5", hasItems && "md:grid-cols-2")}>
      {hasItems && <section className={card} data-testid="shop-inventory">
        <h2 className="text-lg font-bold text-text-primary">{t("coin.inventoryTitle")}</h2>
        <ul className="mt-2 divide-y divide-surface-border">
          {inventory.data?.items.map((i) => (
            <li key={i.product_id} className="flex items-center justify-between gap-2 py-2" data-testid="shop-item" data-equipped={i.equipped ? "1" : "0"}>
              <div className="min-w-0"><p className="truncate text-sm font-medium text-text-primary">{i.name}</p><p className="text-xs text-text-muted">×{i.quantity}{i.equipped ? ` · ${t("coin.equipped")}` : ""}</p></div>
              <button type="button" className={secondary} disabled={equip.isPending} onClick={() => equip.mutate({ id: i.product_id, on: !i.equipped })} data-testid="shop-equip">{i.equipped ? t("coin.unequip") : t("coin.equip")}</button>
            </li>
          ))}
        </ul>
      </section>}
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

/** The "Shop" tab of /wallet — VC-enabled courses and products bought with VC. Prices, stock and the debit are decided by the server; the browser only confirms the purchase with a fresh idempotency key. */
export default function ShopPanel() {
  const { t } = useTranslation();
  const [category, setCategory] = useState("");
  const [notice, setNotice] = useState("");
  const wallet = useQuery({ queryKey: ["coin-wallet"], queryFn: getWalletHome, retry: false });
  const shop = useQuery({ queryKey: ["coin-shop", category], queryFn: () => getShop(category || undefined), retry: false });
  const off = (shop.error as { response?: { status?: number } } | null)?.response?.status === 403;
  const balance = wallet.data?.wallet.available ?? 0;

  return (
    <div className="space-y-5" data-testid="shop-page">
      <div className="text-center">
        <h2 className="text-xl font-bold text-text-primary">{t("coin.shopTitle")}</h2>
        <p className="mt-1 text-sm text-text-secondary">{t("coin.shopTabLead")}</p>
        {wallet.data && <p className="mt-2 inline-block rounded-full bg-surface-card px-4 py-1 text-sm font-bold text-text-primary ring-1 ring-surface-border" data-testid="shop-balance">{fmt(balance)} VC</p>}
      </div>
      {notice && <p className="rounded-xl bg-success/15 p-3 text-center text-sm font-semibold text-text-primary" role="status" data-testid="shop-notice">{t("coin.bought")} {notice}</p>}
      <CatalogView />
      <VcCourses onBought={setNotice} />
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
      {shop.data && <PromoCodes />}
      {shop.data && <Inventory />}
    </div>
  );
}
