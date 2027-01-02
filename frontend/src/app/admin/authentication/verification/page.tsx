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
import { tx } from "@/lib/i18n/tx";

const OVERVIEW_KEY = ["admin-phone-verification"];
const USERS_KEY = ["admin-phone-verification-users"];
const OVERRIDES_KEY = ["admin-phone-verification-overrides"];
const PAGE_SIZE = 25;

const ACTION_LABELS: Record<string, string> = {
  get phone_change() { return tx("Telefonnummer ändern"); },
  get account_recovery() { return tx("Konto-Wiederherstellung"); },
  get wallet() { return tx("Wallet-Vorgänge"); },
  get payment() { return tx("Zahlungen"); },
};
const ERRORS: Record<string, string> = {
  get SETTING_OUT_OF_RANGE() { return tx("Wert außerhalb des erlaubten Bereichs."); },
  get INVALID_CHANNEL() { return tx("Ungültiger Kanal."); },
  get INVALID_FILTER() { return tx("Ungültiger Filter."); },
  get REASON_REQUIRED() { return tx("Bitte einen Grund mit mindestens 10 Zeichen angeben."); },
  get USER_NOT_FOUND() { return tx("Benutzer nicht gefunden."); },
  get NO_PHONE() { return tx("Das Konto hat keine Telefonnummer."); },
  get PHONE_ALREADY_VERIFIED() { return tx("Diese Nummer ist bereits bei einem anderen Konto bestätigt."); },
  get CHANNEL_UNAVAILABLE() { return tx("Der SMS-Anbieter ist nicht konfiguriert."); },
};
const INT_LABELS: Record<VerificationIntSetting, string> = {
  get resend_cooldown_seconds() { return tx("Wartezeit bis zum erneuten Senden (Sek.)"); },
  get expiry_seconds() { return tx("Gültigkeit eines Codes / Links (Sek.)"); },
  get max_attempts() { return tx("Falsche Eingaben pro Code"); },
  get max_sms_per_phone_per_hour() { return tx("SMS pro Nummer und Stunde"); },
  get max_starts_per_user_per_hour() { return tx("Starts pro Konto und Stunde"); },
  get max_starts_per_ip_per_hour() { return tx("Starts pro IP und Stunde"); },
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
  if (!name) return tx("nicht gesetzt");
  return ({ playmobile: tx("Play Mobile"), eskiz: tx("Eskiz"), mock: tx("Mock (nur Test)") } as Record<string, string>)[name] ?? name;
}

