"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";

import { getActivePanel } from "@/lib/active-panel";
import { readNextParam } from "@/lib/auth-redirect";

import { useBfcacheAuthRecheck } from "../hooks/use-bfcache-auth-recheck";
import { useCurrentUser } from "../hooks/use-current-user";

/** Where a signed-in user belongs. The Super Admin keeps the panel chosen last on this device (same rule as AuthGuard). */
export function sessionHome(role: string | undefined): string {
  if (role === "SUPER_ADMIN" && getActivePanel() !== "student") return "/admin";
  return role === "TEACHER" ? "/teacher" : "/dashboard";
}

/** If a still-valid session already exists (e.g. the user hits /login again
 * in a fresh tab), skip straight past the form instead of making them log
 * in twice. Renders nothing — the form underneath stays visible during the
 * brief check, and this only redirects once it resolves. While the intro
 * covers "/", its own button does this instead (features/intro). */
export default function SessionRedirect() {
  const router = useRouter();
  const { user, loading } = useCurrentUser();
  const home = sessionHome(user?.role);
  // back/forward to an old /login page while logged in: continue, no stale form
  useBfcacheAuthRecheck("login", home);

  useEffect(() => {
    if (!loading && user && !document.documentElement.classList.contains("intro-open")) {
      router.replace(readNextParam() ?? home);
    }
  }, [loading, user, router, home]);

  return null;
}
