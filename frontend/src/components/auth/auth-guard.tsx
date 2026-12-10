"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";

import Loading from "@/components/common/loading";
import { useBfcacheAuthRecheck } from "@/features/auth/hooks/use-bfcache-auth-recheck";
import { useCurrentUser } from "@/features/auth/hooks/use-current-user";
import PasswordChangeGate from "@/features/auth/components/password-change-gate";
import { getActivePanel } from "@/lib/active-panel";
import { loginUrl } from "@/lib/auth-redirect";

interface Props {
  children: React.ReactNode;
  /** If set, only this role may view the children — anyone else (including
   * an otherwise-valid session) is redirected to /dashboard instead. */
  requiredRole?: string;
}

export default function AuthGuard({ children, requiredRole }: Props) {
  const router = useRouter();
  const { user, loading, error } = useCurrentUser();
  useBfcacheAuthRecheck("protected");

  const unauthenticated = !loading && (error || !user);
  const forbidden = !loading && !!user && !!requiredRole && user.role !== requiredRole;
  // The Super Admin account must always land on /admin, never /dashboard —
  // even if they navigate here directly instead of via the login flow —
  // UNLESS they deliberately chose "Student Panel" from Settings' panel
  // switcher (getActivePanel(), a per-device preference only — see
  // lib/active-panel.ts). Without that escape hatch, the switcher could
  // never actually show a SUPER_ADMIN their Student Panel.
  const isSuperAdminOnStudentSurface =
    !loading && !!user && user.role === "SUPER_ADMIN" && getActivePanel() !== "student";

  // mandatory phone verification: every role, every page, until the number is confirmed
  const unverified = !loading && !!user && user.phoneVerificationRequired;

  useEffect(() => {
    if (unauthenticated) {
      // keep the requested page: /login?next=<it> (back here after login)
      router.replace(loginUrl());
    } else if (unverified) {
      router.replace("/verify-phone");
    } else if (isSuperAdminOnStudentSurface) {
      router.replace("/admin");
    } else if (forbidden) {
      router.replace("/dashboard");
    }
  }, [unauthenticated, unverified, isSuperAdminOnStudentSurface, forbidden, router]);

  if (loading || unauthenticated || unverified || isSuperAdminOnStudentSurface || forbidden) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-surface-bg">
        <Loading />
      </div>
    );
  }

  if (user?.mustChangePassword) return <PasswordChangeGate />;

  return <>{children}</>;
}
