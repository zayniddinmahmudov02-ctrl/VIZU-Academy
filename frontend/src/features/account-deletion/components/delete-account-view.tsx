"use client";

import { useState } from "react";
import Link from "next/link";
import { useMutation } from "@tanstack/react-query";
import { ArrowLeft, CheckCircle2 } from "lucide-react";

import { LogoMark } from "@/components/common/logo";
import LanguageSwitcher from "@/components/dashboard/languages/language-switcher";
import Button from "@/components/ui/button";
import Input from "@/components/ui/input";
import { SUPPORT_TELEGRAM_URL } from "@/features/auth/components/forgot-password-card";
import { useTranslation } from "@/lib/i18n/use-translation";

import { requestPublicDeletion } from "../services/account-deletion-service";

const SECTIONS = ["pageHow", "pageDeleted", "pageKept"] as const;

/** Public page /delete-account (no login; the link goes into the Google Play Data safety form): what to do, what is deleted, what is kept, and
 * a request form for people who cannot sign in. */
export default function DeleteAccountView() {
  const { t } = useTranslation();
  const [identifier, setIdentifier] = useState("");
  const [message, setMessage] = useState("");
  const send = useMutation({ mutationFn: () => requestPublicDeletion({ identifier: identifier.trim(), message: message.trim() || undefined }) });
  const status = (send.error as { response?: { status?: number } } | null)?.response?.status;

  return (
    <div className="min-h-screen bg-surface-bg" data-testid="delete-account-page">
      <header className="mx-auto flex w-full max-w-2xl items-center justify-between gap-3 px-4 pt-4">
        <LogoMark size={40} />
        <LanguageSwitcher variant="segmented" />
      </header>
      <main className="mx-auto w-full max-w-2xl space-y-5 px-4 py-6 sm:py-10">
        <Link href="/" className="inline-flex min-h-11 items-center gap-1.5 text-sm font-medium text-text-secondary hover:text-text-primary">
          <ArrowLeft size={16} aria-hidden="true" />
          {t("account.back")}
        </Link>
        <div className="space-y-1">
          <h1 className="text-2xl font-bold text-text-primary">{t("account.pageTitle")}</h1>
          <p className="text-xs text-text-secondary">{t("account.pageApp")}</p>
        </div>
        {SECTIONS.map((key) => (
          <section key={key} className="space-y-1.5 rounded-2xl bg-surface-card p-4 ring-1 ring-surface-border" data-testid={`delete-account-${key}`}>
            <h2 className="text-base font-semibold text-text-primary">{t(`account.${key}H`)}</h2>
            <p className="break-words text-sm leading-relaxed text-text-secondary">{t(`account.${key}B`)}</p>
          </section>
        ))}
        <section className="space-y-3 rounded-2xl bg-surface-card p-4 ring-1 ring-surface-border" data-testid="delete-account-form-section">
          <h2 className="text-base font-semibold text-text-primary">{t("account.formTitle")}</h2>
          {send.isSuccess ? (
            <p className="flex items-start gap-2 text-sm text-text-secondary" role="status" data-testid="delete-account-done"><CheckCircle2 size={16} className="mt-0.5 shrink-0 text-success" />{t("account.formDone")}</p>
          ) : (
            <form onSubmit={(e) => { e.preventDefault(); if (identifier.trim().length >= 3) send.mutate(); }} className="space-y-3">
              <Input value={identifier} onChange={(e) => setIdentifier(e.target.value)} maxLength={255} required aria-label={t("account.formIdentifier")}
                     placeholder={t("account.formIdentifier")} data-testid="delete-account-identifier" />
              <Input value={message} onChange={(e) => setMessage(e.target.value)} maxLength={1000} aria-label={t("account.formMessage")}
                     placeholder={t("account.formMessage")} data-testid="delete-account-message" />
              {send.isError && <p role="alert" className="text-sm text-danger" data-testid="delete-account-form-error">{status === 429 ? t("account.errRate") : t("account.errGeneric")}</p>}
              <Button type="submit" variant="danger" disabled={identifier.trim().length < 3 || send.isPending} data-testid="delete-account-submit">{t("account.formSend")}</Button>
            </form>
          )}
          <p className="text-xs text-text-secondary">{t("account.formSupport")} <a href={SUPPORT_TELEGRAM_URL} className="font-semibold underline" target="_blank" rel="noopener noreferrer">{SUPPORT_TELEGRAM_URL}</a></p>
        </section>
      </main>
    </div>
  );
}
