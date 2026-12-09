"use client";

import { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, RefreshCw } from "lucide-react";

import { AdminButton, AdminCard, AdminCheckbox, AdminInput, AdminPageHeader } from "@/components/admin/admin-ui";
import {
  getPublicStatisticsAdmin,
  refreshPublicStatistics,
  updatePublicStatisticsSettings,
  type PublicStatisticsAdmin,
} from "@/features/admin/services/public-statistics-service";
import { apiErrorMessage } from "@/features/admin/services/lesson-skills-admin-service";

const KEY = ["admin-public-statistics"];

function fmtDateTime(value: string | null | undefined): string {
  return value ? new Date(value).toLocaleString("de-DE") : "—";
}

function Editor({ data }: { data: PublicStatisticsAdmin }) {
  const queryClient = useQueryClient();
  const [period, setPeriod] = useState(String(data.settings.activity_period_days));
  const [optional, setOptional] = useState<Record<string, boolean>>(data.settings.optional);
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null);
  const [low, high] = data.period_range;
  const periodNumber = Number(period);
  const periodValid = Number.isInteger(periodNumber) && periodNumber >= low && periodNumber <= high;
  const changed =
    periodNumber !== data.settings.activity_period_days ||
    data.optional_keys.some((key) => optional[key] !== data.settings.optional[key]);

  const save = useMutation({
    mutationFn: () => updatePublicStatisticsSettings({ activity_period_days: periodNumber, optional }),
    onSuccess: (fresh) => {
      queryClient.setQueryData(KEY, fresh);
      setMessage({ ok: true, text: "Gespeichert (im Audit-Log protokolliert)." });
    },
    onError: (err) => setMessage({ ok: false, text: apiErrorMessage(err, "Speichern fehlgeschlagen.") }),
  });
  const refresh = useMutation({
    mutationFn: refreshPublicStatistics,
    onSuccess: (fresh) => {
      queryClient.setQueryData(KEY, fresh);
      setMessage({ ok: true, text: "Zahlen neu berechnet." });
    },
    onError: (err) => setMessage({ ok: false, text: apiErrorMessage(err, "Aktualisieren fehlgeschlagen.") }),
  });

  return (
    <AdminCard>
      <h2 className="text-base font-semibold text-[var(--admin-text-primary)]">Einstellungen</h2>
      <p className="mt-1 text-xs text-[var(--admin-text-muted)]">
        Es gibt nur diese Stellschrauben. Zahlen selbst lassen sich nicht eintragen oder überschreiben; jede Änderung wird im Audit-Log festgehalten.
      </p>

      <div className="mt-4 max-w-xs">
        <label htmlFor="period" className="text-xs font-medium text-[var(--admin-text-secondary)]">
          Aktivitätszeitraum für „Faol o&apos;quvchilar“ (Tage, {low}–{high})
        </label>
        <AdminInput id="period" data-testid="stats-period" inputMode="numeric" value={period} onChange={(e) => setPeriod(e.target.value)} className="mt-1" />
        {!periodValid && <p className="mt-1 text-xs text-[var(--admin-danger)]">Bitte eine ganze Zahl von {low} bis {high} eingeben.</p>}
      </div>

      <p className="mt-5 text-xs font-medium text-[var(--admin-text-secondary)]">Optionale Zusatzwerte („Qo&apos;shimcha natijalar“)</p>
      <ul className="mt-2 grid gap-2 sm:grid-cols-2">
        {data.optional_keys.map((key) => (
          <li key={key}>
            <label className="flex cursor-pointer items-center gap-3 rounded-lg px-1 py-1 text-sm text-[var(--admin-text-primary)]">
              <AdminCheckbox
                checked={optional[key] ?? false}
                onCheckedChange={(checked) => setOptional((prev) => ({ ...prev, [key]: checked }))}
                aria-label={data.definitions[key]?.label ?? key}
              />
              <span data-testid={`stats-optional-${key}`}>{data.definitions[key]?.label ?? key}</span>
            </label>
          </li>
        ))}
      </ul>

      <div className="mt-5 flex flex-wrap items-center gap-3">
        <AdminButton data-testid="stats-save" disabled={!periodValid || !changed || save.isPending} onClick={() => save.mutate()}>
          Speichern
        </AdminButton>
        <AdminButton data-testid="stats-refresh" variant="secondary" disabled={refresh.isPending} onClick={() => refresh.mutate()}>
          <RefreshCw size={15} className={refresh.isPending ? "animate-spin" : ""} />
          Cache jetzt aktualisieren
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

export default function PublicStatisticsPage() {
  const { data, isLoading, isError, refetch } = useQuery({ queryKey: KEY, queryFn: getPublicStatisticsAdmin });

  return (
    <div>
      <AdminPageHeader
        title="Public Statistics"
        description="Zahlen der Seite „VIZU Academy natijalari“ (Informationen): exakte Berechnung, letzte Aktualisierung und Einstellungen."
        action={
          <Link href="/admin/analytics" className="inline-flex items-center gap-1.5 text-sm text-[var(--admin-text-secondary)] hover:text-[var(--admin-text-primary)]">
            <ArrowLeft size={15} /> Analytics
          </Link>
        }
      />

      {isLoading && (
        <div className="flex justify-center py-20">
          <div className="h-8 w-8 animate-spin rounded-full border-[3px] border-white/10 border-t-[var(--admin-primary)]" />
        </div>
      )}
      {isError && (
        <AdminCard>
          <p className="text-sm text-[var(--admin-danger)]">Die Statistik konnte nicht geladen werden.</p>
          <AdminButton className="mt-3" variant="secondary" onClick={() => refetch()}>
            Erneut versuchen
          </AdminButton>
        </AdminCard>
      )}

      {data && (
        <div className="space-y-6">
          <AdminCard>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-base font-semibold text-[var(--admin-text-primary)]">Aktueller Stand</h2>
              <p className="text-xs text-[var(--admin-text-muted)]" data-testid="stats-last-refresh">
                Letzte Berechnung: {fmtDateTime(data.last_refresh)} · Cache-Dauer: {Math.round(data.cache_seconds / 60)} Min.
              </p>
            </div>
            {data.snapshot ? (
              <dl className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                {[...data.headline_keys, ...data.optional_keys].map((key) => {
                  const value = data.snapshot?.[key];
                  return (
                    <div key={key} className="rounded-xl bg-white/5 p-3 ring-1 ring-[var(--admin-border)]" data-testid={`stats-value-${key}`}>
                      <dt className="text-xs text-[var(--admin-text-muted)]">{data.definitions[key]?.label ?? key}</dt>
                      <dd className="mt-1 text-xl font-bold text-[var(--admin-text-primary)]">
                        {typeof value === "number" ? value.toLocaleString("de-DE") : "aus"}
                      </dd>
                    </div>
                  );
                })}
              </dl>
            ) : (
              <p className="mt-3 text-sm text-[var(--admin-text-muted)]">Noch keine Berechnung gespeichert — sie entsteht beim nächsten Aufruf der Seite oder mit „Cache jetzt aktualisieren“.</p>
            )}
            {data.snapshot && (
              <p className="mt-3 text-xs text-[var(--admin-text-muted)]">
                Zertifikate nach Kategorie:{" "}
                {Object.entries(data.snapshot.certificates_by_category).map(([name, count]) => `${name}: ${count}`).join(" · ")}
              </p>
            )}
          </AdminCard>

          <Editor key={`${data.settings.activity_period_days}-${JSON.stringify(data.settings.optional)}`} data={data} />

          <AdminCard>
            <h2 className="text-base font-semibold text-[var(--admin-text-primary)]">Definitionen und Datenquellen</h2>
            <ul className="mt-3 divide-y divide-[var(--admin-border)]">
              {[...data.headline_keys, ...data.optional_keys].map((key) => {
                const d = data.definitions[key];
                if (!d) return null;
                return (
                  <li key={key} className="py-3" data-testid={`stats-definition-${key}`}>
                    <p className="text-sm font-semibold text-[var(--admin-text-primary)]">{d.label}</p>
                    <p className="mt-1 text-sm text-[var(--admin-text-secondary)]">{d.rule}</p>
                    <p className="mt-1 text-xs text-[var(--admin-text-muted)]">Tabellen: {d.tables.join(", ")}</p>
                  </li>
                );
              })}
            </ul>
          </AdminCard>

          <AdminCard>
            <h2 className="text-base font-semibold text-[var(--admin-text-primary)]">Immer ausgeschlossen</h2>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-[var(--admin-text-secondary)]">
              {data.exclusions.map((text) => (
                <li key={text}>{text}</li>
              ))}
            </ul>
          </AdminCard>
        </div>
      )}
    </div>
  );
}
