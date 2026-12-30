"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertCircle, CheckCircle2, ExternalLink, MessageSquareText, Send, ShieldCheck } from "lucide-react";

import Button from "@/components/ui/button";
import Input from "@/components/ui/input";
import { CURRENT_USER_QUERY_KEY, useCurrentUser } from "@/features/auth/hooks/use-current-user";
import { useLogout } from "@/features/auth/hooks/use-logout";
import { readNextParam } from "@/lib/auth-redirect";
import { useTranslation } from "@/lib/i18n/use-translation";

import {
  getVerificationStatus,
  resendVerification,
  startVerification,
  verifyCode,
  type StartResult,
  type VerificationChannel,
} from "../services/verification-service";
import { COUNTRY_CODES, cleanCode, composePhone, formatCountdown, secondsUntil, verificationErrorKey } from "../utils/verification-utils";

export const VERIFICATION_STATUS_KEY = ["phone-verification-status"] as const;

function useNow(active: boolean): number {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    if (!active) return;
    const id = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(id);
  }, [active]);
  return now;
}

function Notice({ kind, children }: { kind: "error" | "info" | "success"; children: React.ReactNode }) {
  const tone = kind === "error" ? "bg-danger/10 text-danger" : kind === "success" ? "bg-success/10 text-success" : "bg-accent-blue/10 text-accent-blue";
  return (
    <div role={kind === "error" ? "alert" : "status"} className={`flex items-start gap-2 rounded-xl px-4 py-3 text-sm ${tone}`}>
      {kind === "success" ? <CheckCircle2 size={16} className="mt-0.5 shrink-0" /> : <AlertCircle size={16} className="mt-0.5 shrink-0" />}
      <span className="min-w-0 break-words">{children}</span>
    </div>
  );
}

