"use client";

import { useEffect, useRef } from "react";
import Link from "next/link";
import { createPortal } from "react-dom";
import { GraduationCap, Lock, RotateCw, X } from "lucide-react";

import { accessDate, canEnroll, levelStatus, PAYMENT_TONE, paymentState, renewHref } from "@/features/lms/level-status";
import type { LmsLessonCard, LmsLevel, LmsLevelSummary } from "@/features/lms/types";
import { SHEET_TITLE, wegHref, wegSheets, wegStyle } from "@/features/lms/weg";
import { usePlayBuild } from "@/features/mobile-app/hooks/use-play-build";
import { useTranslation } from "@/lib/i18n/use-translation";

/** The level panel of the map: numbered lesson circles on the left, an A4-landscape preview of the chosen lesson on the right. The whole
 * level colour comes from `--c`. Opening a lesson goes to /weg/[lessonId]; a locked lesson opens there with its purchase sheet. */
export default function WegLevelPanel({
  level,
  data,
  summary,
  target,
  selected,
  onSelect,
  onClose,
}: {
  level: string;
  data: LmsLevel | undefined;
  summary?: LmsLevelSummary; // the level row of GET /lms/levels: access / price / payment status
  target: number;
  selected: number | null;
  onSelect: (n: number) => void;
  onClose: () => void;
}) {
  const { t } = useTranslation();
  const play = usePlayBuild(); // Google Play build: neutral "closed" wording
  const closeRef = useRef<HTMLButtonElement>(null);
  const lessons = new Map<number, LmsLessonCard>((data?.lessons ?? []).map((l) => [l.number, l]));
  const current = selected != null ? lessons.get(selected) : undefined;

  useEffect(() => {
    closeRef.current?.focus();
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      window.removeEventListener("keydown", onKey);
      document.body.style.overflow = prev;
    };
  }, [onClose]);

  // in <body>: the dashboard layout (sidebar, header, page transition) must not clip or cover the full-screen panel
  return createPortal(
    <div className="fixed inset-0 z-[100] overflow-y-auto bg-[#1b2a5566] p-3 backdrop-blur-sm sm:p-6" data-testid="weg-level-panel" data-level={level}
         onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div role="dialog" aria-modal="true" aria-label={`${level}`} style={wegStyle(level)}
           className="weg-pop mx-auto max-w-[1150px] rounded-[22px] border-[3px] border-[var(--c)] bg-[color-mix(in_srgb,var(--c)_7%,#fff)] p-4 text-[#141c36] sm:p-6">
        <div className="mb-4 flex items-center justify-between gap-3">
          <b className="text-2xl text-[var(--c)]">{level} · {t("weg.lessonsCount", { n: target })}</b>
          <button ref={closeRef} type="button" onClick={onClose} data-testid="weg-panel-close" aria-label={t("weg.close")}
                  className="inline-flex h-10 w-10 items-center justify-center rounded-full border border-[#dde4f3] bg-white text-[#141c36] hover:bg-[#f3f6fd]">
            <X size={18} />
          </button>
        </div>

        {summary?.sale && !play && <SaleStrip summary={summary} />}

        <div className="grid items-start gap-6 md:grid-cols-2">
          <div>
            <p className="mb-3 text-sm font-semibold text-[#6b7694]">{t("weg.panelLessons")}</p>
            <div className="grid grid-cols-4 gap-x-2 gap-y-4 sm:grid-cols-5" data-testid="weg-nodes">
              {Array.from({ length: target }, (_, i) => i + 1).map((n) => {
                const lesson = lessons.get(n);
                const sel = selected === n;
                const locked = lesson?.status === "locked";
                return (
                  <button key={n} type="button" disabled={!!data && !lesson} onClick={() => onSelect(n)} data-testid="weg-node" data-number={n}
                          data-state={lesson?.completed ? "done" : locked ? "locked" : lesson || !data ? "open" : "soon"} aria-pressed={sel}
                          aria-label={t("weg.lessonDot", { n })}
                          className={`relative h-[54px] w-[54px] justify-self-center rounded-full border-[3px] text-lg font-bold transition-transform sm:h-[58px] sm:w-[58px] disabled:cursor-not-allowed disabled:opacity-40 ${
                            lesson?.completed ? "border-[#ffce00] bg-[var(--c)] text-white" : sel ? "scale-110 border-[var(--c)] bg-[var(--c)] text-white" : "border-[var(--c)] bg-white text-[var(--c)] hover:bg-[color-mix(in_srgb,var(--c)_12%,#fff)]"
                          } ${sel && lesson?.completed ? "scale-110" : ""}`}>
                    {n}
                    {locked && <Lock size={12} className="absolute -right-0.5 -top-0.5 rounded-full bg-white p-0.5 text-[var(--c)]" aria-hidden />}
                  </button>
                );
              })}
            </div>
          </div>

          <div>
            <div className="flex aspect-[297/210] min-h-[220px] flex-col overflow-hidden rounded-lg bg-white shadow-[0_8px_30px_#1b2a5530]" data-testid="weg-preview">
              <div className="bg-[var(--c)] px-[18px] py-3 font-bold text-white">{level}{current ? ` · ${t("weg.lessonDot", { n: current.number })}` : ""}</div>
              <div className="flex flex-1 flex-col justify-center gap-2.5 px-[18px] py-3.5">
                {current ? (
                  <>
                    <h2 className="break-words text-xl font-extrabold text-[var(--c)] sm:text-[22px]" data-testid="weg-preview-title">{current.title}</h2>
                    <div className="flex flex-wrap gap-1.5">
                      {wegSheets(level).map((s) => (
                        <span key={s} className="rounded-full border border-[color-mix(in_srgb,var(--c)_35%,#fff)] bg-[color-mix(in_srgb,var(--c)_10%,#fff)] px-2.5 py-1 text-xs">{SHEET_TITLE[s]}</span>
                      ))}
                    </div>
                    {current.status === "locked" && <p className="text-xs font-semibold text-[#6b7694]" data-testid="weg-preview-locked">{t(play ? "weg.playLocked" : "weg.lockedHint")}</p>}
                  </>
                ) : (
                  <p className="text-sm text-[#6b7694]">{selected == null ? t("weg.pickLesson") : !data ? t("common.loading") : t("weg.notReady")}</p>
                )}
              </div>
            </div>
            {current && (
              <Link href={wegHref(current.id)} data-testid="weg-open-lesson"
                    style={{ color: "#fff" }} className="mt-3 block w-full rounded-[10px] bg-[var(--c)] px-4 py-3 text-center text-[15px] font-semibold hover:opacity-90">
                {t("weg.openLesson")}
              </Link>
            )}
          </div>
        </div>
      </div>
    </div>,
    document.body,
  );
}


