"use client";

import { useTranslation } from "@/lib/i18n/use-translation";

export default function DashboardWelcome() {
  const { t } = useTranslation();

  return (
    // compact: greeting and subtitle share one line where there is room
    <header className="flex flex-col gap-0.5 lg:flex-row lg:flex-wrap lg:items-baseline lg:gap-x-3" data-testid="dashboard-welcome">
      <h1 className="on-fon text-[clamp(1.25rem,1.05rem+0.7vw,1.625rem)] font-extrabold leading-tight tracking-tight text-text-primary 3xl:text-4xl">
        {t("dashboard.welcomeBack")}
      </h1>
      <p className="on-fon text-sm leading-snug text-text-secondary 3xl:text-xl">
        {t("dashboard.heroSubtitle")}
      </p>
    </header>
  );
}
