"use client";

import { useTranslation } from "@/lib/i18n/use-translation";

export default function DashboardWelcome() {
  const { t } = useTranslation();

  return (
    <header className="space-y-1" data-testid="dashboard-welcome">
      <h1 className="text-[clamp(1.375rem,1.1rem+1.2vw,1.875rem)] font-extrabold leading-tight tracking-tight text-text-primary">
        {t("dashboard.welcomeBack")}
      </h1>
      <p className="text-sm text-text-secondary sm:text-base">
        {t("dashboard.heroSubtitle")}
      </p>
    </header>
  );
}
