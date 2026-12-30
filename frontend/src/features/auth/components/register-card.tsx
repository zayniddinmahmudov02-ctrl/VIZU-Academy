"use client";

import Logo from "@/components/common/logo";
import { useTranslation } from "@/lib/i18n/use-translation";
import AuthShell from "./auth-shell";
import AuthTabs from "./auth-tabs";
import HelpDialog from "./help-dialog";
import { OrDivider } from "./login-card";
import RegisterForm from "./register-form";
import TelegramLoginButton from "./telegram-login-button";

export default function RegisterCard() {
  const { t } = useTranslation();

  return (
    <AuthShell holding="certificate">
      <div className="mb-5 flex items-center justify-between gap-2">
        <Logo size={44} showText={false} />
        <HelpDialog topic="register" />
      </div>
      <AuthTabs active="register" />

      <h1 className="mt-6 text-2xl font-bold tracking-tight text-text-primary">{t("auth.registerTitle")}</h1>
      <p className="mb-5 mt-1 text-sm leading-6 text-text-secondary">{t("auth.registerSubtitle")}</p>

      <TelegramLoginButton />
      <OrDivider label={t("auth.orForm")} />
      <RegisterForm />
    </AuthShell>
  );
}
