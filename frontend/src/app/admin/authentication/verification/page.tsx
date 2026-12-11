"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { AdminButton, AdminCard, AdminCheckbox, AdminInput, AdminPageHeader, AdminSelect } from "@/components/admin/admin-ui";
import {
  getVerificationAudit,
  getVerificationChallenges,
  getVerificationHealth,
  getVerificationOverrides,
  getVerificationOverview,
  getVerificationUsers,
  overrideVerification,
  refreshVerificationDelivery,
  updateVerificationSettings,
  type VerificationAdminSettings,
  type VerificationIntSetting,
  type VerificationOverview,
  type VerificationUserFilter,
} from "@/features/admin/services/phone-verification-admin-service";
import { apiErrorMessage } from "@/features/admin/services/lesson-skills-admin-service";

const OVERVIEW_KEY = ["admin-phone-verification"];
const USERS_KEY = ["admin-phone-verification-users"];
const OVERRIDES_KEY = ["admin-phone-verification-overrides"];
const PAGE_SIZE = 25;

const ACTION_LABELS: Record<string, string> = {
  phone_change: "Telefonnummer ändern",
  account_recovery: "Konto-Wiederherstellung",
  wallet: "Wallet-Vorgänge",
  payment: "Zahlungen",
};
const ERRORS: Record<string, string> = {
  SETTING_OUT_OF_RANGE: "Wert außerhalb des erlaubten Bereichs.",
  INVALID_CHANNEL: "Ungültiger Kanal.",
  INVALID_FILTER: "Ungültiger Filter.",
  REASON_REQUIRED: "Bitte einen Grund mit mindestens 10 Zeichen angeben.",
  USER_NOT_FOUND: "Benutzer nicht gefunden.",
  NO_PHONE: "Das Konto hat keine Telefonnummer.",
  PHONE_ALREADY_VERIFIED: "Diese Nummer ist bereits bei einem anderen Konto bestätigt.",
  CHANNEL_UNAVAILABLE: "Der SMS-Anbieter ist nicht konfiguriert.",
};
const INT_LABELS: Record<VerificationIntSetting, string> = {
  resend_cooldown_seconds: "Wartezeit bis zum erneuten Senden (Sek.)",
  expiry_seconds: "Gültigkeit eines Codes / Links (Sek.)",
  max_attempts: "Falsche Eingaben pro Code",
  max_sms_per_phone_per_hour: "SMS pro Nummer und Stunde",
  max_starts_per_user_per_hour: "Starts pro Konto und Stunde",
  max_starts_per_ip_per_hour: "Starts pro IP und Stunde",
};
const INT_TESTIDS: Partial<Record<VerificationIntSetting, string>> = { resend_cooldown_seconds: "verification-cooldown", expiry_seconds: "verification-expiry" };
const INT_FIELDS = Object.keys(INT_LABELS) as VerificationIntSetting[];

function errorText(err: unknown, fallback: string): string {
  const code = (err as { response?: { data?: { message?: string } } })?.response?.data?.message ?? "";
  return ERRORS[code.split(":")[0].trim()] ?? apiErrorMessage(err, fallback);
}

function fmt(value: string | null | undefined): string {
  return value ? new Date(value).toLocaleString("de-DE") : "—";
}

function providerLabel(name: string | null | undefined): string {
  if (!name) return "nicht gesetzt";
  return ({ playmobile: "Play Mobile", eskiz: "Eskiz", mock: "Mock (nur Test)" } as Record<string, string>)[name] ?? name;
}

