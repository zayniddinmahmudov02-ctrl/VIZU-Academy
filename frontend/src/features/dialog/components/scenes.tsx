import type { ReactNode } from "react";

import type { SceneKey } from "@/features/dialog/lib/types";

/** The five animated environments of VIZU Dialog (one lightweight SVG each: a few shapes, CSS-only animation, no images / video).
 * The characters stand in front of the lower third (floor), so every scene keeps that area calm. */

const W = 800;
const H = 360;

function Frame({ children, title }: { children: ReactNode; title: string }) {
  return (
    <svg className="vd-scene-svg" viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="xMidYMid slice" role="img" aria-label={title} focusable="false">
      {children}
    </svg>
  );
}

function Intro() {
  return (
    <Frame title="Zimmer / xona">
      <defs>
        <linearGradient id="vd-intro-wall" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#dbeafe" />
          <stop offset="1" stopColor="#bfdbfe" />
        </linearGradient>
      </defs>
      <rect width={W} height={H} fill="url(#vd-intro-wall)" />
      <rect y="268" width={W} height="92" fill="#c4a574" />
      <rect y="262" width={W} height="8" fill="#a9895a" />
      {/* window with sun and a drifting cloud */}
      <g transform="translate(310 48)">
        <rect width="180" height="130" rx="10" fill="#e0f2fe" stroke="#94a3b8" strokeWidth="6" />
        <circle cx="140" cy="36" r="18" fill="#fde047" className="vd-sun" />
        <g className="vd-cloud">
          <ellipse cx="60" cy="52" rx="30" ry="12" fill="#fff" />
          <ellipse cx="82" cy="46" rx="20" ry="11" fill="#fff" />
        </g>
        <path d="M90 0v130M0 65h180" stroke="#94a3b8" strokeWidth="5" />
      </g>
      {/* poster */}
      <g transform="translate(90 70)">
        <rect width="110" height="80" rx="6" fill="#fff" stroke="#93c5fd" strokeWidth="4" />
        <text x="55" y="48" textAnchor="middle" fontSize="26" fontWeight="800" fill="#2563eb" fontFamily="system-ui, sans-serif">Hallo!</text>
        <text x="55" y="68" textAnchor="middle" fontSize="12" fill="#64748b" fontFamily="system-ui, sans-serif">Salom!</text>
      </g>
      {/* plant */}
      <g transform="translate(640 190)" className="vd-sway">
        <path d="M30 80c-24-30-30-58-6-76 4 26 10 44 6 76zM34 80c20-26 40-44 30-70-22 18-34 40-30 70z" fill="#22c55e" />
        <path d="M14 76h40l-6 38H20z" fill="#b45309" />
      </g>
      <rect x="560" y="240" width="130" height="28" rx="6" fill="#92400e" opacity=".25" />
    </Frame>
  );
}

function Cafe() {
  return (
    <Frame title="Café">
      <rect width={W} height={H} fill="#fde8d0" />
      {/* awning */}
      <g>
        {Array.from({ length: 10 }, (_, i) => (
          <rect key={i} x={i * 80} y="0" width="80" height="46" fill={i % 2 ? "#fff7ed" : "#ef4444"} />
        ))}
        {Array.from({ length: 10 }, (_, i) => (
          <path key={i} d={`M${i * 80} 46q40 24 80 0z`} fill={i % 2 ? "#fff7ed" : "#ef4444"} />
        ))}
      </g>
      {/* menu board */}
      <g transform="translate(60 80)">
        <rect width="170" height="110" rx="8" fill="#1f2937" stroke="#92400e" strokeWidth="6" />
        <text x="85" y="34" textAnchor="middle" fontSize="20" fontWeight="800" fill="#fde68a" fontFamily="system-ui, sans-serif">Café</text>
        <text x="20" y="62" fontSize="13" fill="#f9fafb" fontFamily="system-ui, sans-serif">Kaffee ......... 3 €</text>
        <text x="20" y="82" fontSize="13" fill="#f9fafb" fontFamily="system-ui, sans-serif">Tee ............ 2 €</text>
        <text x="20" y="102" fontSize="13" fill="#f9fafb" fontFamily="system-ui, sans-serif">Kuchen ..... 4 €</text>
      </g>
      {/* hanging lamps */}
      <g className="vd-swing" style={{ transformOrigin: "400px 46px" }}>
        <path d="M400 46v50" stroke="#78350f" strokeWidth="3" />
        <path d="M376 130q24-44 48 0z" fill="#f59e0b" />
        <circle cx="400" cy="132" r="7" fill="#fde047" />
      </g>
      <g className="vd-swing vd-swing-2" style={{ transformOrigin: "520px 46px" }}>
        <path d="M520 46v38" stroke="#78350f" strokeWidth="3" />
        <path d="M496 118q24-44 48 0z" fill="#f59e0b" />
        <circle cx="520" cy="120" r="7" fill="#fde047" />
      </g>
      {/* counter + coffee machine with steam */}
      <rect x="470" y="196" width="330" height="164" fill="#92400e" />
      <rect x="470" y="186" width="330" height="16" rx="4" fill="#b45309" />
      <g transform="translate(650 120)">
        <rect width="86" height="66" rx="8" fill="#475569" />
        <rect x="14" y="14" width="58" height="22" rx="4" fill="#0f172a" />
        <circle cx="62" cy="50" r="5" fill="#ef4444" className="vd-blink" />
        <rect x="30" y="52" width="24" height="14" rx="3" fill="#e2e8f0" />
        <g className="vd-steam" fill="none" stroke="#fff" strokeWidth="4" strokeLinecap="round" opacity=".8">
          <path d="M36 44q-6-10 0-18t0-16" className="vd-steam-1" />
          <path d="M46 44q6-10 0-18t0-16" className="vd-steam-2" />
        </g>
      </g>
      <g transform="translate(540 150)">
        <path d="M0 0h34l-4 34H4z" fill="#fff" stroke="#cbd5e1" strokeWidth="2" />
        <path d="M34 8q16 2 0 18" fill="none" stroke="#cbd5e1" strokeWidth="3" />
      </g>
      <rect y="300" width={W} height="60" fill="#d6b48a" opacity=".6" />
    </Frame>
  );
}

