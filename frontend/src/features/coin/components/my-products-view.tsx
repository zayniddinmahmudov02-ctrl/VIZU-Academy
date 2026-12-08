"use client";

import { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";

import { fmt, fmtDate } from "@/features/coin/lib/format";
import { getMyProducts } from "@/features/coin/services/coin-service";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

const card = "rounded-card bg-surface-card p-5 shadow-[var(--shadow-card)] ring-1 ring-surface-border";

/** /my-products: Olingan (everything bought or given, with the amounts) and Aktiv (what opens right now). Both lists are the server's own answer from the existing orders and entitlements:
 * an item is never active just because it appears in the history. */
export default function MyProductsView() {
  const { t } = useTranslation();
  const [tab, setTab] = useState<"owned" | "active">("owned");
  const products = useQuery({ queryKey: ["coin-my-products"], queryFn: getMyProducts, retry: false });
  const data = products.data;
  return (
    <div className="mx-auto w-full max-w-4xl space-y-4" data-testid="my-products">
      <h2 className="text-center text-xl font-bold text-text-primary">{t("coin.myProductsTitle")}</h2>
      <div className="flex justify-center gap-1" role="tablist">
        {(["owned", "active"] as const).map((id) => (
          <button key={id} type="button" role="tab" aria-selected={tab === id} onClick={() => setTab(id)} data-testid={`my-products-tab-${id}`}
                  className={cn("rounded-full px-4 py-1.5 text-sm font-semibold", tab === id ? "bg-accent-blue text-white" : "bg-surface-card text-text-secondary ring-1 ring-surface-border")}>
            {t(id === "owned" ? "coin.tabOwned" : "coin.tabActive")}{data ? ` (${id === "owned" ? data.owned.length : data.active.length})` : ""}
          </button>
        ))}
      </div>
      {products.isLoading && <div className="h-32 animate-pulse rounded-card bg-surface-hover" aria-busy="true" />}
      {products.isError && <p className={cn(card, "text-sm text-danger")}>{t("coin.loadError")}</p>}
      {data && tab === "owned" && (
        data.owned.length === 0 ? <p className={cn(card, "text-sm text-text-secondary")} data-testid="my-products-owned-empty">{t("coin.ownedEmpty")}</p> : (
          <ul className="space-y-3" data-testid="my-products-owned">
            {data.owned.map((o) => (
              <li key={o.order_id} className={card} data-testid="my-product-owned" data-status={o.status} data-method={o.method}>
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div className="min-w-0">
                    <p className="font-semibold text-text-primary">{o.name}</p>
                    <p className="text-xs text-text-muted">{t("coin.prodBoughtOn", { date: fmtDate(o.purchased_at) })} · {t(`coin.method.${o.method}`)}</p>
                  </div>
                  <span className="rounded-full bg-surface-hover px-2 py-0.5 text-[11px] font-bold text-text-secondary" data-testid="my-product-status">{t(`coin.prodStatus.${o.status}`)}</span>
                </div>
                <dl className="mt-3 grid grid-cols-2 gap-x-4 gap-y-1 text-sm sm:grid-cols-4">
                  <div><dt className="text-xs text-text-muted">{t("coin.prodOriginal")}</dt><dd className="font-medium text-text-primary">{fmt(o.original_price_uzs)} UZS</dd></div>
                  <div><dt className="text-xs text-text-muted">{t("coin.prodVcUsed")}</dt><dd className="font-medium text-text-primary" data-testid="my-product-vc">{fmt(o.vc_spent)} VC</dd></div>
                  <div><dt className="text-xs text-text-muted">{t("coin.prodPaid")}</dt><dd className="font-medium text-text-primary" data-testid="my-product-paid">{fmt(o.uzs_paid)} UZS</dd></div>
                  <div><dt className="text-xs text-text-muted">{t("coin.prodDiscount")}</dt><dd className="font-medium text-text-primary">{fmt(o.discount_uzs)} UZS</dd></div>
                </dl>
              </li>
            ))}
          </ul>
        )
      )}
      {data && tab === "active" && (
        data.active.length === 0 ? <p className={cn(card, "text-sm text-text-secondary")} data-testid="my-products-active-empty">{t("coin.activeEmpty")}</p> : (
          <ul className="space-y-3" data-testid="my-products-active">
            {data.active.map((a) => (
              <li key={a.key} className={cn(card, "flex flex-wrap items-center justify-between gap-3")} data-testid="my-product-active">
                <div className="min-w-0">
                  <p className="font-semibold text-text-primary">{a.name}</p>
                  <p className="text-xs text-text-muted">
                    {t(`coin.source.${a.source}`)}{a.levels.length ? ` · ${a.levels.join(", ")}` : ""} · {a.access_end ? t("coin.prodUntil", { date: fmtDate(a.access_end) }) : t("coin.prodUnlimited")}
                  </p>
                </div>
                <Link href={a.href} className="rounded-lg bg-accent-blue px-4 py-2 text-sm font-semibold text-white hover:opacity-90" data-testid="my-product-open">{t("coin.prodOpen")}</Link>
              </li>
            ))}
          </ul>
        )
      )}
    </div>
  );
}