function deliveryLabel(mode: string | null | undefined): string {
  if (mode === "query") return "Zustellstatus: per Abfrage";
  if (mode === "callback") return "Zustellstatus: per Callback des Anbieters";
  return "Zustellstatus nicht verfügbar (Callback nicht eingerichtet)";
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

function Message({ message }: { message: { ok: boolean; text: string } | null }) {
  if (!message) return null;
  return (
    <span role="status" className={`text-sm ${message.ok ? "text-[var(--admin-accent)]" : "text-[var(--admin-danger)]"}`}>
      {message.text}
    </span>
  );
}

function ProviderCard({ data }: { data: VerificationOverview }) {
  const [enabled, setEnabled] = useState(false);
  const health = useQuery({ queryKey: ["admin-phone-verification-health"], queryFn: getVerificationHealth, enabled, retry: false, staleTime: 0 });
  const queryClient = useQueryClient();
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null);
  const delivery = useMutation({
    mutationFn: refreshVerificationDelivery,
    onSuccess: (res) => {
      setMessage(
        res.mode
          ? { ok: res.mode === "callback", text: `${deliveryLabel(res.mode)}.` }
          : { ok: res.provider_errors === 0, text: `${res.checked} Zustellstatus aktualisiert${res.provider_errors ? ", Anbieter nicht erreichbar" : ""}.` },
      );
      queryClient.invalidateQueries({ queryKey: ["admin-phone-verification-challenges"] });
    },
    onError: (err) => setMessage({ ok: false, text: errorText(err, "Prüfung fehlgeschlagen.") }),
  });
  const h = health.data;

  return (
    <AdminCard>
      <h2 className="text-base font-semibold text-[var(--admin-text-primary)]">Anbieter-Status</h2>
      <ul className="mt-3 space-y-2 text-sm text-[var(--admin-text-primary)]" data-testid="verification-provider">
        <li className="flex flex-wrap items-center gap-2" data-testid="verification-active-channels">
          Aktiver Kanal:{" "}
          <strong>{data.available_channels.length ? data.available_channels.map((c) => (c === "telegram" ? "Telegram" : "SMS")).join(", ") : "keiner"}</strong>
          {!data.available_channels.includes("sms") && <span className="text-xs text-[var(--admin-text-muted)]">SMS wird derzeit nicht verwendet und nicht angeboten.</span>}
        </li>
        <li className="flex flex-wrap items-center gap-2">
          SMS-Anbieter: <strong data-testid="verification-sms-provider">{providerLabel(data.provider.sms_provider)}</strong>
          <Badge ok={data.provider.sms_configured} yes="konfiguriert" no="nicht konfiguriert" />
          {data.provider.sms_provider && (
            <span className="text-xs text-[var(--admin-text-muted)]" data-testid="verification-delivery-capability">
              {deliveryLabel(data.provider.sms_delivery_reports)}
            </span>
          )}
        </li>
        <li className="flex flex-wrap items-center gap-2">
          Telegram-Bot: <strong>{data.provider.telegram_bot_username ? `@${data.provider.telegram_bot_username}` : "—"}</strong>
          <Badge ok={data.provider.telegram_configured} yes="konfiguriert" no="nicht konfiguriert" />
        </li>
        <li className="flex flex-wrap items-center gap-2">
          Aktive Kanäle: <strong>{data.available_channels.length ? data.available_channels.join(", ") : "keine"}</strong>
        </li>
      </ul>

      <div className="mt-4 flex flex-wrap items-center gap-3">
        <AdminButton variant="secondary" onClick={() => (enabled ? health.refetch() : setEnabled(true))} disabled={health.isFetching} data-testid="verification-health-check">
          {health.isFetching ? "Wird geprüft…" : "Anbieter jetzt prüfen"}
        </AdminButton>
        <AdminButton
          variant="secondary"
          onClick={() => delivery.mutate()}
          disabled={delivery.isPending || !data.provider.sms_configured || (data.provider.sms_delivery_reports ?? "query") !== "query"}
          data-testid="verification-delivery-refresh"
        >
          SMS-Zustellung aktualisieren
        </AdminButton>
        <Message message={message} />
      </div>
      <p className="mt-2 text-xs text-[var(--admin-text-muted)]">Die Prüfung sendet keine SMS und keine Telegram-Nachricht und ändert keinen Webhook.</p>

      {health.isError && <p className="mt-3 text-sm text-[var(--admin-danger)]">Die Prüfung ist fehlgeschlagen.</p>}
      {h && (
        <ul className="mt-3 space-y-2 text-sm text-[var(--admin-text-primary)]" data-testid="verification-health">
          <li className="flex flex-wrap items-center gap-2">
            SMS: <Badge ok={h.sms.ok} yes={h.sms.credentials_checked === false ? "bereit" : "erreichbar"} no={h.sms.error ?? "Fehler"} />
            {h.sms.balance !== null && h.sms.balance !== undefined && <span className="text-xs text-[var(--admin-text-muted)]">Guthaben: {String(h.sms.balance)}</span>}
          </li>
          {h.sms.credentials_checked === false && (
            <li className="space-y-1 text-xs text-[var(--admin-text-muted)]" data-testid="verification-sms-readiness">
              <div className="flex flex-wrap items-center gap-2">
                <Badge ok={Boolean(h.sms.credentials_configured)} yes="Zugangsdaten gesetzt" no="Zugangsdaten fehlen" />
                <Badge ok={Boolean(h.sms.originator_configured)} yes="Absender (Originator) gesetzt" no="Absender fehlt / ungültig" />
                {h.sms.template_id_configured && <span>Template-ID gesetzt</span>}
              </div>
              <div>Nur die Konfiguration wurde geprüft: der Anbieter bietet keine Prüfung der Zugangsdaten ohne Versand. Der erste echte Versand ist der Nachweis.</div>
            </li>
          )}
          <li className="text-xs text-[var(--admin-text-muted)]" data-testid="verification-sms-activity">
            Letzte akzeptierte SMS: {h.sms.last_accepted_at ? fmt(h.sms.last_accepted_at) : "—"} · Letzter Anbieterfehler:{" "}
            {h.sms.last_error ? `${h.sms.last_error} (${fmt(h.sms.last_error_at ?? null)})` : "—"} · {deliveryLabel(h.sms.delivery_reports)}
          </li>
          <li className="flex flex-wrap items-center gap-2">
            Telegram: <Badge ok={h.telegram.ok} yes="Bot erreichbar" no={h.telegram.error ?? "Fehler"} />
            <Badge ok={h.telegram.webhook_set && h.telegram.webhook_path_ok} yes="Webhook gesetzt" no={h.telegram.webhook_set ? "Webhook-Pfad falsch" : "Webhook fehlt"} />
            {h.telegram.pending_updates !== null && <span className="text-xs text-[var(--admin-text-muted)]">offene Updates: {h.telegram.pending_updates}</span>}
            {h.telegram.last_error && <span className="text-xs text-[var(--admin-danger)]">{h.telegram.last_error}</span>}
          </li>
          <li className="text-xs text-[var(--admin-text-muted)]">Geprüft: {fmt(h.checked_at)}</li>
        </ul>
      )}
      <p className="mt-3 text-xs text-[var(--admin-text-muted)]">Zugangsdaten stehen nur in den Server-Umgebungsvariablen (siehe docs/VIZU_PHONE_VERIFICATION.md).</p>
    </AdminCard>
  );
}

