"use client";

import { useState } from "react";
import { isAxiosError } from "axios";
import { keepPreviousData, useQuery, useQueryClient } from "@tanstack/react-query";
import { Dialog } from "@base-ui/react/dialog";
import { Check, Copy, Loader2, UploadCloud, X } from "lucide-react";

import { useCurrentUser } from "@/features/auth/hooks/use-current-user";
import VcPartPay from "@/features/coin/components/vc-part-pay";
import { clampVc } from "@/features/coin/lib/checkout-vc";
import { updateProfile } from "@/features/profile/services/profile-service";
import { useTranslation } from "@/lib/i18n/use-translation";
import { getCheckoutQuote, requestPromo, validatePromo } from "../services/vizu-pay-service";
import { PAYMENT_METHODS } from "../types";
import type { PaymentCard, PlanOption } from "../types";
import { CardCopyFallback, useCardCopy } from "./receiving-card";

interface Props {
  plan: PlanOption | null;
  paymentCards: PaymentCard[];
  onClose: () => void;
  onSubmit: (paymentMethod: string, promoCode: string | undefined, proofFile: File, vcAmount: number) => Promise<void>;
}

// Mirrors the backend's MAX_PROOF_SIZE_BYTES (vizu_pay/service.py) — checked
// client-side too so a too-large file never even starts uploading.
const MAX_PROOF_SIZE_BYTES = 10 * 1024 * 1024;

function CardRow({ card }: { card: PaymentCard }) {
  const { t } = useTranslation();
  const copy = useCardCopy(card.number);

  return (
    <div className="rounded-xl bg-surface-hover px-3.5 py-2.5" data-testid="checkout-card">
      <div className="flex items-center justify-between gap-2">
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-wide text-text-muted">{card.label}</p>
          {/* shown in groups of four, copied as plain digits */}
          <p className="font-mono text-sm font-semibold text-text-primary">{copy.display}</p>
        </div>
        <button
          type="button"
          onClick={() => void copy.copy()}
          className="flex shrink-0 items-center gap-1.5 rounded-lg border border-surface-border px-3 py-1.5 text-xs font-semibold text-text-secondary transition-colors hover:bg-surface-card"
        >
          {copy.copied ? <Check size={13} className="text-success" /> : <Copy size={13} />}
          {copy.copied ? t("vizuPay.paymentCardCopied") : t("vizuPay.paymentCardCopy")}
        </button>
      </div>
      <CardCopyFallback card={copy} />
    </div>
  );
}

type CheckoutUser = ReturnType<typeof useCurrentUser>["user"];

export default function CheckoutModal(props: Props) {
  const { user } = useCurrentUser();
  const profileKey = [user?.id, user?.firstName, user?.lastName, user?.phoneNumber].join(":");
  return <CheckoutModalContent key={`${props.plan?.plan ?? "closed"}:${profileKey}`} {...props} user={user} />;
}