function Supermarket() {
  const colors = ["#ef4444", "#f59e0b", "#22c55e", "#3b82f6", "#a855f7", "#14b8a6", "#f97316"];
  return (
    <Frame title="Supermarkt">
      <rect width={W} height={H} fill="#ecfeff" />
      <rect y="300" width={W} height="60" fill="#cbd5e1" />
      <g transform="translate(250 22)">
        <rect width="300" height="42" rx="10" fill="#16a34a" />
        <text x="150" y="29" textAnchor="middle" fontSize="22" fontWeight="800" fill="#fff" fontFamily="system-ui, sans-serif">Supermarkt</text>
      </g>
      {/* shelves */}
      {[0, 1].map((side) => (
        <g key={side} transform={`translate(${side ? 520 : 20} 90)`}>
          <rect width="260" height="210" rx="6" fill="#94a3b8" />
          {[0, 1, 2].map((row) => (
            <g key={row} transform={`translate(10 ${row * 66 + 8})`}>
              <rect y="48" width="240" height="8" fill="#64748b" />
              {Array.from({ length: 8 }, (_, i) => (
                <rect key={i} x={i * 30} y={14 + ((i + row) % 3) * 4} width="24" height={34 - ((i + row) % 3) * 4} rx="3" fill={colors[(i + row * 3 + side) % colors.length]} />
              ))}
            </g>
          ))}
        </g>
      ))}
      {/* price tags + a rolling cart */}
      <g transform="translate(300 250)" className="vd-cart">
        <path d="M0 0h14l8 34h62l10-26H20" fill="none" stroke="#475569" strokeWidth="5" strokeLinecap="round" strokeLinejoin="round" />
        <circle cx="30" cy="48" r="6" fill="#334155" />
        <circle cx="76" cy="48" r="6" fill="#334155" />
        <rect x="28" y="8" width="16" height="18" rx="3" fill="#ef4444" />
        <rect x="48" y="12" width="16" height="14" rx="3" fill="#facc15" />
      </g>
      <g fill="#fff" stroke="#0f172a" strokeWidth="1.5" fontFamily="system-ui, sans-serif" fontSize="11" fontWeight="700">
        <rect x="40" y="272" width="46" height="18" rx="3" />
        <text x="63" y="285" textAnchor="middle" fill="#0f172a" stroke="none">1,20 €</text>
        <rect x="620" y="272" width="46" height="18" rx="3" />
        <text x="643" y="285" textAnchor="middle" fill="#0f172a" stroke="none">0,89 €</text>
      </g>
    </Frame>
  );
}