function SettingsEditor({ data }: { data: VerificationOverview }) {
  const queryClient = useQueryClient();
  const initial = data.settings;
  const [values, setValues] = useState<VerificationAdminSettings>(initial);
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null);
  const ranges = data.limits.ranges;
  const valid = INT_FIELDS.every((f) => {
    const [low, high] = ranges[f];
    const v = values[f];
    return Number.isInteger(v) && v >= low && v <= high;
  });
  const changed = JSON.stringify(values) !== JSON.stringify(initial);

  const save = useMutation({
    mutationFn: () => updateVerificationSettings(values),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: OVERVIEW_KEY });
      setMessage({ ok: true, text: "Gespeichert (im Audit-Log protokolliert)." });
    },
    onError: (err) => setMessage({ ok: false, text: errorText(err, "Speichern fehlgeschlagen.") }),
  });
  const set = (patch: Partial<VerificationAdminSettings>) => setValues((prev) => ({ ...prev, ...patch }));

  return (
    <AdminCard>
      <h2 className="text-base font-semibold text-[var(--admin-text-primary)]">Einstellungen</h2>
      <p className="mt-1 text-xs text-[var(--admin-text-muted)]">
        Nur Super-Admins können ändern. Ein Kanal ist nutzbar, wenn er hier aktiviert UND auf dem Server konfiguriert ist (siehe Anbieter-Status). Die Pflicht zur Bestätigung selbst ist ein Server-Schalter
        (PHONE_VERIFICATION_REQUIRED) und hier nicht abschaltbar.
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
        {INT_FIELDS.map((field) => {
          const [low, high] = ranges[field];
          return (
            <div key={field}>
              <label htmlFor={`pv-${field}`} className="text-xs font-medium text-[var(--admin-text-secondary)]">
                {INT_LABELS[field]} ({low}–{high})
              </label>
              <AdminInput
                id={`pv-${field}`}
                data-testid={INT_TESTIDS[field] ?? `verification-${field}`}
                inputMode="numeric"
                value={String(values[field])}
                onChange={(e) => set({ [field]: Number(e.target.value) } as Partial<VerificationAdminSettings>)}
                className="mt-1"
              />
            </div>
          );
        })}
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
        <Message message={message} />
      </div>
    </AdminCard>
  );
}

