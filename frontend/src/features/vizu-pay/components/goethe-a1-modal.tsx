"use client";

import { useState } from "react";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { Dialog } from "@base-ui/react/dialog";
import { Check, Clock3, Copy, Loader2, UploadCloud, X } from "lucide-react";

import VcPartPay from "@/features/coin/components/vc-part-pay";
import { clampVc } from "@/features/coin/lib/checkout-vc";
import { useTranslation } from "@/lib/i18n/use-translation";
import { apiCode, createGoetheOrder, getGoetheQuote, goetheErrorKey } from "../services/goethe-a1-product-service";
import type { GoetheLevel, GoetheStatus } from "../services/goethe-a1-product-service";
import { som } from "./multilevel-premium-modal";
import { CardCopyFallback, useCardCopy } from "./receiving-card";

// mirrors the server (vizu_pay/service.py MAX_PROOF_SIZE_BYTES, ALLOWED_PROOF_EXTENSIONS) — the server checks the content again
const MAX_BYTES = 10 * 1024 * 1024;
const RECEIPT_TYPES = [".jpg", ".jpeg", ".png", ".pdf"];
const INPUT = "w-full rounded-xl border border-surface-border bg-surface-hover p-3 text-sm text-text-primary outline-none focus:border-accent-blue/60";

interface Props {
  open: boolean;
  /** only the card and the price are used: the same dialog serves the A1, A2 and B1 product */
  status: Pick<GoetheStatus, "cards" | "product"> | undefined;
  level?: GoetheLevel;
  onClose: () => void;
  /** after the payment request was sent: reload the status */
  onChanged: () => void;
}

export default function GoetheA1Modal(props: Props) {
  // remount per opening: every opening starts clean
  return props.open ? <GoetheDialog {...props} /> : null;
}

