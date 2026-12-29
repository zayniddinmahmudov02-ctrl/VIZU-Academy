"use client";

import { useQuery } from "@tanstack/react-query";
import dynamic from "next/dynamic";

import { getActiveAdvertisements } from "@/features/advertisements/advertisement";

import AdvertisementCarousel from "./advertisement-carousel";

// lazy chunk: never part of the first dashboard bundle
const NewYearPenguin = dynamic(() => import("./new-year-penguin"), { ssr: false });

/** Dashboard top: the admin-managed Werbung-Banner. Every eligible
 * advertisement rotates in AdvertisementCarousel (7 s each, glass-shatter
 * transition); a single advertisement is simply shown. Impressions are sent
 * only while a banner is really visible, at most once per advertisement per
 * page visit; clicks go through the backend tracking redirect. Without an
 * active advertisement there is no banner (and no placeholder while loading);
 * only the New Year penguin stays, rising from the top edge of the cards below. */
export default function AdvertisementBanner() {
  const { data: ads, isLoading } = useQuery({
    queryKey: ["dashboard-active-advertisements"],
    queryFn: getActiveAdvertisements,
    staleTime: 60_000,
  });

  // mt-[68px] sm:mt-16 = stage for the New Year penguin above
  if (ads && ads.length > 0) {
    // the penguin (z-0) peeks out from BEHIND the banner (z-10)
    return (
      <div data-testid="dashboard-ad" className="mt-[68px] min-w-0 sm:mt-16">
        <div className="relative">
          <NewYearPenguin />
          <div className="relative z-10">
            <AdvertisementCarousel ads={ads} />
          </div>
        </div>
      </div>
    );
  }

  // zero height; the negative margins take back the page's gap, so the next cards start where the penguin ends
  return (
    <div data-testid="dashboard-penguin-stage" className="relative mt-[68px] -mb-3 min-w-0 sm:mt-16 desk-short:-mb-2 3xl:-mb-5 wide-tall:-mb-8">
      {!isLoading && <NewYearPenguin standalone />}
    </div>
  );
}
