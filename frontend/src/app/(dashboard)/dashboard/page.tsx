import AdvertisementBanner from "@/components/dashboard/home/advertisement-banner";
import AppDownloadLink from "@/features/mobile-app/components/app-download-link";
import DashboardHub from "@/components/dashboard/home/dashboard-hub";
import DashboardMotion from "@/components/dashboard/home/dashboard-motion";
import DashboardWelcome from "@/components/dashboard/home/dashboard-welcome";
import LearningLeaderboard from "@/components/dashboard/home/learning-leaderboard";
import LearningStreakCard from "@/components/dashboard/home/learning-streak-card";
import PhoneVerificationBanner from "@/features/verification/components/phone-verification-banner";
import SaleActionBanner from "@/features/vizu-pay/components/sale-action-banner";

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

          {/* time-limited course offer with its countdown (nothing when none runs) */}
          <SaleActionBanner showBuy />

          {/* Werbung-Banner (admin-managed): low, right under the welcome.
              mt-[68px] sm:mt-16 = stage for the New Year penguin that rises from behind the banner (advertisement-banner.tsx) */}
          <div data-testid="dashboard-ad" className="mt-[68px] min-w-0 sm:mt-16">
            <AdvertisementBanner />
          </div>

          {/* All entries as cards of one size: A1–C1 Kurse, Kauf-Center, Online-Kurse, Mein Lehrer/in, Wörterbuch, Medien, Vorbereitung, KI-Lehrer,
              Frag deinen Lehrer, Spiele, Stufe Bestimmung, Medaillen (the wallet card is gone: the VC chip in the header opens it) */}
          <DashboardHub />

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
