"use client";

import { useState, type FormEvent } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { isAxiosError } from "axios";
import { Loader2, Ticket } from "lucide-react";

import { useSaleAction } from "@/features/vizu-pay/hooks/use-sale-action";
import { redeemPromo } from "@/features/vizu-pay/services/vizu-pay-service";
import { useTranslation } from "@/lib/i18n/use-translation";

/** The purchase center's own promo code page: codes that open something (free course, Premium days, 100 % Multilevel) are redeemed here.
 * Discount codes belong to the checkout window of a purchase; the server refuses them here. While a time-limited offer runs there is no field at all. */
export default function PromoCodeRedeem() {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const [code, setCode] = useState("");
  const { data: action } = useSaleAction();
  const redeem = useMutation({
    mutationFn: (value: string) => redeemPromo(value),
    onSuccess: () => {
      setCode("");
      void queryClient.invalidateQueries(); // access has changed: cached locked courses / lessons must be read again
    },
  });

  function submit(event: FormEvent) {
    event.preventDefault();
    if (code.trim() && !redeem.isPending) redeem.mutate(code.trim());
  }

  const serverMessage = isAxiosError<{ message?: string }>(redeem.error) ? redeem.error.response?.data?.message : undefined;

  if (action) {
    return (
      <div className="mx-auto w-full max-w-5xl" data-testid="purchase-promo">
        <p className="rounded-card bg-warning/10 p-4 text-sm font-medium text-warning ring-1 ring-warning/20" data-testid="promo-closed">{t("sale.noDiscounts")}</p>
      </div>
    );
  }

  return (
    <div className="mx-auto w-full max-w-5xl" data-testid="purchase-promo">
      <form onSubmit={submit} className="rounded-card bg-surface-card p-6 shadow-[var(--shadow-md)] ring-1 ring-surface-border">
        <h2 className="flex items-center gap-2 text-lg font-bold text-text-primary">
          <Ticket size={20} className="text-accent-blue" aria-hidden="true" /> {t("vizuPay.promoRedeemTitle")}
        </h2>
        <p className="mt-1 text-sm text-text-secondary">{t("vizuPay.promoPageHint")}</p>

        <div className="mt-4 flex max-w-xl flex-wrap gap-2">
          <input
            value={code}
            onChange={(e) => {
              setCode(e.target.value.toUpperCase());
              if (!redeem.isPending) redeem.reset();
            }}
            placeholder={t("vizuPay.promoRedeemPlaceholder")}
            aria-label={t("vizuPay.promoRedeemPlaceholder")}
            autoComplete="off"
            data-testid="promo-input"
            className="min-h-[44px] min-w-0 flex-1 basis-48 rounded-xl border border-surface-border bg-surface-hover px-3 text-sm text-text-primary outline-none focus:border-accent-blue/60"
          />
          <button
            type="submit"
            disabled={!code.trim() || redeem.isPending}
            data-testid="promo-submit"
            className="inline-flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl bg-accent-blue px-5 text-sm font-bold text-white transition-opacity hover:opacity-90 disabled:opacity-50"
          >
            {redeem.isPending && <Loader2 size={14} className="animate-spin" aria-hidden="true" />}
            {t("vizuPay.promoRedeemButton")}
          </button>
        </div>

        {redeem.isSuccess && (
          <p className="mt-3 text-sm text-success" role="status" data-testid="promo-result">
            {redeem.data.grantedOffers.length > 0 ? t("vizuPay.promoRedeemFreeAccessSuccess") : t("vizuPay.promoRedeemSuccess")}
          </p>
        )}
        {redeem.isError && (
          <p className="mt-3 text-sm text-danger" role="alert" data-testid="promo-result">
            {serverMessage ?? t("vizuPay.promoRedeemError")}
          </p>
        )}
      </form>
    </div>
  );
}
