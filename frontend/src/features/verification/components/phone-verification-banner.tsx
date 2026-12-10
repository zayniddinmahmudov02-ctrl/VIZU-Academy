"use client";

import { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ShieldAlert, X } from "lucide-react";

import { useCurrentUser } from "@/features/auth/hooks/use-current-user";
import { useTranslation } from "@/lib/i18n/use-translation";

import { getVerificationStatus } from "../services/verification-service";

const DISMISS_KEY = "vizu-phone-verification-dismissed";

/** Dashboard reminder for students whose phone number is not verified yet. Never blocks anything: it is shown only while at least one
 * verification channel is available on the server, can be dismissed for the session, and disappears once the number is verified. */
export default function PhoneVerificationBanner() {
  const { t } = useTranslation();
  const { user } = useCurrentUser();
  const [dismissed, setDismissed] = useState(() => {
    try {
      return typeof window !== "undefined" && window.sessionStorage.getItem(DISMISS_KEY) === "1";
    } catch {
      return false;
    }
  });
  const enabled = Boolean(user) && !user?.phoneVerifiedAt && !dismissed;
  const { data } = useQuery({ queryKey: ["phone-verification-status"], queryFn: getVerificationStatus, enabled, staleTime: 5 * 60 * 1000, retry: false });

  if (!enabled || !data || data.verified || data.channels.length === 0) return null;

  function later() {
    try {
      window.sessionStorage.setItem(DISMISS_KEY, "1");
    } catch {
      // storage blocked: hide for this view only
    }
    setDismissed(true);
  }

  return (
    <div data-testid="phone-verification-banner" className="flex items-center gap-3 rounded-2xl bg-accent-blue/10 px-4 py-3 ring-1 ring-accent-blue/25">
      <ShieldAlert size={20} className="shrink-0 text-accent-blue" aria-hidden="true" />
      <p className="min-w-0 flex-1 text-sm text-text-primary">{t("verify.bannerText")}</p>
      {/* colour on the child: globals.css `a { color: inherit }` beats utilities on the <a> */}
      <Link href="/verify-phone" prefetch={false} className="inline-flex min-h-11 shrink-0 items-center rounded-button bg-accent-blue px-4">
        <span className="text-sm font-semibold text-white">{t("verify.bannerCta")}</span>
      </Link>
      <button type="button" onClick={later} aria-label={t("verify.bannerLater")} className="flex h-11 w-11 shrink-0 items-center justify-center text-text-muted hover:text-text-primary">
        <X size={16} aria-hidden="true" />
      </button>
    </div>
  );
}
