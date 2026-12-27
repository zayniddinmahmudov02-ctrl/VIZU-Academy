"use client";

import { detectPlatform } from "@/features/mobile-app/utils/platform";
import { useTranslation } from "@/lib/i18n/use-translation";

import { openAppSettings } from "../utils/device";
import type { ReminderMode } from "../utils/support";

/** How to allow notifications after "Block", or what an iPhone needs first. */
export default function ReminderHelp({ mode, denied }: { mode: ReminderMode; denied: boolean }) {
  const { t } = useTranslation();

  if (mode === "ios-install") {
    return <p className="text-sm text-text-secondary" data-testid="reminder-help-ios">{t("reminders.iosSteps")}</p>;
  }
  if (mode === "app-outdated") return <p className="text-sm text-text-secondary">{t("reminders.updateApp")}</p>;
  if (mode === "unsupported") return <p className="text-sm text-text-secondary">{t("reminders.unsupported")}</p>;
  if (!denied) return null;

  const os = detectPlatform(navigator.userAgent, navigator.maxTouchPoints).os;
  const steps = mode === "app" ? "reminders.deniedApp" : os === "ios" ? "reminders.deniedIos" : os === "android" ? "reminders.deniedAndroid" : "reminders.deniedDesktop";
  return (
    <div className="space-y-3 text-sm text-text-secondary" data-testid="reminder-help-denied">
      <p className="font-semibold text-text-primary">{t("reminders.deniedTitle")}</p>
      <p>{t(steps)}</p>
      {mode === "app" && (
        <button type="button" onClick={() => void openAppSettings()} className="min-h-11 rounded-button bg-accent-blue/10 px-4 text-sm font-semibold text-accent-blue">
          {t("reminders.openSettings")}
        </button>
      )}
    </div>
  );
}
