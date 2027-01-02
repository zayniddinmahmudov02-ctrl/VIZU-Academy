"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, ChevronLeft, ChevronRight, X } from "lucide-react";

import { AdminButton, AdminCard, AdminInput, AdminPageHeader, AdminSelect } from "@/components/admin/admin-ui";
import { useCurrentUser } from "@/features/auth/hooks/use-current-user";
import {
  addWord, getMatchDetail, getOverview, getSettings, getSuspicious, listMatches, listPlayers, listReports, listWords, patchWord, resolveReport, saveSettings,
  type AdminMatchRow, type AdminSetting, type AdminWord,
} from "@/features/admin/services/checkers-admin-service";
import { apiErrorMessage } from "@/features/admin/services/lesson-skills-admin-service";
import CheckersBoard from "@/features/games/checkers/components/checkers-board";
import { MoveList } from "@/features/games/checkers/components/checkers-parts";
import { cn } from "@/lib/utils";

import "@/features/games/games.css";
import { tx } from "@/lib/i18n/tx";

const TABS = [
  { key: "overview", get label() { return tx("Übersicht"); } },
  { key: "matches", get label() { return tx("Partien"); } },
  { key: "players", get label() { return tx("Spieler"); } },
  { key: "suspicious", get label() { return tx("Auffälligkeiten"); } },
  { key: "reports", get label() { return tx("Meldungen"); } },
  { key: "words", get label() { return tx("Wort-Karten"); } },
  { key: "settings", get label() { return tx("Einstellungen"); } },
] as const;

type Tab = (typeof TABS)[number]["key"];

const th = "py-1.5 pr-3 text-left text-xs font-semibold text-[var(--admin-text-muted)]";
const td = "py-1.5 pr-3 align-top text-sm text-[var(--admin-text-primary)]";
const muted = "text-sm text-[var(--admin-text-secondary)]";
const fmt = (iso: string | null) => (iso ? new Date(iso).toLocaleString("de-DE", { dateStyle: "short", timeStyle: "short" }) : "–");

/** Game Management → Shashka (online draughts): live and finished games, players, suspicious results, reports, motivation cards, clock / Elo settings. */
export default function CheckersAdmin() {
  const [tab, setTab] = useState<Tab>("overview");
  return (
    <div data-testid="admin-checkers">
      <AdminPageHeader title={tx("Game Management · Shashka")} description={tx("Shashka (Online-Dame 8×8, auch gegen Bot; frühere 10×10-Partien bleiben sichtbar): Partien, Spieler, Auffälligkeiten, Meldungen, Wort-Karten und Spiel-Einstellungen.")} />
      <div className="mb-5 flex gap-1 overflow-x-auto rounded-xl bg-[var(--admin-card)] p-1 ring-1 ring-[var(--admin-border)]" role="tablist">
        {TABS.map((t) => (
          <button key={t.key} type="button" role="tab" aria-selected={tab === t.key} onClick={() => setTab(t.key)} data-testid={`admin-checkers-tab-${t.key}`}
                  className={cn("shrink-0 rounded-lg px-4 py-2 text-sm font-semibold transition", tab === t.key ? "bg-[var(--admin-primary)] text-white" : "text-[var(--admin-text-secondary)] hover:bg-[var(--admin-hover)]")}>
            {t.label}
          </button>
        ))}
      </div>
      {tab === "overview" && <Overview />}
      {tab === "matches" && <Matches />}
      {tab === "players" && <Players />}
      {tab === "suspicious" && <Suspicious />}
      {tab === "reports" && <Reports />}
      {tab === "words" && <Words />}
      {tab === "settings" && <Settings />}
    </div>
  );
}

function Loading({ q }: { q: { isLoading: boolean; isError: boolean } }) {
  if (q.isLoading) return <AdminCard><p className={muted}>{tx("Lädt…")}</p></AdminCard>;
  if (q.isError) return <AdminCard><p className="text-sm text-[var(--admin-danger)]">{tx("Konnte nicht geladen werden.")}</p></AdminCard>;
  return null;
}