function CheckoutModalContent({ plan, paymentCards, onClose, onSubmit, user }: Props & { user: CheckoutUser }) {
  const { t, language } = useTranslation();

  const [paymentMethod, setPaymentMethod] = useState<string>(PAYMENT_METHODS[0]);
  const [promoCode, setPromoCode] = useState("");
  const [promoResult, setPromoResult] = useState<{
    valid: boolean;
    message: string | null;
    discountType: string | null;
    discountValue: number | null;
    plan: string;
    approvalStatus?: string | null;
  } | null>(null);
  const [requesting, setRequesting] = useState(false);
  const queryClient = useQueryClient();
  const [checkingPromo, setCheckingPromo] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [firstName, setFirstName] = useState(user?.firstName ?? "");
  const [lastName, setLastName] = useState(user?.lastName ?? "");
  const [phoneNumber, setPhoneNumber] = useState(user?.phoneNumber ?? "");

  // the price is the server's (sale price, promo, medal reward) — the order recomputes it again
  const promoIsForSelectedPlan = promoResult?.plan === plan?.plan;
  const appliedPromo = promoResult?.valid && promoIsForSelectedPlan ? promoCode.trim() : "";
  // VIZU Coin part payment (at most half of the price): the wanted amount goes to the server, which limits it and answers with the preview
  const [vcWanted, setVcWanted] = useState(0);
  const { data: quote, isFetching: quoteLoading, isError: quoteError } = useQuery({
    queryKey: ["vizu-pay", "quote", plan?.plan, appliedPromo, vcWanted],
    queryFn: () => getCheckoutQuote(plan!.plan, appliedPromo || undefined, vcWanted),
    enabled: !!plan,
    staleTime: 0,
    placeholderData: keepPreviousData,
  });

  if (!plan) return null;

  const subtotal = quote?.base_amount ?? plan.price;
  const discount = quote?.promo_discount ?? 0;
  const rewardDiscount = quote?.reward_discount ?? 0;
  const rewardName = quote?.reward_name ? (language === "uz" ? quote.reward_name.uz : quote.reward_name.de) : "";
  const vcUsed = clampVc(vcWanted, quote?.vc);
  const vcDiscount = vcUsed > 0 ? quote?.vc?.discount_uzs ?? 0 : 0;
  const finalPrice = quote ? (vcUsed > 0 ? quote.payable_amount ?? quote.final_amount : quote.final_amount) : plan.price;

  // codes that need an admin's approval: the server answers with a state, never with a discount before approval
  const APPROVAL_TEXT: Record<string, string> = {
    PROMO_APPROVAL_REQUIRED: t("angebote.promoNeedsApproval"),
    PROMO_APPROVAL_PENDING: t("angebote.promoPending"),
    PROMO_REJECTED: t("angebote.promoRejected"),
    PROMO_NOT_ACTIVE: t("angebote.promoNotActive"),
    PROMO_WRONG_PRODUCT: t("angebote.promoWrongProduct"),
  };
  const promoMessage = (message: string | null | undefined) => (message ? APPROVAL_TEXT[message] ?? message : null);

  async function handleRequestApproval() {
    setRequesting(true);
    try {
      const req = await requestPromo(promoCode.trim(), plan!.plan);
      const state = req.status === "APPROVED" ? null : req.status === "REJECTED" ? "PROMO_REJECTED" : "PROMO_APPROVAL_PENDING";
      setPromoResult({ valid: req.status === "APPROVED", message: state, discountType: null, discountValue: null, plan: plan!.plan,
        approvalStatus: state ?? "APPROVED" });
      await queryClient.invalidateQueries({ queryKey: ["vizu-pay", "promo-requests"] });
    } catch (err) {
      const code = isAxiosError<{ message?: string; detail?: string }>(err) ? err.response?.data?.message ?? err.response?.data?.detail : undefined;
      setPromoResult({ valid: false, message: code ?? t("vizuPay.checkoutSubmitError"), discountType: null, discountValue: null, plan: plan!.plan });
    } finally {
      setRequesting(false);
    }
  }

  async function handleCheckPromo() {
    if (!promoCode.trim()) return;
    setCheckingPromo(true);
    try {
      const result = await validatePromo(promoCode.trim(), plan!.plan);
      setPromoResult({ ...result, plan: plan!.plan, approvalStatus: result.approvalStatus });
    } catch {
      setPromoResult({
        valid: false,
        message: t("vizuPay.checkoutSubmitError"),
        discountType: null,
        discountValue: null,
        plan: plan!.plan,
      });
    } finally {
      setCheckingPromo(false);
    }
  }

  async function handleSubmit() {
    if (!file) {
      setError(t("vizuPay.checkoutProofRequired"));
      return;
    }
    setError(null);
    setSubmitting(true);
    try {
      const changed =
        user &&
        (firstName !== (user.firstName ?? "") ||
          lastName !== (user.lastName ?? "") ||
          phoneNumber !== (user.phoneNumber ?? ""));
      if (changed) {
        await updateProfile({ firstName, lastName, phoneNumber });
      }
      await onSubmit(
        paymentMethod,
        promoResult?.valid && promoIsForSelectedPlan ? promoCode.trim() : undefined,
        file,
        vcUsed,
      );
      onClose();
    } catch (err: unknown) {
      const code = isAxiosError<{ message?: string; detail?: string }>(err)
        ? err.response?.data?.message ?? err.response?.data?.detail
        : undefined;
      if (code === "PAYMENT_REQUEST_BLOCKED") {
        setError(t("vizuPay.checkoutBlockedError"));
      } else if (code === "PAYMENT_REQUEST_ALREADY_PENDING") {
        setError(t("vizuPay.checkoutPendingError"));
      } else if (code === "OFFER_NOT_AVAILABLE") {
        setError(t("angebote.notAvailable"));
      } else {
        setError(promoMessage(code) ?? t("vizuPay.checkoutSubmitError"));
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Dialog.Root open={plan !== null} onOpenChange={(open) => !open && onClose()}>
      <Dialog.Portal>
        <Dialog.Backdrop className="fixed inset-0 z-[60] bg-black/50 backdrop-blur-sm" />
        <Dialog.Popup className="fixed left-1/2 top-1/2 z-[61] max-h-[90vh] w-[92vw] max-w-md -translate-x-1/2 -translate-y-1/2 overflow-y-auto rounded-card bg-surface-card p-6 shadow-[var(--shadow-lg)] ring-1 ring-surface-border outline-none">
          <div className="mb-4 flex items-center justify-between">
            <h3 className="text-lg font-bold text-text-primary">{plan.label}</h3>
            <Dialog.Close className="rounded-lg p-1 text-text-muted transition-colors hover:bg-surface-hover hover:text-text-primary">
              <X size={18} />
            </Dialog.Close>
          </div>

          <div className="space-y-4">
            <div>
              <p className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-text-muted">
                {t("vizuPay.paymentCardsTitle")}
              </p>
              <div className="space-y-2">
                {paymentCards.map((card) => (
                  <CardRow key={card.number} card={card} />
                ))}
              </div>
              <p className="mt-2 text-xs text-text-secondary">{t("vizuPay.paymentInstructions")}</p>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="mb-1.5 block text-xs font-semibold text-text-secondary">{t("vizuPay.checkoutFirstName")}</label>
                <input
                  value={firstName}
                  onChange={(e) => setFirstName(e.target.value)}
                  className="w-full rounded-xl border border-surface-border bg-surface-hover p-3 text-sm text-text-primary outline-none focus:border-accent-blue/60"
                />
              </div>
              <div>
                <label className="mb-1.5 block text-xs font-semibold text-text-secondary">{t("vizuPay.checkoutLastName")}</label>
                <input
                  value={lastName}
                  onChange={(e) => setLastName(e.target.value)}
                  className="w-full rounded-xl border border-surface-border bg-surface-hover p-3 text-sm text-text-primary outline-none focus:border-accent-blue/60"
                />
              </div>
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-semibold text-text-secondary">{t("vizuPay.checkoutPhone")}</label>
              <input
                value={phoneNumber}
                onChange={(e) => setPhoneNumber(e.target.value)}
                placeholder="+998 90 123 45 67"
                className="w-full rounded-xl border border-surface-border bg-surface-hover p-3 text-sm text-text-primary outline-none focus:border-accent-blue/60"
              />
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-semibold text-text-secondary">{t("vizuPay.checkoutPaymentMethod")}</label>
              <select
                value={paymentMethod}
                onChange={(e) => setPaymentMethod(e.target.value)}
                className="w-full rounded-xl border border-surface-border bg-surface-hover p-3 text-sm text-text-primary outline-none focus:border-accent-blue/60"
              >
                {PAYMENT_METHODS.map((m) => (
                  <option key={m} value={m}>{m}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-semibold text-text-secondary">{t("vizuPay.checkoutPromoCode")}</label>
              <div className="flex gap-2">
                <input
                  aria-label={t("vizuPay.checkoutPromoCode")}
                  value={promoCode}
                  onChange={(e) => {
                    setPromoCode(e.target.value.toUpperCase());
                    setPromoResult(null);
                  }}
                  placeholder={t("vizuPay.checkoutPromoPlaceholder")}
                  className="w-full rounded-xl border border-surface-border bg-surface-hover p-3 text-sm text-text-primary outline-none focus:border-accent-blue/60"
                />
                {promoResult?.valid && promoIsForSelectedPlan && (
                  <button
                    type="button"
                    onClick={() => { setPromoCode(""); setPromoResult(null); }}
                    className="shrink-0 rounded-xl border border-surface-border px-3 text-xs font-semibold text-text-secondary transition-colors hover:bg-surface-hover"
                    aria-label={t("angebote.removePromo")}
                  >
                    <X size={14} />
                  </button>
                )}
                <button
                  type="button"
                  onClick={handleCheckPromo}
                  disabled={!promoCode.trim() || checkingPromo || quoteLoading}
                  className="shrink-0 rounded-xl border border-surface-border px-3 text-xs font-semibold text-text-secondary transition-colors hover:bg-surface-hover disabled:opacity-40"
                >
                  {checkingPromo || quoteLoading ? <Loader2 size={14} className="animate-spin" /> : t("vizuPay.checkoutApply")}
                </button>
              </div>
              {quoteLoading && <p className="mt-1.5 text-xs text-text-muted" role="status">{t("angebote.checkingPrice")}</p>}
              {quoteError && <p className="mt-1.5 text-xs text-danger" role="alert">{t("angebote.priceError")}</p>}
              {promoResult && promoIsForSelectedPlan && (
                <div data-testid="promo-status">
                  <p className={`mt-1.5 text-xs ${promoResult.valid ? "text-success" : promoResult.approvalStatus === "PROMO_APPROVAL_PENDING" ? "text-warning" : "text-danger"}`}>
                    {promoResult.valid && !quote?.promo_error
                      ? promoResult.approvalStatus === "APPROVED" ? t("angebote.promoApproved") : t("vizuPay.checkoutPromoApplied")
                      : promoMessage(quote?.promo_error) ?? promoMessage(promoResult.message)}
                  </p>
                  {promoResult.approvalStatus === "PROMO_APPROVAL_REQUIRED" && (
                    <button
                      type="button"
                      onClick={handleRequestApproval}
                      disabled={requesting}
                      data-testid="promo-request-approval"
                      className="mt-2 inline-flex items-center gap-1.5 rounded-xl bg-warning/15 px-3 py-2 text-xs font-bold text-warning ring-1 ring-warning/30 transition-colors hover:bg-warning/25 disabled:opacity-50"
                    >
                      {requesting && <Loader2 size={13} className="animate-spin" />}
                      {t("angebote.promoRequest")}
                    </button>
                  )}
                </div>
              )}
            </div>

            <VcPartPay vc={quote?.vc} value={vcWanted} onChange={setVcWanted} disabled={submitting} />

            <div>
              <label className="mb-1.5 block text-xs font-semibold text-text-secondary">{t("vizuPay.checkoutProof")}</label>
              <label className="flex cursor-pointer items-center justify-center gap-2 rounded-xl border border-dashed border-surface-border bg-surface-hover p-4 text-sm text-text-secondary transition-colors hover:border-accent-blue/50">
                <UploadCloud size={18} />
                {file ? file.name : t("vizuPay.checkoutProofUpload")}
                <input
                  type="file"
                  accept=".jpg,.jpeg,.png,.webp,.pdf"
                  className="hidden"
                  onChange={(e) => {
                    const selected = e.target.files?.[0] ?? null;
                    if (selected && selected.size > MAX_PROOF_SIZE_BYTES) {
                      setError(t("vizuPay.checkoutProofTooLarge"));
                      setFile(null);
                      e.target.value = "";
                      return;
                    }
                    setError(null);
                    setFile(selected);
                  }}
                />
              </label>
              <p className="mt-1 text-[11px] text-text-muted">{t("vizuPay.checkoutProofHint")}</p>
            </div>

            <div className="rounded-xl bg-surface-hover p-4">
              {quote?.original_price != null && quote.original_price > subtotal && (
                <div className="mb-1 flex items-center justify-between text-sm">
                  <span className="text-text-secondary">{t("vizuPay.checkoutOriginalPrice")}</span>
                  <span className="text-text-muted line-through">
                    {new Intl.NumberFormat("de-DE").format(quote.original_price)} UZS
                  </span>
                </div>
              )}
              <div className="flex items-center justify-between text-sm">
                <span className="text-text-secondary">{t("vizuPay.checkoutSubtotal")}</span>
                <span className={discount + rewardDiscount > 0 ? "text-text-muted line-through" : "text-text-primary"}>
                  {new Intl.NumberFormat("de-DE").format(subtotal)} UZS
                </span>
              </div>
              {discount > 0 && (
                <div className="mt-1 flex items-center justify-between text-sm text-success">
                  <span>{t("vizuPay.checkoutDiscount")}</span>
                  <span>-{new Intl.NumberFormat("de-DE").format(discount)} UZS</span>
                </div>
              )}
              {rewardDiscount > 0 && (
                <div className="mt-1 flex items-center justify-between text-sm text-success" data-testid="checkout-reward">
                  <span>{t("vizuPay.checkoutRewardDiscount", { name: rewardName })}</span>
                  <span>-{new Intl.NumberFormat("de-DE").format(rewardDiscount)} UZS</span>
                </div>
              )}
              {vcDiscount > 0 && (
                <div className="mt-1 flex items-center justify-between text-sm text-success" data-testid="checkout-vc-discount">
                  <span>{t("coin.vcPayDiscount")} ({vcUsed} VC)</span>
                  <span>-{new Intl.NumberFormat("de-DE").format(vcDiscount)} UZS</span>
                </div>
              )}
              <div className="mt-2 flex items-center justify-between border-t border-surface-border pt-2 text-base font-bold text-text-primary">
                <span>{t("vizuPay.checkoutTotal")}</span>
                <span>{new Intl.NumberFormat("de-DE").format(finalPrice)} UZS</span>
              </div>
            </div>

            {error && <p className="text-xs text-danger">{error}</p>}

            <button
              type="button"
              onClick={handleSubmit}
              disabled={submitting || quoteLoading || quoteError || !quote}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-accent-blue py-3 text-sm font-semibold text-white transition-opacity hover:opacity-90 disabled:opacity-50"
            >
              {submitting ? <Loader2 size={16} className="animate-spin" /> : null}
              {t("vizuPay.checkoutSubmit")}
            </button>
          </div>
        </Dialog.Popup>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