/** Access line of a level (moved here from the removed level cards, 2026-12-24): owned + until when, expired + renew, price + enrol, payment status.
 * Not rendered in the Google Play build (no prices / purchase links there). */
function SaleStrip({ summary }: { summary: LmsLevelSummary }) {
  const { t } = useTranslation();
  const sale = summary.sale!;
  const status = levelStatus(summary);
  const btn = "inline-flex items-center justify-center gap-2 rounded-xl px-4 py-2 text-sm font-bold !text-white hover:opacity-90";
  return (
    <div className="mb-4 flex flex-wrap items-center gap-x-4 gap-y-2 rounded-2xl border border-[#dde4f3] bg-white px-4 py-3 text-sm" data-testid="weg-sale" data-status={status}>
      {sale.owned ? (
        <>
          <span className="rounded-full bg-emerald-100 px-2.5 py-1 text-xs font-semibold text-emerald-700">{t("lms.owned")}</span>
          {sale.access_until && <span className="text-xs text-[#6b7694]" data-testid="lms-level-access-until">{t("lms.accessUntil", { date: accessDate(sale.access_until) })}</span>}
        </>
      ) : status === "EXPIRED" ? (
        <span className="flex w-full flex-wrap items-center justify-between gap-2" data-testid="lms-level-expired">
          <span className="text-xs font-medium text-amber-700">{t("lms.accessExpired", { date: accessDate(sale.expired_at) })}</span>
          <Link href={renewHref(sale)} data-testid="lms-level-renew" className={`${btn} bg-amber-500 !px-3 !py-1 text-xs`}><RotateCw size={12} /> {t("lms.renew")}</Link>
        </span>
      ) : (
        <>
          {sale.coming_soon ? (
            <span className="inline-flex items-center gap-1 rounded-full bg-[#f3f6fd] px-2.5 py-1 text-xs font-bold text-[#6b7694]"><Lock size={11} /> {t("lms.comingSoon")}</span>
          ) : sale.offer?.purchasable && sale.offer.sale_price ? (
            <span className="rounded-full bg-[#e7efff] px-2.5 py-1 text-xs font-bold text-[#1565d8]" data-testid="lms-level-price">
              {t("lms.som", { n: sale.offer.sale_price.toLocaleString("ru-RU").replace(/ /g, " ") })}
            </span>
          ) : sale.sales_closed ? (
            <span className="inline-flex items-center gap-1 rounded-full bg-[#f3f6fd] px-2.5 py-1 text-xs font-bold text-[#6b7694]"><Lock size={11} /> {t("lms.comingSoon")}</span>
          ) : null}
          {sale.free_lessons > 0 && <span className="text-xs text-[#6b7694]">{t("lms.buyFree")}</span>}
          {sale.payment && (
            <span className={`inline-flex rounded-full px-2.5 py-1 text-xs font-bold ${PAYMENT_TONE[paymentState(sale.payment.status)]}`}
                  data-testid="lms-level-payment" data-payment={paymentState(sale.payment.status)}>{t(`lms.pay${paymentState(sale.payment.status)}`)}</span>
          )}
          {canEnroll(sale) && (
            <Link href={renewHref(sale)} data-testid="lms-level-enroll" className={`${btn} ml-auto bg-[#1565d8]`}><GraduationCap size={16} /> {t("lms.enroll")}</Link>
          )}
        </>
      )}
    </div>
  );
}
