"use client";

import { useTranslation } from "@/lib/i18n/use-translation";

export function ListSkeleton({ rows = 3 }: { rows?: number }) {
  const { t } = useTranslation();
  return (
    <div className="mx-auto w-full max-w-5xl space-y-3" aria-busy="true" aria-label={t("dashboard.loading")} data-testid="purchase-loading">
      {Array.from({ length: rows }, (_, i) => <div key={i} className="h-24 animate-pulse rounded-card bg-surface-hover" />)}
    </div>
  );
}

export function ErrorBox({ onRetry }: { onRetry: () => void }) {
  const { t } = useTranslation();
  return (
    <div className="mx-auto w-full max-w-5xl rounded-card bg-surface-card p-6 text-center text-sm text-text-secondary ring-1 ring-surface-border" role="alert" data-testid="purchase-error">
      <p>{t("buy.loadError")}</p>
      <button type="button" onClick={onRetry} className="mt-3 min-h-[44px] rounded-xl bg-accent-blue px-5 text-sm font-bold text-white hover:brightness-110">{t("buy.retry")}</button>
    </div>
  );
}