function UserRow({ user }: { user: { id: string; username: string; name: string | null; role: string; verified: boolean; phone_masked: string | null; method: string | null; verified_at: string | null } }) {
  const queryClient = useQueryClient();
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState("");
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null);
  const run = useMutation({
    mutationFn: () => overrideVerification(user.id, reason.trim()),
    onSuccess: (res) => {
      setMessage({ ok: true, text: `Nummer ${res.phone_masked} als bestätigt markiert (Audit-Log).` });
      setReason("");
      setOpen(false);
      queryClient.invalidateQueries({ queryKey: OVERVIEW_KEY });
      queryClient.invalidateQueries({ queryKey: USERS_KEY });
      queryClient.invalidateQueries({ queryKey: OVERRIDES_KEY });
      queryClient.invalidateQueries({ queryKey: ["admin-phone-verification-audit"] });
    },
    onError: (err) => setMessage({ ok: false, text: errorText(err, "Fehlgeschlagen.") }),
  });
  return (
    <>
      <tr className="border-t border-white/5 align-top" data-testid="verification-user-row">
        <td className="py-1.5 pr-3">
          <span className="font-medium">{user.username}</span>
          {user.name && <span className="block text-xs text-[var(--admin-text-muted)]">{user.name}</span>}
        </td>
        <td className="pr-3">{user.role}</td>
        <td className="pr-3">{user.phone_masked ?? "—"}</td>
        <td className="pr-3">
          <Badge ok={user.verified} yes="bestätigt" no="offen" />
          {user.verified && <span className="ml-2 text-xs text-[var(--admin-text-muted)]">{user.method} · {fmt(user.verified_at)}</span>}
        </td>
        <td className="text-right">
          {!user.verified && (
            <AdminButton variant="secondary" onClick={() => setOpen((v) => !v)} data-testid="verification-user-override-open">
              Manuell bestätigen
            </AdminButton>
          )}
        </td>
      </tr>
      {(open || message) && (
        <tr>
          <td colSpan={5} className="pb-3">
            {open && (
              <div className="flex flex-wrap items-center gap-2">
                <AdminInput placeholder="Grund (mind. 10 Zeichen, wird protokolliert)" aria-label="Grund" value={reason} onChange={(e) => setReason(e.target.value)} className="min-w-[16rem] flex-1" data-testid="override-reason" />
                <AdminButton disabled={reason.trim().length < 10 || run.isPending} onClick={() => run.mutate()} data-testid="override-submit">
                  Bestätigen
                </AdminButton>
              </div>
            )}
            <Message message={message} />
          </td>
        </tr>
      )}
    </>
  );
}

