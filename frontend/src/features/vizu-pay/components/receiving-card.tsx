"use client";

import { useState } from "react";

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
