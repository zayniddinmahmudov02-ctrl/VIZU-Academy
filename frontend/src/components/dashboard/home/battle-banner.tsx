"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ChevronRight, Coins, Play, Trophy } from "lucide-react";

import BattleIcon from "@/components/icons/battle-icon";
import PlayerAvatar from "@/features/battle/components/player-avatar";
import { getBattleSummary } from "@/features/battle/services/battle-service";
import { useTranslation } from "@/lib/i18n/use-translation";

import "@/features/battle/battle.css";

/** Compact Battle tile for all logged-in dashboard users. */
export default function BattleBanner() {
  const { t } = useTranslation();
  const { data } = useQuery({ queryKey: ["battle-summary"], queryFn: getBattleSummary, staleTime: 30_000, retry: 1 });
  const rank = data?.rank;
  const href = data?.open_match_id ? `/battle/match/${data.open_match_id}` : "/battle";
  const pct = Math.round((rank?.progress ?? 0) * 100);

  return (
    <article
      // `battle-root` sets its own min-height (battle.css): the tile is only as high as its content
      className="battle-root @container relative isolate flex h-full flex-col overflow-hidden rounded-card text-white shadow-[0_20px_44px_-24px_rgba(16,29,53,0.9)] ring-1 ring-[#F2C45B]/30"
      style={{ minHeight: 0 }}
      aria-labelledby="battle-banner-title"
      data-testid="dashboard-battle-banner"
    >
      <picture>
        <source media="(max-width: 767px)" srcSet="/battle/themes/berlin-mobile.webp" />
        <img src="/battle/themes/berlin-desktop.webp" alt="" decoding="async" className="bt-scene-img absolute inset-0 -z-10 h-full w-full object-cover object-[50%_40%]" />
      </picture>
      <div aria-hidden="true" className="absolute inset-0 -z-10 bg-[linear-gradient(100deg,rgba(11,20,38,0.96)_0%,rgba(16,29,53,0.82)_45%,rgba(16,29,53,0.35)_100%)] max-md:bg-[linear-gradient(180deg,rgba(11,20,38,0.55)_0%,rgba(16,29,53,0.92)_55%,rgba(11,20,38,0.98)_100%)]" />
      <div aria-hidden="true" className="bt-flag-line absolute inset-x-0 top-0 h-1" />
      <div aria-hidden="true" className="bt-beam absolute -top-1/3 right-[22%] h-[170%] w-24" />

      {/* a wide tile: what you are and where you stand on the left, the two buttons on the right */}
      <div className="relative flex h-full flex-1 flex-col gap-2 p-3.5 @min-[460px]:flex-row @min-[460px]:items-stretch @min-[460px]:gap-4 sm:p-4 desk-short:p-3 3xl:p-6">
        <div className="flex min-w-0 flex-1 flex-col gap-1.5 3xl:gap-3">
          <div className="flex items-center gap-2">
            <BattleIcon size={34} className="shrink-0 drop-shadow-[0_5px_12px_rgba(242,196,91,0.45)]" />
            <div className="min-w-0">
              <p className="text-[9px] font-extrabold uppercase leading-tight tracking-[0.15em] text-[#F2C45B] 3xl:text-xs">1 vs 1 · A1 → C1+</p>
              <h2 id="battle-banner-title" className="bt-display text-base leading-tight sm:text-lg 3xl:text-3xl">
                VIZU <span className="text-[#3984E8]">DEUTSCH</span> <span className="bt-gold-text">BATTLE</span>
              </h2>
            </div>
          </div>
          <p className="text-xs font-bold leading-snug text-white/90 3xl:text-lg">{t("battle.bannerSlogan")}</p>
          {!data?.played && <p className="text-[11px] font-semibold leading-snug text-[#F2C45B] 3xl:text-base" data-testid="battle-banner-first">{t("battle.bannerFirst")}</p>}

          <div className="mt-auto flex min-w-0 items-center gap-2" data-testid="battle-banner-stats">
            {data ? (
              <span className="grid h-8 w-8 shrink-0 place-items-center overflow-hidden rounded-full bg-[#172A46] ring-1 ring-[#3984E8]">
                <PlayerAvatar player={data.player} size={32} round />
              </span>
            ) : <span className="h-8 w-8 shrink-0 animate-pulse rounded-full bg-white/10" />}
            <div className="min-w-0 flex-1">
              <p className="break-words text-xs font-black leading-tight 3xl:text-lg">
                <span className="sr-only">{t("battle.currentRank")}: </span>
                <span data-testid="battle-banner-rank">{rank?.title ?? "A1-Einsteiger"}</span>
              </p>
              <p className="truncate text-[10px] font-semibold text-white/75 3xl:text-sm">
                <Coins size={10} aria-hidden="true" className="mr-0.5 inline" />{data?.player.points ?? 0}
                <span className="px-1">·</span>
                <Trophy size={10} aria-hidden="true" className="mr-0.5 inline" />{data?.wins ?? 0} {t("battle.wins")}
              </p>
            </div>
          </div>

          <div className="h-1.5 shrink-0 overflow-hidden rounded-full bg-white/10" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100} aria-label={t("battle.nextRank")}>
            <div className="h-full rounded-full bg-gradient-to-r from-[#c8901f] via-[#F2C45B] to-[#fff2c4] transition-[width] duration-700" style={{ width: `${pct}%` }} />
          </div>
        </div>

        {/* wraps on narrow phone tiles: the buttons keep their full text and move to a second line */}
        <div className="flex flex-wrap items-center gap-2 pt-1 @min-[460px]:w-[190px] @min-[460px]:shrink-0 @min-[460px]:flex-col @min-[460px]:items-stretch @min-[460px]:justify-end @min-[460px]:pt-0 3xl:w-[280px]">
          <Link
            href={href}
            prefetch={false}
            data-testid="battle-banner-cta"
            className="bt-btn-start shadow-md! inline-flex min-h-[44px] grow items-center justify-center gap-1.5 rounded-button px-3 text-center text-xs font-black uppercase leading-tight tracking-wide transition-[scale,filter] duration-150 hover:brightness-105 motion-safe:active:scale-[0.97] @min-[460px]:grow-0 3xl:text-base"
          >
            <Play size={14} aria-hidden="true" className="relative shrink-0 fill-current" />
            <span className="relative">{data?.open_match_id ? t("battle.resume") : t("battle.bannerCta")}</span>
          </Link>
          <Link href="/battle/rangliste" prefetch={false}
                className="inline-flex min-h-[44px] grow items-center justify-center rounded-button bg-white/10 px-3 ring-1 ring-inset ring-[#F2C45B]/45 transition-[background-color,scale] duration-150 hover:bg-white/[0.18] motion-safe:active:scale-[0.97] @min-[460px]:grow-0">
            {/* the colour sits on the child: globals.css `a { color: inherit }` beats utilities on the <a> */}
            <span className="inline-flex items-center gap-1 text-xs font-bold text-[#F2C45B] 3xl:text-base">
              {t("battle.navLeaderboard")} <ChevronRight size={14} aria-hidden="true" />
            </span>
          </Link>
        </div>
      </div>
    </article>
  );
}