function UsersCard() {
  const [status, setStatus] = useState<VerificationUserFilter>("unverified");
  const [q, setQ] = useState("");
  const [query, setQuery] = useState("");
  const [page, setPage] = useState(0);
  const users = useQuery({
    queryKey: [...USERS_KEY, status, query, page],
    queryFn: () => getVerificationUsers({ status, q: query, limit: PAGE_SIZE, offset: page * PAGE_SIZE }),
    retry: false,
  });
  const total = users.data?.total ?? 0;
  return (
    <AdminCard>
      <h2 className="text-base font-semibold text-[var(--admin-text-primary)]">Konten</h2>
      <p className="mt-1 text-xs text-[var(--admin-text-muted)]">Nummern sind maskiert. Eine manuelle Bestätigung braucht einen Grund und wird unveränderlich protokolliert (nur Super-Admin).</p>
      <form
        className="mt-3 flex flex-wrap items-center gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          setPage(0);
          setQuery(q.trim());
        }}
      >
        <AdminSelect
          aria-label="Filter"
          value={status}
          onChange={(e) => {
            setStatus(e.target.value as VerificationUserFilter);
            setPage(0);
          }}
          data-testid="verification-users-filter"
        >
          <option value="unverified">Nicht bestätigt</option>
          <option value="no_phone">Ohne Telefonnummer</option>
          <option value="verified">Bestätigt</option>
          <option value="all">Alle</option>
        </AdminSelect>
        <AdminInput placeholder="Name, Benutzername oder Ziffern der Nummer" aria-label="Suche" value={q} onChange={(e) => setQ(e.target.value)} className="min-w-[14rem] flex-1" data-testid="verification-users-search" />
        <AdminButton type="submit" variant="secondary">Suchen</AdminButton>
      </form>
      {users.isError && <p className="mt-2 text-sm text-[var(--admin-text-muted)]">Nur für Super-Admins sichtbar.</p>}
      <div className="mt-3 overflow-x-auto">
        <table className="w-full min-w-[640px] text-left text-sm text-[var(--admin-text-primary)]" data-testid="verification-users">
          <thead className="text-xs text-[var(--admin-text-muted)]">
            <tr><th className="py-1 pr-3 font-medium">Konto</th><th className="pr-3 font-medium">Rolle</th><th className="pr-3 font-medium">Nummer</th><th className="pr-3 font-medium">Status</th><th /></tr>
          </thead>
          <tbody>
            {(users.data?.items ?? []).map((u) => (
              <UserRow key={u.id} user={u} />
            ))}
          </tbody>
        </table>
      </div>
      <div className="mt-3 flex items-center justify-between text-xs text-[var(--admin-text-muted)]">
        <span data-testid="verification-users-total">{total} Konten</span>
        <span className="flex gap-2">
          <AdminButton variant="secondary" disabled={page === 0} onClick={() => setPage((p) => Math.max(0, p - 1))}>Zurück</AdminButton>
          <AdminButton variant="secondary" disabled={(page + 1) * PAGE_SIZE >= total} onClick={() => setPage((p) => p + 1)}>Weiter</AdminButton>
        </span>
      </div>
    </AdminCard>
  );
}

