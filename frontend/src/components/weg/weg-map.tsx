"use client";

import { useEffect, useRef, useState, useSyncExternalStore } from "react";
import { useRouter } from "next/navigation";
import { useQueries, useQueryClient } from "@tanstack/react-query";

import { retryUnlessClientError } from "@/features/lms/errors";
import { lmsKeys } from "@/features/lms/hooks/use-lms";
import { getLmsLevel } from "@/features/lms/services/lms-service";
import type { LmsLevel, LmsLevelSummary } from "@/features/lms/types";
import { WEG_COLOR, layoutRoad, unitQuery, wegHref, type Point } from "@/features/lms/weg";
import { WEG_STARS, useWegStars } from "@/features/lms/weg-stars";
import { useTranslation } from "@/lib/i18n/use-translation";

import WegLevelPanel from "./weg-level-panel";

const ROAD = "M110 750 C400 790 700 710 1000 750 C1180 770 1180 500 1000 500 C700 460 500 540 200 500 C20 480 20 260 200 260 C450 220 700 300 960 260 C1040 250 1070 230 1060 205";
const RING = 2 * Math.PI * 52;

/** Phone layout (screen narrower than 768 px): a tall serpentine road, home at the bottom, Berlin at the top, no sideways scrolling. */
function verticalRoad(): string {
  const left = 70, right = 350, bottom = 1600, step = 130, rows = 11;
  let d = `M${left} ${bottom}`;
  for (let k = 0; k < rows; k++) {
    const y = bottom - k * step;
    const dir = k % 2 === 0 ? 1 : -1;
    const from = dir === 1 ? left : right;
    const to = dir === 1 ? right : left;
    d += ` C${from + dir * 90} ${y + 22} ${to - dir * 90} ${y - 22} ${to} ${y}`;
    if (k < rows - 1) d += ` C${to + dir * 62} ${y} ${to + dir * 62} ${y - step} ${to} ${y - step}`;
  }
  return d;
}
const ROAD_V = verticalRoad();
const PHONE_QUERY = "(max-width: 767px)";
const subscribePhone = (cb: () => void) => {
  const mq = window.matchMedia(PHONE_QUERY);
  mq.addEventListener("change", cb);
  return () => mq.removeEventListener("change", cb);
};
const isPhone = () => window.matchMedia(PHONE_QUERY).matches;

const STYLE = `
.weg-flow{fill:none;stroke:#8494c4;stroke-width:3;stroke-dasharray:10 14;animation:weg-flow 1.2s linear infinite}
.weg-spin{transform-box:fill-box;transform-origin:center;animation:weg-spin 14s linear infinite}
.weg-float{animation:weg-float 5s ease-in-out infinite}.weg-blink{animation:weg-blink 3s infinite}
.weg-wave{animation:weg-wave 3s ease-in-out infinite;transform-origin:left center}
.weg-pop{animation:weg-pop .35s ease}
.weg-lv .weg-core{transition:r .2s}.weg-lv:hover .weg-core,.weg-lv:focus-visible .weg-core{r:44}
.weg-dot circle{transition:r .15s}.weg-dot:hover circle,.weg-dot:focus-visible circle{r:13}
@keyframes weg-flow{to{stroke-dashoffset:-24}}@keyframes weg-spin{to{transform:rotate(360deg)}}@keyframes weg-float{50%{transform:translateY(-9px)}}
@keyframes weg-blink{50%{opacity:.35}}@keyframes weg-wave{50%{transform:skewY(-6deg)}}@keyframes weg-pop{from{opacity:0;transform:translateY(18px) scale(.97)}}
@media (prefers-reduced-motion:reduce){.weg-flow,.weg-spin,.weg-float,.weg-blink,.weg-wave,.weg-pop{animation:none!important}}
`;

interface Layout {
  start: Point;
  levels: Point[];
  dots: Point[][];
}

/** Where the marker that follows lesson `after` sits: beside the road, half way between that lesson's dot and the next one, pushed `off` px
 * to the side so it never covers a numbered dot; its label goes further out, away from the road. The closing marker (`final`) sits on the
 * other side of the last dot, clear of the next level's circle. */
