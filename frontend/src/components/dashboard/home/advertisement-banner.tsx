"use client";

import { useQuery } from "@tanstack/react-query";
import dynamic from "next/dynamic";

import { useTranslation } from "@/lib/i18n/use-translation";
import { getActiveAdvertisements } from "@/features/advertisements/advertisement";

import AdvertisementBannerView, { BANNER_HEIGHT } from "./advertisement-banner-view";
import AdvertisementCarousel from "./advertisement-carousel";

// lazy chunk: never part of the first dashboard bundle
const NewYearPenguin = dynamic(() => import("./new-year-penguin"), { ssr: false });

/** Dashboard top: the admin-managed Werbung-Banner. Every eligible
 * advertisement rotates in AdvertisementCarousel (7 s each, glass-shatter
 * transition); a single advertisement is simply shown. Impressions are sent
 * only while a banner is really visible, at most once per advertisement per
 * page visit; clicks go through the backend tracking redirect. Without an
 * active advertisement a neutral VIZU Academy banner is shown (no fake ad). */
export default function AdvertisementBanner() {
  const { t } = useTranslation();
  const { data: ads, isLoading } = useQuery({
    queryKey: ["dashboard-active-advertisements"],
    queryFn: getActiveAdvertisements,
    staleTime: 60_000,
  });

  if (isLoading) {
    return <div className={`h-[150px] animate-pulse rounded-card bg-surface-card ring-1 ring-surface-border motion-reduce:animate-none ${BANNER_HEIGHT}`} />;
  }

  // The New Year penguin (z-0) peeks out from BEHIND the banner (z-10); the banner itself is unchanged.
  if (!ads || ads.length === 0) {
    return (
      <div className="relative">
        <NewYearPenguin />
        <div className="relative z-10">
          <AdvertisementBannerView
            title={t("dashboard.adFallbackTitle")}
            description={t("dashboard.adFallbackBody")}
            ctaText={t("dashboard.adFallbackCta")}
            href="/kurse"
          />
        </div>
      </div>
    );
  }

  return (
    <div className="relative">
      <NewYearPenguin />
      <div className="relative z-10">
        <AdvertisementCarousel ads={ads} />
      </div>
    </div>
  );
}
