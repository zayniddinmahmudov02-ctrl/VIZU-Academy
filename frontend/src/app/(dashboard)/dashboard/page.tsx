import AdvertisementBanner from "@/components/dashboard/home/advertisement-banner";
import AppDownloadLink from "@/features/mobile-app/components/app-download-link";
import DashboardHub from "@/components/dashboard/home/dashboard-hub";
import DashboardMotion from "@/components/dashboard/home/dashboard-motion";
import DashboardQuickLinks from "@/components/dashboard/home/dashboard-quick-links";
import DashboardWelcome from "@/components/dashboard/home/dashboard-welcome";
import LearningTools from "@/components/dashboard/home/learning-tools";
import LearningStreakCard from "@/components/dashboard/home/learning-streak-card";

// This page's content is 100% client-fetched (React Query) — forcing
// dynamic rendering just drops the default 1-year static-shell cache
// (`s-maxage=31536000`) that Next.js otherwise applies, so a deploy is
// never at risk of a stale cached shell outliving its own JS bundle.
export const dynamic = "force-dynamic";

export default function DashboardPage() {
  return (
    <div className="relative">
      {/* Subtle page-scoped background glow (dashboard only) */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -inset-x-4 -top-8 -z-10 h-[420px] bg-[radial-gradient(ellipse_at_top,_var(--accent-gold)_0%,transparent_65%)] opacity-[0.08]"
      />

      <DashboardMotion>
        <div className="space-y-6 lg:space-y-8">
          <DashboardWelcome />

          {/* Werbung-Banner (admin-managed): compact, right under the welcome; the quick buttons sit directly under it */}
          <div className="space-y-3">
            <div data-testid="dashboard-ad">
              <AdvertisementBanner />
            </div>
            <DashboardQuickLinks />
          </div>

          {/* The five main entries: A1–C1 Kurse (one card — the levels live on /kurse), Medien, Vorbereitung, Zertifikate, Angebote
              (Mein Lehrer/in, Online Kurslar and Lug'at are the quick buttons under the banner) */}
          <DashboardHub />

          {/* Battle and Stufe Bestimmung (Vorbereitung is a main card above, the Wörterbuch a quick button) */}
          <LearningTools />

          <div data-testid="dashboard-stats">
            <LearningStreakCard />
          </div>

          {/* Footer */}
          <footer className="border-t border-surface-border pt-8 pb-4 text-center">
            <AppDownloadLink className="mb-6" />
            <p className="text-sm font-semibold text-text-secondary">
              Author des Projekts
            </p>

            <p className="mt-1 text-lg font-bold text-accent-gold">
              Zayniddinkhuja Makhmudov
            </p>
          </footer>
        </div>
      </DashboardMotion>
    </div>
  );
}
