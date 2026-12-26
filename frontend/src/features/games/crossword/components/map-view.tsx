"use client";

import { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, Check, Lock, MapPin, Star, Trophy } from "lucide-react";

import { GlassPanel } from "@/features/battle/components/battle-ui";
import SoundControls from "@/features/games/crossword/components/sound-controls";
import { useCrosswordSound } from "@/features/games/crossword/hooks/use-crossword-sound";
import cities from "@/features/games/crossword/lib/map-cities.json";
import citiesFr from "@/features/games/crossword/lib/map-cities-fr.json";
import { getHome, type PartSummary, type RoomCard } from "@/features/games/crossword/services/crossword-service";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

import "@/features/games/crossword/crossword.css";

type Spot = { x: number; y: number };
type SpotMap = Record<string, Spot | string[]>;
/** Pin positions (percent of the map picture) per part: part 1 = Deutschland, part 2 = Frankreich. */
const SPOT_MAPS: Record<number, SpotMap> = { 1: cities as unknown as SpotMap, 2: citiesFr as unknown as SpotMap };
const spotIn = (part: number, slug: string): Spot | null => {
  const s = (SPOT_MAPS[part] ?? SPOT_MAPS[1])[slug];
  return s && !Array.isArray(s) ? s : null;
};

/** "Deutschland Reise" + "Frankreich Reise": the illustrated map of the chosen part with its ten cities (locked / open / current / completed), the player's progress and the room list. */
export default function MapView() {
  const { t } = useTranslation();
  const home = useQuery({ queryKey: ["crossword-home"], queryFn: getHome, staleTime: 15_000, retry: 1 });
  const data = home.data;
  const sound = useCrosswordSound(data?.music, data?.settings.sfx_volume ?? 70);
  const [picked, setPicked] = useState<number | null>(null);
  const [partPick, setPartPick] = useState<number | null>(null);

  if (home.isLoading) return <p className="py-16 text-center text-white/70" data-testid="cw-loading">{t("games.loading")}</p>;
  if (home.isError || !data) {
    return (
      <GlassPanel strong className="mx-auto max-w-md space-y-3 p-6 text-center" data-testid="cw-error">
        <p className="font-bold">{t("games.loadError")}</p>
        <button type="button" onClick={() => void home.refetch()} className="bt-btn-start h-11 rounded-xl px-5 text-sm font-black uppercase">{t("games.retry")}</button>
      </GlassPanel>
    );
  }
  if (!data.enabled) {
    return <GlassPanel strong className="mx-auto max-w-md p-6 text-center font-bold" data-testid="cw-disabled">{t("games.cwErr_GAME_DISABLED")}</GlassPanel>;
  }

  const { settings } = data;
  // the journeys (parts): an older API answer without `parts` is one journey made of all rooms
  const parts: PartSummary[] = data.parts?.length ? data.parts : [{ ...data.summary, part: 1, country: "Deutschland", level: "A1", words_per_room: 6, map: "map" }];
  const activePart = parts.find((p) => p.part === partPick) ?? parts.find((p) => p.rooms_completed < p.rooms_total) ?? parts[parts.length - 1];
  const part = activePart.part;
  const summary = activePart;
  const rooms = data.rooms.filter((r) => r.part === part);
  const selected = rooms.find((r) => r.number === (picked ?? summary.current_room ?? rooms[0]?.number)) ?? null;
  const placed = rooms.filter((r) => spotIn(part, r.slug));
  const stateLabel = (r: RoomCard) => t(`games.cwState_${r.state}`);
  const subtitle = part === 1 ? settings.subtitle : t(`games.cwSubtitle_${part}`) || settings.subtitle;

  return (
    <div className="mx-auto max-w-5xl space-y-5" data-testid="cw-map-page">
      <div className="flex flex-wrap items-start gap-3">
        <div className="min-w-0 flex-1">
          <h1 className="bt-display text-3xl sm:text-5xl" data-testid="cw-title">{settings.title}</h1>
          <p className="mt-1 max-w-xl text-sm text-white/75 sm:text-base" data-testid="cw-subtitle">{subtitle}</p>
        </div>
        <SoundControls prefs={sound.prefs} onToggleSfx={sound.toggleSfx} onToggleMusic={sound.toggleMusic} musicAvailable={(data.music?.tracks.length ?? 0) > 0} />
      </div>

      {parts.length > 1 && (
        <div role="tablist" aria-label={t("games.cwPartTabs")} className="grid grid-cols-2 gap-2" data-testid="cw-part-tabs">
          {parts.map((p) => (
            <button key={p.part} type="button" role="tab" aria-selected={p.part === part} data-testid={`cw-part-tab-${p.part}`}
                    onClick={() => { setPartPick(p.part); setPicked(null); sound.play("click"); }}
                    className={cn("min-w-0 rounded-2xl px-3 py-2.5 text-left ring-1 transition-colors",
                      p.part === part ? "bg-[var(--bt-gold)]/15 ring-[var(--bt-gold)]/60" : "bg-white/5 ring-white/10 hover:bg-white/10")}>
              <span className="block text-[10px] font-black uppercase tracking-[0.16em] text-[var(--bt-gold)]">{t("games.cwPart", { n: p.part })} · {p.level}</span>
              <span className="block truncate text-base font-black sm:text-lg">{t(`games.cwCountry_${p.country}`)}</span>
              <span className="block truncate text-[11px] font-bold text-white/65">{p.rooms_completed}/{p.rooms_total} · {t("games.cwLevelWords", { level: p.level, n: p.words_per_room })}</span>
            </button>
          ))}
        </div>
      )}

      <GlassPanel strong className="grid grid-cols-2 gap-2 p-3 sm:grid-cols-4 sm:p-4" data-testid="cw-progress">
        <Fact label={t("games.cwRoomsDone")} value={`${summary.rooms_completed}/${summary.rooms_total}`} testid="cw-p-rooms" />
        <Fact label={t("games.cwCurrentRoom")} value={summary.current_room ? (rooms.find((r) => r.number === summary.current_room)?.city ?? "–") : "–"} testid="cw-p-current" />
        <Fact label={t("games.cwTotalScore")} value={String(summary.total_score)} testid="cw-p-total" />
        <Fact label={t("games.cwBestRoomScore")} value={String(summary.best_score)} testid="cw-p-best" />
        <div className="col-span-2 sm:col-span-4">
          <div className="mb-1 flex justify-between text-[11px] font-bold text-white/70"><span>{t("games.cwJourney")}</span><span data-testid="cw-p-percent">{summary.completion_percent}%</span></div>
          <div className="h-2.5 overflow-hidden rounded-full bg-white/10" role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={summary.completion_percent} aria-label={t("games.cwJourney")}>
            <div className="h-full rounded-full bg-[var(--bt-gold)] transition-[width] duration-500" style={{ width: `${summary.completion_percent}%` }} />
          </div>
        </div>
      </GlassPanel>

      <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_minmax(0,22rem)] lg:items-start">
        <div className="cw-map" data-testid="cw-map" data-part={part} key={part}>
          {/* eslint-disable-next-line @next/next/no-img-element -- static illustrated SVG, decoration only */}
          <img src={`/crossword/scenes/${/^[a-z-]+$/.test(activePart.map) ? activePart.map : "map"}.svg`} alt="" className="cw-map-img" fetchPriority="high" decoding="async" />
          <svg className="cw-route" viewBox="0 0 100 125" preserveAspectRatio="none" aria-hidden="true">
            {/* only the journey so far: solid green between completed cities, one dashed leg to the city that is open next (the room order zigzags across Germany) */}
            {placed.slice(0, -1).map((r, i) => {
              const next = placed[i + 1];
              const travelled = r.state === "completed" && next.state !== "locked";
              if (!travelled) return null;
              const a = spotIn(part, r.slug)!;
              const b = spotIn(part, next.slug)!;
              const reached = next.state === "completed";
              return <line key={r.slug} x1={a.x} y1={a.y * 1.25} x2={b.x} y2={b.y * 1.25} stroke={reached ? "#1f9d55" : "#f2a900"} strokeOpacity={0.95}
                           strokeWidth="3" strokeDasharray={reached ? undefined : "6 6"} strokeLinecap="round" vectorEffect="non-scaling-stroke" data-testid={`cw-leg-${r.number}`} />;
            })}
          </svg>
          {placed.map((r) => {
            const spot = spotIn(part, r.slug)!;
            return (
              <button key={r.slug} type="button" className="cw-pin" data-state={r.state} data-testid={`cw-pin-${r.number}`} aria-pressed={selected?.number === r.number}
                      aria-label={`${r.index}. ${r.city} — ${stateLabel(r)}`}
                      style={{ left: `${spot.x}%`, top: `${spot.y}%` }}
                      onClick={() => {
                        setPicked(r.number);
                        sound.play(r.state === "locked" ? "wrong" : "select");
                      }}>
                {r.state === "locked" ? <Lock size={16} aria-hidden="true" /> : r.state === "completed" ? <Check size={18} aria-hidden="true" /> : r.index}
                <span className="cw-pin-label hidden sm:block">{r.city}</span>
              </button>
            );
          })}
        </div>

        {selected && (
          <GlassPanel strong className="space-y-3 p-4 lg:sticky lg:top-24" data-testid="cw-selected" data-state={selected.state}>
            {selected.background && selected.state !== "locked" && (
              // eslint-disable-next-line @next/next/no-img-element -- decoration
              <img src={selected.background} alt="" loading="lazy" decoding="async" width={1600} height={900} className="aspect-video w-full rounded-xl object-cover" />
            )}
            <p className="text-xs font-black uppercase tracking-[0.18em] text-[var(--bt-gold)]">{t("games.cwRoomNo", { n: selected.index, total: selected.part_total })} · {stateLabel(selected)}</p>
            <h2 className="text-2xl font-black leading-tight" data-testid="cw-selected-city">{selected.city}</h2>
            <p className="text-sm text-white/75">{selected.title}{selected.theme ? ` · ${selected.theme}` : ""}</p>
            {selected.completions > 0 && <p className="flex items-center gap-1 text-sm font-bold text-emerald-300"><Trophy size={14} aria-hidden="true" /> {t("games.cwBestLine", { n: selected.best_score })}</p>}
            {selected.state === "locked" ? (
              <p className="rounded-xl bg-white/5 p-3 text-sm font-bold text-white/85" data-testid="cw-lock-note">
                <Lock size={14} className="mr-1 inline text-[var(--bt-gold)]" aria-hidden="true" />
                {selected.unlock_after ? t("games.cwUnlockAfter", { city: selected.unlock_after.city }) : t("games.cwLockedBody")}
              </p>
            ) : (
              <Link href={`/spiele/kreuzwortraetsel/${selected.number}`} prefetch={false} data-testid="cw-enter" onClick={() => sound.play("click")}
                    className="bt-btn-start inline-flex h-12 w-full items-center justify-center gap-2 rounded-2xl text-base font-black uppercase tracking-wider">
                {selected.state === "completed" ? t("games.cwOpenAgain") : t("games.cwEnter")} <ArrowRight size={18} aria-hidden="true" />
              </Link>
            )}
          </GlassPanel>
        )}
      </div>

      <section aria-label={t("games.cwRoomList")}>
        <h2 className="mb-2 text-xs font-black uppercase tracking-wider text-white/70">{t("games.cwRoomList")}</h2>
        <ol className="grid gap-2 sm:grid-cols-2" data-testid="cw-room-list">
          {rooms.map((r) => (
            <li key={r.number}>
              <button type="button" onClick={() => setPicked(r.number)} data-testid={`cw-list-${r.number}`} data-state={r.state}
                      className={cn("flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left ring-1 transition-colors",
                        selected?.number === r.number ? "bg-[var(--bt-gold)]/15 ring-[var(--bt-gold)]/50" : "bg-white/5 ring-white/10 hover:bg-white/10", r.state === "locked" && "opacity-70")}>
                <span className={cn("grid h-9 w-9 shrink-0 place-items-center rounded-full text-sm font-black",
                  r.state === "completed" ? "bt-on-color bg-emerald-500" : r.state === "current" ? "bg-[var(--bt-gold)] text-[#1c1300]" : r.state === "locked" ? "bt-on-color bg-slate-600" : "bt-on-color bg-blue-500")}>
                  {r.state === "locked" ? <Lock size={14} aria-hidden="true" /> : r.state === "completed" ? <Check size={16} aria-hidden="true" /> : r.index}
                </span>
                <span className="min-w-0 flex-1">
                  <span className="block truncate font-bold">{r.city}</span>
                  <span className="block truncate text-xs text-white/65">{stateLabel(r)}{r.completions > 0 ? ` · ${r.best_score}` : ""}</span>
                </span>
                {r.state === "current" && <MapPin size={16} className="shrink-0 text-[var(--bt-gold)]" aria-hidden="true" />}
                {r.state === "completed" && <Star size={16} className="shrink-0 fill-[var(--bt-gold)] text-[var(--bt-gold)]" aria-hidden="true" />}
              </button>
            </li>
          ))}
        </ol>
      </section>
    </div>
  );
}

function Fact({ label, value, testid }: { label: string; value: string; testid: string }) {
  return (
    <div className="rounded-xl bg-white/5 px-3 py-2">
      <div className="text-[10px] font-bold uppercase tracking-wide text-white/55">{label}</div>
      <div className="truncate text-lg font-black" data-testid={testid}>{value}</div>
    </div>
  );
}
