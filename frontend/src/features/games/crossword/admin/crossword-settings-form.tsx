"use client";

import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";

import { AdminButton, AdminCard, AdminCheckbox, AdminInput, AdminSelect } from "@/components/admin/admin-ui";
import { cwErrorMessage, saveSettings, type AdminOverview, type AdminSetting, type SettingValue } from "@/features/admin/services/crossword-admin-service";

/** German label + short help for every setting key of the game. */
export const SETTING_TEXT: Record<string, [string, string]> = {
  title: ["Spielname", "Überschrift der Karte (1–60 Zeichen)."],
  subtitle: ["Untertitel", "Kurzer Text unter dem Titel."],
  enabled: ["Spiel sichtbar", "Aus: Karte, Städte und Hub-Karte sind für Lernende nicht erreichbar."],
  unlock_mode: ["Freischaltung", "sequential = eine Stadt öffnet nach der vorherigen; open = alle veröffentlichten Städte sind offen."],
  points_letter: ["Punkte pro Buchstabe", "Nur für selbst gelöste Buchstaben (Tipp-Buchstaben zählen nicht)."],
  points_word: ["Punkte pro Wort", "Zusatzpunkte für jedes fertige Wort."],
  points_complete: ["Punkte für das Rätsel", "Bonus für das gelöste Kreuzworträtsel."],
  hint_penalty: ["Tipp-Abzug", "Punkte, die ein Tipp kostet."],
  max_hints: ["Tipps pro Versuch", "0 = keine Tipps."],
  sfx_volume: ["Lautstärke Soundeffekte (%)", "Gilt für alle Lernenden."],
  music_volume: ["Lautstärke Musik (%)", "Hintergrundmusik."],
  music_loop: ["Musik wiederholen", "Die Liste beginnt nach dem Ende von vorn."],
  music_mode: ["Wiedergabe", "single = Standard-Titel; order = Reihenfolge; random = zufällig."],
  music_continue: ["Musik zwischen Städten weiterlaufen lassen", "Aus: Jede Stadt startet ihre Musik neu."],
  max_audio_mb: ["Maximale Dateigröße (MB)", "Gilt für Musik und Wort-Aussprache."],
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
      setMsg({ ok: true, text: "Gespeichert." });
      void qc.invalidateQueries({ queryKey: ["admin-crossword"] });
      void qc.invalidateQueries({ queryKey: ["crossword-home"] });
    },
    onError: (e) => setMsg({ ok: false, text: cwErrorMessage(e, "Speichern fehlgeschlagen (nur Super-Admins dürfen Einstellungen ändern).") }),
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
                  <span className="text-sm text-[var(--admin-text-secondary)]">{v ? "Ja" : "Nein"}</span>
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
        <AdminButton onClick={() => save.mutate()} disabled={changed.length === 0 || save.isPending} data-testid={`${testid}-save`}>Speichern</AdminButton>
        {changed.length > 0 && <AdminButton variant="ghost" onClick={() => { setDraft({}); setMsg(null); }}>Zurücksetzen</AdminButton>}
        {msg && <span className={msg.ok ? "text-sm text-emerald-500" : "text-sm text-[var(--admin-danger)]"} role="status" data-testid={`${testid}-msg`}>{msg.text}</span>}
      </div>
    </AdminCard>
  );
}
