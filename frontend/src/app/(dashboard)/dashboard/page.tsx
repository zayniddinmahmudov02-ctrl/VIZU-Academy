import AdvertisementBanner from "@/components/dashboard/home/advertisement-banner";
import AppDownloadLink from "@/features/mobile-app/components/app-download-link";
import DashboardHub from "@/components/dashboard/home/dashboard-hub";
import DashboardMotion from "@/components/dashboard/home/dashboard-motion";
import DashboardQuickLinks from "@/components/dashboard/home/dashboard-quick-links";
import DashboardWelcome from "@/components/dashboard/home/dashboard-welcome";
import LearningLeaderboard from "@/components/dashboard/home/learning-leaderboard";
import LearningTools from "@/components/dashboard/home/learning-tools";
import LearningStreakCard from "@/components/dashboard/home/learning-streak-card";
import WalletWidget from "@/components/dashboard/home/wallet-widget";
import PhoneVerificationBanner from "@/features/verification/components/phone-verification-banner";

// This page's content is 100% client-fetched (React Query) — forcing
// dynamic rendering just drops the default 1-year static-shell cache
// (`s-maxage=31536000`) that Next.js otherwise applies, so a deploy is
// never at risk of a stale cached shell outliving its own JS bundle.
export const dynamic = "force-dynamic";

export default function DashboardPage() {
  return (
    <div className="relative">
      <DashboardMotion>
        {/* one spacing step between all blocks, so that the main part fits one desktop screen */}
        <div className="flex flex-col gap-3 desk-short:gap-2 3xl:gap-5 wide-tall:gap-8">
          <DashboardWelcome />

          {/* reminder to verify the phone number (hidden when verified, unavailable or dismissed) */}
          <PhoneVerificationBanner />

          {/* Werbung-Banner (admin-managed): low, right under the welcome; the quick buttons sit directly under it
              (beside it on very wide screens, where a row of its own would leave the width unused).
              mt-[68px] sm:mt-16 = stage for the New Year penguin that rises from behind the banner (advertisement-banner.tsx) */}
          <div className="grid grid-cols-[minmax(0,1fr)] gap-3 desk-short:gap-2 mt-[68px] sm:mt-16 3xl:grid-cols-[minmax(0,4fr)_minmax(0,1fr)] 3xl:gap-5">
            <div data-testid="dashboard-ad" className="min-w-0">
              <AdvertisementBanner />
            </div>
            <DashboardQuickLinks />
          </div>

          {/* The five main entries: A1–C1 Kurse (one card — the levels live on /kurse), Medien, Vorbereitung, Zertifikate, Angebote
              (Mein Lehrer/in, Online Kurslar and Lug'at are the quick buttons under the banner) */}
          <DashboardHub />

          {/* Battle and Stufe Bestimmung (Vorbereitung is a main card above, the Wörterbuch a quick button) */}
          <LearningTools />

          {/* VIZU Wallet: balance, latest reward, one button (hidden while the wallet is off); below the first screen so the main part still fits it */}
          <WalletWidget />

          <div data-testid="dashboard-stats">
            <LearningStreakCard />
          </div>

          {/* small collapsible Top 15 by learning time */}
          <LearningLeaderboard />

          {/* Footer */}
          <footer className="mt-1 flex flex-wrap items-center justify-center gap-x-6 gap-y-2 border-t border-surface-border pt-3 text-center">
            <AppDownloadLink />
            <p className="text-sm font-semibold text-text-secondary">
              Author des Projekts{" "}
              <span className="ml-1 font-bold text-accent-gold">Zayniddinkhuja Makhmudov</span>
            </p>
          </footer>
        </div>
      </DashboardMotion>
    </div>
  );
}
