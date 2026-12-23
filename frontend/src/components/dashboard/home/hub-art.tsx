import type { CSSProperties, ReactNode } from "react";

import s from "@/components/dashboard/home/hub-art.module.css";
import { cn } from "@/lib/utils";

/* Small animated pictures of the dashboard cards (one per card). Plain inline SVG + CSS transforms (hub-art.module.css), decorative
   only (aria-hidden), switched off for `prefers-reduced-motion`. The pictures are illustrations, not logos. */

export type HubArtId =
  | "courses" | "media" | "prep" | "medals" | "purchase" | "my-teacher" | "online-courses" | "dictionary" | "ai-teacher" | "ask-teacher" | "games" | "multilevel" | "ebooks";

const d = (seconds: number): CSSProperties => ({ animationDelay: `${seconds}s` });
const at = (x: number, y: number): CSSProperties => ({ transformOrigin: `${x}px ${y}px` });
const G = "#ffffff";

function Spark({ x, y, size = 6, delay = 0, fill = "#fde68a" }: { x: number; y: number; size?: number; delay?: number; fill?: string }) {
  return (
    <path className={cn(s.g, s.twinkle)} style={d(delay)} fill={fill}
      d={`M${x} ${y - size}L${x + size * 0.3} ${y - size * 0.3}L${x + size} ${y}L${x + size * 0.3} ${y + size * 0.3}L${x} ${y + size}L${x - size * 0.3} ${y + size * 0.3}L${x - size} ${y}L${x - size * 0.3} ${y - size * 0.3}Z`} />
  );
}

