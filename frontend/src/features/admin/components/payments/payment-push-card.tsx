"use client";

import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { BellRing } from "lucide-react";

import { AdminButton } from "@/components/admin/admin-ui";
import { apiErrorMessage } from "@/features/admin/services/lesson-skills-admin-service";
import { sendPaymentPushTest } from "@/features/admin/services/vizu-pay-service";
import { useCurrentUser } from "@/features/auth/hooks/use-current-user";
import { getReminders } from "@/features/reminders/services/reminder-service";
import { currentMode, forgetDevice, readFlag, subscribeOnly, writeFlag } from "@/features/reminders/utils/device";
import type { ReminderMode } from "@/features/reminders/utils/support";
import { tx } from "@/lib/i18n/tx";

const IN_APP = "In der Android-App kommen keine Push-Nachrichten an. Öffnen Sie diese Seite auf dem Handy in Chrome und schalten Sie sie dort ein.";
const NO_PUSH: Record<Exclude<ReminderMode, "web">, string> = {
  app: IN_APP,
  "app-outdated": IN_APP,
  get "ios-install"() { return tx("iPhone / iPad: zuerst über „Teilen → Zum Home-Bildschirm“ hinzufügen und die Seite von dort öffnen."); },
  get unsupported() { return tx("Dieser Browser kann keine Push-Nachrichten empfangen."); },
};

/** Push message on this device for every new payment request (Super Admin). The same browser subscription as the study reminders. */
export default function PaymentPushCard() {
  const { user } = useCurrentUser();
  const userId = user?.role === "SUPER_ADMIN" ? user.id : undefined;
  const { data } = useQuery({ queryKey: ["reminders"], queryFn: getReminders, enabled: Boolean(userId), retry: false });
  const publicKey = data?.public_key;
  const [active, setActive] = useState(false);
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState<string | null>(null);

  // a browser that had it on re-sends its subscription (signed in again, new key)
  useEffect(() => {
    if (!userId || !publicKey || currentMode() !== "web" || Notification.permission !== "granted") return;
    if (readFlag("alerts", userId) !== "on" && readFlag("device", userId) !== "on") return;
    let gone = false;
    void subscribeOnly(publicKey).then((result) => { if (!gone) setActive(result === "on"); });
    return () => { gone = true; };
  }, [userId, publicKey]);

  if (!userId || !data) return null;
  const mode = currentMode();

  async function enable() {
    if (!userId || !publicKey) return;
    setBusy(true);
    setNote(null);
    const result = await subscribeOnly(publicKey);
    setBusy(false);
    if (result === "on") {
      writeFlag("alerts", userId, "on");
      setActive(true);
      return;
    }
    setNote(result === "denied"
      ? tx("Der Browser blockiert Benachrichtigungen. Erlauben Sie sie über das Symbol neben der Adresse (Website-Einstellungen).")
      : tx("Einschalten fehlgeschlagen. Bitte erneut versuchen."));
  }

  async function test() {
    setBusy(true);
    setNote(null);
    try {
      const { sent } = await sendPaymentPushTest();
      setNote(sent ? tx("Testnachricht gesendet ({0} Gerät(e)).", sent) : tx("Die Testnachricht konnte nicht zugestellt werden."));
    } catch (error) {
      setNote(apiErrorMessage(error, tx("Die Testnachricht konnte nicht gesendet werden.")));
    } finally {
      setBusy(false);
    }
  }

  async function disable() {
    if (!userId) return;
    setBusy(true);
    setNote(null);
    await forgetDevice(null);
    writeFlag("alerts", userId, null);
    writeFlag("device", userId, null);
    setActive(false);
    setBusy(false);
  }

  const problem = !data.available ? tx("Push ist auf dem Server nicht eingerichtet.") : mode !== "web" ? tx(NO_PUSH[mode]) : null;

  return (
    <section data-testid="payment-push-card" className="mb-4 flex flex-wrap items-center gap-3 rounded-2xl bg-[var(--admin-card)] p-4 shadow-[var(--admin-shadow-card)] ring-1 ring-[var(--admin-border)]">
      <BellRing size={18} className="shrink-0 text-[var(--admin-primary)]" />
      <div className="min-w-0 flex-1 basis-56">
        <p className="text-sm font-semibold text-[var(--admin-text-primary)]">
          {active ? tx("Push bei neuen Zahlungen ist auf diesem Gerät an") : tx("Push bei neuen Zahlungen")}
        </p>
        <p className="text-xs text-[var(--admin-text-muted)]">
          {problem ?? (active ? tx("Ausschalten beendet auf diesem Gerät auch die Lern-Erinnerungen.") : tx("Sie bekommen eine Nachricht, sobald jemand eine Zahlung einreicht."))}
        </p>
        <p role="status" data-testid="payment-push-note" className="text-xs text-[var(--admin-text-secondary)]">{note}</p>
      </div>
      {!problem && !active && (
        <AdminButton size="sm" disabled={busy} onClick={() => void enable()} data-testid="payment-push-enable">{tx("Einschalten")}</AdminButton>
      )}
      {!problem && active && (
        <>
          <AdminButton size="sm" variant="secondary" disabled={busy} onClick={() => void test()} data-testid="payment-push-test">{tx("Testen")}</AdminButton>
          <AdminButton size="sm" variant="ghost" disabled={busy} onClick={() => void disable()} data-testid="payment-push-disable">{tx("Ausschalten")}</AdminButton>
        </>
      )}
    </section>
  );
}
