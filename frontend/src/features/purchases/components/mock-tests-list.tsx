"use client";

import { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Check, Clock3, Crown, GraduationCap, Lock } from "lucide-react";

import MultilevelPremiumModal, { som } from "@/features/vizu-pay/components/multilevel-premium-modal";
import GoetheA1Modal from "@/features/vizu-pay/components/goethe-a1-modal";
import { getMlStatus } from "@/features/vizu-pay/services/multilevel-premium-service";
import { getGoetheA2Status, getGoetheStatus, goetheKeys } from "@/features/vizu-pay/services/goethe-a1-product-service";
import type { GoetheA2Status } from "@/features/vizu-pay/services/goethe-a1-product-service";
import { useTranslation } from "@/lib/i18n/use-translation";
import { ErrorBox, ListSkeleton } from "./purchase-ui";

const ROW = "flex flex-wrap items-center gap-3 rounded-card bg-surface-card p-3 shadow-[var(--shadow-sm)] ring-1 ring-surface-border sm:flex-nowrap sm:gap-4 sm:p-4";
const ICON = "flex size-16 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-brand-700 to-brand-900 text-white sm:size-20";
const BUY = "inline-flex min-h-[44px] items-center gap-1.5 rounded-xl bg-accent-blue px-5 text-sm font-bold text-white transition hover:brightness-110 disabled:opacity-40";
const OWNED = "inline-flex min-h-[44px] items-center gap-1.5 rounded-xl bg-emerald-500/12 px-4 text-sm font-bold text-emerald-600 dark:text-emerald-400";

/** Mock-Testlar: the Multilevel Modelltest Premium and the Goethe A1 / A2 Modelltests. Access is decided by the server (entitlements, the
 * A1 / A2 course, the free first test); the page only shows what /vizu-pay/multilevel and /vizu-pay/goethe-a1|a2 answer. */
