"use client";

import Logo from "@/components/common/logo";
import AppDownloadLink from "@/features/mobile-app/components/app-download-link";
import { useTranslation } from "@/lib/i18n/use-translation";
import AuthShell from "./auth-shell";
import AuthTabs from "./auth-tabs";
import HelpDialog from "./help-dialog";
import LoginForm from "./login-form";
import SessionRedirect from "./session-redirect";
import TelegramAutoLogin from "./telegram-auto-login";
import TelegramLoginButton from "./telegram-login-button";

export default function LoginCard() {
  const { t } = useTranslation();

  return (
    <AuthShell holding="pretzel">
      <SessionRedirect />

      <div className="mb-5 flex items-center justify-between gap-2">
        <Logo size={44} showText={false} />
        <HelpDialog topic="login" />
      </div>
      <AuthTabs active="login" />

      <h1 className="mt-6 text-2xl font-bold tracking-tight text-text-primary">{t("auth.loginTitle")}</h1>
      <p className="mb-5 mt-1 text-sm leading-6 text-text-secondary">{t("auth.loginSubtitle")}</p>

      <TelegramAutoLogin />
      <TelegramLoginButton />
      <OrDivider label={t("auth.orPassword")} />
      <LoginForm />
      {/* hidden inside the app itself */}
      <div className="mt-5 flex justify-center empty:hidden">
        <AppDownloadLink />
      </div>
    </AuthShell>
  );
}

export function OrDivider({ label }: { label: string }) {
  return (
    <div className="my-5 flex items-center gap-3">
      <span aria-hidden="true" className="h-px flex-1 bg-surface-border" />
      <span className="text-xs font-semibold text-text-muted">{label}</span>
      <span aria-hidden="true" className="h-px flex-1 bg-surface-border" />
    </div>
  );
}
