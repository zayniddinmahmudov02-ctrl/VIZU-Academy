"use client";

import Link from "next/link";
import { ArrowLeft } from "lucide-react";

import { LogoMark } from "@/components/common/logo";
import LanguageSwitcher from "@/components/dashboard/languages/language-switcher";
import { SUPPORT_TELEGRAM_URL } from "@/features/auth/components/forgot-password-card";
import { useTranslation } from "@/lib/i18n/use-translation";

const GENERAL = ["Collect", "Use", "Share", "Security", "Delete", "Contact"] as const;
const SECTIONS = ["Why", "How", "Who", "Store", "Keep", "Rights", "Security"] as const;

/** Public page /privacy: what happens with the phone number (no login needed, so people can read it before they register). */
export default function PrivacyView() {
  const { t } = useTranslation();
  return (
    <div className="min-h-screen bg-surface-bg" data-testid="privacy-page">
      <header className="mx-auto flex w-full max-w-2xl items-center justify-between gap-3 px-4 pt-4">
        <LogoMark size={40} />
        <LanguageSwitcher variant="segmented" />
      </header>
      <main className="mx-auto w-full max-w-2xl space-y-5 px-4 py-6 sm:py-10">
        <Link href="/" className="inline-flex min-h-11 items-center gap-1.5 text-sm font-medium text-text-secondary hover:text-text-primary" data-testid="privacy-back">
          <ArrowLeft size={16} aria-hidden="true" />
          {t("verify.privacyBack")}
        </Link>
        <div className="space-y-1">
          <h1 className="text-2xl font-bold text-text-primary">{t("account.privTitle")}</h1>
          <p className="text-xs text-text-secondary">{t("account.privUpdated")}</p>
        </div>
        <p className="break-words text-sm leading-relaxed text-text-primary">{t("account.privIntro")}</p>
        {GENERAL.map((key) => (
          <section key={key} className="space-y-1.5 rounded-2xl bg-surface-card p-4 ring-1 ring-surface-border" data-testid={`privacy-general-${key.toLowerCase()}`}>
            <h2 className="text-base font-semibold text-text-primary">{t(`account.priv${key}H`)}</h2>
            <p className="break-words text-sm leading-relaxed text-text-secondary">{t(`account.priv${key}B`)}</p>
            {key === "Contact" && <p className="text-sm"><a href={SUPPORT_TELEGRAM_URL} className="font-semibold underline" target="_blank" rel="noopener noreferrer">{SUPPORT_TELEGRAM_URL}</a></p>}
            {key === "Delete" && <p className="text-sm"><Link href="/delete-account" className="font-semibold underline" data-testid="privacy-delete-link">/delete-account</Link></p>}
          </section>
        ))}
        <h2 className="pt-2 text-lg font-bold text-text-primary">{t("account.privPhoneTitle")}</h2>
        <p className="break-words text-sm leading-relaxed text-text-primary">{t("verify.privacyIntro")}</p>
        {SECTIONS.map((key) => (
          <section key={key} className="space-y-1.5 rounded-2xl bg-surface-card p-4 ring-1 ring-surface-border" data-testid={`privacy-section-${key.toLowerCase()}`}>
            <h2 className="text-base font-semibold text-text-primary">{t(`verify.privacy${key}H`)}</h2>
            <p className="break-words text-sm leading-relaxed text-text-secondary">{t(`verify.privacy${key}B`)}</p>
          </section>
        ))}
      </main>
    </div>
  );
}