export default function VerifyPhoneView() {
  const { t } = useTranslation();
  const router = useRouter();
  const queryClient = useQueryClient();
  const { user } = useCurrentUser();
  const logout = useLogout();

  const status = useQuery({
    queryKey: VERIFICATION_STATUS_KEY,
    queryFn: getVerificationStatus,
    staleTime: 0,
    // while a Telegram challenge is open the bot may finish it at any moment: poll every 3 s
    refetchInterval: (query) => (query.state.data?.pending?.channel === "telegram" ? 3000 : false),
  });

  const [channel, setChannel] = useState<VerificationChannel | null>(null);
  const [country, setCountry] = useState("998");
  const [national, setNational] = useState("");
  const [code, setCode] = useState("");
  const [errorKey, setErrorKey] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [deepLink, setDeepLink] = useState<string | null>(null);
  const [justVerified, setJustVerified] = useState(false);
  const [restarting, setRestarting] = useState(false);
  const data = status.data;
  const pending = data?.pending ?? null;
  const now = useNow(Boolean(pending));

  const active: VerificationChannel | null = channel ?? pending?.channel ?? data?.default_channel ?? null;

  function done() {
    setJustVerified(true);
    setNotice(null);
    setErrorKey(null);
    queryClient.invalidateQueries({ queryKey: VERIFICATION_STATUS_KEY });
    queryClient.invalidateQueries({ queryKey: CURRENT_USER_QUERY_KEY });
  }

  function onStarted(result: StartResult) {
    setErrorKey(null);
    setCode("");
    setRestarting(false);
    queryClient.invalidateQueries({ queryKey: VERIFICATION_STATUS_KEY });
    if (result.channel === "sms") {
      setNotice(t(result.delivery_uncertain ? "verify.codeMaybeSent" : "verify.codeSent"));
    } else if (result.deep_link) {
      setDeepLink(result.deep_link);
      setNotice(t("verify.telegramStart"));
      window.open(result.deep_link, "_blank", "noopener,noreferrer");
    }
  }

  const start = useMutation({
    mutationFn: (variables: { channel: VerificationChannel; phone: string }) => startVerification(variables.channel, variables.phone),
    onSuccess: onStarted,
    onError: (error) => {
      setNotice(null);
      setErrorKey(verificationErrorKey(error));
    },
  });
  const resend = useMutation({
    mutationFn: resendVerification,
    onSuccess: onStarted,
    onError: (error) => {
      setNotice(null);
      setErrorKey(verificationErrorKey(error));
    },
  });
  const verify = useMutation({
    mutationFn: verifyCode,
    onSuccess: done,
    onError: (error) => {
      setNotice(null);
      setErrorKey(verificationErrorKey(error));
      queryClient.invalidateQueries({ queryKey: VERIFICATION_STATUS_KEY });
    },
  });

  // verification is off the site (owner 2026-12-30): an old link or bookmark leads on to the page wanted or the dashboard
  const switchedOff = data?.required === false;
  useEffect(() => {
    if (switchedOff) router.replace(readNextParam() ?? (user?.role === "TEACHER" ? "/teacher" : "/dashboard"));
  }, [switchedOff, router, user?.role]);

  // a Telegram verification completed in the bot shows up through the poll
  useEffect(() => {
    if (data?.verified && deepLink) {
      queryClient.invalidateQueries({ queryKey: CURRENT_USER_QUERY_KEY });
    }
  }, [data?.verified, deepLink, queryClient]);

  // verified just now (code accepted or confirmed in the bot): refresh the account so the guards let it through, then continue
  const verifiedNow = Boolean(data?.verified) && (justVerified || Boolean(deepLink));
  const home = readNextParam() ?? (user?.role === "TEACHER" ? "/teacher" : "/dashboard");
  const adminRelogin = verifiedNow && user?.role === "SUPER_ADMIN";
  useEffect(() => {
    if (!verifiedNow) return;
    queryClient.invalidateQueries({ queryKey: CURRENT_USER_QUERY_KEY });
    // a Super Admin signs in again: the sign-in flow then asks for the admin password, as always
    const id = window.setTimeout(() => (adminRelogin ? void logout() : router.replace(home)), 2500);
    return () => window.clearTimeout(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps -- logout is a fresh closure every render; only the flags matter
  }, [verifiedNow, adminRelogin, home, queryClient, router]);

  if (status.isLoading) return <p className="py-10 text-center text-sm text-text-secondary">{t("verify.loading")}</p>;
  if (status.isError || !data) return <Notice kind="error">{t("verify.errGeneric")}</Notice>;

  const methodLabel = (m: string | null) => (m === "sms" ? t("verify.methodSms") : m === "telegram" ? t("verify.methodTelegram") : t("verify.methodAdmin"));

  if (data.verified) {
    return (
      <div className="space-y-4 text-center" data-testid="verify-done">
        <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-full bg-success/10">
          <ShieldCheck size={26} className="text-success" />
        </div>
        <h1 className="text-xl font-bold text-text-primary">{t("verify.verifiedTitle")}</h1>
        {(justVerified || deepLink) && <Notice kind="success">{adminRelogin ? t("verify.successAdmin") : t("verify.success")}</Notice>}
        <p className="text-sm text-text-secondary">
          {data.phone_masked} · {t("verify.verifiedVia", { method: methodLabel(data.method) })}
        </p>
        {/* colour on the child: globals.css `a { color: inherit }` beats utilities on the <a> */}
        <Link href={home} className="inline-flex min-h-11 items-center justify-center rounded-button bg-accent-blue px-5">
          <span className="text-sm font-semibold text-white">{t("verify.backToDashboard")}</span>
        </Link>
      </div>
    );
  }

  // Verification is optional unless the server switch makes it mandatory again: then there is no way past this page
  const skipLink = user?.phoneVerificationRequired ? null : (
    <Link href={home} data-testid="verify-skip" className="flex min-h-11 w-full items-center justify-center rounded-button text-sm font-medium text-text-secondary ring-1 ring-surface-border hover:text-text-primary">
      {t("verify.skip")}
    </Link>
  );

  if (data.channels.length === 0) {
    return (
      <div className="space-y-3 text-center">
        <h1 className="text-xl font-bold text-text-primary">{t("verify.title")}</h1>
        <Notice kind="info">{t("verify.unavailable")}</Notice>
        <p className="text-sm text-text-secondary" data-testid="verify-support">{t("verify.supportInfo")}</p>
        {skipLink}
      </div>
    );
  }

  const phone = composePhone(country, national);
  const busy = start.isPending || resend.isPending || verify.isPending;
  const smsPending = pending?.channel === "sms" ? pending : null;
  const telegramPending = pending?.channel === "telegram" ? pending : null;
  const resendIn = secondsUntil(smsPending?.resend_available_at, now);
  const expiresIn = secondsUntil(pending?.expires_at, now);

  const phoneField = (
    <div>
      <label htmlFor="verify-phone-input" className="mb-2 block text-sm font-medium text-text-primary">
        {t("verify.phoneLabel")}
      </label>
      <div className="flex gap-2">
        <select
          aria-label={t("verify.countryCode")}
          value={country}
          onChange={(e) => setCountry(e.target.value)}
          className="h-11 w-[8.5rem] shrink-0 rounded-input bg-surface-card px-2 text-sm text-text-primary shadow-sm ring-1 ring-surface-border outline-none focus:ring-2 focus:ring-accent-blue/50"
          data-testid="verify-country"
        >
          {COUNTRY_CODES.map((c) => (
            <option key={c.code} value={c.code}>
              {c.label}
            </option>
          ))}
        </select>
        <Input
          id="verify-phone-input"
          type="tel"
          inputMode="tel"
          autoComplete="tel-national"
          placeholder={t("verify.phonePlaceholder")}
          value={national}
          onChange={(e) => setNational(e.target.value)}
          className="min-w-0 flex-1"
          data-testid="verify-phone"
        />
      </div>
      {data.login_phone_masked && <p className="mt-2 text-xs text-text-secondary">{t("verify.loginPhoneHint")} ({data.login_phone_masked})</p>}
    </div>
  );

  return (
    <div className="space-y-5" data-testid="verify-phone-view">
      <div className="space-y-2 text-center">
        <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-full bg-accent-blue/10">
          <ShieldCheck size={26} className="text-accent-blue" />
        </div>
        <h1 className="text-xl font-bold text-text-primary">{t("verify.title")}</h1>
        <p className="text-sm text-text-secondary">{t("verify.intro")}</p>
      </div>

      {data.channels.length > 1 && (
        <div role="radiogroup" className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          {data.channels.map((c) => {
            const selected = active === c;
            const Icon = c === "telegram" ? Send : MessageSquareText;
            return (
              <button
                key={c}
                type="button"
                role="radio"
                aria-checked={selected}
                onClick={() => {
                  setChannel(c);
                  setErrorKey(null);
                  setNotice(null);
                }}
                data-testid={`verify-channel-${c}`}
                className={`flex min-h-[4.5rem] items-start gap-3 rounded-2xl p-4 text-left ring-1 transition ${
                  selected ? "bg-accent-blue/10 ring-2 ring-accent-blue" : "bg-surface-card ring-surface-border hover:ring-accent-blue/40"
                }`}
              >
                <Icon size={20} className="mt-0.5 shrink-0 text-accent-blue" />
                <span className="min-w-0">
                  <span className="block text-sm font-semibold text-text-primary">{c === "telegram" ? t("verify.telegramOption") : t("verify.smsOption")}</span>
                  <span className="block text-xs text-text-secondary">{c === "telegram" ? t("verify.telegramHint") : t("verify.smsHint")}</span>
                </span>
              </button>
            );
          })}
        </div>
      )}

      {data.channels.length === 1 && (
        <p className="text-center text-xs text-text-secondary" data-testid="verify-one-channel">
          {data.channels[0] === "sms" ? t("verify.onlySms") : t("verify.onlyTelegram")}
        </p>
      )}

      {notice && <Notice kind="info">{notice}</Notice>}
      {errorKey && <Notice kind="error">{t(errorKey)}</Notice>}

      {active === "sms" && (
        <div className="space-y-4" data-testid="verify-sms">
          {!smsPending || restarting ? (
            <>
              {phoneField}
              <Button
                type="button"
                fullWidth
                disabled={busy || !phone}
                onClick={() => phone && start.mutate({ channel: "sms", phone })}
                data-testid="verify-sms-send"
              >
                {start.isPending ? t("verify.sending") : t("verify.sendCode")}
              </Button>
            </>
          ) : (
            <>
              <p className="text-center text-sm text-text-secondary">{t("verify.codeSentTo", { phone: smsPending.phone_masked })}</p>
              <div>
                <label htmlFor="verify-code-input" className="mb-2 block text-sm font-medium text-text-primary">
                  {t("verify.codeLabel")}
                </label>
                <Input
                  id="verify-code-input"
                  type="text"
                  inputMode="numeric"
                  autoComplete="one-time-code"
                  maxLength={6}
                  placeholder="000000"
                  value={code}
                  onChange={(e) => setCode(cleanCode(e.target.value))}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && code.length === 6 && !busy) verify.mutate(code);
                  }}
                  className="text-center text-lg tracking-[0.5em]"
                  data-testid="verify-code"
                />
                <p className="mt-2 flex flex-wrap justify-between gap-x-3 text-xs text-text-secondary">
                  <span>{expiresIn > 0 ? t("verify.expiresIn", { time: formatCountdown(expiresIn) }) : t("verify.errCodeExpired")}</span>
                  <span>{t("verify.attemptsLeft", { n: smsPending.attempts_left })}</span>
                </p>
              </div>
              <Button type="button" fullWidth disabled={busy || code.length !== 6} onClick={() => verify.mutate(code)} data-testid="verify-submit">
                {verify.isPending ? t("verify.verifying") : t("verify.verifyButton")}
              </Button>
              <button
                type="button"
                disabled={busy || resendIn > 0}
                onClick={() => resend.mutate()}
                data-testid="verify-resend"
                className="min-h-11 w-full text-center text-sm font-medium text-accent-blue disabled:text-text-muted"
              >
                {resendIn > 0 ? t("verify.resendIn", { time: formatCountdown(resendIn) }) : t("verify.resend")}
              </button>
              <button
                type="button"
                disabled={busy}
                onClick={() => {
                  setCode("");
                  setErrorKey(null);
                  setNotice(null);
                  setRestarting(true);
                }}
                data-testid="verify-change-number"
                className="min-h-11 w-full text-center text-sm font-medium text-text-secondary hover:text-text-primary"
              >
                {t("verify.changeNumber")}
              </button>
            </>
          )}
        </div>
      )}

      {active === "telegram" && (
        <div className="space-y-4" data-testid="verify-telegram">
          {restarting || (!telegramPending && !deepLink) ? (
            <>
              {phoneField}
              <Button
                type="button"
                fullWidth
                disabled={busy || !phone}
                onClick={() => phone && start.mutate({ channel: "telegram", phone })}
                data-testid="verify-telegram-start"
              >
                <Send size={16} className="mr-2" aria-hidden="true" />
                {start.isPending ? t("verify.sending") : t("verify.telegramContinue")}
              </Button>
              <p className="text-center text-xs text-text-secondary">{t("verify.telegramOwnOnly")}</p>
            </>
          ) : (
            <>
              <ol className="list-decimal space-y-1 pl-5 text-sm text-text-primary">
                <li>{t("verify.telegramStep1")}</li>
                <li>{t("verify.telegramStep2")}</li>
                <li>{t("verify.telegramStep3")}</li>
              </ol>
              <p className="text-center text-xs text-text-secondary">{t("verify.telegramOwnOnly")}</p>
              {deepLink && (
                <a
                  href={deepLink}
                  target="_blank"
                  rel="noopener noreferrer"
                  data-testid="verify-telegram-link"
                  className="inline-flex min-h-11 w-full items-center justify-center rounded-button bg-accent-blue px-5"
                >
                  <span className="inline-flex items-center gap-2 text-sm font-semibold text-white">
                    <ExternalLink size={16} aria-hidden="true" /> {t("verify.telegramOpenAgain")}
                  </span>
                </a>
              )}
              <p className="text-center text-sm text-text-secondary" data-testid="verify-telegram-waiting">
                {t("verify.telegramWaiting")} {expiresIn > 0 && `(${formatCountdown(expiresIn)})`}
              </p>
              <button
                type="button"
                disabled={busy}
                onClick={() => {
                  // a fresh link replaces the old one on the server: show the number form again
                  setDeepLink(null);
                  setNotice(null);
                  setRestarting(true);
                }}
                className="min-h-11 w-full text-center text-sm font-medium text-text-secondary hover:text-text-primary"
              >
                {t("verify.telegramRestart")}
              </button>
            </>
          )}
        </div>
      )}

      {skipLink && <div className="space-y-2 pt-1">{skipLink}<p className="text-center text-xs text-text-muted">{t("verify.skipHint")}</p></div>}

      <Link href="/privacy" className="block min-h-11 pt-3 text-center text-xs text-text-secondary underline hover:text-text-primary" data-testid="verify-privacy-link">
        {t("verify.privacyLink")}
      </Link>
    </div>
  );
}
