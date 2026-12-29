import WelcomeCard from "@/features/auth/components/welcome-card";
import SaleActionBanner from "@/features/vizu-pay/components/sale-action-banner";

export default function HomePage() {
  return (
    <main className="flex min-h-screen items-center justify-center bg-surface-bg px-4 py-12">
      <div className="w-full">
        {/* time-limited course offer, for visitors too (nothing when none runs); buying starts after sign-in */}
        <SaleActionBanner className="mx-auto mb-4 max-w-xl" />
        <WelcomeCard />
      </div>
    </main>
  );
}