function starPoint(dots: Point[], after: number, off: number, final: boolean): Point & { lx: number; ly: number } {
  const last = dots.length - 1;
  const i = final ? last : Math.min(Math.max(after - 1, 0), last);
  const a = dots[i];
  const b = i < last ? dots[i + 1] : { x: a.x + (a.x - (dots[i - 1]?.x ?? a.x - 1)), y: a.y + (a.y - (dots[i - 1]?.y ?? a.y)) };
  const dx = b.x - a.x, dy = b.y - a.y;
  const len = Math.hypot(dx, dy) || 1;
  const k = final ? 0 : i < last ? 0.5 : 0.7;
  const nx = (final ? 1 : -1) * (dy / len), ny = (final ? -1 : 1) * (dx / len); // unit normal, the "outer" side of the road (the other one for the closing marker)
  const x = a.x + dx * k + nx * off, y = a.y + dy * k + ny * off;
  return { x, y, lx: x + nx * 19, ly: y + ny * 19 + 3 };
}
const STAR_PATH = "M0 -13 3.8 -4.6 13 -4 5.9 2.2 8.2 11 0 6.3 -8.2 11 -5.9 2.2 -13 -4 -3.8 -4.6Z";

/** "/kurse?level=A1" (the buttons of the intro screen on "/") opens the map with that level's panel. */
function linkedPanel(levels: LmsLevelSummary[]): { level: string; lesson: number | null } | null {
  if (typeof window === "undefined") return null;
  const wanted = new URLSearchParams(window.location.search).get("level")?.toUpperCase();
  const found = levels.find((l) => l.level === wanted);
  return found ? { level: found.level, lesson: null } : null;
}

/** "Mein Weg nach Deutschland": the course map — a road from home (Uzbekistan) to the Brandenburger Tor with a "Start" circle, one numbered
 * dot per lesson and, after each level's lessons, that level's circle (A1 blue ... C1 violet). Every number (lessons per level, done) comes
 * from the server (`levels` = GET /lms/levels, the lesson cards = GET /lms/levels/{level}); a big or a small circle opens the level panel
 * ("Start" opens the first level). */
