"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { CheckCircle2, ShieldAlert } from "lucide-react";

import { useTranslation } from "@/lib/i18n/use-translation";

import { getVerificationStatus } from "../services/verification-service";

/** Settings entry for the optional phone verification: shows the verified number, or a button that opens /verify-phone (skippable there). */
export default function PhoneVerificationSettingsCard() {
  const { t } = useTranslation();
  const { data } = useQuery({ queryKey: ["phone-verification-status"], queryFn: getVerificationStatus, staleTime: 60 * 1000, retry: false });

  if (!data) return null;
  if (!data.verified && data.channels.length === 0) return null;

  return (
    <section data-testid="settings-phone-verification" className="rounded-card bg-surface-card p-7 shadow-[var(--shadow-md)] ring-1 ring-surface-border">
      <h2 className="flex items-center gap-2 text-lg font-bold text-text-primary">
        {data.verified ? <CheckCircle2 size={18} className="text-success" /> : <ShieldAlert size={18} className="text-accent-blue" />}
        {t("verify.settingsTitle")}
      </h2>
      {data.verified ? (
        <p className="mt-3 text-sm text-text-secondary" data-testid="settings-phone-verified">
          {t("verify.settingsVerified", { phone: data.phone_masked ?? "" })}
        </p>
      ) : (
        <>
          <p className="mt-3 text-sm text-text-secondary">{t("verify.settingsNotVerified")}</p>
          {/* colour on the child: globals.css `a { color: inherit }` beats utilities on the <a> */}
          <Link href="/verify-phone" prefetch={false} data-testid="settings-verify-phone" className="mt-4 inline-flex min-h-11 items-center rounded-button bg-accent-blue px-5">
            <span className="text-sm font-semibold text-white">{t("verify.settingsCta")}</span>
          </Link>
        </>
      )}
    </section>
  );
}
