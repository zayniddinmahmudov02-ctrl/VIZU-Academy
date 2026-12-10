import VerifyPhoneView from "@/features/verification/components/verify-phone-view";

// Client-fetched content only; force-dynamic drops the long static-shell cache (same reason as the dashboard page).
export const dynamic = "force-dynamic";

export default function VerifyPhonePage() {
  return (
    <div className="mx-auto w-full max-w-md px-4 py-6 sm:py-10">
      <div className="rounded-3xl bg-surface-card p-5 shadow-sm ring-1 ring-surface-border sm:p-7">
        <VerifyPhoneView />
      </div>
    </div>
  );
}
