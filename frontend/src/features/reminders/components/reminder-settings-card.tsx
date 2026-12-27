"use client";

import { useCallback, useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BellRing, BookOpen, Languages, Music, Send } from "lucide-react";

import ToggleRow from "@/components/ui/toggle-row";
import { useCurrentUser } from "@/features/auth/hooks/use-current-user";
import { useTranslation } from "@/lib/i18n/use-translation";

import { getReminders, saveReminderSettings } from "../services/reminder-service";
import type { ReminderChange, ReminderKind, ReminderState } from "../types";
import {
  currentMode, deviceReady, deviceTimezone, enableOnDevice, permissionState, syncApp, testOnDevice, writeFlag, type Permission,
} from "../utils/device";
import type { ReminderMode } from "../utils/support";
import ReminderHelp from "./reminder-help";

const KINDS: { kind: ReminderKind; icon: typeof BookOpen }[] = [
  { kind: "kurs", icon: BookOpen },
  { kind: "wortschatz", icon: Languages },
  { kind: "media", icon: Music },
];
const KEY = ["reminders"] as const;

interface Device {
  mode: ReminderMode;
  permission: Permission;
  ready: boolean;
}

/** Settings → "Eslatmalar": master switch, the three kinds with their times, this device, test message. */
export default function ReminderSettingsCard() {
  const { t } = useTranslation();
  const { user } = useCurrentUser();
  const userId = user?.id;
  const queryClient = useQueryClient();
  const { data, isError } = useQuery({ queryKey: KEY, queryFn: getReminders, retry: false });
  const [device, setDevice] = useState<Device | null>(null);
  const [note, setNote] = useState("");

  const readDevice = useCallback(async () => {
    if (!userId) return;
    const mode = currentMode();
    const usable = mode === "app" || mode === "web";
    setDevice({ mode, permission: usable ? await permissionState() : "default", ready: usable ? await deviceReady(userId) : false });
  }, [userId]);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- what the browser / phone allows is only known on the client
    void readDevice();
    // back from the phone's settings or the browser's site permissions
    const onShow = () => { if (!document.hidden) void readDevice(); };
    document.addEventListener("visibilitychange", onShow);
    return () => document.removeEventListener("visibilitychange", onShow);
  }, [readDevice]);

  const save = useMutation({
    mutationFn: saveReminderSettings,
    onSuccess: async (state: ReminderState) => {
      queryClient.setQueryData(KEY, state);
      await syncApp().catch(() => undefined); // Android app: the phone's alarms follow at once
    },
    onError: () => setNote(t("reminders.saveError")),
  });

  const change = (value: ReminderChange) => {
    setNote("");
    save.mutate(value);
  };

  const enable = useMutation({
    mutationFn: () => enableOnDevice(userId as string, data as ReminderState),
    onSuccess: async (result) => {
      setNote(result === "failed" ? t("reminders.failed") : "");
      await readDevice();
      await queryClient.invalidateQueries({ queryKey: KEY });
    },
  });

  const test = useMutation({
    mutationFn: () => testOnDevice(),
    onSuccess: (sent) => setNote(t(sent ? "reminders.testSent" : "reminders.testFailed")),
    onError: (error) => {
      const status = (error as { response?: { status?: number } }).response?.status;
      setNote(t(status === 429 ? "reminders.testWait" : "reminders.testFailed"));
    },
  });

  if (!data) {
    return isError ? (
      <section id="eslatmalar" className="rounded-card bg-surface-card p-7 text-sm text-text-secondary shadow-[var(--shadow-md)] ring-1 ring-surface-border">
        {t("reminders.unavailable")}
      </section>
    ) : null;
  }

  const { settings } = data;
  const usable = device?.mode === "app" || (device?.mode === "web" && data.available);
  const otherZone = typeof window !== "undefined" && deviceTimezone() !== settings.timezone;

  return (
    <section id="eslatmalar" data-testid="reminder-settings" className="scroll-mt-24 rounded-card bg-surface-card p-7 shadow-[var(--shadow-md)] ring-1 ring-surface-border">
      <h2 className="flex items-center gap-2 text-lg font-bold text-text-primary">
        <BellRing size={18} className="text-accent-blue" aria-hidden /> {t("reminders.title")}
      </h2>
      <p className="mt-1 text-sm text-text-secondary">{t("reminders.subtitle")}</p>

      <div className="mt-5 space-y-2">
        <ToggleRow
          label={t("reminders.master")}
          checked={settings.enabled}
          testId="reminder-master"
          disabled={save.isPending}
          onChange={(on) => {
            if (userId) writeFlag("off", userId, on ? null : "1");
            change({ enabled: on });
          }}
        />

        {KINDS.map(({ kind, icon: Icon }) => (
          <div key={kind} data-testid={`reminder-kind-${kind}`}>
            <ToggleRow
              icon={<Icon size={18} aria-hidden />}
              label={t(`reminders.${kind}`)}
              checked={settings.kinds[kind]}
              testId={`reminder-toggle-${kind}`}
              disabled={save.isPending || !settings.enabled}
              onChange={(on) => change({ kinds: { [kind]: on } })}
            />
            <div className="flex flex-wrap items-center gap-3 px-4 pt-2 pb-1">
              <span className="text-xs text-text-muted">{t("reminders.time")}</span>
              {settings.slots.filter((s) => s.kind === kind).map((slot, i) => (
                <TimeField
                  key={`${slot.key}-${slot.time}`}
                  label={`${t(`reminders.${kind}`)} ${t("reminders.time")} ${i + 1}`}
                  testId={`reminder-time-${slot.key}`}
                  value={slot.time}
                  disabled={!settings.enabled || !settings.kinds[kind]}
                  onSave={(time) => change({ times: { [slot.key]: time } })}
                />
              ))}
            </div>
          </div>
        ))}
      </div>

      <p className="mt-3 flex flex-wrap items-center gap-2 text-xs text-text-muted">
        {t("reminders.timezone", { zone: settings.timezone })}
        {otherZone && (
          <button type="button" onClick={() => change({ timezone: deviceTimezone() })} className="min-h-9 font-semibold text-accent-blue underline">
            {t("reminders.useDeviceZone")}
          </button>
        )}
      </p>

      {device && (
        <div className="mt-4 space-y-3">
          {!usable && device.mode === "web" && <p className="text-sm text-text-secondary">{t("reminders.unavailable")}</p>}
          <ReminderHelp mode={device.mode} denied={device.permission === "denied"} />
          {usable && device.permission !== "denied" && (
            <div className="flex flex-wrap gap-2">
              {device.ready && settings.enabled ? (
                <span className="inline-flex min-h-11 items-center text-sm font-semibold text-success" data-testid="reminder-device-on">{t("reminders.deviceOn")}</span>
              ) : (
                <button type="button" onClick={() => enable.mutate()} disabled={enable.isPending} data-testid="reminder-device-enable"
                        className="min-h-11 rounded-button bg-accent-blue px-5 text-sm font-semibold text-white disabled:opacity-60">
                  {enable.isPending ? t("reminders.working") : t("reminders.thisDevice")}
                </button>
              )}
              <button type="button" onClick={() => { setNote(""); test.mutate(); }} disabled={!device.ready || test.isPending} data-testid="reminder-test"
                      className="inline-flex min-h-11 items-center gap-2 rounded-button bg-accent-blue/10 px-5 text-sm font-semibold text-accent-blue disabled:opacity-50">
                <Send size={15} aria-hidden /> {t("reminders.test")}
              </button>
            </div>
          )}
        </div>
      )}

      <p className="mt-3 min-h-5 text-sm text-text-secondary" role="status" data-testid="reminder-note">{note}</p>
    </section>
  );
}

/** Saves when the time is complete and the field is left (or Enter): typing does not send half a time. */
function TimeField({ label, testId, value, disabled, onSave }: {
  label: string;
  testId: string;
  value: string;
  disabled: boolean;
  onSave: (time: string) => void;
}) {
  const [draft, setDraft] = useState(value);
  const commit = () => { if (/^\d{2}:\d{2}$/.test(draft) && draft !== value) onSave(draft); };
  return (
    <input
      type="time"
      aria-label={label}
      data-testid={testId}
      value={draft}
      disabled={disabled}
      onChange={(e) => setDraft(e.target.value)}
      onBlur={commit}
      onKeyDown={(e) => { if (e.key === "Enter") commit(); }}
      className="min-h-11 rounded-button bg-surface-bg px-3 text-sm font-medium text-text-primary ring-1 ring-surface-border disabled:opacity-50"
    />
  );
}
