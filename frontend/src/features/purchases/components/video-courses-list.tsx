"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Check, Clock3, Lock, PlayCircle } from "lucide-react";

import { useVizuPay } from "@/features/vizu-pay/hooks/use-vizu-pay";
import CheckoutModal from "@/features/vizu-pay/components/checkout-modal";
import CoursePromoRequest from "@/features/vizu-pay/components/course-promo-request";
import OrderHistoryList from "@/features/vizu-pay/components/order-history-list";
import PackageWarningModal from "@/features/vizu-pay/components/package-warning-modal";
import SubscriptionStatusCard from "@/features/vizu-pay/components/subscription-status-card";
import { OfferBadges, OfferPrice, durationLabel, laterLevels } from "@/features/vizu-pay/components/offer-card";
import type { OfferState } from "@/features/vizu-pay/components/offer-card";
import { offerState } from "@/features/vizu-pay/offer-state";
import type { Offer, PlanOption } from "@/features/vizu-pay/types";
import { useLmsLevels } from "@/features/lms/hooks/use-lms";
import { useTranslation } from "@/lib/i18n/use-translation";
import { ErrorBox, ListSkeleton } from "./purchase-ui";
import PromoRequests from "./promo-requests";

/** Video-Kurslar: every course offer (A1–C1 and the packages) as a compact row, plus what the former "Angebote" page held (status + promo code,
 * price request, request list, order history). Price, duration, "owned" and "pending" are the server's (/vizu-pay/offers + /vizu-pay/status);
 * buying goes through the existing checkout (manual card payment, receipt, admin approval). `?offer=A1` (from a course card) opens that checkout. */
export default function VideoCoursesList() {
  const { t, language } = useTranslation();
  const { offers, paymentCards, status, orders, loading, error, refetch, submitOrder, redeemPromo, cancelOrder } = useVizuPay();
  const levels = useLmsLevels();
  const router = useRouter();
  const [picked, setPicked] = useState<Offer | null>(null);
  const [warnFor, setWarnFor] = useState<Offer | null>(null);
  // from the router, not window.location: during a client-side navigation the browser URL is not updated yet while the page renders
  const offerParam = useSearchParams().get("offer");
  const [dismissed, setDismissed] = useState(false);

  const lessonsOf = (offer: Offer) =>
    (levels.data?.levels ?? []).filter((l) => offer.levels.includes(l.level)).reduce((sum, l) => sum + (l.lessons_published || 0), 0);

  function buy(offer: Offer) {
    if (offer.kind === "PACKAGE" && laterLevels(offer).length > 0) setWarnFor(offer);
    else setPicked(offer);
  }

  const requested = dismissed ? undefined : offers.find((o) => o.code === offerParam);
  const requestedOk = requested && offerState(requested, status) === "available" && laterLevels(requested).length === 0;
  const selected = picked ?? (requestedOk ? requested : null);

  /** "Try again" on a failed / cancelled request: the same course offer's checkout, or the page that sells the other products. */
  function retry(plan: string) {
    const offer = offers.find((o) => o.code === plan);
    if (offer) buy(offer);
    else router.push(plan === "ML_PREMIUM" ? "/vorbereitung/multilevel" : plan === "GA1_MODELLTEST" ? "/purchases/mock-tests" : "/my-teacher/meine-kurse");
  }

  function closeCheckout() {
    setPicked(null);
    setDismissed(true);
  }

  const checkoutPlan: PlanOption | null = selected
    ? { plan: selected.code, label: selected.label, days: 0, price: selected.salePrice ?? 0, currency: selected.currency }
    : null;

  if (loading) return <ListSkeleton />;
  if (error) return <ErrorBox onRetry={() => void refetch()} />;

  const rows = [...offers.filter((o) => o.kind === "LEVEL"), ...offers.filter((o) => o.kind === "PACKAGE")];

  return (
    <div className="mx-auto w-full max-w-5xl space-y-6" data-testid="purchase-video-list">
      {status && <SubscriptionStatusCard status={status} onRedeemPromo={redeemPromo} />}
      {status?.hasPendingOrder && !status.isBlocked && (
        <div className="rounded-card bg-warning/10 p-4 text-center text-sm font-medium text-warning ring-1 ring-warning/20">{t("vizuPay.pendingNotice")}</div>
      )}

      <div className="space-y-3">
        {rows.length === 0 && <p className="rounded-card bg-surface-card p-6 text-center text-sm text-text-secondary ring-1 ring-surface-border">{t("buy.empty")}</p>}
        {rows.map((offer) => {
          const state: OfferState = offerState(offer, status);
          const lessons = lessonsOf(offer);
          const duration = durationLabel(t, offer.durationDays);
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
                {state !== "inactive" && <div className="mt-1.5"><OfferBadges offer={offer} /></div>}
                {state !== "inactive" && laterLevels(offer).length > 0 && (
                  <p className="mt-1.5 rounded-lg bg-warning/10 px-2.5 py-1.5 text-xs font-medium text-warning ring-1 ring-warning/20" data-testid="offer-later-note">{t("angebote.a1c1Short")}</p>
                )}
              </div>
              <div className="flex w-full shrink-0 items-center justify-between gap-3 sm:w-auto sm:flex-col sm:items-end sm:gap-2">
                {state !== "inactive" && (
                  <div className="sm:text-right">
                    <OfferPrice offer={offer} size="md" />
                    {duration && <p className="mt-0.5 text-xs font-semibold text-text-secondary" data-testid="offer-duration">{duration}</p>}
                  </div>
                )}
                {state === "owned" && (
                  <Link href={`/kurse${offer.levels.length === 1 ? `/${offer.levels[0]}` : ""}`} data-testid="purchase-owned"
                    className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl bg-emerald-500/12 px-4 text-sm font-bold text-emerald-600 dark:text-emerald-400">
                    <Check size={15} aria-hidden="true" /> {t("angebote.owned")}
                  </Link>
                )}
                {state === "pending" && <span className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl bg-warning/10 px-4 text-sm font-bold text-warning"><Clock3 size={15} aria-hidden="true" /> {t("angebote.pending")}</span>}
                {state === "inactive" && <span data-testid="offer-coming-soon" className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl bg-surface-hover px-4 text-sm font-bold text-text-muted"><Lock size={14} aria-hidden="true" /> {t("angebote.comingSoon")}</span>}
                {(state === "available" || state === "blocked") && (
                  <button type="button" onClick={() => buy(offer)} disabled={state === "blocked"} data-testid="offer-buy"
                    className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl bg-accent-blue px-5 text-sm font-bold text-white transition hover:brightness-110 disabled:opacity-40">
                    <PlayCircle size={15} aria-hidden="true" /> {t("angebote.buy")}
                  </button>
                )}
              </div>
            </article>
          );
        })}
      </div>

      {status && <CoursePromoRequest offers={offers} ownedLevels={status.ownedLevels} />}
      <PromoRequests />
      <section>
        <h2 className="mb-4 text-lg font-bold text-text-primary">{t("vizuPay.historyTitle")}</h2>
        <OrderHistoryList orders={orders?.items ?? []} onCancel={cancelOrder} onRetry={retry} />
      </section>

      <PackageWarningModal offer={warnFor} onCancel={() => setWarnFor(null)} onConfirm={() => { setPicked(warnFor); setWarnFor(null); }} />
      <CheckoutModal plan={checkoutPlan} paymentCards={paymentCards} onClose={closeCheckout}
        onSubmit={async (paymentMethod, promoCode, proofFile, vcAmount) => { await submitOrder({ plan: selected!.code, paymentMethod, promoCode, proofFile, vcAmount }); }} />
    </div>
  );
}
