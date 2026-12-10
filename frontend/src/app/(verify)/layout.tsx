import VerifyShell from "@/features/verification/components/verify-shell";

/** The phone-verification page lives outside the (dashboard) group on purpose: AuthGuard sends every unverified account here, so this
 * page must not sit behind that guard (redirect loop). It has its own minimal shell: logo, language, logout. */
export default function VerifyLayout({ children }: { children: React.ReactNode }) {
  return <VerifyShell>{children}</VerifyShell>;
}