function Overview() {
  const q = useQuery({ queryKey: ["admin-checkers-overview"], queryFn: getOverview, refetchInterval: 15_000 });
  const d = q.data;
  if (!d) return <Loading q={q} />;
  const cards: [string, number | string][] = [
    [tx("Laufende Partien"), d.active], [tx("Offene Räume"), d.waiting_rooms], [tx("Warteschlange"), d.queue], [tx("Heute gestartet"), d.started_today], [tx("Heute beendet"), d.finished_today],
    [tx("Gewertete Partien"), d.rated_total], [tx("Spieler (mit Spiel)"), d.players], [tx("Aktiv (7 Tage)"), d.active_players_7d], [tx("Ø Halbzüge"), d.avg_plies.toFixed(1)], [tx("Offene Meldungen"), d.open_reports],
  ];
  const max = Math.max(1, ...d.per_day.map((x) => x.matches));
  return (
    <div className="space-y-5" data-testid="admin-checkers-overview">
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
        {cards.map(([label, v]) => (
          <AdminCard key={label}><p className="text-2xl font-bold text-[var(--admin-text-primary)]">{v}</p><p className="text-xs text-[var(--admin-text-secondary)]">{label}</p></AdminCard>
        ))}
      </div>
      <div className="grid gap-5 lg:grid-cols-2">
        <AdminCard>
          <h2 className="mb-3 text-sm font-bold text-[var(--admin-text-primary)]">{tx("Partien pro Tag (14 Tage)")}</h2>
          {d.per_day.length === 0 ? <p className={muted}>{tx("Noch keine Partien.")}</p> : (
            <ul className="space-y-1">
              {d.per_day.map((x) => (
                <li key={x.day} className="flex items-center gap-2 text-xs text-[var(--admin-text-primary)]">
                  <span className="w-20 shrink-0 text-[var(--admin-text-secondary)]">{x.day}</span>
                  <span className="h-2 rounded bg-[var(--admin-primary)]" style={{ width: `${(x.matches / max) * 100}%`, minWidth: 4 }} />
                  <b>{x.matches}</b>
                </li>
              ))}
            </ul>
          )}
        </AdminCard>
        <AdminCard>
          <h2 className="mb-3 text-sm font-bold text-[var(--admin-text-primary)]">{tx("Endgründe (30 Tage)")}</h2>
          {Object.keys(d.reasons).length === 0 ? <p className={muted}>{tx("Noch keine beendeten Partien.")}</p> : (
            <ul className="space-y-1 text-sm text-[var(--admin-text-primary)]">
              {Object.entries(d.reasons).map(([k, n]) => <li key={k} className="flex justify-between"><span>{k}</span><b>{n}</b></li>)}
            </ul>
          )}
        </AdminCard>
      </div>
    </div>
  );
}

