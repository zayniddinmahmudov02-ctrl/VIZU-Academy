"use client";

import { useQuery } from "@tanstack/react-query";

import { getMyPromoRequests } from "@/features/vizu-pay/services/vizu-pay-service";
import { useTranslation } from "@/lib/i18n/use-translation";

/** The student's price requests / promo requests with their status and, once approved, the personal code (moved here from the former Angebote page). */
export default function PromoRequests() {
  const { t } = useTranslation();
  const { data: promoRequests = [] } = useQuery({ queryKey: ["vizu-pay", "promo-requests"], queryFn: getMyPromoRequests });
  if (promoRequests.length === 0) return null;
  return (
    <section data-testid="promo-requests">
      <h2 className="mb-3 text-lg font-bold text-text-primary">{t("angebote.promoRequestsTitle")}</h2>
      <ul className="space-y-2">
        {promoRequests.map((r) => (
          <li key={r.id} className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-surface-card px-4 py-3 text-sm ring-1 ring-surface-border"
            data-testid="promo-request-row" data-kind={r.kind} data-status={r.status}>
            <span className="font-semibold text-text-primary">
              {r.kind === "COURSE_REQUEST" ? t("angebote.courseRequestKind") : r.code} · {r.planLabel}
            </span>
            <span className={`rounded-full px-2.5 py-0.5 text-xs font-bold ${
              r.status === "APPROVED" ? "bg-success/15 text-success" : r.status === "PENDING_APPROVAL" ? "bg-warning/15 text-warning"
                : r.status === "REJECTED" ? "bg-danger/15 text-danger" : "bg-surface-hover text-text-muted"}`}>
              {t(`angebote.requestStatus${r.status}`)}
            </span>
            {r.kind === "COURSE_REQUEST" && r.code && (
              <div className="w-full rounded-lg bg-success/10 px-3 py-2 text-xs text-text-primary" data-testid="promo-request-code">
                <p className="font-mono text-sm font-bold">{t("angebote.courseRequestYourCode", { code: r.code })}</p>
                {r.discount && (
                  <p className="text-text-secondary">
                    {r.discount.type === "PERCENT" ? t("angebote.courseRequestPercent", { value: r.discount.value })
                      : r.discount.type === "FIXED" ? t("angebote.courseRequestFixed", { value: r.discount.value })
                        : t("angebote.courseRequestFree")} · {t("angebote.courseRequestUse")}
                  </p>
                )}
              </div>
            )}
            {r.reason && <p className="w-full text-xs text-text-muted">{r.reason}</p>}
          </li>
        ))}
      </ul>
    </section>
  );
}