const ART: Record<HubArtId, () => ReactNode> = {
  // five rising steps A1 … C1 and a star above the top one
  courses: () => (
    <>
      {["A1", "A2", "B1", "B2", "C1"].map((label, i) => (
        <g key={label}>
          <rect className={cn(s.g, s.rise)} style={{ ...d(i * 0.25), transformOrigin: "50% 100%" }} x={20 + i * 25} y={80 - (22 + i * 11)} width={21} height={22 + i * 11} rx={4}
            fill={["#93c5fd", "#60a5fa", "#3b82f6", "#2563eb", "#1d4ed8"][i]} />
          <text x={30.5 + i * 25} y={76} textAnchor="middle" fontSize={8.5} fontWeight={700} fill={G}>{label}</text>
        </g>
      ))}
      <Spark x={133} y={17} size={9} delay={0.2} fill="#fbbf24" />
    </>
  ),
  // spinning record with floating notes
  media: () => (
    <>
      <g className={cn(s.g, s.spin)}>
        <circle cx={64} cy={50} r={32} fill="#1e1b4b" />
        <circle cx={64} cy={50} r={25} fill="none" stroke="#4c1d95" strokeWidth={1.4} />
        <circle cx={64} cy={50} r={18} fill="none" stroke="#4c1d95" strokeWidth={1.4} />
        <circle cx={64} cy={50} r={10} fill="#8b5cf6" />
        <circle cx={64} cy={50} r={2.5} fill={G} />
        <path d="M64 19a31 31 0 0 1 22 9" fill="none" stroke={G} strokeOpacity={0.35} strokeWidth={2} strokeLinecap="round" />
      </g>
      <path d="M108 20l-4 28" stroke="#6d28d9" strokeWidth={3} strokeLinecap="round" />
      <g className={cn(s.g, s.float)}>
        <path d="M114 62V34l16-4v26" fill="none" stroke="#7c3aed" strokeWidth={3} strokeLinecap="round" strokeLinejoin="round" />
        <circle cx={109} cy={63} r={6} fill="#7c3aed" />
        <circle cx={125} cy={59} r={6} fill="#7c3aed" />
      </g>
      <g className={cn(s.g, s.float)} style={d(1.2)}><circle cx={142} cy={30} r={3.4} fill="#c4b5fd" /><path d="M145.4 30V16" stroke="#c4b5fd" strokeWidth={2.4} strokeLinecap="round" /></g>
    </>
  ),
  // checklist with ticks that draw one after another, a graduation cap above
  prep: () => (
    <>
      <rect x={42} y={18} width={68} height={68} rx={9} fill={G} />
      <rect x={62} y={12} width={28} height={10} rx={4} fill="#475569" />
      {[0, 1, 2].map((i) => (
        <g key={i}>
          <rect x={51} y={34 + i * 17} width={11} height={11} rx={3} fill="#e2e8f0" />
          <path className={cn(s.g, s.draw)} style={d(i * 0.5)} d={`M53 ${39.5 + i * 17}l3 3.4 5-7`} fill="none" stroke="#16a34a" strokeWidth={2.6} strokeLinecap="round" strokeLinejoin="round" />
          <rect x={68} y={36 + i * 17} width={30 - i * 5} height={5} rx={2.5} fill="#cbd5e1" />
        </g>
      ))}
      <g className={cn(s.g, s.bounce)}>
        <path d="M134 22l22 9-22 9-22-9z" fill="#1e293b" />
        <path d="M122 36v8c8 6 16 6 24 0v-8l-12 5z" fill="#334155" />
        <path d="M156 31v13" stroke="#fbbf24" strokeWidth={2.2} strokeLinecap="round" />
      </g>
    </>
  ),
  // swinging medal on a ribbon
  medals: () => (
    <>
      <g className={cn(s.g, s.vb, s.swing)} style={at(80, 8)}>
        <path d="M63 6l17 30 17-30z" fill="#ef4444" />
        <path d="M71 6l9 16 9-16z" fill="#2563eb" />
        <circle cx={80} cy={58} r={24} fill="#f5c542" />
        <circle cx={80} cy={58} r={18} fill="#fcd34d" stroke="#d99a06" strokeWidth={2} />
        <path d="M80 46l3.8 7.7 8.5 1.2-6.2 6 1.5 8.4-7.6-4-7.6 4 1.5-8.4-6.2-6 8.5-1.2z" fill="#d99a06" />
      </g>
      <Spark x={34} y={32} delay={0} />
      <Spark x={128} y={42} size={7} delay={0.9} />
      <Spark x={118} y={14} size={5} delay={1.6} />
    </>
  ),
  // shopping bag, a coin drops in
  purchase: () => (
    <>
      <path d="M66 34c0-12 28-12 28 0" fill="none" stroke="#047857" strokeWidth={4} strokeLinecap="round" />
      <path d="M50 34h60l5 44a8 8 0 0 1-8 9H53a8 8 0 0 1-8-9z" fill="#10b981" />
      <path d="M50 34h60l1.2 10H48.8z" fill="#059669" />
      <circle cx={80} cy={64} r={10} fill="none" stroke={G} strokeOpacity={0.75} strokeWidth={2.4} />
      <path d="M76 64l3 3 5-6" fill="none" stroke={G} strokeOpacity={0.9} strokeWidth={2.4} strokeLinecap="round" strokeLinejoin="round" />
      <g className={cn(s.g, s.drop)}><circle cx={80} cy={22} r={9} fill="#fbbf24" stroke="#d99a06" strokeWidth={2} /><path d="M80 17v10M76.5 20.5h5.5a2.2 2.2 0 0 1 0 4.4h-4.2a2.2 2.2 0 0 0 0 4.4h5.5" fill="none" stroke="#b45309" strokeWidth={1.4} strokeLinecap="round" /></g>
      <Spark x={124} y={30} size={6} delay={0.4} fill="#a7f3d0" />
      <Spark x={36} y={50} size={5} delay={1.3} fill="#a7f3d0" />
    </>
  ),
  // e-reader with a page that turns, a stack of level books beside it and sparkles (E-books card, 2026-12-23)
  ebooks: () => (
    <>
      <rect x={90} y={50} width={40} height={9} rx={2.5} fill="#b45309" />
      <rect x={94} y={41} width={34} height={9} rx={2.5} fill="#f59e0b" />
      <g className={cn(s.g, s.float)}><rect x={98} y={32} width={28} height={9} rx={2.5} fill="#d97706" /></g>
      <text x={110} y={58} textAnchor="middle" fontSize={6} fontWeight={800} fill={G}>A1 · C1</text>
      <rect x={20} y={14} width={62} height={72} rx={8} fill="#1c1917" />
      <rect x={25} y={19} width={52} height={62} rx={3} fill="#fffbeb" />
      {[0, 1, 2, 3, 4].map((i) => <rect key={i} x={30} y={26 + i * 8} width={42 - (i % 3) * 7} height={3.2} rx={1.6} fill="#d6d3d1" />)}
      <rect className={cn(s.g, s.flip)} style={{ transformOrigin: "100% 50%" }} x={25} y={19} width={52} height={62} rx={3} fill="#fde68a" />
      <rect x={30} y={72} width={42} height={4} rx={2} fill="#78716c" fillOpacity={0.35} />
      <rect className={cn(s.g, s.bar)} style={{ transformOrigin: "0% 50%" }} x={30} y={72} width={42} height={4} rx={2} fill="#d97706" />
      <Spark x={104} y={20} size={8} delay={0.3} fill="#fbbf24" />
      <Spark x={142} y={46} size={5} delay={1.2} fill="#fde68a" />
      <Spark x={84} y={90} size={4} delay={0.8} fill="#fde68a" />
    </>
  ),
  // teacher at a board
  "my-teacher": () => (
    <>
      <rect x={86} y={20} width={58} height={42} rx={5} fill={G} stroke="#a78bfa" strokeWidth={3} />
      {[0, 1, 2].map((i) => (
        <rect key={i} className={cn(s.g, s.write)} style={{ ...d(i * 0.45), transformOrigin: "0% 50%" }} x={93} y={28 + i * 11} width={44 - i * 8} height={4.5} rx={2.2} fill={["#8b5cf6", "#a78bfa", "#c4b5fd"][i]} />
      ))}
      <path d="M96 62l-4 20M134 62l4 20" stroke="#7c3aed" strokeWidth={3} strokeLinecap="round" />
      <path d="M22 88c0-18 9-26 22-26s22 8 22 26z" fill="#7c3aed" />
      <path d="M44 62l-6 8 6 6 6-6z" fill={G} />
      <circle cx={44} cy={42} r={14} fill="#fcd0a4" />
      <path d="M30 40c1-14 27-14 28 0-6-5-22-5-28 0z" fill="#4c1d95" />
      <g className={cn(s.g, s.pulse)}><rect x={50} y={6} width={30} height={19} rx={9} fill="#ddd6fe" /><path d="M58 24l-3 7 9-7z" fill="#ddd6fe" />
        <circle cx={58} cy={15.5} r={2} fill="#7c3aed" /><circle cx={65} cy={15.5} r={2} fill="#7c3aed" /><circle cx={72} cy={15.5} r={2} fill="#7c3aed" /></g>
    </>
  ),
  // monitor with a play button, progress bar and a live dot
  "online-courses": () => (
    <>
      <rect x={30} y={12} width={100} height={64} rx={8} fill="#1e3a8a" />
      <rect x={36} y={18} width={88} height={46} rx={4} fill="#3b82f6" />
      <g className={cn(s.g, s.pulse)}><circle cx={80} cy={41} r={14} fill={G} fillOpacity={0.95} /><path d="M75.5 33.5l13 7.5-13 7.5z" fill="#2563eb" /></g>
      <rect x={42} y={57} width={76} height={4} rx={2} fill={G} fillOpacity={0.35} />
      <rect className={cn(s.g, s.bar)} style={{ transformOrigin: "0% 50%" }} x={42} y={57} width={76} height={4} rx={2} fill="#fbbf24" />
      <circle className={cn(s.g, s.blink)} cx={44} cy={25} r={3.4} fill="#ef4444" />
      <text x={50} y={28} fontSize={8} fontWeight={800} fill={G}>LIVE</text>
      <path d="M68 76l-5 10h34l-5-10z" fill="#1e3a8a" />
      <rect x={54} y={85} width={52} height={4} rx={2} fill="#1e40af" />
    </>
  ),
  // open book, a magnifier glides over the words
  dictionary: () => (
    <>
      <path d="M24 26c18-6 36-4 56 6v50c-20-10-38-12-56-6z" fill={G} />
      <path d="M136 26c-18-6-36-4-56 6v50c20-10 38-12 56-6z" fill="#f1f5f9" />
      <path d="M80 32v50" stroke="#94a3b8" strokeWidth={2} />
      {[0, 1, 2, 3].map((i) => <rect key={i} x={34} y={38 + i * 10} width={32 - (i % 2) * 8} height={3.6} rx={1.8} fill="#cbd5e1" />)}
      {[0, 1, 2, 3].map((i) => <rect key={i} x={92} y={38 + i * 10} width={32 - (i % 2) * 6} height={3.6} rx={1.8} fill="#cbd5e1" />)}
      <text x={36} y={34} fontSize={11} fontWeight={800} fill="#475569">Ab</text>
      <g className={cn(s.g, s.scan)}>
        <circle cx={70} cy={50} r={13} fill="#fef9c3" fillOpacity={0.55} stroke="#d99a06" strokeWidth={3.4} />
        <path d="M79.5 59.5l12 12" stroke="#d99a06" strokeWidth={5} strokeLinecap="round" />
      </g>
    </>
  ),
  // chat with typing dots and sparkles
  "ai-teacher": () => (
    <>
      <rect x={26} y={14} width={86} height={42} rx={14} fill={G} />
      <path d="M44 55l-8 14 19-14z" fill={G} />
      {[0, 1, 2].map((i) => <circle key={i} className={cn(s.g, s.type)} style={d(i * 0.22)} cx={52 + i * 17} cy={35} r={4.6} fill="#d99a06" />)}
      <g className={cn(s.g, s.float)} style={d(0.6)}>
        <rect x={84} y={58} width={50} height={26} rx={11} fill="#f5c542" />
        <path d="M122 83l7 8-14-8z" fill="#f5c542" />
        <rect x={92} y={67} width={34} height={4} rx={2} fill="#92400e" fillOpacity={0.55} />
        <rect x={92} y={75} width={22} height={4} rx={2} fill="#92400e" fillOpacity={0.55} />
      </g>
      <Spark x={130} y={20} size={9} delay={0.2} fill="#fbbf24" />
      <Spark x={146} y={40} size={5} delay={1.2} fill="#fde68a" />
    </>
  ),
  // a question that gets an answer
  "ask-teacher": () => (
    <>
      <rect x={20} y={14} width={62} height={44} rx={14} fill={G} />
      <path d="M34 57l-6 13 17-13z" fill={G} />
      <text className={cn(s.g, s.pulse)} x={51} y={46} textAnchor="middle" fontSize={32} fontWeight={800} fill="#10b981">?</text>
      <g className={cn(s.g, s.pop)} style={at(120, 58)}>
        <rect x={80} y={44} width={62} height={38} rx={13} fill="#10b981" />
        <path d="M132 81l8 8-15-8z" fill="#10b981" />
        <path d="M96 62l7 7 14-15" fill="none" stroke={G} strokeWidth={4.2} strokeLinecap="round" strokeLinejoin="round" />
      </g>
      <Spark x={110} y={24} size={6} delay={0.8} fill="#a7f3d0" />
    </>
  ),
  // game controller with blinking buttons and a floating die
  games: () => (
    <>
      <path d="M38 44c0-9 6-14 16-14h52c10 0 16 5 16 14l6 26c1.6 8-8 12-14 6l-9-11H55L46 76c-6 6-15 2-14-6z" fill="#f59e0b" />
      <path d="M38 44c0-9 6-14 16-14h52c10 0 16 5 16 14l.6 3.5H37.4z" fill="#fbbf24" />
      <path d="M58 44v16M50 52h16" stroke="#7c2d12" strokeWidth={5} strokeLinecap="round" />
      <circle className={cn(s.g, s.blink)} cx={106} cy={46} r={5} fill="#ef4444" />
      <circle className={cn(s.g, s.blink)} style={d(0.7)} cx={118} cy={56} r={5} fill="#2563eb" />
      <circle cx={94} cy={56} r={3.4} fill="#7c2d12" fillOpacity={0.6} />
      <g className={cn(s.g, s.bounce)}>
        <rect x={110} y={8} width={22} height={22} rx={5} fill={G} />
        <circle cx={117} cy={15} r={2.1} fill="#334155" /><circle cx={125} cy={23} r={2.1} fill="#334155" /><circle cx={121} cy={19} r={2.1} fill="#334155" />
      </g>
      <g className={cn(s.g, s.float)} style={d(0.9)}><circle cx={30} cy={22} r={9} fill="#1e293b" /><circle cx={30} cy={22} r={5.2} fill="none" stroke="#fbbf24" strokeWidth={2} /></g>
    </>
  ),
  // gauge whose needle sweeps over the levels
  multilevel: () => (
    <>
      <path d="M26 76a54 54 0 0 1 108 0" fill="none" stroke="#e2e8f0" strokeWidth={14} strokeLinecap="round" />
      <path d="M26 76a54 54 0 0 1 20-42" fill="none" stroke="#22c55e" strokeWidth={14} strokeLinecap="round" />
      <path d="M52 29a54 54 0 0 1 28-9" fill="none" stroke="#eab308" strokeWidth={14} />
      <path d="M86 21a54 54 0 0 1 26 12" fill="none" stroke="#f97316" strokeWidth={14} />
      <path d="M118 40a54 54 0 0 1 16 36" fill="none" stroke="#7c3aed" strokeWidth={14} strokeLinecap="round" />
      <g className={cn(s.g, s.vb, s.sweep)} style={at(80, 76)}>
        <path d="M80 76L80 30" stroke="#1e293b" strokeWidth={4} strokeLinecap="round" />
      </g>
      <circle cx={80} cy={76} r={8} fill="#1e293b" />
      <circle cx={80} cy={76} r={3} fill={G} />
      <text x={26} y={92} textAnchor="middle" fontSize={9} fontWeight={800} fill="#6d28d9">A1</text>
      <text x={134} y={92} textAnchor="middle" fontSize={9} fontWeight={800} fill="#6d28d9">C1</text>
    </>
  ),
};

/** The card's picture; `tint` is a Tailwind gradient that sits behind it. */
export default function HubArt({ id, tint, className }: { id: HubArtId; tint: string; className?: string }) {
  return (
    <div aria-hidden="true" data-testid="hub-art"
      className={cn("flex h-[100px] w-full items-center justify-center overflow-hidden rounded-xl bg-gradient-to-br @min-[240px]:h-[118px] 3xl:h-[150px]", tint, className)}>
      <svg viewBox="0 0 160 96" className="h-full w-auto max-w-full" focusable="false">{ART[id]()}</svg>
    </div>
  );
}
