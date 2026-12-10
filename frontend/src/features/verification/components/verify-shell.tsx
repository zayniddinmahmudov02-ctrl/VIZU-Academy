"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { LogOut, ShieldAlert } from "lucide-react";

import { LogoMark } from "@/components/common/logo";
import Loading from "@/components/common/loading";
import LanguageSwitcher from "@/components/dashboard/languages/language-switcher";
import { useCurrentUser } from "@/features/auth/hooks/use-current-user";
import { useLogout } from "@/features/auth/hooks/use-logout";
import { loginUrl } from "@/lib/auth-redirect";
import { useTranslation } from "@/lib/i18n/use-translation";

/** Minimal frame of /verify-phone for every role: logo, language switcher, logout and — while the account is still blocked —
 * a persistent "verification required" notice. No navigation to other pages: until the number is verified the backend refuses them anyway. */
export default function VerifyShell({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const { t } = useTranslation();
  const { user, loading, error } = useCurrentUser();
  const logout = useLogout();
  const unauthenticated = !loading && (Boolean(error) || !user);

  useEffect(() => {
    if (unauthenticated) router.replace(loginUrl());
  }, [unauthenticated, router]);

  if (loading || unauthenticated) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-surface-bg">
        <Loading />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-surface-bg" data-testid="verify-shell">
      <header className="mx-auto flex w-full max-w-md items-center justify-between gap-3 px-4 pt-4">
        <LogoMark size={40} />
        <div className="flex items-center gap-2">
          <LanguageSwitcher variant="segmented" />
          <button
            type="button"
            onClick={() => void logout()}
            data-testid="verify-logout"
            aria-label={t("verify.logout")}
            title={t("verify.logout")}
            className="flex h-11 w-11 items-center justify-center rounded-full text-text-secondary ring-1 ring-surface-border hover:text-text-primary"
          >
            <LogOut size={18} aria-hidden="true" />
          </button>
        </div>
      </header>
      <main className="mx-auto w-full max-w-md space-y-4 px-4 py-6 sm:py-10">
        {user?.phoneVerificationRequired && (
          <div role="status" data-testid="verify-required-notice" className="flex items-start gap-2 rounded-2xl bg-warning/10 px-4 py-3 text-sm text-text-primary ring-1 ring-warning/30">
            <ShieldAlert size={18} className="mt-0.5 shrink-0 text-warning" aria-hidden="true" />
            <span className="min-w-0 break-words">{t("verify.requiredNotice")}</span>
          </div>
        )}
        {children}
      </main>
    </div>
  );
}