export default function MockTestsList() {
  const { t } = useTranslation();
  const ml = useQuery({ queryKey: ["vizu-pay", "multilevel"], queryFn: getMlStatus });
  const ga = useQuery({ queryKey: goetheKeys.status, queryFn: getGoetheStatus });
  const gb = useQuery({ queryKey: goetheKeys.statusA2, queryFn: getGoetheA2Status });
  const [mlOpen, setMlOpen] = useState(false);
  const [gaOpen, setGaOpen] = useState(false);
  const [gbOpen, setGbOpen] = useState(false);

  if (ml.isLoading || ga.isLoading || gb.isLoading) return <ListSkeleton rows={2} />;
  if (ml.isError && ga.isError && gb.isError) return <ErrorBox onRetry={() => { void ml.refetch(); void ga.refetch(); void gb.refetch(); }} />;

  const m = ml.data;
  const g = ga.data;
  const g2 = gb.data;
  const mlOwned = !!m && (m.entitled || m.staff || !!m.group_access);
  const mlCanBuy = !!m && !mlOwned && !m.pending_order && !m.blocked && m.product.purchasable;
  const gaOwned = !!g && g.has_access;
  const gaCanBuy = !!g && !gaOwned && !g.pending_order && !g.blocked && g.product.purchasable;

  return (
    <div className="mx-auto w-full max-w-5xl space-y-3" data-testid="purchase-mock-list">
      {m && (
        <article className={ROW} data-testid="purchase-mock-multilevel" data-state={mlOwned ? "owned" : m.pending_order ? "pending" : "available"}>
          <div className={ICON} aria-hidden="true"><Crown size={28} /></div>
          <div className="min-w-0 flex-1 basis-[55%]">
            <h2 className="break-words text-base font-bold text-text-primary">{t("buy.mockMultilevelTitle")}</h2>
            <p className="mt-0.5 text-sm text-text-secondary">{t("buy.mockMultilevelDesc")}</p>
            <p className="mt-0.5 text-xs text-text-muted">{t("buy.mockTests", { available: m.tests.premium_available ?? m.tests.available, total: m.tests.premium_total ?? m.tests.total })}</p>
          </div>
          <div className="flex w-full shrink-0 items-center justify-between gap-3 sm:w-auto sm:flex-col sm:items-end sm:gap-2">
            <p className="text-lg font-extrabold text-accent-blue" data-testid="purchase-mock-price">{t("buy.price", { price: som(m.product.price) })}</p>
            {mlOwned ? (
              <Link href="/vorbereitung/multilevel" className={OWNED} data-testid="purchase-owned"><Check size={15} aria-hidden="true" /> {t("buy.bought")}</Link>
            ) : m.pending_order ? (
              <span className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl bg-warning/10 px-4 text-sm font-bold text-warning"><Clock3 size={15} aria-hidden="true" /> {t("buy.pending")}</span>
            ) : mlCanBuy ? (
              <button type="button" onClick={() => setMlOpen(true)} className={BUY} data-testid="purchase-buy">{t("buy.buy")}</button>
            ) : (
              <span className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl bg-surface-hover px-4 text-sm font-bold text-text-muted"><Lock size={14} aria-hidden="true" /> {m.blocked ? t("buy.mockBlocked") : t("buy.mockUnavailable")}</span>
            )}
          </div>
        </article>
      )}

      {g && (
        <article className={ROW} data-testid="purchase-mock-goethe"
          data-state={g.included_with_a1 ? "included" : gaOwned ? "owned" : g.pending_order ? "pending" : "available"}>
          <div className={ICON} aria-hidden="true"><GraduationCap size={28} /></div>
          <div className="min-w-0 flex-1 basis-[55%]">
            <h2 className="break-words text-base font-bold text-text-primary">{t("buy.mockGoetheTitle")}</h2>
            <p className="mt-0.5 text-sm text-text-secondary">{t("buy.mockGoetheDesc")}</p>
            <p className="mt-1 rounded-lg bg-emerald-500/10 px-2.5 py-1.5 text-xs font-semibold text-emerald-700 dark:text-emerald-300" data-testid="goethe-a1-offer">
              {g.included_with_a1 ? t("buy.mockIncluded") : t("buy.mockGoetheOffer")}
            </p>
            {g.pending_order && <p className="mt-1 text-xs text-warning" data-testid="goethe-pending">{t("buy.mockPending")}</p>}
            {g.last_rejected && !g.pending_order && !gaOwned && <p className="mt-1 text-xs text-danger">{t("buy.mockRejected")}{g.last_rejected.reason ? ` ${g.last_rejected.reason}` : ""}</p>}
            <p className="mt-0.5 text-xs text-text-muted">{t("buy.mockFirstFree")} · {t("buy.mockTests", { available: g.tests.available, total: g.tests.total })}</p>
          </div>
          <div className="flex w-full shrink-0 items-center justify-between gap-3 sm:w-auto sm:flex-col sm:items-end sm:gap-2">
            {!g.included_with_a1 && <p className="text-lg font-extrabold text-accent-blue" data-testid="goethe-a1-price">{t("buy.price", { price: som(g.product.price) })}</p>}
            {gaOwned ? (
              <Link href="/vorbereitung/goethe-a1" className={OWNED} data-testid="purchase-owned"><Check size={15} aria-hidden="true" /> {t("buy.bought")}</Link>
            ) : g.pending_order ? (
              <span className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl bg-warning/10 px-4 text-sm font-bold text-warning"><Clock3 size={15} aria-hidden="true" /> {t("buy.pending")}</span>
            ) : gaCanBuy ? (
              <button type="button" onClick={() => setGaOpen(true)} className={BUY} data-testid="goethe-a1-buy">{t("buy.buy")}</button>
            ) : (
              <span className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl bg-surface-hover px-4 text-sm font-bold text-text-muted"><Lock size={14} aria-hidden="true" /> {g.blocked ? t("buy.mockBlocked") : t("buy.mockUnavailable")}</span>
            )}
            <Link href="/vorbereitung/goethe-a1" className="text-xs font-semibold text-accent-blue hover:underline" data-testid="goethe-a1-open">{t("buy.mockStart")}</Link>
          </div>
        </article>
      )}

      {g2 && <GoetheA2Row status={g2} onBuy={() => setGbOpen(true)} />}

      <MultilevelPremiumModal open={mlOpen} status={m} onClose={() => setMlOpen(false)} onChanged={() => void ml.refetch()} />
      <GoetheA1Modal open={gaOpen} status={g} onClose={() => setGaOpen(false)} onChanged={() => void ga.refetch()} />
      <GoetheA1Modal open={gbOpen} status={g2} level="A2" onClose={() => setGbOpen(false)} onChanged={() => void gb.refetch()} />
    </div>
  );
}

