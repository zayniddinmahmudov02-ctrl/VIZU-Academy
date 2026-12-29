"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useQueryClient } from "@tanstack/react-query";
import { Clock3 } from "lucide-react";

import { usePlayBuild } from "@/features/mobile-app/hooks/use-play-build";
import { useTranslation } from "@/lib/i18n/use-translation";
import { useSaleAction } from "../hooks/use-sale-action";
import { countdown, lastMinute } from "../lib/sale-countdown";

const som = (value: number) => value.toLocaleString("ru-RU").replace(/\s/g, " ");

/** Banner of the time-limited offer with a countdown on the server's clock. At zero it asks for the prices again (`onEnd` for a page that loads them by hand).
 * Nothing in the Google Play build (no prices or purchase links there). */
export default function SaleActionBanner({ showBuy = false, className = "", onEnd }: { showBuy?: boolean; className?: string; onEnd?: () => void }) {
  const { t } = useTranslation();
  const play = usePlayBuild();
  const queryClient = useQueryClient();
  const { data: action } = useSaleAction();
  const [now, setNow] = useState(() => Date.now());

  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(id);
  }, []);

  const msLeft = action ? Date.parse(action.endsAt) - (now + action.clockOffset) : 0;
  const ended = !!action && msLeft <= 0;

  useEffect(() => {
    if (!ended) return;
    void queryClient.invalidateQueries({ queryKey: ["vizu-pay"] });
    void queryClient.invalidateQueries({ queryKey: ["vizu-pay-offers"] });
    onEnd?.();
    // once, when the countdown reaches zero (`onEnd` changes identity on every render)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ended, queryClient]);

  if (play || !action || ended) return null;
  const { days, clock } = countdown(msLeft);

  return (
    <section className={`rounded-card bg-gradient-to-r from-orange-700 to-orange-600 p-4 text-white shadow-[var(--shadow-md)] sm:p-5 ${className}`} data-testid="sale-banner">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="min-w-0">
          <p className="flex flex-wrap items-center gap-2 text-base font-extrabold sm:text-lg">
            <span className="rounded-full bg-white px-2.5 py-0.5 text-sm font-extrabold text-orange-700" data-testid="sale-badge">-{action.discountPercent}%</span>
            {t("sale.title")}
          </p>
          <p className="mt-0.5 text-xs text-white/90">{t("sale.lead")}</p>
          <p className="mt-1.5 flex flex-wrap items-baseline gap-x-2.5">
            <span className="text-sm font-medium text-white/80 line-through decoration-2" data-testid="sale-old-price">{t("sale.price", { price: som(action.originalPrice) })}</span>
            <span className="text-2xl font-extrabold tracking-tight" data-testid="sale-price">{t("sale.price", { price: som(action.price) })}</span>
          </p>
          <p className="mt-0.5 text-xs text-white/90">{t("sale.until", { date: lastMinute(action.endsAt) })}</p>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <p className="flex items-center gap-1.5 rounded-xl bg-black/20 px-3 py-2 text-lg font-bold tabular-nums" data-testid="sale-countdown" role="timer" aria-label={t("sale.left")}>
            <Clock3 size={18} aria-hidden="true" />
            {days > 0 && <span>{t("sale.days", { n: days })}</span>}
            <span>{clock}</span>
          </p>
          {showBuy && (
            <Link href={`/purchases/video-courses?offer=${encodeURIComponent(action.plan)}`} data-testid="sale-buy"
              className="inline-flex min-h-[44px] items-center rounded-xl bg-white px-5 text-sm font-extrabold hover:bg-orange-50">
              {/* the colour sits on the child: the unlayered `a { color: inherit }` in globals.css beats a utility on the link */}
              <span className="text-orange-700">{t("sale.buy")}</span>
            </Link>
          )}
        </div>
      </div>
    </section>
  );
}