function Tables() {
  const [problems, setProblems] = useState(false);
  const challenges = useQuery({ queryKey: ["admin-phone-verification-challenges", problems], queryFn: () => getVerificationChallenges(50, problems), retry: false });
  const audit = useQuery({ queryKey: ["admin-phone-verification-audit"], queryFn: () => getVerificationAudit(100), retry: false });
  const overrides = useQuery({ queryKey: OVERRIDES_KEY, queryFn: () => getVerificationOverrides(100), retry: false });
  return (
    <>
      <AdminCard>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-base font-semibold text-[var(--admin-text-primary)]">Letzte Bestätigungsversuche (Nummern maskiert)</h2>
          <label className="flex cursor-pointer items-center gap-2 text-xs text-[var(--admin-text-secondary)]">
            <AdminCheckbox checked={problems} onCheckedChange={setProblems} aria-label="Nur Probleme" />
            <span>Nur Probleme (fehlgeschlagen, Sendefehler, abgelaufen)</span>
          </label>
        </div>
        {challenges.isError && <p className="mt-2 text-sm text-[var(--admin-text-muted)]">Nur für Super-Admins sichtbar.</p>}
        <div className="mt-3 overflow-x-auto">
          <table className="w-full min-w-[720px] text-left text-sm text-[var(--admin-text-primary)]" data-testid="verification-challenges">
            <thead className="text-xs text-[var(--admin-text-muted)]">
              <tr>
                <th className="py-1 pr-3 font-medium">Zeit</th><th className="pr-3 font-medium">Kanal</th><th className="pr-3 font-medium">Nummer</th>
                <th className="pr-3 font-medium">Status</th><th className="pr-3 font-medium">Zustellung</th><th className="pr-3 font-medium">Versuche</th><th className="font-medium">Grund</th>
              </tr>
            </thead>
            <tbody>
              {(challenges.data ?? []).map((c) => (
                <tr key={c.id} className="border-t border-white/5">
                  <td className="py-1.5 pr-3">{fmt(c.created_at)}</td><td className="pr-3">{c.channel}</td><td className="pr-3">{c.phone_masked}</td>
                  <td className="pr-3">{c.status}</td><td className="pr-3">{c.delivery_status ?? "—"}</td><td className="pr-3">{c.attempts}</td><td>{c.failure_reason ?? "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </AdminCard>

      <AdminCard>
        <h2 className="text-base font-semibold text-[var(--admin-text-primary)]">Manuelle Bestätigungen (unveränderlich)</h2>
        {overrides.isError && <p className="mt-2 text-sm text-[var(--admin-text-muted)]">Nur für Super-Admins sichtbar.</p>}
        <div className="mt-3 overflow-x-auto">
          <table className="w-full min-w-[640px] text-left text-sm text-[var(--admin-text-primary)]" data-testid="verification-overrides">
            <thead className="text-xs text-[var(--admin-text-muted)]">
              <tr><th className="py-1 pr-3 font-medium">Zeit</th><th className="pr-3 font-medium">Nummer</th><th className="pr-3 font-medium">Admin</th><th className="font-medium">Grund</th></tr>
            </thead>
            <tbody>
              {(overrides.data ?? []).map((r) => (
                <tr key={r.id} className="border-t border-white/5 align-top">
                  <td className="py-1.5 pr-3 whitespace-nowrap">{fmt(r.created_at)}</td><td className="pr-3">{r.phone_masked}</td>
                  <td className="pr-3 font-mono text-xs">{r.admin_id.slice(0, 8)}</td><td className="break-words">{r.reason}</td>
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
        description="Telefonnummern per Telegram-Kontakt oder SMS-Code bestätigen: Zahlen, Anbieter-Status, Einstellungen, Konten und Audit. Es werden nie Codes, Tokens, Zugangsdaten oder vollständige Nummern angezeigt."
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
          <AdminCard>
            <p className="flex flex-wrap items-center gap-2 text-sm text-[var(--admin-text-primary)]" data-testid="verification-enforcement">
              Pflicht-Bestätigung für alle Konten:
              <Badge ok={data.enforcement_enabled} yes="aktiv" no="aus (Server-Schalter)" />
            </p>
            {data.enforcement_enabled && data.available_channels.length === 0 && (
              <p className="mt-2 text-sm text-[var(--admin-danger)]" role="alert" data-testid="verification-lockout-warning">
                Achtung: Die Pflicht ist aktiv, aber kein Kanal ist nutzbar. Niemand kann sich bestätigen. Zugangsdaten konfigurieren oder die Pflicht serverseitig ausschalten.
              </p>
            )}
          </AdminCard>

          <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-5">
            <Stat label="Konten gesamt" value={data.users_total} testId="stat-users-total" />
            <Stat label="Noch nicht bestätigt" value={data.users_unverified} testId="stat-users-unverified" />
            <Stat label="Ohne Telefonnummer" value={data.users_without_phone} testId="stat-users-no-phone" />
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

          <ProviderCard data={data} />
          <SettingsEditor key={JSON.stringify(data.settings)} data={data} />
          <UsersCard />
          <Tables />
        </div>
      )}
    </div>
  );
}