/** Goethe A2 Modelltest row: the price, "included with the A2 course", the pending / rejected order and the free first test all come from /vizu-pay/goethe-a2. */
function GoetheA2Row({ status: g, onBuy }: { status: GoetheA2Status; onBuy: () => void }) {
  const { t } = useTranslation();
  const owned = g.has_access;
  const canBuy = !owned && !g.pending_order && !g.blocked && g.product.purchasable;
  return (
    <article className={ROW} data-testid="purchase-mock-goethe-a2"
      data-state={g.included_with_a2 ? "included" : owned ? "owned" : g.pending_order ? "pending" : "available"}>
      <div className={ICON} aria-hidden="true"><GraduationCap size={28} /></div>
      <div className="min-w-0 flex-1 basis-[55%]">
        <h2 className="break-words text-base font-bold text-text-primary">{t("buy.mockGoetheA2Title")}</h2>
        <p className="mt-0.5 text-sm text-text-secondary">{t("buy.mockGoetheA2Desc")}</p>
        <p className="mt-1 rounded-lg bg-emerald-500/10 px-2.5 py-1.5 text-xs font-semibold text-emerald-700 dark:text-emerald-300" data-testid="goethe-a2-offer">
          {g.included_with_a2 ? t("buy.mockIncludedA2") : t("buy.mockGoetheA2Offer")}
        </p>
        {g.pending_order && <p className="mt-1 text-xs text-warning" data-testid="goethe-a2-pending">{t("buy.mockPending")}</p>}
        {g.last_rejected && !g.pending_order && !owned && <p className="mt-1 text-xs text-danger">{t("buy.mockRejected")}{g.last_rejected.reason ? ` ${g.last_rejected.reason}` : ""}</p>}
        <p className="mt-0.5 text-xs text-text-muted">{t("buy.mockFirstFree")} · {t("buy.mockTests", { available: g.tests.available, total: g.tests.total })}</p>
      </div>
      <div className="flex w-full shrink-0 items-center justify-between gap-3 sm:w-auto sm:flex-col sm:items-end sm:gap-2">
        {!g.included_with_a2 && <p className="text-lg font-extrabold text-accent-blue" data-testid="goethe-a2-price">{t("buy.price", { price: som(g.product.price) })}</p>}
        {owned ? (
          <Link href="/vorbereitung/goethe-a2" className={OWNED} data-testid="purchase-owned-a2"><Check size={15} aria-hidden="true" /> {t("buy.bought")}</Link>
        ) : g.pending_order ? (
          <span className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl bg-warning/10 px-4 text-sm font-bold text-warning"><Clock3 size={15} aria-hidden="true" /> {t("buy.pending")}</span>
        ) : canBuy ? (
          <button type="button" onClick={onBuy} className={BUY} data-testid="goethe-a2-buy">{t("buy.buy")}</button>
        ) : (
          <span className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl bg-surface-hover px-4 text-sm font-bold text-text-muted"><Lock size={14} aria-hidden="true" /> {g.blocked ? t("buy.mockBlocked") : t("buy.mockUnavailable")}</span>
        )}
        <Link href="/vorbereitung/goethe-a2" className="text-xs font-semibold text-accent-blue hover:underline" data-testid="goethe-a2-open">{t("buy.mockStart")}</Link>
      </div>
    </article>
  );
}
