"use client";

import { Send } from "lucide-react";

import { readNextParam } from "@/lib/auth-redirect";
import { useTranslation } from "@/lib/i18n/use-translation";

import { rememberNextForTelegram, TELEGRAM_LOGIN_URL } from "../telegram-login";

/** "Telegram orqali kirish": no registration form and no verification, the bot only asks for a name. */
export default function TelegramLoginButton({ hint = true }: { hint?: boolean }) {
  const { t } = useTranslation();

  return (
    <div>
      {/* colours sit on the children: the unlayered `a { color: inherit }` in globals.css beats a colour utility on the link */}
      <a
        href={TELEGRAM_LOGIN_URL}
        onClick={() => rememberNextForTelegram(readNextParam())}
        data-testid="telegram-login"
        className="flex min-h-12 w-full items-center justify-center rounded-button bg-brand-600 px-4 shadow-md transition-[background-color,box-shadow,scale] hover:bg-brand-700 hover:shadow-lg focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent-blue motion-safe:active:scale-[0.98]"
      >
        <span className="flex items-center gap-2.5 text-[15px] font-bold text-white">
          <Send size={18} aria-hidden="true" />
          {t("auth.telegramLogin")}
        </span>
      </a>
      {hint && <p className="mt-2 text-center text-xs leading-5 text-text-muted">{t("auth.telegramLoginHint")}</p>}
    </div>
  );
}
