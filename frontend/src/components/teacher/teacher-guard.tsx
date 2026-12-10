"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";

import { loginUrl } from "@/lib/auth-redirect";

import { useBfcacheAuthRecheck } from "@/features/auth/hooks/use-bfcache-auth-recheck";
import { useCurrentUser } from "@/features/auth/hooks/use-current-user";
import PasswordChangeGate from "@/features/auth/components/password-change-gate";

/** Gate for the entire /teacher route tree — TEACHER or SUPER_ADMIN only
 * (mirrors components/admin/admin-guard.tsx's independent-guard pattern:
 * deliberately standalone, not importing AuthGuard/AdminGuard, so none of
 * the three dashboards depend on each other's components). The actual,
 * unbypassable check is server-side (require_teacher_panel_access,
 * backend/app/api/dependencies/auth.py) — this is UX only. */
export default function TeacherGuard({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const { user, loading, error } = useCurrentUser();
  useBfcacheAuthRecheck("protected");

  const unauthenticated = !loading && (error || !user);
  const forbidden = !loading && !!user && user.role !== "TEACHER" && user.role !== "SUPER_ADMIN";

  const unverified = !loading && !!user && user.phoneVerificationRequired;

  useEffect(() => {
    if (unauthenticated) {
      router.replace(loginUrl());
    } else if (unverified) {
      router.replace("/verify-phone");
    } else if (forbidden) {
      router.replace("/dashboard");
    }
  }, [unauthenticated, unverified, forbidden, router]);

  if (loading || unauthenticated || unverified || forbidden) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-surface-bg">
        <div className="h-10 w-10 animate-spin rounded-full border-[3px] border-surface-border border-t-accent-blue" />
      </div>
    );
  }

  if (user?.mustChangePassword) return <PasswordChangeGate />;

  return <>{children}</>;
}
