"use client";

import { useState } from "react";
import Link from "next/link";
import { Check, Clock3, Lock, PlayCircle } from "lucide-react";

import { useVizuPay } from "@/features/vizu-pay/hooks/use-vizu-pay";
import CheckoutModal from "@/features/vizu-pay/components/checkout-modal";
import PackageWarningModal from "@/features/vizu-pay/components/package-warning-modal";
import { OfferPrice, laterLevels } from "@/features/vizu-pay/components/offer-card";
import type { OfferState } from "@/features/vizu-pay/components/offer-card";
import { offerState } from "@/features/vizu-pay/offer-state";
import type { Offer, PlanOption } from "@/features/vizu-pay/types";
import { useLmsLevels } from "@/features/lms/hooks/use-lms";
import { useTranslation } from "@/lib/i18n/use-translation";
import { ErrorBox, ListSkeleton } from "./purchase-ui";

/** Video-Kurslar: every course offer (A1–C1 and the packages) as a compact row. Price, "owned" and "pending" are the server's
 * (/vizu-pay/offers + /vizu-pay/status); buying goes through the existing checkout (manual card payment, receipt, admin approval). */
export default function VideoCoursesList() {
  const { t, language } = useTranslation();
  const { offers, paymentCards, status, loading, error, refetch, submitOrder } = useVizuPay();
  const levels = useLmsLevels();
  const [picked, setPicked] = useState<Offer | null>(null);
  const [warnFor, setWarnFor] = useState<Offer | null>(null);

  const lessonsOf = (offer: Offer) =>
    (levels.data?.levels ?? []).filter((l) => offer.levels.includes(l.level)).reduce((sum, l) => sum + (l.lessons_published || 0), 0);

  function buy(offer: Offer) {
    if (offer.kind === "PACKAGE" && laterLevels(offer).length > 0) setWarnFor(offer);
    else setPicked(offer);
  }

  const checkoutPlan: PlanOption | null = picked
    ? { plan: picked.code, label: picked.label, days: 0, price: picked.salePrice ?? 0, currency: picked.currency }
    : null;

  if (loading) return <ListSkeleton />;
  if (error) return <ErrorBox onRetry={() => void refetch()} />;

  const rows = [...offers.filter((o) => o.kind === "LEVEL"), ...offers.filter((o) => o.kind === "PACKAGE")];

  return (
    <div className="mx-auto w-full max-w-5xl space-y-3" data-testid="purchase-video-list">
      {rows.length === 0 && <p className="rounded-card bg-surface-card p-6 text-center text-sm text-text-secondary ring-1 ring-surface-border">{t("buy.empty")}</p>}
      {rows.map((offer) => {
        const state: OfferState = offerState(offer, status);
        const lessons = lessonsOf(offer);
        const description = offer.description[language] ?? offer.description.de ?? t("buy.videoDesc");
        const title = offer.levels.length > 1 ? `${offer.levels[0]}–${offer.levels[offer.levels.length - 1]}` : t("buy.videoCourse", { level: offer.levels[0] ?? offer.label });
        return (
          <article key={offer.code} data-testid="purchase-video-row" data-offer={offer.code} data-state={state}
            className="flex flex-wrap items-center gap-3 rounded-card bg-surface-card p-3 shadow-[var(--shadow-sm)] ring-1 ring-surface-border sm:flex-nowrap sm:gap-4 sm:p-4">
            <div className="flex size-16 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-brand-700 to-brand-900 text-lg font-extrabold text-white sm:size-20" aria-hidden="true">
              {offer.levels.length > 1 ? offer.levels.length + "×" : offer.levels[0]}
            </div>
            <div className="min-w-0 flex-1 basis-[55%]">
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="break-words text-base font-bold text-text-primary">{title}</h2>
                <span className="rounded-md bg-accent-blue/10 px-2 py-0.5 text-[11px] font-bold text-accent-blue">{offer.levels.join(" + ")}</span>
                {offer.kind === "PACKAGE" && <span className="rounded-md bg-surface-hover px-2 py-0.5 text-[11px] font-bold text-text-secondary">{t("buy.packageLabel")}</span>}
              </div>
              <p className="mt-0.5 line-clamp-2 text-sm text-text-secondary">{description}</p>
              {lessons > 0 && <p className="mt-0.5 text-xs text-text-muted">{t("buy.lessons", { n: lessons })}</p>}
            </div>
            <div className="flex w-full shrink-0 items-center justify-between gap-3 sm:w-auto sm:flex-col sm:items-end sm:gap-2">
              {state !== "inactive" && <OfferPrice offer={offer} size="md" />}
              {state === "owned" && (
                <Link href={`/kurse${offer.levels.length === 1 ? `/${offer.levels[0]}` : ""}`} data-testid="purchase-owned"
                  className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl bg-emerald-500/12 px-4 text-sm font-bold text-emerald-600 dark:text-emerald-400">
                  <Check size={15} aria-hidden="true" /> {t("buy.bought")}
                </Link>
              )}
              {state === "pending" && <span className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl bg-warning/10 px-4 text-sm font-bold text-warning"><Clock3 size={15} aria-hidden="true" /> {t("buy.pending")}</span>}
              {state === "inactive" && <span className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl bg-surface-hover px-4 text-sm font-bold text-text-muted"><Lock size={14} aria-hidden="true" /> {t("buy.comingSoon")}</span>}
              {(state === "available" || state === "blocked") && (
                <button type="button" onClick={() => buy(offer)} disabled={state === "blocked"} data-testid="purchase-buy"
                  className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl bg-accent-blue px-5 text-sm font-bold text-white transition hover:brightness-110 disabled:opacity-40">
                  <PlayCircle size={15} aria-hidden="true" /> {t("buy.buy")}
                </button>
              )}
            </div>
          </article>
        );
      })}

      <PackageWarningModal offer={warnFor} onCancel={() => setWarnFor(null)} onConfirm={() => { setPicked(warnFor); setWarnFor(null); }} />
      <CheckoutModal plan={checkoutPlan} paymentCards={paymentCards} onClose={() => setPicked(null)}
        onSubmit={async (paymentMethod, promoCode, proofFile) => { await submitOrder({ plan: picked!.code, paymentMethod, promoCode, proofFile }); }} />
    </div>
  );
}