function GoetheDialog({ status, level = "A1", onClose, onChanged }: Props) {
  const { t } = useTranslation();
  const k = level === "B1" ? "g3" : level === "A2" ? "g2" : "g"; // buy.gTitle / gIntro / gSent (A1) · g2… (A2) · g3… (B1)
  const [sent, setSent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [noReceipt, setNoReceipt] = useState(false);
  const [paidDate, setPaidDate] = useState("");
  const [paidTime, setPaidTime] = useState("");
  const [note, setNote] = useState("");

  const card = status?.cards?.[0];
  const cardCopy = useCardCopy(card?.number ?? "");
  // VIZU Coin part payment (at most half of the price): the server limits the wanted amount and answers with the preview
  const [vcWanted, setVcWanted] = useState(0);
  const { data: quote } = useQuery({
    queryKey: ["vizu-pay", "goethe-quote", level, vcWanted],
    queryFn: () => getGoetheQuote(vcWanted, level),
    staleTime: 0,
    placeholderData: keepPreviousData,
  });
  const vcUsed = clampVc(vcWanted, quote?.vc);
  const price = quote && vcUsed > 0 ? quote.payable_amount : status?.product.price ?? 0;

  function pickFile(next: File | null) {
    setError(null);
    if (!next) return setFile(null);
    const ext = next.name.slice(next.name.lastIndexOf(".")).toLowerCase();
    if (!RECEIPT_TYPES.includes(ext)) { setFile(null); return setError(t("buy.gErrFileType")); }
    if (next.size > MAX_BYTES) { setFile(null); return setError(t("buy.gErrFileSize")); }
    setFile(next);
  }

  async function submit() {
    setError(null);
    if (!noReceipt && !file) return setError(t("buy.gErrReceipt"));
    if (noReceipt && (!paidDate || !paidTime)) return setError(t("buy.gErrPaidAt"));
    if ((paidDate && !paidTime) || (!paidDate && paidTime)) return setError(t("buy.gErrPaidAt"));
    setBusy(true);
    try {
      await createGoetheOrder({ vcAmount: vcUsed, noReceipt, receipt: noReceipt ? null : file, paidDate, paidTime, note }, level);
      setSent(true);
      onChanged();
    } catch (err) {
      setError(t(goetheErrorKey(apiCode(err))));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Dialog.Root open onOpenChange={(open) => !open && onClose()}>
      <Dialog.Portal>
        <Dialog.Backdrop className="fixed inset-0 z-[60] bg-black/50 backdrop-blur-sm" />
        <Dialog.Popup className="fixed left-1/2 top-1/2 z-[61] max-h-[90vh] w-[92vw] max-w-md -translate-x-1/2 -translate-y-1/2 overflow-y-auto rounded-card bg-surface-card p-5 shadow-[var(--shadow-lg)] ring-1 ring-surface-border outline-none sm:p-6"
          data-testid="goethe-modal" data-step={sent ? "sent" : "pay"}>
          <div className="mb-4 flex items-start justify-between gap-3">
            <Dialog.Title className="text-base font-extrabold tracking-tight text-text-primary sm:text-lg">{t(`buy.${k}Title`)}</Dialog.Title>
            <Dialog.Close className="rounded-lg p-1 text-text-muted transition-colors hover:bg-surface-hover hover:text-text-primary" aria-label={t("buy.gClose")}><X size={18} /></Dialog.Close>
          </div>

          {sent ? (
            <div className="space-y-3 text-center" data-testid="goethe-sent">
              <Clock3 size={36} className="mx-auto text-warning" />
              <p className="text-sm text-text-secondary">{t(`buy.${k}Sent`)}</p>
              <button type="button" onClick={onClose} className="w-full rounded-xl bg-surface-hover px-4 py-2.5 text-sm font-bold text-text-primary">{t("buy.gClose")}</button>
            </div>
          ) : (
            <div className="space-y-4">
              <p className="text-sm text-text-secondary">{t(`buy.${k}Intro`)}</p>
              {card && (
                <div className="rounded-xl bg-surface-hover px-3.5 py-2.5">
                  <div className="flex items-center justify-between gap-2">
                    <div className="min-w-0">
                      <p className="text-[11px] font-semibold uppercase tracking-wide text-text-muted">{t("buy.gCard")}</p>
                      <p className="font-mono text-base font-bold tracking-wide text-text-primary" data-testid="goethe-card-number">{cardCopy.display}</p>
                    </div>
                    <button type="button" onClick={() => void cardCopy.copy()} data-testid="goethe-card-copy"
                      className="flex shrink-0 items-center gap-1.5 rounded-lg border border-surface-border px-3 py-1.5 text-xs font-semibold text-text-secondary transition-colors hover:bg-surface-card">
                      {cardCopy.copied ? <Check size={13} className="text-success" /> : <Copy size={13} />}
                      {cardCopy.copied ? t("buy.gCopied") : t("buy.gCopy")}
                    </button>
                  </div>
                  <CardCopyFallback card={cardCopy} />
                </div>
              )}
              <div>
                <label className="mb-1.5 block text-xs font-semibold text-text-secondary" htmlFor="goethe-amount">{t("buy.gAmount")}</label>
                {/* shown, never sent: the server sets the amount */}
                <input id="goethe-amount" readOnly value={t("buy.price", { price: som(price) })} data-testid="goethe-amount" className={`${INPUT} font-bold`} />
              </div>
              <VcPartPay vc={quote?.vc} value={vcWanted} onChange={setVcWanted} disabled={busy} />

              {!noReceipt && (
                <div>
                  <p className="mb-1.5 text-xs font-semibold text-text-secondary">{t("buy.gReceipt")}</p>
                  <label className="flex cursor-pointer items-center gap-2 rounded-xl border border-dashed border-surface-border px-3 py-3 text-sm text-text-secondary transition hover:bg-surface-hover">
                    <UploadCloud size={18} className="shrink-0" />
                    <span className="min-w-0 truncate">{file ? file.name : t("buy.gChoose")}</span>
                    <input type="file" className="sr-only" accept=".jpg,.jpeg,.png,.pdf,image/jpeg,image/png,application/pdf" data-testid="goethe-receipt"
                      onChange={(e) => pickFile(e.target.files?.[0] ?? null)} />
                  </label>
                </div>
              )}
              <label className="flex items-start gap-2 text-sm text-text-primary">
                <input type="checkbox" className="mt-1" checked={noReceipt} data-testid="goethe-no-receipt"
                  onChange={(e) => { setNoReceipt(e.target.checked); setError(null); if (e.target.checked) setFile(null); }} />
                <span>{t("buy.gNoReceipt")}{noReceipt && <span className="block text-xs text-text-muted">{t("buy.gNoReceiptHint")}</span>}</span>
              </label>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1.5 block text-xs font-semibold text-text-secondary" htmlFor="goethe-date">{t("buy.gDate")}{noReceipt && " *"}</label>
                  <input id="goethe-date" type="date" value={paidDate} onChange={(e) => setPaidDate(e.target.value)} data-testid="goethe-date" className={INPUT} />
                </div>
                <div>
                  <label className="mb-1.5 block text-xs font-semibold text-text-secondary" htmlFor="goethe-time">{t("buy.gTime")}{noReceipt && " *"}</label>
                  <input id="goethe-time" type="time" value={paidTime} onChange={(e) => setPaidTime(e.target.value)} data-testid="goethe-time" className={INPUT} />
                </div>
              </div>
              <div>
                <label className="mb-1.5 block text-xs font-semibold text-text-secondary" htmlFor="goethe-note">{t("buy.gNote")}</label>
                <textarea id="goethe-note" rows={2} maxLength={1000} value={note} onChange={(e) => setNote(e.target.value)} data-testid="goethe-note" className={INPUT} />
              </div>
              <button type="button" onClick={() => void submit()} disabled={busy} data-testid="goethe-submit"
                className="flex w-full items-center justify-center gap-2 rounded-xl bg-accent-blue px-4 py-3 text-sm font-bold text-white transition hover:brightness-110 disabled:opacity-50">
                {busy && <Loader2 size={15} className="animate-spin" />}
                {busy ? t("buy.gSubmitting") : t("buy.gSubmit")}
              </button>
            </div>
          )}

          {error && <p className="mt-3 rounded-xl bg-danger/10 px-3 py-2 text-sm text-danger" role="alert" data-testid="goethe-error">{error}</p>}
        </Dialog.Popup>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
