"use client";

import { useState } from "react";
import { Check, Copy } from "lucide-react";

import { useTranslation } from "@/lib/i18n/use-translation";

/** The receiving card in every student checkout (owner 2026-11-29: the whole number is shown so the student can transfer to it).
 * `display` = groups of four; `copy` puts the plain digits on the clipboard. */
export function useCardCopy(number: string, ms = 1800) {
  const [state, setState] = useState<"" | "copied" | "failed">("");
  const plain = number.replace(/\s/g, "");
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(plain);
      setState("copied");
      window.setTimeout(() => setState((s) => (s === "copied" ? "" : s)), ms);
    } catch {
      setState("failed");
    }
  };
  return { copy, copied: state === "copied", failed: state === "failed", display: plain.replace(/(\d{4})(?=\d)/g, "$1 ") };
}

export function CardCopyFallback({ card }: { card: { failed: boolean } }) {
  const { t } = useTranslation();
  if (!card.failed) return null;
  return <p className="mt-1 text-xs text-text-secondary" role="alert" data-testid="card-copy-fallback">{t("online.copyFailed")}</p>;
}

/** One receiving card: label (UzCard / Visa), number, holder and a copy button. Every checkout lists all cards with it. */
export function ReceivingCard({ card, label, copyText, copiedText, numberTestId, copyTestId, holderTestId, testId, className = "bg-surface-hover px-3.5 py-2.5" }: {
  card: { label: string; number: string; holder?: string };
  /** shown when the card has no own label */
  label?: string;
  copyText: string;
  copiedText: string;
  numberTestId?: string;
  copyTestId?: string;
  holderTestId?: string;
  testId?: string;
  className?: string;
}) {
  const { t } = useTranslation();
  const copy = useCardCopy(card.number);
  const title = card.label || label;
  return (
    <div className={`rounded-xl ${className}`} data-testid={testId}>
      <div className="flex items-center justify-between gap-2">
        <div className="min-w-0">
          {title && <p className="text-[11px] font-semibold uppercase tracking-wide text-text-muted">{title}</p>}
          {/* shown in groups of four, copied as plain digits */}
          <p className="font-mono text-base font-bold tracking-wide text-text-primary" data-testid={numberTestId}>{copy.display}</p>
          {card.holder && <p className="text-xs text-text-secondary" data-testid={holderTestId}>{t("vizuPay.paymentCardHolder")}: {card.holder}</p>}
        </div>
        <button type="button" onClick={() => void copy.copy()} data-testid={copyTestId}
          className="flex shrink-0 items-center gap-1.5 rounded-lg border border-surface-border px-3 py-1.5 text-xs font-semibold text-text-secondary transition-colors hover:bg-surface-card">
          {copy.copied ? <Check size={13} className="text-success" /> : <Copy size={13} />}
          {copy.copied ? copiedText : copyText}
        </button>
      </div>
      <CardCopyFallback card={copy} />
    </div>
  );
}
