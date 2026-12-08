"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { BookOpenCheck, ClipboardCheck, GraduationCap, type LucideIcon } from "lucide-react";

import { fmt } from "@/features/coin/lib/format";
import { getShopCatalog, type CatalogCategory, type CatalogItem } from "@/features/coin/services/coin-service";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

const ICONS: Record<CatalogCategory, LucideIcon> = { VIDEO_COURSES: GraduationCap, GOETHE: ClipboardCheck, MULTILEVEL: BookOpenCheck };
const STATUS_TONE: Record<string, string> = {
  AVAILABLE: "bg-success/15 text-success",
  OWNED: "bg-accent-blue/15 text-accent-blue",
  PENDING: "bg-warning/15 text-warning",
  COMING_SOON: "bg-surface-card text-text-muted ring-1 ring-surface-border",
  UNAVAILABLE: "bg-surface-card text-text-muted ring-1 ring-surface-border",
};

function CatalogCard({ item, pct }: { item: CatalogItem; pct: number }) {
  const { t } = useTranslation();
  const Icon = ICONS[item.category];
  const buyable = item.status === "AVAILABLE";
  return (
    <li className="flex flex-col rounded-xl bg-surface-hover p-4" data-testid="catalog-item" data-key={item.key} data-category={item.category} data-status={item.status}>
      <div className="flex items-start justify-between gap-2">
        <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-accent-blue/15 text-accent-blue" aria-hidden><Icon size={20} /></span>
        <span className={cn("rounded-full px-2 py-0.5 text-[11px] font-bold", STATUS_TONE[item.status])} data-testid="catalog-status">{t(`coin.shopStatus.${item.status}`)}</span>
      </div>
      <p className="mt-2 font-semibold text-text-primary">{item.name}</p>
      <p className="text-xs text-text-muted">{t(`coin.shopCat.${item.category}`)}{item.level ? ` · ${t("coin.catLevel", { level: item.level })}` : ""}</p>
      {item.description && <p className="mt-1 line-clamp-2 text-xs text-text-secondary">{item.description}</p>}
      {item.price_uzs ? (
        <>
          <p className="mt-2 text-xl font-extrabold text-text-primary" data-testid="catalog-price-uzs">{fmt(item.price_uzs)} <span className="text-sm text-text-secondary">UZS</span></p>
          <p className="text-xs text-text-muted" data-testid="catalog-price-vc">{t("coin.catPriceVc", { vc: fmt(item.price_vc ?? 0) })}</p>
          {pct > 0 && item.max_vc > 0 && (
            <p className="mt-1 text-xs font-medium text-text-secondary" data-testid="catalog-vc-limit">{t("coin.catVcLimit", { vc: fmt(item.max_vc), uzs: fmt(item.max_vc_uzs) })}</p>
          )}
        </>
      ) : <div className="mt-2" />}
      <div className="mt-3 flex-1" />
      {buyable ? (
        <div className="grid gap-2">
          <Link href={item.href} className="rounded-lg bg-accent-blue px-4 py-2 text-center text-sm font-semibold text-white hover:opacity-90" data-testid="catalog-buy-vc">{pct > 0 ? t("coin.catPayVc") : t("coin.catPayCash")}</Link>
          {pct > 0 && <Link href={item.href} className="rounded-lg px-4 py-2 text-center text-sm font-semibold text-text-secondary ring-1 ring-surface-border hover:bg-surface-card" data-testid="catalog-buy-cash">{t("coin.catPayCash")}</Link>}
        </div>
      ) : item.status === "OWNED" ? (
        <Link href="/my-products" className="rounded-lg px-4 py-2 text-center text-sm font-semibold text-text-secondary ring-1 ring-surface-border hover:bg-surface-card">{t("coin.tabActive")}</Link>
      ) : null}
    </li>
  );
}

/** The educational Shop: the existing paid products (never profile decorations), grouped by category — only categories that hold a product. Buying happens in the normal VIZU Pay checkout,
 * where at most 50 % of the price can be paid with VC. Everything (price, limit, status) is the server's answer. */
export default function CatalogView() {
  const { t } = useTranslation();
  const catalog = useQuery({ queryKey: ["coin-catalog"], queryFn: getShopCatalog, retry: false });
  if (catalog.isLoading) return <div className="h-32 animate-pulse rounded-card bg-surface-hover" aria-busy="true" />;
  if (catalog.isError || !catalog.data) return <p className="rounded-card bg-surface-card p-5 text-sm text-danger ring-1 ring-surface-border">{t("coin.catalogError")}</p>;
  const { items, categories, vc_percent: pct, vc_enabled: vcOn } = catalog.data;
  return (
    <section className="space-y-4 rounded-card bg-surface-card p-5 shadow-[var(--shadow-card)] ring-1 ring-surface-border" data-testid="shop-catalog">
      <div>
        <h2 className="text-lg font-bold text-text-primary">{t("coin.catalogTitle")}</h2>
        <p className="text-sm text-text-secondary">{t("coin.catalogLead", { pct })}</p>
        <Link href="/my-products" className="mt-1 inline-block text-sm font-semibold text-accent-blue underline" data-testid="catalog-my-products">{t("coin.myProductsLink")}</Link>
      </div>
      {categories.map((category) => (
        <div key={category} data-testid={`catalog-cat-${category}`}>
          <h3 className="mb-2 text-sm font-bold uppercase tracking-wide text-text-muted">{t(`coin.shopCat.${category}`)}</h3>
          <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {items.filter((i) => i.category === category).map((i) => <CatalogCard key={i.key} item={i} pct={vcOn ? pct : 0} />)}
          </ul>
        </div>
      ))}
    </section>
  );
}
