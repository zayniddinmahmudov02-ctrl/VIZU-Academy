"use client";

import { useState, useSyncExternalStore } from "react";
import Link from "next/link";
import { useMutation, useQuery } from "@tanstack/react-query";
import { AlertCircle, Loader2 } from "lucide-react";

import Logo from "@/components/common/logo";
import Button from "@/components/ui/button";
import { useTranslation } from "@/lib/i18n/use-translation";
import { saveRefreshToken, saveToken } from "@/lib/token";

import { telegramLinkExchangeService, telegramLinkPreviewService } from "../services/auth.service";
import { takeNextAfterTelegram, TELEGRAM_LOGIN_URL } from "../telegram-login";
import AuthShell from "./auth-shell";

const ERROR_KEYS: Record<string, string> = {
  ACCOUNT_BLOCKED: "auth.telegramLinkBlocked",
  STAFF_PASSWORD_ONLY: "auth.telegramLinkStaff",
};

function errorKey(error: unknown): string {
  const code = (error as { response?: { data?: { message?: string } } })?.response?.data?.message ?? "";
  return ERROR_KEYS[code] ?? "auth.telegramLinkInvalid";
}

function subscribeHash(onChange: () => void) {
  window.addEventListener("hashchange", onChange);
  return () => window.removeEventListener("hashchange", onChange);
}

/** /login/telegram#<code>, the address the bot sends. Nothing happens until the button is pressed (link previews must not use the code
 * up), and the name is shown first so nobody is signed into someone else's account unnoticed. */
export default function TelegramLinkCard() {
  const { t } = useTranslation();
  // the code is only in the fragment: the server never sees it (undefined = not read yet)
  const code = useSyncExternalStore(subscribeHash, () => window.location.hash.slice(1), () => undefined);
  const [done, setDone] = useState(false);

  const preview = useQuery({
    queryKey: ["telegram-link", code],
    queryFn: () => telegramLinkPreviewService(code as string),
    enabled: Boolean(code),
    retry: false,
    staleTime: Infinity,
    refetchOnWindowFocus: false,
  });

  const exchange = useMutation({
    mutationFn: telegramLinkExchangeService,
    onSuccess: (tokens) => {
      setDone(true);
      saveToken(tokens.access_token, true);
      saveRefreshToken(tokens.refresh_token, true);
      // a full load: nothing of a previously signed-in account stays in memory, and the code leaves the history
      window.location.replace(takeNextAfterTelegram() ?? "/dashboard");
    },
  });

  const failure = code === "" ? "auth.telegramLinkInvalid" : exchange.error ? errorKey(exchange.error) : preview.error ? errorKey(preview.error) : null;

  return (
    <AuthShell holding="pretzel">
      <div className="mb-5">
        <Logo size={44} showText={false} />
      </div>
      <h1 className="text-2xl font-bold tracking-tight text-text-primary">{t("auth.telegramLogin")}</h1>

      {failure ? (
        <div className="mt-5 space-y-5">
          <div role="alert" className="flex items-start gap-2 rounded-xl bg-danger/10 px-4 py-3 text-sm text-danger">
            <AlertCircle size={16} className="mt-0.5 shrink-0" />
            <span>{t(failure)}</span>
          </div>
          <a href={TELEGRAM_LOGIN_URL} data-testid="telegram-link-new" className="flex min-h-12 w-full items-center justify-center rounded-button bg-brand-600 px-4 hover:bg-brand-700">
            <span className="text-[15px] font-bold text-white">{t("auth.telegramNewLink")}</span>
          </a>
        </div>
      ) : preview.data && !done ? (
        <div className="mt-5 space-y-5">
          <p className="text-lg font-semibold text-text-primary" data-testid="telegram-link-hello">
            {t("auth.telegramHello", { name: preview.data.first_name })}
          </p>
          <p className="text-sm leading-6 text-text-secondary">{t("auth.telegramConfirmText")}</p>
          <Button type="button" fullWidth size="lg" loading={exchange.isPending} onClick={() => exchange.mutate(code as string)} data-testid="telegram-link-confirm">
            {t("auth.telegramConfirm")}
          </Button>
          <p className="text-xs leading-5 text-text-muted">{t("auth.telegramSeparateHint")}</p>
        </div>
      ) : (
        <div role="status" className="mt-6 flex items-center gap-2 text-sm text-text-secondary">
          <Loader2 size={16} className="animate-spin" />
          {t("auth.telegramChecking")}
        </div>
      )}

      <p className="mt-6 text-center">
        <Link href="/login" className="text-sm font-medium">
          <span className="text-text-secondary hover:text-text-primary">{t("auth.backToLogin")}</span>
        </Link>
      </p>
    </AuthShell>
  );
}