function MatchTable({ rows, onOpen }: { rows: AdminMatchRow[]; onOpen: (id: string) => void }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[640px]" data-testid="admin-checkers-matches">
        <thead><tr><th className={th}>{tx("Start")}</th><th className={th}>{tx("Weiß")}</th><th className={th}>{tx("Schwarz")}</th><th className={th}>{tx("Modus")}</th><th className={th}>{tx("Status")}</th><th className={th}>{tx("Halbzüge")}</th><th className={th}>{tx("Ergebnis")}</th><th className={th}>{tx("Elo (W / S)")}</th></tr></thead>
        <tbody>
          {rows.map((m) => (
            <tr key={m.id} className="cursor-pointer border-t border-[var(--admin-border)] hover:bg-[var(--admin-hover)]" onClick={() => onOpen(m.id)} data-testid="admin-checkers-match-row">
              <td className={td}>{fmt(m.created_at)}</td><td className={td}>{m.white}</td><td className={td}>{m.black ?? "–"}</td>
              <td className={td}>{m.rated ? tx("gewertet") : m.mode === "rated" ? tx("ungewertet") : tx("Freunde")}</td><td className={td}>{m.status}</td><td className={td}>{m.ply}</td>
              <td className={td}>{m.result ?? "–"}{m.reason ? ` · ${m.reason}` : ""}</td>
              <td className={td}>{m.white_rating[0] ?? "–"}→{m.white_rating[1] ?? "–"} / {m.black_rating[0] ?? "–"}→{m.black_rating[1] ?? "–"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Matches() {
  const [status, setStatus] = useState("");
  const [mode, setMode] = useState("");
  const [q, setQ] = useState("");
  const [page, setPage] = useState(1);
  const [open, setOpen] = useState<string | null>(null);
  const query = useQuery({ queryKey: ["admin-checkers-matches", status, mode, q, page], queryFn: () => listMatches({ status: status || undefined, mode: mode || undefined, q: q || undefined, page }) });
  const pages = query.data ? Math.max(1, Math.ceil(query.data.total / query.data.page_size)) : 1;
  if (open) return <MatchDetail id={open} onBack={() => setOpen(null)} />;
  return (
    <AdminCard>
      <div className="mb-4 grid gap-3 sm:grid-cols-4">
        <AdminSelect value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }} aria-label={tx("Status")} data-testid="admin-checkers-filter-status">
          <option value="">{tx("Alle Status")}</option><option value="active">{tx("Laufend")}</option><option value="finished">{tx("Beendet")}</option><option value="cancelled">{tx("Abgebrochen")}</option><option value="waiting">{tx("Wartend")}</option>
        </AdminSelect>
        <AdminSelect value={mode} onChange={(e) => { setMode(e.target.value); setPage(1); }} aria-label={tx("Modus")}>
          <option value="">{tx("Alle Modi")}</option><option value="rated">{tx("Schnelles Spiel (gewertet)")}</option><option value="friendly">{tx("Freundesraum")}</option>
        </AdminSelect>
        <AdminInput value={q} onChange={(e) => { setQ(e.target.value); setPage(1); }} placeholder={tx("Spieler suchen (Name / Benutzername)")} aria-label={tx("Suche")} className="sm:col-span-2" data-testid="admin-checkers-search" />
      </div>
      {query.data ? (
        <>
          {query.data.items.length === 0 ? <p className={muted}>{tx("Keine Partien gefunden.")}</p> : <MatchTable rows={query.data.items} onOpen={setOpen} />}
          <Pager page={page} pages={pages} total={query.data.total} onPage={setPage} />
        </>
      ) : <Loading q={query} />}
    </AdminCard>
  );
}

function Pager({ page, pages, total, onPage }: { page: number; pages: number; total: number; onPage: (p: number) => void }) {
  return (
    <div className="mt-4 flex items-center justify-between text-sm text-[var(--admin-text-secondary)]">
      <span>{tx("{0} Einträge", total)}</span>
      <span className="flex items-center gap-2">
        <AdminButton variant="secondary" size="sm" disabled={page <= 1} onClick={() => onPage(page - 1)} aria-label={tx("Zurück")}><ChevronLeft size={14} /></AdminButton>
        {page}/{pages}
        <AdminButton variant="secondary" size="sm" disabled={page >= pages} onClick={() => onPage(page + 1)} aria-label={tx("Weiter")}><ChevronRight size={14} /></AdminButton>
      </span>
    </div>
  );
}

function MatchDetail({ id, onBack }: { id: string; onBack: () => void }) {
  const q = useQuery({ queryKey: ["admin-checkers-match", id], queryFn: () => getMatchDetail(id) });
  const [step, setStep] = useState<number | null>(null);
  const d = q.data;
  if (!d) return <Loading q={q} />;
  const at = step ?? d.moves.length;
  const last = at > 0 ? d.moves[at - 1] : null;
  return (
    <div className="space-y-4" data-testid="admin-checkers-match-detail">
      <AdminButton variant="secondary" size="sm" onClick={onBack}><ChevronLeft size={14} />{" "}{tx("Zurück zur Liste")}</AdminButton>
      <div className="grid gap-5 lg:grid-cols-[minmax(0,28rem)_1fr]">
        <div>
          <CheckersBoard board={d.boards[at]} ply={at} myColor="w" legal={[]} lastMove={last ? { path: last.path, captured: last.captured } : null} interactive={false} busy={false} onMove={() => undefined} label={tx("Partie")} />
          <div className="mt-3 flex items-center justify-center gap-2">
            <AdminButton variant="secondary" size="sm" disabled={at === 0} onClick={() => setStep(Math.max(0, at - 1))}><ChevronLeft size={14} /></AdminButton>
            <span className={muted}>{at} / {d.moves.length}</span>
            <AdminButton variant="secondary" size="sm" disabled={at >= d.moves.length} onClick={() => setStep(Math.min(d.moves.length, at + 1))}><ChevronRight size={14} /></AdminButton>
          </div>
        </div>
        <AdminCard>
          <h2 className="text-sm font-bold text-[var(--admin-text-primary)]">{tx("{0} (Weiß) – {1} (Schwarz)", d.white, d.black ?? "?")}</h2>
          <p className={muted}>{d.status} · {d.rated ? tx("gewertet") : tx("ohne Wertung")} · {d.result ?? "–"}{d.reason ? ` (${d.reason})` : ""} · {fmt(d.created_at)}</p>
          <div className="mt-3 rounded-xl bg-[#101d35] p-3 text-white"><MoveList moves={d.moves.slice(0, at)} /></div>
          {d.reports.length > 0 && (
            <div className="mt-3">
              <h3 className="text-sm font-bold text-[var(--admin-text-primary)]">{tx("Meldungen")}</h3>
              <ul className="mt-1 space-y-1 text-sm text-[var(--admin-text-primary)]">{d.reports.map((r) => <li key={r.id}>{r.reason} · {r.status}{r.note ? ` – ${r.note}` : ""}</li>)}</ul>
            </div>
          )}
        </AdminCard>
      </div>
    </div>
  );
}

function Players() {
  const [q, setQ] = useState("");
  const [page, setPage] = useState(1);
  const query = useQuery({ queryKey: ["admin-checkers-players", q, page], queryFn: () => listPlayers({ q: q || undefined, page }) });
  const pages = query.data ? Math.max(1, Math.ceil(query.data.total / query.data.page_size)) : 1;
  return (
    <AdminCard>
      <AdminInput value={q} onChange={(e) => { setQ(e.target.value); setPage(1); }} placeholder={tx("Spieler suchen")} aria-label={tx("Suche")} className="mb-4 max-w-sm" data-testid="admin-checkers-player-search" />
      {query.data ? (
        <>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[560px]" data-testid="admin-checkers-players">
              <thead><tr><th className={th}>{tx("Spieler")}</th><th className={th}>{tx("Elo")}</th><th className={th}>{tx("Höchstwert")}</th><th className={th}>{tx("Rang")}</th><th className={th}>{tx("Spiele")}</th><th className={th}>S / N / R</th><th className={th} /></tr></thead>
              <tbody>
                {query.data.items.map((p) => (
                  <tr key={p.username} className="border-t border-[var(--admin-border)]">
                    <td className={td}>{p.name}<span className="block text-xs text-[var(--admin-text-muted)]">{p.username}</span></td><td className={td}><b>{p.rating}</b></td><td className={td}>{p.peak}</td>
                    <td className={td}>{p.rank}</td><td className={td}>{p.games}</td><td className={td}>{p.wins} / {p.losses} / {p.draws}</td><td className={td}>{p.banned ? tx("gesperrt") : ""}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Pager page={page} pages={pages} total={query.data.total} onPage={setPage} />
        </>
      ) : <Loading q={query} />}
    </AdminCard>
  );
}

function Suspicious() {
  const q = useQuery({ queryKey: ["admin-checkers-suspicious"], queryFn: getSuspicious });
  const d = q.data;
  if (!d) return <Loading q={q} />;
  return (
    <div className="space-y-5" data-testid="admin-checkers-suspicious">
      <AdminCard>
        <h2 className="mb-3 text-sm font-bold text-[var(--admin-text-primary)]">{tx("Sehr kurze gewertete Partien (< 14 Halbzüge, 7 Tage)")}</h2>
        {d.short_rated.length === 0 ? <p className={muted}>{tx("Keine.")}</p> : <MatchTable rows={d.short_rated} onOpen={() => undefined} />}
      </AdminCard>
      <AdminCard>
        <h2 className="mb-3 text-sm font-bold text-[var(--admin-text-primary)]">{tx("Gleiche Paarung ≥ 4 gewertete Partien (7 Tage)")}</h2>
        {d.repeated_pairs.length === 0 ? <p className={muted}>{tx("Keine.")}</p> : (
          <ul className="space-y-1 text-sm text-[var(--admin-text-primary)]">{d.repeated_pairs.map((p) => <li key={`${p.a}-${p.b}`}>{p.a} ↔ {p.b}: <b>{p.games}</b></li>)}</ul>
        )}
      </AdminCard>
      <AdminCard>
        <h2 className="mb-3 text-sm font-bold text-[var(--admin-text-primary)]">{tx("System-Ereignisse (große Elo-Änderung, Tageslimit, blockierte Doppelwertung, ungültige Züge)")}</h2>
        {d.events.length === 0 ? <p className={muted}>{tx("Keine.")}</p> : (
          <ul className="space-y-1 text-xs text-[var(--admin-text-primary)]">{d.events.map((e, i) => <li key={i}><b>{e.action}</b> · {fmt(e.at)} · <span className="text-[var(--admin-text-secondary)]">{JSON.stringify(e.details)}</span></li>)}</ul>
        )}
      </AdminCard>
    </div>
  );
}

function Reports() {
  const qc = useQueryClient();
  const [status, setStatus] = useState("open");
  const q = useQuery({ queryKey: ["admin-checkers-reports", status], queryFn: () => listReports(status || undefined) });
  const act = useMutation({
    mutationFn: ({ id, s }: { id: string; s: "resolved" | "dismissed" }) => resolveReport(id, s),
    onSuccess: () => { void qc.invalidateQueries({ queryKey: ["admin-checkers-reports"] }); void qc.invalidateQueries({ queryKey: ["admin-checkers-overview"] }); },
  });
  return (
    <AdminCard>
      <AdminSelect value={status} onChange={(e) => setStatus(e.target.value)} aria-label={tx("Status")} className="mb-4 max-w-xs">
        <option value="open">{tx("Offen")}</option><option value="resolved">{tx("Erledigt")}</option><option value="dismissed">{tx("Abgelehnt")}</option><option value="">{tx("Alle")}</option>
      </AdminSelect>
      {act.isError && <p className="mb-3 text-sm text-[var(--admin-danger)]">{apiErrorMessage(act.error, tx("Aktion fehlgeschlagen."))}</p>}
      {!q.data ? <Loading q={q} /> : q.data.length === 0 ? <p className={muted}>{tx("Keine Meldungen.")}</p> : (
        <ul className="space-y-3" data-testid="admin-checkers-reports">
          {q.data.map((r) => (
            <li key={r.id} className="rounded-xl p-3 ring-1 ring-[var(--admin-border)]">
              <p className="text-sm text-[var(--admin-text-primary)]">{tx("{0} · von {1} · {2} · {3}", <b>{r.reason}</b>, r.reporter, fmt(r.created_at), r.status)}</p>
              {r.note && <p className={muted}>{r.note}</p>}
              {r.status === "open" && (
                <div className="mt-2 flex gap-2">
                  <AdminButton size="sm" disabled={act.isPending} onClick={() => act.mutate({ id: r.id, s: "resolved" })}><Check size={13} />{" "}{tx("Erledigt")}</AdminButton>
                  <AdminButton size="sm" variant="secondary" disabled={act.isPending} onClick={() => act.mutate({ id: r.id, s: "dismissed" })}><X size={13} />{" "}{tx("Ablehnen")}</AdminButton>
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
    </AdminCard>
  );
}

const EMPTY: Omit<AdminWord, "id"> = { german: "", uzbek: "", sentence_de: null, sentence_uz: null, level: "A1", kind: "noun", is_active: true };

function Words() {
  const qc = useQueryClient();
  const [q, setQ] = useState("");
  const [form, setForm] = useState(EMPTY);
  const query = useQuery({ queryKey: ["admin-checkers-words", q], queryFn: () => listWords({ q: q || undefined }) });
  const refresh = () => qc.invalidateQueries({ queryKey: ["admin-checkers-words"] });
  const add = useMutation({ mutationFn: () => addWord(form), onSuccess: () => { setForm(EMPTY); void refresh(); } });
  const toggle = useMutation({ mutationFn: (w: AdminWord) => patchWord(w.id, { is_active: !w.is_active }), onSuccess: () => void refresh() });
  const err = add.error ?? toggle.error;
  return (
    <div className="space-y-5" data-testid="admin-checkers-words">
      <AdminCard>
        <h2 className="mb-3 text-sm font-bold text-[var(--admin-text-primary)]">{tx("Neue Wort-Karte (Deutsch – Usbekisch)")}</h2>
        <form className="grid gap-3 sm:grid-cols-5" onSubmit={(e) => { e.preventDefault(); add.mutate(); }}>
          <AdminInput value={form.german} onChange={(e) => setForm({ ...form, german: e.target.value })} placeholder={tx("Deutsch")} aria-label={tx("Deutsch")} maxLength={80} data-testid="admin-checkers-word-de" />
          <AdminInput value={form.uzbek} onChange={(e) => setForm({ ...form, uzbek: e.target.value })} placeholder={tx("Usbekisch")} aria-label={tx("Usbekisch")} maxLength={200} data-testid="admin-checkers-word-uz" />
          <AdminSelect value={form.level} onChange={(e) => setForm({ ...form, level: e.target.value as AdminWord["level"] })} aria-label={tx("Level")}>
            {["A1", "A2", "B1", "B2", "C1"].map((l) => <option key={l}>{l}</option>)}
          </AdminSelect>
          <AdminSelect value={form.kind} onChange={(e) => setForm({ ...form, kind: e.target.value as AdminWord["kind"] })} aria-label={tx("Art")}>
            {["noun", "verb", "adjective", "phrase", "adverb"].map((l) => <option key={l}>{l}</option>)}
          </AdminSelect>
          <AdminButton type="submit" disabled={add.isPending || !form.german.trim() || !form.uzbek.trim()} data-testid="admin-checkers-word-add">{tx("Hinzufügen")}</AdminButton>
        </form>
        {err && <p className="mt-2 text-sm text-[var(--admin-danger)]" role="alert">{apiErrorMessage(err, tx("Speichern fehlgeschlagen."))}</p>}
      </AdminCard>
      <AdminCard>
        <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
          <AdminInput value={q} onChange={(e) => setQ(e.target.value)} placeholder={tx("Suchen")} aria-label={tx("Suche")} className="max-w-xs" />
          {query.data && <p className={muted}>{tx("{0} aktiv von {1}", query.data.active, query.data.total)}</p>}
        </div>
        {!query.data ? <Loading q={query} /> : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[520px]">
              <thead><tr><th className={th}>{tx("Deutsch")}</th><th className={th}>{tx("Usbekisch")}</th><th className={th}>{tx("Level")}</th><th className={th}>{tx("Art")}</th><th className={th}>{tx("Aktiv")}</th></tr></thead>
              <tbody>
                {query.data.items.map((w) => (
                  <tr key={w.id} className={cn("border-t border-[var(--admin-border)]", !w.is_active && "opacity-55")}>
                    <td className={td}><b>{w.german}</b></td><td className={td}>{w.uzbek}</td><td className={td}>{w.level}</td><td className={td}>{w.kind}</td>
                    <td className={td}><AdminButton size="sm" variant={w.is_active ? "secondary" : "primary"} disabled={toggle.isPending} onClick={() => toggle.mutate(w)}>{w.is_active ? tx("Deaktivieren") : tx("Aktivieren")}</AdminButton></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </AdminCard>
    </div>
  );
}

function Settings() {
  const { user } = useCurrentUser();
  const isSuper = user?.role === "SUPER_ADMIN";
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["admin-checkers-settings"], queryFn: getSettings });
  const [draft, setDraft] = useState<Record<string, number>>({});
  const save = useMutation({
    mutationFn: () => saveSettings(draft),
    onSuccess: (items) => { qc.setQueryData(["admin-checkers-settings"], items); setDraft({}); },
  });
  if (!q.data) return <Loading q={q} />;
  const value = (s: AdminSetting) => draft[s.key] ?? s.value;
  return (
    <AdminCard>
      <h2 className="text-sm font-bold text-[var(--admin-text-primary)]">{tx("Spiel-Einstellungen")}</h2>
      <p className={cn(muted, "mb-4")}>{isSuper ? tx("Änderungen gelten für neue Partien (laufende Partien behalten ihre Uhr).") : tx("Nur der Super Admin darf diese Werte ändern.")}</p>
      <div className="space-y-3" data-testid="admin-checkers-settings">
        {q.data.map((s) => (
          <div key={s.key} className="grid items-center gap-2 sm:grid-cols-[1fr_9rem_9rem]">
            <div><p className="text-sm font-semibold text-[var(--admin-text-primary)]">{s.key}</p><p className="text-xs text-[var(--admin-text-secondary)]">{s.description}</p></div>
            <AdminInput type="number" min={s.min} max={s.max} value={value(s)} disabled={!isSuper} aria-label={s.key} data-testid={`admin-checkers-setting-${s.key}`}
                        onChange={(e) => setDraft({ ...draft, [s.key]: Number(e.target.value) })} />
            <p className="text-xs text-[var(--admin-text-muted)]">{tx("{0}–{1} · Standard {2}", s.min, s.max, s.default)}</p>
          </div>
        ))}
      </div>
      {save.isError && <p className="mt-3 text-sm text-[var(--admin-danger)]" role="alert">{apiErrorMessage(save.error, tx("Speichern fehlgeschlagen."))}</p>}
      {isSuper && <AdminButton className="mt-4" disabled={save.isPending || Object.keys(draft).length === 0} onClick={() => save.mutate()} data-testid="admin-checkers-settings-save">{tx("Speichern")}</AdminButton>}
    </AdminCard>
  );
}
