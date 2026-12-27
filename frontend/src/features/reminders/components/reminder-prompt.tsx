"use client";

import Image from "next/image";
import { useCallback, useEffect, useRef, useState } from "react";

import { useCurrentUser } from "@/features/auth/hooks/use-current-user";
import { useTranslation } from "@/lib/i18n/use-translation";

import { getReminders } from "../services/reminder-service";
import type { ReminderState } from "../types";
import { currentMode, deviceReady, enableOnDevice, permissionState, readFlag, writeFlag } from "../utils/device";
import { shouldOffer, type ReminderMode } from "../utils/support";
import ReminderHelp from "./reminder-help";

type Step = "ask" | "denied" | "done" | "failed";

/** After signing in, on the dashboard: "Dars eslatmalarini yoqasizmi?". The browser's own question comes only after
 * "Yoqish"; "Keyinroq" brings the offer back three days later. */
export default function ReminderPrompt() {
  const { t } = useTranslation();
  const { user } = useCurrentUser();
  const userId = user?.id;
  const [offer, setOffer] = useState<{ mode: ReminderMode; state: ReminderState } | null>(null);
  const [step, setStep] = useState<Step>("ask");
  const [busy, setBusy] = useState(false);
  const primaryRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!userId) return;
    let cancelled = false;
    // after the page has settled, so the window never races the first paint
    const timer = window.setTimeout(async () => {
      try {
        const mode = currentMode();
        if (mode === "app-outdated" || mode === "unsupported") return;
        const local = { turnedOff: readFlag("off", userId) === "1", laterAt: readFlag("later", userId), now: Date.now() };
        const permission = mode === "ios-install" ? "default" : await permissionState();
        const deviceOn = mode === "ios-install" ? false : await deviceReady(userId);
        if (!shouldOffer({ ...local, mode, permission, deviceOn, serverReady: true })) return;
        const state = await getReminders();
        if (!cancelled && shouldOffer({ ...local, mode, permission, deviceOn, serverReady: state.available })) setOffer({ mode, state });
      } catch {
        // no server answer: no offer
      }
    }, 1500);
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [userId]);

  const later = useCallback(() => {
    if (userId && step === "ask") writeFlag("later", userId, String(Date.now()));
    setOffer(null);
  }, [userId, step]);

  useEffect(() => {
    if (!offer) return;
    primaryRef.current?.focus();
    // Escape is also what the Android back button sends to an open dialog
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") later(); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [offer, later]);

  if (!offer || !userId) return null;
  const { mode, state } = offer;
  const ios = mode === "ios-install";

  async function enable() {
    if (!userId) return;
    setBusy(true);
    const result = await enableOnDevice(userId, state);
    setBusy(false);
    // a refused permission is remembered like "later": no nagging on every visit
    if (result === "denied") writeFlag("later", userId, String(Date.now()));
    setStep(result === "on" ? "done" : result);
  }

  return (
    <div className="fixed inset-0 z-[120] flex items-end justify-center bg-black/55 p-3 sm:items-center" onClick={later} data-testid="reminder-prompt">
      <div role="dialog" aria-modal="true" aria-labelledby="reminder-prompt-title" onClick={(e) => e.stopPropagation()}
           className="max-h-[92dvh] w-full max-w-sm overflow-y-auto rounded-card bg-surface-card p-6 text-center shadow-[var(--shadow-lg)] ring-1 ring-surface-border">
        <Image src="/reminders/kurs.png" alt="" width={144} height={144} unoptimized className="mx-auto h-36 w-36" />
        <h2 id="reminder-prompt-title" className="mt-3 text-lg font-bold text-text-primary">
          {t(ios ? "reminders.iosTitle" : step === "done" ? "reminders.doneTitle" : "reminders.promptTitle")}
        </h2>
        <div className="mt-2 space-y-2 text-sm text-text-secondary">
          {step === "ask" && !ios && <p>{t("reminders.promptBody")}</p>}
          {ios && <ReminderHelp mode={mode} denied={false} />}
          {step === "denied" && <ReminderHelp mode={mode} denied />}
          {step === "done" && <p data-testid="reminder-prompt-done">{t("reminders.doneBody")}</p>}
          {step === "failed" && <p role="alert">{t("reminders.failed")}</p>}
        </div>
        <div className="mt-5 flex flex-col gap-2">
          {!ios && (step === "ask" || step === "failed") && (
            <button ref={primaryRef} type="button" onClick={() => void enable()} disabled={busy} data-testid="reminder-enable"
                    className="min-h-11 rounded-button bg-accent-blue px-5 text-sm font-semibold text-white disabled:opacity-60">
              {busy ? t("reminders.working") : t("reminders.enable")}
            </button>
          )}
          <button ref={ios || step === "done" || step === "denied" ? primaryRef : undefined} type="button" onClick={later} data-testid="reminder-later"
                  className="min-h-11 rounded-button bg-surface-hover px-5 text-sm font-semibold text-text-primary">
            {t(ios || step === "done" || step === "denied" ? "reminders.close" : "reminders.later")}
          </button>
        </div>
      </div>
    </div>
  );
}