function deliveryLabel(mode: string | null | undefined): string {
  if (mode === "query") return tx("Zustellstatus: per Abfrage");
  if (mode === "callback") return tx("Zustellstatus: per Callback des Anbieters");
  return tx("Zustellstatus nicht verfügbar (Callback nicht eingerichtet)");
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
          : { ok: res.provider_errors === 0, text: tx("{0} Zustellstatus aktualisiert{1}.", res.checked, res.provider_errors ? tx(", Anbieter nicht erreichbar") : "") },
      );
      queryClient.invalidateQueries({ queryKey: ["admin-phone-verification-challenges"] });
    },
    onError: (err) => setMessage({ ok: false, text: errorText(err, tx("Prüfung fehlgeschlagen.")) }),
  });
  const h = health.data;

  return (
    <AdminCard>
      <h2 className="text-base font-semibold text-[var(--admin-text-primary)]">{tx("Anbieter-Status")}</h2>
      <ul className="mt-3 space-y-2 text-sm text-[var(--admin-text-primary)]" data-testid="verification-provider">
        <li className="flex flex-wrap items-center gap-2" data-testid="verification-active-channels">
          {tx("Aktiver Kanal: {0}", <strong>{data.available_channels.length ? data.available_channels.map((c) => (c === "telegram" ? "Telegram" : "SMS")).join(", ") : tx("keiner")}</strong>)}
          {!data.available_channels.includes("sms") && <span className="text-xs text-[var(--admin-text-muted)]">{tx("SMS wird derzeit nicht verwendet und nicht angeboten.")}</span>}
        </li>
        <li className="flex flex-wrap items-center gap-2">
          {tx("SMS-Anbieter: {0}", <strong data-testid="verification-sms-provider">{providerLabel(data.provider.sms_provider)}</strong>)}
          <Badge ok={data.provider.sms_configured} yes="konfiguriert" no={tx("nicht konfiguriert")} />
          {data.provider.sms_provider && (
            <span className="text-xs text-[var(--admin-text-muted)]" data-testid="verification-delivery-capability">
              {deliveryLabel(data.provider.sms_delivery_reports)}
            </span>
          )}
        </li>
        <li className="flex flex-wrap items-center gap-2">
          {tx("Telegram-Bot: {0}", <strong>{data.provider.telegram_bot_username ? `@${data.provider.telegram_bot_username}` : "—"}</strong>)}
          <Badge ok={data.provider.telegram_configured} yes="konfiguriert" no={tx("nicht konfiguriert")} />
        </li>
        <li className="flex flex-wrap items-center gap-2">
          {tx("Aktive Kanäle: {0}", <strong>{data.available_channels.length ? data.available_channels.join(", ") : tx("keine")}</strong>)}
        </li>
      </ul>

      <div className="mt-4 flex flex-wrap items-center gap-3">
        <AdminButton variant="secondary" onClick={() => (enabled ? health.refetch() : setEnabled(true))} disabled={health.isFetching} data-testid="verification-health-check">
          {health.isFetching ? tx("Wird geprüft…") : tx("Anbieter jetzt prüfen")}
        </AdminButton>
        <AdminButton
          variant="secondary"
          onClick={() => delivery.mutate()}
          disabled={delivery.isPending || !data.provider.sms_configured || (data.provider.sms_delivery_reports ?? "query") !== "query"}
          data-testid="verification-delivery-refresh"
        >
          {tx("SMS-Zustellung aktualisieren")}
        </AdminButton>
        <Message message={message} />
      </div>
      <p className="mt-2 text-xs text-[var(--admin-text-muted)]">{tx("Die Prüfung sendet keine SMS und keine Telegram-Nachricht und ändert keinen Webhook.")}</p>

      {health.isError && <p className="mt-3 text-sm text-[var(--admin-danger)]">{tx("Die Prüfung ist fehlgeschlagen.")}</p>}
      {h && (
        <ul className="mt-3 space-y-2 text-sm text-[var(--admin-text-primary)]" data-testid="verification-health">
          <li className="flex flex-wrap items-center gap-2">
            {tx("SMS:")}{" "}<Badge ok={h.sms.ok} yes={h.sms.credentials_checked === false ? "bereit" : "erreichbar"} no={h.sms.error ?? tx("Fehler")} />
            {h.sms.balance !== null && h.sms.balance !== undefined && <span className="text-xs text-[var(--admin-text-muted)]">{tx("Guthaben: {0}", String(h.sms.balance))}</span>}
          </li>
          {h.sms.credentials_checked === false && (
            <li className="space-y-1 text-xs text-[var(--admin-text-muted)]" data-testid="verification-sms-readiness">
              <div className="flex flex-wrap items-center gap-2">
                <Badge ok={Boolean(h.sms.credentials_configured)} yes={tx("Zugangsdaten gesetzt")} no={tx("Zugangsdaten fehlen")} />
                <Badge ok={Boolean(h.sms.originator_configured)} yes={tx("Absender (Originator) gesetzt")} no={tx("Absender fehlt / ungültig")} />
                {h.sms.template_id_configured && <span>{tx("Template-ID gesetzt")}</span>}
              </div>
              <div>{tx("Nur die Konfiguration wurde geprüft: der Anbieter bietet keine Prüfung der Zugangsdaten ohne Versand. Der erste echte Versand ist der Nachweis.")}</div>
            </li>
          )}
          <li className="text-xs text-[var(--admin-text-muted)]" data-testid="verification-sms-activity">
            {tx("Letzte akzeptierte SMS: {0} · Letzter Anbieterfehler: {1} · {2}", h.sms.last_accepted_at ? fmt(h.sms.last_accepted_at) : "—", h.sms.last_error ? `${h.sms.last_error} (${fmt(h.sms.last_error_at ?? null)})` : "—", deliveryLabel(h.sms.delivery_reports))}
          </li>
          <li className="flex flex-wrap items-center gap-2">
            Telegram: <Badge ok={h.telegram.ok} yes={tx("Bot erreichbar")} no={h.telegram.error ?? tx("Fehler")} />
            <Badge ok={h.telegram.webhook_set && h.telegram.webhook_path_ok} yes={tx("Webhook gesetzt")} no={h.telegram.webhook_set ? tx("Webhook-Pfad falsch") : tx("Webhook fehlt")} />
            {h.telegram.pending_updates !== null && <span className="text-xs text-[var(--admin-text-muted)]">{tx("offene Updates: {0}", h.telegram.pending_updates)}</span>}
            {h.telegram.last_error && <span className="text-xs text-[var(--admin-danger)]">{h.telegram.last_error}</span>}
          </li>
          <li className="text-xs text-[var(--admin-text-muted)]">{tx("Geprüft: {0}", fmt(h.checked_at))}</li>
        </ul>
      )}
      <p className="mt-3 text-xs text-[var(--admin-text-muted)]">{tx("Zugangsdaten stehen nur in den Server-Umgebungsvariablen (siehe docs/VIZU_PHONE_VERIFICATION.md).")}</p>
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
      setMessage({ ok: true, text: tx("Gespeichert (im Audit-Log protokolliert).") });
    },
    onError: (err) => setMessage({ ok: false, text: errorText(err, tx("Speichern fehlgeschlagen.")) }),
  });
  const set = (patch: Partial<VerificationAdminSettings>) => setValues((prev) => ({ ...prev, ...patch }));

  return (
    <AdminCard>
      <h2 className="text-base font-semibold text-[var(--admin-text-primary)]">{tx("Einstellungen")}</h2>
      <p className="mt-1 text-xs text-[var(--admin-text-muted)]">
        {tx("Nur Super-Admins können ändern. Ein Kanal ist nutzbar, wenn er hier aktiviert UND auf dem Server konfiguriert ist (siehe Anbieter-Status). Die Pflicht zur Bestätigung selbst ist ein Server-Schalter (PHONE_VERIFICATION_REQUIRED) und hier nicht abschaltbar.")}
      </p>
      <div className="mt-4 grid gap-4 sm:grid-cols-2">
        <label className="flex cursor-pointer items-center gap-3 text-sm text-[var(--admin-text-primary)]">
          <AdminCheckbox checked={values.telegram_enabled} onCheckedChange={(v) => set({ telegram_enabled: v })} aria-label={tx("Telegram-Bestätigung aktiv")} />
          <span data-testid="verification-telegram-enabled">{tx("Telegram-Bestätigung aktiv")}</span>
        </label>
        <label className="flex cursor-pointer items-center gap-3 text-sm text-[var(--admin-text-primary)]">
          <AdminCheckbox checked={values.sms_enabled} onCheckedChange={(v) => set({ sms_enabled: v })} aria-label={tx("SMS-Bestätigung aktiv")} />
          <span data-testid="verification-sms-enabled">{tx("SMS-Bestätigung aktiv")}</span>
        </label>
        <div>
          <label htmlFor="pv-default" className="text-xs font-medium text-[var(--admin-text-secondary)]">{tx("Standardkanal")}</label>
          <AdminSelect id="pv-default" value={values.default_channel} onChange={(e) => set({ default_channel: e.target.value as "telegram" | "sms" })} className="mt-1">
            <option value="sms">{tx("SMS")}</option>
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
      {!valid && <p className="mt-2 text-xs text-[var(--admin-danger)]">{tx("Bitte Werte im angegebenen Bereich eingeben.")}</p>}

      <p className="mt-5 text-xs font-medium text-[var(--admin-text-secondary)]">{tx("Bestätigte Nummer erforderlich für (Vorbereitung, noch an keinen Vorgang angeschlossen)")}</p>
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
          {tx("Speichern")}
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
      setMessage({ ok: true, text: tx("Nummer {0} als bestätigt markiert (Audit-Log).", res.phone_masked) });
      setReason("");
      setOpen(false);
      queryClient.invalidateQueries({ queryKey: OVERVIEW_KEY });
      queryClient.invalidateQueries({ queryKey: USERS_KEY });
      queryClient.invalidateQueries({ queryKey: OVERRIDES_KEY });
      queryClient.invalidateQueries({ queryKey: ["admin-phone-verification-audit"] });
    },
    onError: (err) => setMessage({ ok: false, text: errorText(err, tx("Fehlgeschlagen.")) }),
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
          <Badge ok={user.verified} yes={tx("bestätigt")} no="offen" />
          {user.verified && <span className="ml-2 text-xs text-[var(--admin-text-muted)]">{user.method} · {fmt(user.verified_at)}</span>}
        </td>
        <td className="text-right">
          {!user.verified && (
            <AdminButton variant="secondary" onClick={() => setOpen((v) => !v)} data-testid="verification-user-override-open">
              {tx("Manuell bestätigen")}
            </AdminButton>
          )}
        </td>
      </tr>
      {(open || message) && (
        <tr>
          <td colSpan={5} className="pb-3">
            {open && (
              <div className="flex flex-wrap items-center gap-2">
                <AdminInput placeholder={tx("Grund (mind. 10 Zeichen, wird protokolliert)")} aria-label={tx("Grund")} value={reason} onChange={(e) => setReason(e.target.value)} className="min-w-[16rem] flex-1" data-testid="override-reason" />
                <AdminButton disabled={reason.trim().length < 10 || run.isPending} onClick={() => run.mutate()} data-testid="override-submit">
                  {tx("Bestätigen")}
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
      <h2 className="text-base font-semibold text-[var(--admin-text-primary)]">{tx("Konten")}</h2>
      <p className="mt-1 text-xs text-[var(--admin-text-muted)]">{tx("Nummern sind maskiert. Eine manuelle Bestätigung braucht einen Grund und wird unveränderlich protokolliert (nur Super-Admin).")}</p>
      <form
        className="mt-3 flex flex-wrap items-center gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          setPage(0);
          setQuery(q.trim());
        }}
      >
        <AdminSelect
          aria-label={tx("Filter")}
          value={status}
          onChange={(e) => {
            setStatus(e.target.value as VerificationUserFilter);
            setPage(0);
          }}
          data-testid="verification-users-filter"
        >
          <option value="unverified">{tx("Nicht bestätigt")}</option>
          <option value="no_phone">{tx("Ohne Telefonnummer")}</option>
          <option value="verified">{tx("Bestätigt")}</option>
          <option value="all">{tx("Alle")}</option>
        </AdminSelect>
        <AdminInput placeholder={tx("Name, Benutzername oder Ziffern der Nummer")} aria-label={tx("Suche")} value={q} onChange={(e) => setQ(e.target.value)} className="min-w-[14rem] flex-1" data-testid="verification-users-search" />
        <AdminButton type="submit" variant="secondary">{tx("Suchen")}</AdminButton>
      </form>
      {users.isError && <p className="mt-2 text-sm text-[var(--admin-text-muted)]">{tx("Nur für Super-Admins sichtbar.")}</p>}
      <div className="mt-3 overflow-x-auto">
        <table className="w-full min-w-[640px] text-left text-sm text-[var(--admin-text-primary)]" data-testid="verification-users">
          <thead className="text-xs text-[var(--admin-text-muted)]">
            <tr><th className="py-1 pr-3 font-medium">{tx("Konto")}</th><th className="pr-3 font-medium">{tx("Rolle")}</th><th className="pr-3 font-medium">{tx("Nummer")}</th><th className="pr-3 font-medium">{tx("Status")}</th><th /></tr>
          </thead>
          <tbody>
            {(users.data?.items ?? []).map((u) => (
              <UserRow key={u.id} user={u} />
            ))}
          </tbody>
        </table>
      </div>
      <div className="mt-3 flex items-center justify-between text-xs text-[var(--admin-text-muted)]">
        <span data-testid="verification-users-total">{tx("{0} Konten", total)}</span>
        <span className="flex gap-2">
          <AdminButton variant="secondary" disabled={page === 0} onClick={() => setPage((p) => Math.max(0, p - 1))}>{tx("Zurück")}</AdminButton>
          <AdminButton variant="secondary" disabled={(page + 1) * PAGE_SIZE >= total} onClick={() => setPage((p) => p + 1)}>{tx("Weiter")}</AdminButton>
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
          <h2 className="text-base font-semibold text-[var(--admin-text-primary)]">{tx("Letzte Bestätigungsversuche (Nummern maskiert)")}</h2>
          <label className="flex cursor-pointer items-center gap-2 text-xs text-[var(--admin-text-secondary)]">
            <AdminCheckbox checked={problems} onCheckedChange={setProblems} aria-label={tx("Nur Probleme")} />
            <span>{tx("Nur Probleme (fehlgeschlagen, Sendefehler, abgelaufen)")}</span>
          </label>
        </div>
        {challenges.isError && <p className="mt-2 text-sm text-[var(--admin-text-muted)]">{tx("Nur für Super-Admins sichtbar.")}</p>}
        <div className="mt-3 overflow-x-auto">
          <table className="w-full min-w-[720px] text-left text-sm text-[var(--admin-text-primary)]" data-testid="verification-challenges">
            <thead className="text-xs text-[var(--admin-text-muted)]">
              <tr>
                <th className="py-1 pr-3 font-medium">{tx("Zeit")}</th><th className="pr-3 font-medium">{tx("Kanal")}</th><th className="pr-3 font-medium">{tx("Nummer")}</th>
                <th className="pr-3 font-medium">{tx("Status")}</th><th className="pr-3 font-medium">{tx("Zustellung")}</th><th className="pr-3 font-medium">{tx("Versuche")}</th><th className="font-medium">{tx("Grund")}</th>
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
        <h2 className="text-base font-semibold text-[var(--admin-text-primary)]">{tx("Manuelle Bestätigungen (unveränderlich)")}</h2>
        {overrides.isError && <p className="mt-2 text-sm text-[var(--admin-text-muted)]">{tx("Nur für Super-Admins sichtbar.")}</p>}
        <div className="mt-3 overflow-x-auto">
          <table className="w-full min-w-[640px] text-left text-sm text-[var(--admin-text-primary)]" data-testid="verification-overrides">
            <thead className="text-xs text-[var(--admin-text-muted)]">
              <tr><th className="py-1 pr-3 font-medium">{tx("Zeit")}</th><th className="pr-3 font-medium">{tx("Nummer")}</th><th className="pr-3 font-medium">{tx("Admin")}</th><th className="font-medium">{tx("Grund")}</th></tr>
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
        <h2 className="text-base font-semibold text-[var(--admin-text-primary)]">{tx("Audit-Protokoll")}</h2>
        {audit.isError && <p className="mt-2 text-sm text-[var(--admin-text-muted)]">{tx("Nur für Super-Admins sichtbar.")}</p>}
        <div className="mt-3 overflow-x-auto">
          <table className="w-full min-w-[640px] text-left text-sm text-[var(--admin-text-primary)]" data-testid="verification-audit">
            <thead className="text-xs text-[var(--admin-text-muted)]">
              <tr><th className="py-1 pr-3 font-medium">{tx("Zeit")}</th><th className="pr-3 font-medium">{tx("Aktion")}</th><th className="font-medium">{tx("Details")}</th></tr>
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
        title={tx("Authentication · Verifizierung")}
        description={tx("Telefonnummern per Telegram-Kontakt oder SMS-Code bestätigen: Zahlen, Anbieter-Status, Einstellungen, Konten und Audit. Es werden nie Codes, Tokens, Zugangsdaten oder vollständige Nummern angezeigt.")}
      />
      {isLoading && (
        <div className="flex justify-center py-20">
          <div className="h-8 w-8 animate-spin rounded-full border-[3px] border-white/10 border-t-[var(--admin-primary)]" />
        </div>
      )}
      {isError && (
        <AdminCard>
          <p className="text-sm text-[var(--admin-danger)]">{tx("Die Übersicht konnte nicht geladen werden.")}</p>
          <AdminButton className="mt-3" variant="secondary" onClick={() => refetch()}>{tx("Erneut versuchen")}</AdminButton>
        </AdminCard>
      )}
      {data && (
        <div className="space-y-6">
          <AdminCard>
            <p className="flex flex-wrap items-center gap-2 text-sm text-[var(--admin-text-primary)]" data-testid="verification-enforcement">
              {tx("Pflicht-Bestätigung für alle Konten:")}
              <Badge ok={data.enforcement_enabled} yes="aktiv" no="aus (Server-Schalter)" />
            </p>
            {data.enforcement_enabled && data.available_channels.length === 0 && (
              <p className="mt-2 text-sm text-[var(--admin-danger)]" role="alert" data-testid="verification-lockout-warning">
                {tx("Achtung: Die Pflicht ist aktiv, aber kein Kanal ist nutzbar. Niemand kann sich bestätigen. Zugangsdaten konfigurieren oder die Pflicht serverseitig ausschalten.")}
              </p>
            )}
          </AdminCard>

          <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-5">
            <Stat label={tx("Konten gesamt")} value={data.users_total} testId="stat-users-total" />
            <Stat label={tx("Noch nicht bestätigt")} value={data.users_unverified} testId="stat-users-unverified" />
            <Stat label={tx("Ohne Telefonnummer")} value={data.users_without_phone} testId="stat-users-no-phone" />
            <Stat label={tx("Bestätigte Nummern")} value={data.verified_total} testId="stat-verified-total" />
            <Stat label={tx("davon Telegram")} value={data.verified_telegram} testId="stat-verified-telegram" />
            <Stat label={tx("davon SMS")} value={data.verified_sms} testId="stat-verified-sms" />
            <Stat label={tx("davon manuell (Override)")} value={data.verified_override} testId="stat-verified-override" />
            <Stat label={tx("Offen (wartet)")} value={data.pending} testId="stat-pending" />
            <Stat label={tx("Fehlgeschlagen ({0} T.)", data.period_days)} value={data.failed_challenges} testId="stat-failed" />
            <Stat label={tx("Falsche Eingaben ({0} T.)", data.period_days)} value={data.wrong_attempts} testId="stat-wrong-attempts" />
            <Stat label={tx("SMS-Sendefehler ({0} T.)", data.period_days)} value={data.sms_send_failures} testId="stat-sms-failures" />
            <Stat label={tx("Rate-Limit-Treffer (24 Std.)")} value={data.rate_limit_events_24h} testId="stat-rate-limited" />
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
