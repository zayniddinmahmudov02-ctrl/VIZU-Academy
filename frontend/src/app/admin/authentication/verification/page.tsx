"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { AdminButton, AdminCard, AdminCheckbox, AdminInput, AdminPageHeader, AdminSelect } from "@/components/admin/admin-ui";
import {
  getVerificationAudit,
  getVerificationChallenges,
  getVerificationOverview,
  overrideVerification,
  updateVerificationSettings,
  type VerificationAdminSettings,
  type VerificationOverview,
} from "@/features/admin/services/phone-verification-admin-service";
import { apiErrorMessage } from "@/features/admin/services/lesson-skills-admin-service";

const OVERVIEW_KEY = ["admin-phone-verification"];
const ACTION_LABELS: Record<string, string> = {
  phone_change: "Telefonnummer ändern",
  account_recovery: "Konto-Wiederherstellung",
  wallet: "Wallet-Vorgänge",
  payment: "Zahlungen",
};
const ERRORS: Record<string, string> = {
  SETTING_OUT_OF_RANGE: "Wert außerhalb des erlaubten Bereichs.",
  INVALID_CHANNEL: "Ungültiger Kanal.",
  REASON_REQUIRED: "Bitte einen Grund mit mindestens 10 Zeichen angeben.",
  USER_NOT_FOUND: "Benutzer nicht gefunden.",
  NO_PHONE: "Das Konto hat keine Telefonnummer.",
  PHONE_ALREADY_VERIFIED: "Diese Nummer ist bereits bei einem anderen Konto bestätigt.",
};

function fmt(value: string | null | undefined): string {
  return value ? new Date(value).toLocaleString("de-DE") : "—";
}

function Stat({ label, value, testId }: { label: string; value: number | string; testId: string }) {
  return (
    <div className="rounded-xl bg-white/[0.03] p-4 ring-1 ring-white/10">
      <p className="text-xs text-[var(--admin-text-muted)]">{label}</p>
      <p data-testid={testId} className="mt-1 text-2xl font-semibold text-[var(--admin-text-primary)]">
        {value}
      </p>
    </div>
  );
}