function City() {
  return (
    <Frame title="Stadt / shahar">
      <defs>
        <linearGradient id="vd-city-sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#7dd3fc" />
          <stop offset="1" stopColor="#e0f2fe" />
        </linearGradient>
      </defs>
      <rect width={W} height={H} fill="url(#vd-city-sky)" />
      <g className="vd-cloud" opacity=".9">
        <ellipse cx="160" cy="58" rx="46" ry="16" fill="#fff" />
        <ellipse cx="194" cy="50" rx="28" ry="14" fill="#fff" />
      </g>
      {/* buildings */}
      {[
        [30, 110, 110, "#94a3b8"],
        [150, 70, 130, "#64748b"],
        [290, 130, 100, "#a8a29e"],
        [400, 90, 120, "#78716c"],
        [530, 120, 100, "#94a3b8"],
        [640, 80, 140, "#64748b"],
      ].map(([x, y, w, c], i) => (
        <g key={i}>
          <rect x={x as number} y={y as number} width={w as number} height={280 - (y as number)} fill={c as string} />
          {Array.from({ length: 3 }, (_, r) =>
            Array.from({ length: Math.floor((w as number) / 34) }, (_, k) => (
              <rect key={`${r}-${k}`} x={(x as number) + 10 + k * 30} y={(y as number) + 14 + r * 30} width="16" height="18" rx="2" fill={(r + k + i) % 3 ? "#fef08a" : "#e2e8f0"} />
            )),
          )}
        </g>
      ))}
      {/* signs */}
      <g transform="translate(300 214)">
        <rect width="150" height="36" rx="6" fill="#1d4ed8" />
        <text x="75" y="24" textAnchor="middle" fontSize="16" fontWeight="800" fill="#fff" fontFamily="system-ui, sans-serif">Bahnhof →</text>
      </g>
      {/* road, crossing and a bus */}
      <rect y="280" width={W} height="80" fill="#475569" />
      <path d="M0 322h800" stroke="#e2e8f0" strokeWidth="4" strokeDasharray="30 22" />
      <g className="vd-bus" transform="translate(0 232)">
        <rect width="150" height="56" rx="10" fill="#f59e0b" />
        <rect x="10" y="10" width="26" height="20" rx="3" fill="#e0f2fe" />
        <rect x="42" y="10" width="26" height="20" rx="3" fill="#e0f2fe" />
        <rect x="74" y="10" width="26" height="20" rx="3" fill="#e0f2fe" />
        <rect x="108" y="10" width="30" height="30" rx="3" fill="#e0f2fe" />
        <circle cx="34" cy="58" r="10" fill="#1e293b" />
        <circle cx="116" cy="58" r="10" fill="#1e293b" />
      </g>
      {/* traffic light */}
      <g transform="translate(740 160)">
        <rect x="6" y="40" width="8" height="90" fill="#334155" />
        <rect width="20" height="48" rx="6" fill="#1e293b" />
        <circle cx="10" cy="12" r="5" fill="#ef4444" className="vd-light-red" />
        <circle cx="10" cy="26" r="5" fill="#facc15" opacity=".3" />
        <circle cx="10" cy="40" r="5" fill="#22c55e" className="vd-light-green" />
      </g>
    </Frame>
  );
}

function Day() {
  return (
    <Frame title="Tagesablauf / kun tartibi">
      <defs>
        <linearGradient id="vd-day-sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#fdba74" className="vd-sky-a" />
          <stop offset="1" stopColor="#fef3c7" className="vd-sky-b" />
        </linearGradient>
      </defs>
      <rect width={W} height={H} fill="url(#vd-day-sky)" />
      <g className="vd-sunpath">
        <circle cx="120" cy="260" r="26" fill="#fde047" />
      </g>
      <path d="M0 300q160-60 340-20t460-30V360H0z" fill="#86efac" />
      <path d="M0 330q200-40 400-10t400-20V360H0z" fill="#4ade80" />
      {/* house */}
      <g transform="translate(480 150)">
        <rect x="20" y="60" width="150" height="100" fill="#fef2f2" stroke="#fca5a5" strokeWidth="4" />
        <path d="M6 66L95 0l89 66z" fill="#ef4444" />
        <rect x="80" y="100" width="34" height="60" rx="4" fill="#92400e" />
        <rect x="36" y="82" width="30" height="28" rx="3" fill="#bae6fd" />
        <rect x="126" y="82" width="30" height="28" rx="3" fill="#bae6fd" />
      </g>
      {/* clock */}
      <g transform="translate(330 50)">
        <circle r="46" cx="46" cy="46" fill="#fff" stroke="#334155" strokeWidth="5" />
        {Array.from({ length: 12 }, (_, i) => (
          <line key={i} x1="46" y1="10" x2="46" y2={i % 3 ? 14 : 18} stroke="#334155" strokeWidth="3" transform={`rotate(${i * 30} 46 46)`} />
        ))}
        <line x1="46" y1="46" x2="46" y2="22" stroke="#0f172a" strokeWidth="4" strokeLinecap="round" className="vd-hand-min" style={{ transformOrigin: "46px 46px" }} />
        <line x1="46" y1="46" x2="46" y2="30" stroke="#ef4444" strokeWidth="5" strokeLinecap="round" className="vd-hand-hour" style={{ transformOrigin: "46px 46px" }} />
        <circle cx="46" cy="46" r="4" fill="#0f172a" />
      </g>
      <g className="vd-cloud" opacity=".9">
        <ellipse cx="620" cy="60" rx="42" ry="14" fill="#fff" />
        <ellipse cx="650" cy="52" rx="24" ry="12" fill="#fff" />
      </g>
    </Frame>
  );
}

const SCENES: Record<SceneKey, () => ReactNode> = { intro: Intro, cafe: Cafe, supermarket: Supermarket, city: City, day: Day };

/** The background of a topic (unknown keys fall back to the room). */
export function Scene({ sceneKey }: { sceneKey: string }) {
  const render = SCENES[sceneKey as SceneKey] ?? Intro;
  return (
    <div className="vd-scene" data-scene={sceneKey} aria-hidden="false">
      {render()}
    </div>
  );
}

/** A small preview used on the topic cards. */
export function SceneThumb({ sceneKey }: { sceneKey: string }) {
  return (
    <div className="vd-thumb" data-scene={sceneKey}>
      <Scene sceneKey={sceneKey} />
    </div>
  );
}
