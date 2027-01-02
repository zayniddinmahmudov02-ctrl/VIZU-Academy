"use client";

import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";

import { AdminButton, AdminCard, AdminCheckbox, AdminInput, AdminSelect } from "@/components/admin/admin-ui";
import { cwErrorMessage, saveSettings, type AdminOverview, type AdminSetting, type SettingValue } from "@/features/admin/services/crossword-admin-service";
import { tx } from "@/lib/i18n/tx";

/** German label + short help for every setting key of the game. */
export const SETTING_TEXT: Record<string, [string, string]> = {
  get title(): [string, string] { return [tx("Spielname"), tx("Überschrift der Karte (1–60 Zeichen).")]; },
  get subtitle(): [string, string] { return [tx("Untertitel"), tx("Kurzer Text unter dem Titel.")]; },
  get enabled(): [string, string] { return [tx("Spiel sichtbar"), tx("Aus: Karte, Städte und Hub-Karte sind für Lernende nicht erreichbar.")]; },
  get unlock_mode(): [string, string] { return [tx("Freischaltung"), tx("sequential = eine Stadt öffnet nach der vorherigen; open = alle veröffentlichten Städte sind offen.")]; },
  get points_letter(): [string, string] { return [tx("Punkte pro Buchstabe"), tx("Nur für selbst gelöste Buchstaben (Tipp-Buchstaben zählen nicht).")]; },
  get points_word(): [string, string] { return [tx("Punkte pro Wort"), tx("Zusatzpunkte für jedes fertige Wort.")]; },
  get points_complete(): [string, string] { return [tx("Punkte für das Rätsel"), tx("Bonus für das gelöste Kreuzworträtsel.")]; },
  get hint_penalty(): [string, string] { return [tx("Tipp-Abzug"), tx("Punkte, die ein Tipp kostet.")]; },
  get max_hints(): [string, string] { return [tx("Tipps pro Versuch"), tx("0 = keine Tipps.")]; },
  get sfx_volume(): [string, string] { return [tx("Lautstärke Soundeffekte (%)"), tx("Gilt für alle Lernenden.")]; },
  get music_volume(): [string, string] { return [tx("Lautstärke Musik (%)"), tx("Hintergrundmusik.")]; },
  get music_loop(): [string, string] { return [tx("Musik wiederholen"), tx("Die Liste beginnt nach dem Ende von vorn.")]; },
  get music_mode(): [string, string] { return [tx("Wiedergabe"), tx("single = Standard-Titel; order = Reihenfolge; random = zufällig.")]; },
  get music_continue(): [string, string] { return [tx("Musik zwischen Städten weiterlaufen lassen"), tx("Aus: Jede Stadt startet ihre Musik neu.")]; },
  get max_audio_mb(): [string, string] { return [tx("Maximale Dateigröße (MB)"), tx("Gilt für Musik und Wort-Aussprache.")]; },
};

/** Edits the game's settings (only the given keys). Saving needs the Super-Admin role (the server decides). */
export default function SettingsForm({ settings, keys, testid }: { settings: AdminSetting[]; keys?: string[]; testid: string }) {
  const qc = useQueryClient();
  const shown = settings.filter((s) => !keys || keys.includes(s.key));
  const [draft, setDraft] = useState<Record<string, SettingValue>>({});
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const value = (s: AdminSetting) => (s.key in draft ? draft[s.key] : s.value);
  const changed = shown.filter((s) => s.key in draft && draft[s.key] !== s.value);

  const save = useMutation({
    onMutate: () => setMsg(null),
    mutationFn: () => saveSettings(Object.fromEntries(changed.map((s) => [s.key, draft[s.key]]))),
    onSuccess: (res) => {
      // show the saved values at once (the PUT returns them); the refetch below only confirms
      qc.setQueryData<AdminOverview>(["admin-crossword", "overview"], (old) => (old ? { ...old, settings: res.items } : old));
      setDraft({});
      setMsg({ ok: true, text: tx("Gespeichert.") });
      void qc.invalidateQueries({ queryKey: ["admin-crossword"] });
      void qc.invalidateQueries({ queryKey: ["crossword-home"] });
    },
    onError: (e) => setMsg({ ok: false, text: cwErrorMessage(e, tx("Speichern fehlgeschlagen (nur Super-Admins dürfen Einstellungen ändern).")) }),
  });

  return (
    <AdminCard>
      <div className="grid gap-4 sm:grid-cols-2" data-testid={testid}>
        {shown.map((s) => {
          const [label, help] = SETTING_TEXT[s.key] ?? [s.key, s.description];
          const v = value(s);
          return (
            <div key={s.key} className="space-y-1">
              <label className="block text-sm font-medium text-[var(--admin-text-primary)]" htmlFor={`cw-set-${s.key}`}>{label}</label>
              {s.kind === "bool" ? (
                <div className="flex h-10 items-center gap-2">
                  <AdminCheckbox checked={Boolean(v)} aria-label={label} onCheckedChange={(c) => setDraft((d) => ({ ...d, [s.key]: c }))} />
                  <span className="text-sm text-[var(--admin-text-secondary)]">{v ? tx("Ja") : tx("Nein")}</span>
                </div>
              ) : s.kind === "choice" ? (
                <AdminSelect id={`cw-set-${s.key}`} value={String(v)} onChange={(e) => setDraft((d) => ({ ...d, [s.key]: e.target.value }))} data-testid={`cw-set-${s.key}`}>
                  {(s.choices ?? []).map((c) => <option key={c} value={c}>{c}</option>)}
                </AdminSelect>
              ) : s.kind === "int" ? (
                <AdminInput id={`cw-set-${s.key}`} type="number" min={s.min} max={s.max} value={String(v)} data-testid={`cw-set-${s.key}`}
                            onChange={(e) => setDraft((d) => ({ ...d, [s.key]: e.target.value === "" ? 0 : Number(e.target.value) }))} />
              ) : (
                <AdminInput id={`cw-set-${s.key}`} value={String(v)} maxLength={s.max} data-testid={`cw-set-${s.key}`} onChange={(e) => setDraft((d) => ({ ...d, [s.key]: e.target.value }))} />
              )}
              <p className="text-xs text-[var(--admin-text-muted)]">{help}{s.kind === "int" ? ` (${s.min}–${s.max})` : ""}</p>
            </div>
          );
        })}
      </div>
      <div className="mt-4 flex flex-wrap items-center gap-3">
        <AdminButton onClick={() => save.mutate()} disabled={changed.length === 0 || save.isPending} data-testid={`${testid}-save`}>{tx("Speichern")}</AdminButton>
        {changed.length > 0 && <AdminButton variant="ghost" onClick={() => { setDraft({}); setMsg(null); }}>{tx("Zurücksetzen")}</AdminButton>}
        {msg && <span className={msg.ok ? "text-sm text-emerald-500" : "text-sm text-[var(--admin-danger)]"} role="status" data-testid={`${testid}-msg`}>{msg.text}</span>}
      </div>
    </AdminCard>
  );
}