function Badge({ ok, yes, no }: { ok: boolean; yes: string; no: string }) {
  return (
    <span className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-medium ${ok ? "bg-emerald-500/15 text-emerald-400" : "bg-red-500/15 text-red-400"}`}>{ok ? yes : no}</span>
  );
}

function SettingsEditor({ data }: { data: VerificationOverview }) {
  const queryClient = useQueryClient();
  const initial = data.settings;
  const [values, setValues] = useState<VerificationAdminSettings>(initial);
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null);
  const [cLow, cHigh] = data.limits.cooldown_range;
  const [eLow, eHigh] = data.limits.expiry_range;
  const valid =
    Number.isInteger(values.resend_cooldown_seconds) && values.resend_cooldown_seconds >= cLow && values.resend_cooldown_seconds <= cHigh &&
    Number.isInteger(values.expiry_seconds) && values.expiry_seconds >= eLow && values.expiry_seconds <= eHigh;
  const changed = JSON.stringify(values) !== JSON.stringify(initial);

  const save = useMutation({
    mutationFn: () => updateVerificationSettings(values),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: OVERVIEW_KEY });
      setMessage({ ok: true, text: "Gespeichert (im Audit-Log protokolliert)." });
    },
    onError: (err) => setMessage({ ok: false, text: ERRORS[(err as { response?: { data?: { message?: string } } })?.response?.data?.message ?? ""] ?? apiErrorMessage(err, "Speichern fehlgeschlagen.") }),
  });
  const set = (patch: Partial<VerificationAdminSettings>) => setValues((prev) => ({ ...prev, ...patch }));

  return (
    <AdminCard>
      <h2 className="text-base font-semibold text-[var(--admin-text-primary)]">Einstellungen</h2>
      <p className="mt-1 text-xs text-[var(--admin-text-muted)]">
        Nur Super-Admins können ändern. Ein Kanal ist nutzbar, wenn er hier aktiviert UND auf dem Server konfiguriert ist (siehe Anbieter-Status).
      </p>
      <div className="mt-4 grid gap-4 sm:grid-cols-2">
        <label className="flex cursor-pointer items-center gap-3 text-sm text-[var(--admin-text-primary)]">
          <AdminCheckbox checked={values.telegram_enabled} onCheckedChange={(v) => set({ telegram_enabled: v })} aria-label="Telegram-Bestätigung aktiv" />
          <span data-testid="verification-telegram-enabled">Telegram-Bestätigung aktiv</span>
        </label>
        <label className="flex cursor-pointer items-center gap-3 text-sm text-[var(--admin-text-primary)]">
          <AdminCheckbox checked={values.sms_enabled} onCheckedChange={(v) => set({ sms_enabled: v })} aria-label="SMS-Bestätigung aktiv" />
          <span data-testid="verification-sms-enabled">SMS-Bestätigung aktiv</span>
        </label>
        <div>
          <label htmlFor="pv-default" className="text-xs font-medium text-[var(--admin-text-secondary)]">Standardkanal</label>
          <AdminSelect id="pv-default" value={values.default_channel} onChange={(e) => set({ default_channel: e.target.value as "telegram" | "sms" })} className="mt-1">
            <option value="sms">SMS</option>
            <option value="telegram">Telegram</option>
          </AdminSelect>
        </div>
        <div>
          <label htmlFor="pv-cooldown" className="text-xs font-medium text-[var(--admin-text-secondary)]">Wartezeit bis zum erneuten Senden (Sek., {cLow}–{cHigh})</label>
          <AdminInput id="pv-cooldown" data-testid="verification-cooldown" inputMode="numeric" value={String(values.resend_cooldown_seconds)} onChange={(e) => set({ resend_cooldown_seconds: Number(e.target.value) })} className="mt-1" />
        </div>
        <div>
          <label htmlFor="pv-expiry" className="text-xs font-medium text-[var(--admin-text-secondary)]">Gültigkeit eines Codes / Links (Sek., {eLow}–{eHigh})</label>
          <AdminInput id="pv-expiry" data-testid="verification-expiry" inputMode="numeric" value={String(values.expiry_seconds)} onChange={(e) => set({ expiry_seconds: Number(e.target.value) })} className="mt-1" />
        </div>
      </div>
      {!valid && <p className="mt-2 text-xs text-[var(--admin-danger)]">Bitte Werte im angegebenen Bereich eingeben.</p>}

      <p className="mt-5 text-xs font-medium text-[var(--admin-text-secondary)]">Bestätigte Nummer erforderlich für (Vorbereitung, noch an keinen Vorgang angeschlossen)</p>
      <ul className="mt-2 grid gap-2 sm:grid-cols-2">
        {data.protectable_actions.map((action) => (
          <li key={action}>
            <label className="flex cursor-pointer items-center gap-3 text-sm text-[var(--admin-text-primary)]">
              <AdminCheckbox
                checked={values.required_actions.includes(action)}
                onCheckedChange={(v) => set({ required_actions: v ? [...values.required_actions, action] : values.required_actions.filter((a) => a !== action) })}
                aria-label={ACTION_LABELS[action] ?? action}
              />
              <span>{ACTION_LABELS[action] ?? action}</span>
            </label>
          </li>
        ))}
      </ul>

      <div className="mt-5 flex flex-wrap items-center gap-3">
        <AdminButton data-testid="verification-save" disabled={!valid || !changed || save.isPending} onClick={() => save.mutate()}>
          Speichern
        </AdminButton>
        {message && (
          <span role="status" className={`text-sm ${message.ok ? "text-[var(--admin-accent)]" : "text-[var(--admin-danger)]"}`}>
            {message.text}
          </span>
        )}
      </div>
    </AdminCard>
  );
}

function OverrideCard() {
  const queryClient = useQueryClient();
  const [userId, setUserId] = useState("");
  const [reason, setReason] = useState("");
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null);
  const run = useMutation({
    mutationFn: () => overrideVerification(userId.trim(), reason.trim()),
    onSuccess: (res) => {
      setMessage({ ok: true, text: `Nummer ${res.phone_masked} als bestätigt markiert (Audit-Log).` });
      setReason("");
      queryClient.invalidateQueries({ queryKey: OVERVIEW_KEY });
    },
    onError: (err) => setMessage({ ok: false, text: ERRORS[(err as { response?: { data?: { message?: string } } })?.response?.data?.message ?? ""] ?? apiErrorMessage(err, "Fehlgeschlagen.") }),
  });
  const ready = /^[0-9a-fA-F-]{36}$/.test(userId.trim()) && reason.trim().length >= 10;
  return (
    <AdminCard>
      <h2 className="text-base font-semibold text-[var(--admin-text-primary)]">Manuelle Bestätigung (Override)</h2>
      <p className="mt-1 text-xs text-[var(--admin-text-muted)]">
        Ausnahme ohne Code, z. B. nach einem Anruf im Büro. Verwendet die Nummer des Kontos, braucht einen schriftlichen Grund und wird mit Admin, Benutzer und Grund im Audit-Log festgehalten. Eine Nummer kann nur bei einem Konto bestätigt sein.
      </p>
      <div className="mt-3 grid gap-3 sm:grid-cols-2">
        <AdminInput placeholder="Benutzer-ID (UUID)" aria-label="Benutzer-ID" value={userId} onChange={(e) => setUserId(e.target.value)} data-testid="override-user" />
        <AdminInput placeholder="Grund (mind. 10 Zeichen)" aria-label="Grund" value={reason} onChange={(e) => setReason(e.target.value)} data-testid="override-reason" />
      </div>
      <div className="mt-3 flex flex-wrap items-center gap-3">
        <AdminButton variant="secondary" disabled={!ready || run.isPending} onClick={() => run.mutate()} data-testid="override-submit">
          Als bestätigt markieren
        </AdminButton>
        {message && (
          <span role="status" className={`text-sm ${message.ok ? "text-[var(--admin-accent)]" : "text-[var(--admin-danger)]"}`}>
            {message.text}
          </span>
        )}
      </div>
    </AdminCard>
  );
}

function Tables() {
  const challenges = useQuery({ queryKey: ["admin-phone-verification-challenges"], queryFn: () => getVerificationChallenges(50), retry: false });
  const audit = useQuery({ queryKey: ["admin-phone-verification-audit"], queryFn: () => getVerificationAudit(100), retry: false });
  return (
    <>
      <AdminCard>
        <h2 className="text-base font-semibold text-[var(--admin-text-primary)]">Letzte Bestätigungsversuche (Nummern maskiert)</h2>
        {challenges.isError && <p className="mt-2 text-sm text-[var(--admin-text-muted)]">Nur für Super-Admins sichtbar.</p>}
        <div className="mt-3 overflow-x-auto">
          <table className="w-full min-w-[640px] text-left text-sm text-[var(--admin-text-primary)]" data-testid="verification-challenges">
            <thead className="text-xs text-[var(--admin-text-muted)]">
              <tr>
                <th className="py-1 pr-3 font-medium">Zeit</th><th className="pr-3 font-medium">Kanal</th><th className="pr-3 font-medium">Nummer</th>
                <th className="pr-3 font-medium">Status</th><th className="pr-3 font-medium">Versuche</th><th className="font-medium">Grund</th>
              </tr>
            </thead>
            <tbody>
              {(challenges.data ?? []).map((c) => (
                <tr key={c.id} className="border-t border-white/5">
                  <td className="py-1.5 pr-3">{fmt(c.created_at)}</td><td className="pr-3">{c.channel}</td><td className="pr-3">{c.phone_masked}</td>
                  <td className="pr-3">{c.status}</td><td className="pr-3">{c.attempts}</td><td>{c.failure_reason ?? "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </AdminCard>
      <AdminCard>
        <h2 className="text-base font-semibold text-[var(--admin-text-primary)]">Audit-Protokoll</h2>
        {audit.isError && <p className="mt-2 text-sm text-[var(--admin-text-muted)]">Nur für Super-Admins sichtbar.</p>}
        <div className="mt-3 overflow-x-auto">
          <table className="w-full min-w-[640px] text-left text-sm text-[var(--admin-text-primary)]" data-testid="verification-audit">
            <thead className="text-xs text-[var(--admin-text-muted)]">
              <tr><th className="py-1 pr-3 font-medium">Zeit</th><th className="pr-3 font-medium">Aktion</th><th className="font-medium">Details</th></tr>
            </thead>
            <tbody>
              {(audit.data ?? []).map((r) => (
                <tr key={r.id} className="border-t border-white/5 align-top">
                  <td className="py-1.5 pr-3 whitespace-nowrap">{fmt(r.created_at)}</td><td className="pr-3">{r.action.replace("phone_verification_", "")}</td>
                  <td className="break-words">{r.details ?? "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </AdminCard>
    </>
  );
}

export default function VerificationAdminPage() {
  const { data, isLoading, isError, refetch } = useQuery({ queryKey: OVERVIEW_KEY, queryFn: getVerificationOverview, retry: false });
  return (
    <div>
      <AdminPageHeader
        title="Authentication · Verifizierung"
        description="Telefonnummern per Telegram-Kontakt oder SMS-Code bestätigen: Zahlen, Anbieter-Status, Einstellungen und Audit. Es werden nie Codes, Tokens, Zugangsdaten oder vollständige Nummern angezeigt."
      />
      {isLoading && (
        <div className="flex justify-center py-20">
          <div className="h-8 w-8 animate-spin rounded-full border-[3px] border-white/10 border-t-[var(--admin-primary)]" />
        </div>
      )}
      {isError && (
        <AdminCard>
          <p className="text-sm text-[var(--admin-danger)]">Die Übersicht konnte nicht geladen werden.</p>
          <AdminButton className="mt-3" variant="secondary" onClick={() => refetch()}>Erneut versuchen</AdminButton>
        </AdminCard>
      )}
      {data && (
        <div className="space-y-6">
          <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-5">
            <Stat label="Bestätigte Nummern" value={data.verified_total} testId="stat-verified-total" />
            <Stat label="davon Telegram" value={data.verified_telegram} testId="stat-verified-telegram" />
            <Stat label="davon SMS" value={data.verified_sms} testId="stat-verified-sms" />
            <Stat label="davon manuell (Override)" value={data.verified_override} testId="stat-verified-override" />
            <Stat label="Offen (wartet)" value={data.pending} testId="stat-pending" />
            <Stat label={`Fehlgeschlagen (${data.period_days} T.)`} value={data.failed_challenges} testId="stat-failed" />
            <Stat label={`Falsche Eingaben (${data.period_days} T.)`} value={data.wrong_attempts} testId="stat-wrong-attempts" />
            <Stat label={`SMS-Sendefehler (${data.period_days} T.)`} value={data.sms_send_failures} testId="stat-sms-failures" />
            <Stat label="Rate-Limit-Treffer (24 Std.)" value={data.rate_limit_events_24h} testId="stat-rate-limited" />
          </div>

          <AdminCard>
            <h2 className="text-base font-semibold text-[var(--admin-text-primary)]">Anbieter-Status</h2>
            <ul className="mt-3 space-y-2 text-sm text-[var(--admin-text-primary)]" data-testid="verification-provider">
              <li className="flex flex-wrap items-center gap-2">
                SMS-Anbieter: <strong>{data.provider.sms_provider ?? "nicht gesetzt"}</strong>
                <Badge ok={data.provider.sms_configured} yes="konfiguriert" no="nicht konfiguriert" />
              </li>
              <li className="flex flex-wrap items-center gap-2">
                Telegram-Bot: <strong>{data.provider.telegram_bot_username ? `@${data.provider.telegram_bot_username}` : "—"}</strong>
                <Badge ok={data.provider.telegram_configured} yes="konfiguriert" no="nicht konfiguriert" />
              </li>
              <li className="flex flex-wrap items-center gap-2">
                Aktive Kanäle: <strong>{data.available_channels.length ? data.available_channels.join(", ") : "keine"}</strong>
              </li>
            </ul>
            <p className="mt-3 text-xs text-[var(--admin-text-muted)]">
              Zugangsdaten stehen nur in den Server-Umgebungsvariablen (siehe docs/VIZU_PHONE_VERIFICATION.md). Grenzen: {data.limits.max_attempts} Fehlversuche pro Code,{" "}
              {data.limits.max_sms_per_phone_per_hour} SMS pro Nummer und Stunde, {data.limits.max_starts_per_user_per_hour} Starts pro Konto und {data.limits.max_starts_per_ip_per_hour} pro IP und Stunde.
            </p>
          </AdminCard>

          <SettingsEditor key={JSON.stringify(data.settings)} data={data} />
          <OverrideCard />
          <Tables />
        </div>
      )}
    </div>
  );
}