export default function WegMap({ levels }: { levels: LmsLevelSummary[] }) {
  const { t } = useTranslation();
  const vertical = useSyncExternalStore(subscribePhone, isPhone, () => false);
  const road = vertical ? ROAD_V : ROAD;
  const roadRef = useRef<SVGPathElement>(null);
  const [layout, setLayout] = useState<Layout | null>(null);
  const [open, setOpen] = useState<{ level: string; lesson: number | null } | null>(() => linkedPanel(levels));
  const router = useRouter();
  const queryClient = useQueryClient();
  const [going, setGoing] = useState<string | null>(null); // "A1-3": the lesson dot that is being opened
  const [starsOn] = useWegStars();

  // The lesson cards of a level are loaded for the levels the student has progress in (their dots show "done") and for the level that is
  // open in the panel — not all five at once: each is a full level overview on the server.
  const details = useQueries({
    queries: levels.map((l) => ({
      queryKey: lmsKeys.level(l.level),
      queryFn: () => getLmsLevel(l.level),
      retry: retryUnlessClientError,
      staleTime: 30_000,
      enabled: l.lessons_completed > 0 || open?.level === l.level,
    })),
  });
  const byLevel = new Map<string, LmsLevel | undefined>(levels.map((l, i) => [l.level, details[i]?.data]));
  /** One click on a lesson dot opens that lesson (/weg/[lessonId]); a closed lesson opens with its purchase sheet. The lesson cards of a level
   * the student has no progress in are loaded on the click (same query as the panel). Without a card ("soon") the panel opens instead. */
  const openLesson = async (level: string, n: number, hash = "") => {
    const key = `${level}-${n}${hash}`;
    if (going) return;
    setGoing(key);
    try {
      const detail: LmsLevel = byLevel.get(level) ?? (await queryClient.fetchQuery({ queryKey: lmsKeys.level(level), queryFn: () => getLmsLevel(level), staleTime: 30_000 }));
      const card = detail.lessons.find((l) => l.number === n);
      if (card) router.push(wegHref(card.id) + hash);
      else setOpen({ level, lesson: n });
    } catch {
      setOpen({ level, lesson: n }); // the panel shows the loading / error state of the level
    } finally {
      setGoing(null);
    }
  };
  const counts = levels.map((l) => l.lessons_target);
  const countsKey = counts.join(",");

  useEffect(() => {
    const road = roadRef.current;
    if (!road) return;
    const total = road.getTotalLength();
    setLayout(layoutRoad(total, countsKey.split(",").map(Number), (d) => {
      const p = road.getPointAtLength(d);
      return { x: p.x, y: p.y };
    }));
  }, [countsKey, vertical]);

  const done = levels.reduce((a, l) => a + l.lessons_completed, 0);
  const total = levels.reduce((a, l) => a + l.lessons_target, 0);
  const activeLevel = open ? levels.find((l) => l.level === open.level) : undefined;

  const homeG = (
    <>
          <g transform="translate(30,690)"><g className="weg-float"><path d="M0 45 55 0l55 45v60H0Z" fill="#dbe8ff" stroke="#1565d8" strokeWidth={3} /><rect x={42} y={65} width={26} height={40} fill="#ff8a00" /><rect className="weg-blink" x={12} y={55} width={20} height={18} fill="#ffe37a" /><rect className="weg-blink" x={78} y={55} width={20} height={18} fill="#ffe37a" /></g></g>
          <text x={90} y={825} textAnchor="middle" fontSize={16} fontWeight={700} fill="#2b3558">{t("weg.home")}</text>
    </>
  );
  const berlinG = (
    <>
          <g transform="translate(1000,60)" stroke="#b8860b" strokeWidth={3} fill="#ffe7a3"><path d="M60 0 75 22H45Z" /><rect x={5} y={30} width={110} height={18} /><rect x={0} y={22} width={120} height={8} /><g><rect x={10} y={48} width={12} height={70} /><rect x={33} y={48} width={12} height={70} /><rect x={54} y={48} width={12} height={70} /><rect x={75} y={48} width={12} height={70} /><rect x={98} y={48} width={12} height={70} /></g><rect x={-6} y={118} width={132} height={10} /></g>
          {/* above the gate: the road and the closing C1 circle run below it */}
          <text x={1060} y={46} textAnchor="middle" fontSize={20} fontWeight={800} fill="#2b3558">{t("weg.berlin")}</text>
    </>
  );
  const tvG = (
    <>
          <g transform="translate(640,50)"><g className="weg-float" stroke="#2b3558" strokeWidth={3} fill="#cfe0ff"><path d="M30 0v55M22 120l6-52h4l6 52Z" /><circle cx={30} cy={55} r={17} /></g></g>
          <text x={670} y={195} textAnchor="middle" fontSize={16} fontWeight={700} fill="#2b3558">Fernsehturm</text>
    </>
  );
  const castleG = (
    <>
          <g transform="translate(620,565)" stroke="#4a3f8f" strokeWidth={3} fill="#ece9ff"><path d="M0 130 30 90h170l40 40Z" /><path d="M45 90V45h25v45M70 90V60h70v30M140 90V30h28v60" /><path d="M40 45 57 8l18 37ZM65 60l40-28 40 28ZM135 30 154-12l19 42Z" fill="#dd0000" /></g>
          <text x={855} y={722} textAnchor="middle" fontSize={16} fontWeight={700} fill="#2b3558">Neuschwanstein</text>
    </>
  );
  const pretzelG = (
    <>
          <g transform="translate(230,70)"><g className="weg-float" fill="none" stroke="#d98a2b" strokeWidth={13} strokeLinecap="round"><path d="M45 85C-20 60 0-5 40 10C75 24 80 70 98 90M75 85C140 60 120-5 80 10C45 24 40 70 22 90" /></g></g>
          <text x={290} y={176} textAnchor="middle" fontSize={16} fontWeight={700} fill="#2b3558">Brezel</text>
    </>
  );
  const cloudsG = (
    <>
          <g className="weg-float" fill="#dbe6fb"><ellipse cx={480} cy={100} rx={70} ry={16} /><ellipse cx={850} cy={370} rx={85} ry={18} /><ellipse cx={420} cy={380} rx={60} ry={14} /></g>
    </>
  );
  const flagG = (
    <>
          <g transform="translate(860,590)"><path d="M0 0v90" stroke="#2b3558" strokeWidth={4} /><g className="weg-float"><path d="M2 0h75v17H2Z" fill="#111" /><path d="M2 17h75v17H2Z" fill="#dd0000" /><path d="M2 34h75v17H2Z" fill="#ffce00" /></g></g>
          <text x={330} y={640} textAnchor="middle" fontSize={16} fontWeight={700} fill="#2b3558">{t("weg.welcome")}</text>
    </>
  );

  return (
    <section data-testid="weg-map" aria-label={t("weg.mapTitle")}>
      <style>{STYLE}</style>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-2xl font-extrabold tracking-wide text-[#141c36] dark:text-white sm:text-[26px]">
          <i className="weg-wave mr-3 inline-block h-[26px] w-[38px] rounded-[5px] align-[-4px] shadow-[0_0_18px_#ffce0088]"
             style={{ background: "linear-gradient(#111 33%,#dd0000 33% 66%,#ffce00 66%)" }} aria-hidden />
          Mein Weg nach <span className="bg-gradient-to-r from-[#ff4d5a] to-[#ffce3a] bg-clip-text text-transparent">Deutschland</span>
        </h2>
        <span className="rounded-full border border-[#dde4f3] bg-[#f3f6fd] px-4 py-2 text-sm text-[#141c36]" data-testid="weg-stat">{t("weg.stat", { done, total })}</span>
      </div>

      <div className={vertical ? "rounded-[22px] border border-[#dde4f3] bg-white shadow-[0_10px_40px_#1b2a5518]" : "overflow-x-auto rounded-[22px] border border-[#dde4f3] bg-white shadow-[0_10px_40px_#1b2a5518]"} data-layout={vertical ? "vertical" : "wide"}>
        <svg viewBox={vertical ? "-30 70 480 1730" : "0 0 1200 850"} className={vertical ? "block w-full" : "block w-full min-w-[760px]"} role="img" aria-label={t("weg.mapAria")}>
          <path ref={roadRef} id="weg-road" d={road} fill="none" stroke="#e8edf8" strokeWidth={26} strokeLinecap="round" />
          <path d={road} className="weg-flow" />
          {vertical ? (<>
          <g transform="translate(10 1073) scale(.85)">{homeG}</g>
          <g transform="translate(-600 49) scale(.85)">{berlinG}</g>
          <g transform="translate(-344 80) scale(.6)">{tvG}</g>
          <g transform="translate(-11 71) scale(.7)">{pretzelG}</g>
          <g className="weg-float" fill="#dbe6fb"><ellipse cx={330} cy={1500} rx={50} ry={11} /><ellipse cx={90} cy={900} rx={46} ry={10} /><ellipse cx={330} cy={520} rx={50} ry={11} /></g>
          </>) : (<>
          {homeG}
          {berlinG}
          {tvG}
          {castleG}
          {pretzelG}
          {cloudsG}
          {flagG}
          </>)}

          {layout && levels.length > 0 && (
            <g className="weg-lv" tabIndex={0} role="button" aria-label="Start" data-testid="weg-start" style={{ cursor: "pointer", outline: "none" }}
               onClick={() => setOpen({ level: levels[0].level, lesson: null })}
               onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && setOpen({ level: levels[0].level, lesson: null })}>
              <circle className="weg-spin" cx={layout.start.x} cy={layout.start.y} r={60} fill="none" stroke="#141c36" strokeWidth={2} strokeDasharray="14 8" opacity={0.5} pointerEvents="none" />
              <circle cx={layout.start.x} cy={layout.start.y} r={52} fill="none" stroke="#e4e9f6" strokeWidth={6} />
              <circle className="weg-core" cx={layout.start.x} cy={layout.start.y} r={40} fill="#141c36" />
              <text x={layout.start.x} y={layout.start.y + 8} textAnchor="middle" fontSize={23} fontWeight={800} fill="#fff" pointerEvents="none">Start</text>
            </g>
          )}

          {layout && levels.map((lv, li) => {
            const color = WEG_COLOR[lv.level] ?? WEG_COLOR.A1;
            const loaded = byLevel.get(lv.level);
            const lessons = new Map((loaded?.lessons ?? []).map((l) => [l.number, l]));
            return (
              <g key={lv.level}>
                {layout.dots[li].map((p, i) => {
                  const n = i + 1;
                  const lesson = lessons.get(n);
                  const finished = !!lesson?.completed;
                  const enabled = !loaded || !!lesson; // cards not loaded yet: the panel loads them; loaded and no card: "soon"
                  return (
                    <g key={n} className="weg-dot" tabIndex={enabled ? 0 : -1} role="button" aria-label={`${lv.level} ${t("weg.lessonDot", { n })}`}
                       data-testid="weg-dot" data-level={lv.level} data-number={n} data-state={finished ? "done" : enabled ? "open" : "soon"}
                       aria-busy={going === `${lv.level}-${n}`}
                       style={{ cursor: enabled ? (going ? "progress" : "pointer") : "default", outline: "none", opacity: enabled ? (going === `${lv.level}-${n}` ? 0.6 : 1) : 0.4 }}
                       onClick={() => enabled && void openLesson(lv.level, n)}
                       onKeyDown={(e) => enabled && (e.key === "Enter" || e.key === " ") && (e.preventDefault(), void openLesson(lv.level, n))}>
                      <circle cx={p.x} cy={p.y} r={vertical ? 19 : 15} fill="transparent" stroke="none" />
                      <circle cx={p.x} cy={p.y} r={vertical ? 13 : 10} fill={finished ? color : "#fff"} stroke={finished ? "#ffce00" : color} strokeWidth={2.5} />
                      <text x={p.x} y={p.y + (vertical ? 4 : 3)} textAnchor="middle" fontSize={vertical ? 11 : 9} fontWeight={700} fill={finished ? "#fff" : "#141c36"} pointerEvents="none">{n}</text>
                    </g>
                  );
                })}
                <circle className="weg-spin" cx={layout.levels[li].x} cy={layout.levels[li].y} r={60} fill="none" stroke={color} strokeWidth={2} strokeDasharray="14 8" opacity={0.5} pointerEvents="none" />
                <g className="weg-lv" tabIndex={0} role="button" aria-label={`${lv.level} · ${t("weg.lessonsCount", { n: lv.lessons_target })}`}
                   data-testid="weg-level" data-level={lv.level} style={{ cursor: "pointer", outline: "none" }}
                   onClick={() => setOpen({ level: lv.level, lesson: null })}
                   onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && setOpen({ level: lv.level, lesson: null })}>
                  <circle cx={layout.levels[li].x} cy={layout.levels[li].y} r={52} fill="none" stroke="#e4e9f6" strokeWidth={6} />
                  <circle cx={layout.levels[li].x} cy={layout.levels[li].y} r={52} fill="none" stroke={color} strokeWidth={6} strokeLinecap="round"
                          strokeDasharray={`${(RING * lv.percent) / 100} ${RING}`} transform={`rotate(-90 ${layout.levels[li].x} ${layout.levels[li].y})`} />
                  <circle className="weg-core" cx={layout.levels[li].x} cy={layout.levels[li].y} r={40} fill={color} />
                  <text x={layout.levels[li].x} y={layout.levels[li].y + 4} textAnchor="middle" fontSize={25} fontWeight={800} fill="#fff" pointerEvents="none">{lv.level}</text>
                  <text x={layout.levels[li].x} y={layout.levels[li].y + 22} textAnchor="middle" fontSize={12} fontWeight={600} fill="#fff" pointerEvents="none">{lv.lessons_target}</text>
                </g>
              </g>
            );
          })}

          {/* the stars are painted after every level, so the closing marker of a level stays readable next to the following level circle */}
          {layout && starsOn && levels.map((lv, li) => (WEG_STARS[lv.level] ?? []).map((s) => {
            const color = WEG_COLOR[lv.level] ?? WEG_COLOR.A1;
            const pt = starPoint(layout.dots[li], s.after, vertical ? 30 : 25, !!s.final);
            const label = s.final ? t("weg.starFinal") : s.id;
            const aria = s.final ? t("weg.starFinalAria") : t("weg.starAria", { n: s.after });
            const busy = going === `${lv.level}-${s.after}${unitQuery(s)}`;
            return (
              <g key={`${lv.level}-${s.id}`} className="weg-star" tabIndex={0} role="button" aria-label={`${lv.level} ${aria}`} data-testid="weg-star"
                 data-level={lv.level} data-after={s.after} data-kind={s.final ? "final" : "unit"} aria-busy={busy}
                 style={{ cursor: going ? "progress" : "pointer", outline: "none" }}
                 onClick={() => void openLesson(lv.level, s.after, unitQuery(s))}
                 onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && (e.preventDefault(), void openLesson(lv.level, s.after, unitQuery(s)))}>
                <circle cx={pt.x} cy={pt.y} r={vertical ? 20 : 17} fill="transparent" stroke="none" />
                <path d={STAR_PATH} transform={`translate(${pt.x} ${pt.y}) scale(${vertical ? 1.15 : 1})`} fill="#ffce00" stroke={color} strokeWidth={2} strokeLinejoin="round" />
                {/* the phone road starts at the left edge of the drawing: keep the label inside it */}
                <text x={vertical ? Math.max(pt.lx, 2) : pt.lx} y={pt.ly} textAnchor="middle" fontSize={vertical ? 11 : 9} fontWeight={800} fill="#141c36" stroke="#fff" strokeWidth={3} paintOrder="stroke" pointerEvents="none">{label}</text>
              </g>
            );
          }))}

          <g><path d="M22 0 4-5-6-22h-6l5 19-11-1-5-7h-4l3 16-3 16h4l5-7 11-1-5 19h6L4 5Z" fill="#141c36" /><animateMotion dur="18s" repeatCount="indefinite" rotate="auto"><mpath href="#weg-road" /></animateMotion></g>
        </svg>
      </div>

      {open && activeLevel && (
        <WegLevelPanel level={open.level} data={byLevel.get(open.level)} summary={levels.find((l) => l.level === open.level)} target={activeLevel.lessons_target} selected={open.lesson}
                       onSelect={(n) => setOpen({ level: open.level, lesson: n })} onClose={() => setOpen(null)} />
      )}
    </section>
  );
}
