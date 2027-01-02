"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";

import { AdminCard, AdminPageHeader } from "@/components/admin/admin-ui";
import { getOverview } from "@/features/admin/services/crossword-admin-service";
import AudioAdmin from "@/features/games/crossword/admin/crossword-audio-admin";
import RoomsAdmin from "@/features/games/crossword/admin/crossword-rooms-admin";
import SettingsForm from "@/features/games/crossword/admin/crossword-settings-form";
import { cn } from "@/lib/utils";
import { tx } from "@/lib/i18n/tx";

const TABS = [
  { key: "overview", get label() { return tx("Übersicht"); } },
  { key: "rooms", get label() { return tx("Städte & Wortschatz"); } },
  { key: "audio", get label() { return tx("Audio"); } },
  { key: "settings", get label() { return tx("Einstellungen"); } },
] as const;

type Tab = (typeof TABS)[number]["key"];
const muted = "text-sm text-[var(--admin-text-secondary)]";

/** Game Management → Kreuzworträtsel (Deutschland Reise): overview, cities with vocabulary and crossword preview / publishing, audio management, settings. */
export default function CrosswordAdmin() {
  const [tab, setTab] = useState<Tab>("overview");
  const overview = useQuery({ queryKey: ["admin-crossword", "overview"], queryFn: getOverview });
  const data = overview.data;

  return (
    <div data-testid="admin-crossword">
      <AdminPageHeader title={tx("Game Management · Kreuzworträtsel")}
                       description={tx("Deutschland Reise: zehn Städte mit je sechs A1-Wörtern. Städte und Wörter bearbeiten, das Kreuzworträtsel prüfen, Entwürfe veröffentlichen, Hintergrundmusik verwalten und Punkte einstellen.")} />
      <div className="mb-5 flex gap-1 overflow-x-auto rounded-xl bg-[var(--admin-card)] p-1 ring-1 ring-[var(--admin-border)]" role="tablist">
        {TABS.map((t) => (
          <button key={t.key} type="button" role="tab" aria-selected={tab === t.key} onClick={() => setTab(t.key)} data-testid={`admin-crossword-tab-${t.key}`}
                  className={cn("shrink-0 rounded-lg px-4 py-2 text-sm font-semibold transition", tab === t.key ? "bg-[var(--admin-primary)] text-white" : "text-[var(--admin-text-secondary)] hover:bg-[var(--admin-hover)]")}>
            {t.label}
          </button>
        ))}
      </div>

      {overview.isLoading && <AdminCard><p className={muted}>{tx("Lädt…")}</p></AdminCard>}
      {overview.isError && <AdminCard><p className="text-sm text-[var(--admin-danger)]">{tx("Konnte nicht geladen werden.")}</p></AdminCard>}
      {data && tab === "overview" && (
        <div className="space-y-4" data-testid="admin-crossword-overview">
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            {([
              [tx("Städte"), tx("{0} / {1} veröffentlicht", data.rooms.filter((r) => r.status === "published").length, data.rooms.length)],
              [tx("Spielende"), String(data.players)],
              [tx("Abgeschlossene Städte"), String(data.room_completions)],
              [tx("Musiktitel"), String(data.tracks)],
            ] as const).map(([k, v]) => (
              <AdminCard key={k}><p className="text-xs text-[var(--admin-text-muted)]">{k}</p><p className="text-xl font-bold text-[var(--admin-text-primary)]">{v}</p></AdminCard>
            ))}
          </div>
          <AdminCard>
            <h2 className="mb-3 text-base font-semibold text-[var(--admin-text-primary)]">{tx("Städte")}</h2>
            <div className="overflow-x-auto">
              <table className="w-full text-left" data-testid="admin-crossword-table">
                <thead><tr className="text-xs font-semibold text-[var(--admin-text-muted)]"><th className="py-1.5 pr-3">{tx("Nr.")}</th><th className="pr-3">{tx("Stadt")}</th><th className="pr-3">{tx("Status")}</th><th className="pr-3">{tx("Wörter")}</th><th>{tx("Prüfung")}</th></tr></thead>
                <tbody>
                  {data.rooms.map((r) => (
                    <tr key={r.id} className="border-t border-[var(--admin-border)] text-sm text-[var(--admin-text-primary)]">
                      <td className="py-1.5 pr-3">{r.number}</td><td className="pr-3 font-medium">{r.city}{r.part > 1 ? <span className="ml-1.5 text-xs font-normal text-[var(--admin-text-muted)]">{tx("Teil {0}", r.part)}</span> : null}</td>
                      <td className="pr-3">{r.status === "published" ? (r.is_enabled ? tx("Veröffentlicht") : tx("Veröffentlicht (aus)")) : tx("Entwurf")}</td>
                      <td className="pr-3">{r.words_active}/{r.words_needed}</td>
                      <td className={r.errors.length ? "text-[var(--admin-danger)]" : "text-emerald-500"}>{r.errors.length ? tx("{0} Problem(e)", r.errors.length) : "OK"}{r.warnings.length ? " " + tx("· {0} Hinweis(e)", r.warnings.length) : ""}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </AdminCard>
        </div>
      )}
      {data && tab === "rooms" && <RoomsAdmin overview={data} />}
      {data && tab === "audio" && <AudioAdmin settings={data.settings} />}
      {data && tab === "settings" && (
        <SettingsForm settings={data.settings} keys={["title", "subtitle", "enabled", "unlock_mode", "points_letter", "points_word", "points_complete", "hint_penalty", "max_hints"]} testid="cw-general-settings" />
      )}
    </div>
  );
}
