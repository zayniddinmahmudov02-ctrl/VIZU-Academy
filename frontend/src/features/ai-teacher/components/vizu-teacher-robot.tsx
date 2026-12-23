import type { Ref } from "react";

import type { TeacherEmotion, VoicePhase } from "../lib/voice-chat-model";

/** VIZU-Teacher's head, one SVG. The face shows `emotion`; `phase` adds body language (listening glow, thinking dots); while `speaking` the mouth follows the
 * CSS variable `--mouth` (0..1) that the voice chat sets from the audio level (or loops by itself when `talkLoop` is set, e.g. with the browser voice).
 * All motion lives in voice-chat.css (CSS transforms only, switched off for `prefers-reduced-motion`). */
export function TeacherRobot({
  emotion,
  phase,
  speaking,
  talkLoop = false,
  svgRef,
  className = "",
}: {
  emotion: TeacherEmotion;
  phase: VoicePhase;
  speaking: boolean;
  talkLoop?: boolean;
  svgRef?: Ref<SVGSVGElement>;
  className?: string;
}) {
  return (
    <svg
      ref={svgRef}
      className={`vt-robot ${className}`}
      viewBox="0 0 200 190"
      role="img"
      aria-label={`VIZU-Teacher (${emotion})`}
      data-testid="teacher-robot"
      data-emotion={emotion}
      data-phase={phase}
      data-speaking={speaking ? "true" : "false"}
      data-talk-loop={talkLoop ? "true" : "false"}
    >
      <defs>
        <linearGradient id="vt-shell" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#ffffff" />
          <stop offset="1" stopColor="#c9d7f2" />
        </linearGradient>
        <radialGradient id="vt-face" cx="50%" cy="38%" r="70%">
          <stop offset="0" stopColor="#14337a" />
          <stop offset="1" stopColor="#071a45" />
        </radialGradient>
      </defs>

      <g className="vt-fx vt-fx-think" aria-hidden="true">
        <circle cx="150" cy="30" r="4.5" className="vt-dot vt-dot-1" />
        <circle cx="164" cy="22" r="5.5" className="vt-dot vt-dot-2" />
        <circle cx="180" cy="12" r="6.5" className="vt-dot vt-dot-3" />
      </g>
      <g className="vt-fx vt-fx-sparkle" aria-hidden="true">
        <path d="M30 30l3 8 8 1-6 5 2 8-7-5-7 5 2-8-6-5 8-1z" className="vt-spark vt-spark-1" />
        <path d="M172 52l2.4 6 6 .8-4.6 4 1.4 6-5.2-3.6-5.2 3.6 1.4-6-4.6-4 6-.8z" className="vt-spark vt-spark-2" />
      </g>

      <g className="vt-head">
        <line x1="100" y1="22" x2="100" y2="42" className="vt-antenna" />
        <circle cx="100" cy="16" r="7" className="vt-bulb" />

        <rect x="20" y="74" width="16" height="40" rx="8" className="vt-ear" />
        <rect x="164" y="74" width="16" height="40" rx="8" className="vt-ear" />
        <g className="vt-listen-rings" aria-hidden="true">
          <path d="M12 80q-8 14 0 28" className="vt-ring vt-ring-1" />
          <path d="M5 72q-14 22 0 44" className="vt-ring vt-ring-2" />
          <path d="M188 80q8 14 0 28" className="vt-ring vt-ring-1" />
          <path d="M195 72q14 22 0 44" className="vt-ring vt-ring-2" />
        </g>

        <rect x="34" y="40" width="132" height="104" rx="36" className="vt-shell" fill="url(#vt-shell)" />
        <rect x="48" y="54" width="104" height="76" rx="26" className="vt-face" fill="url(#vt-face)" />

        <g className="vt-cheeks" aria-hidden="true">
          <circle cx="62" cy="108" r="6" className="vt-cheek" />
          <circle cx="138" cy="108" r="6" className="vt-cheek" />
        </g>

        <g className="vt-eyes">
          <g className="vt-eyes-open">
            <ellipse cx="78" cy="88" rx="10" ry="13" className="vt-eye vt-eye-l" />
            <ellipse cx="122" cy="88" rx="10" ry="13" className="vt-eye vt-eye-r" />
          </g>
          <g className="vt-eyes-happy">
            <path d="M65 93q13-18 26 0" className="vt-arc" />
            <path d="M109 93q13-18 26 0" className="vt-arc" />
          </g>
        </g>
        <g className="vt-brows">
          <line x1="66" y1="68" x2="90" y2="68" className="vt-brow vt-brow-l" />
          <line x1="110" y1="68" x2="134" y2="68" className="vt-brow vt-brow-r" />
        </g>

        <g className="vt-mouths">
          <path d="M88 111q12 8 24 0" className="vt-mouth vt-mouth-soft" />
          <path d="M80 109q20 18 40 0" className="vt-mouth vt-mouth-smile" />
          <path d="M86 114h28" className="vt-mouth vt-mouth-flat" />
          <path d="M84 118q16-13 32 0" className="vt-mouth vt-mouth-frown" />
          <ellipse cx="100" cy="114" rx="7" ry="9" className="vt-mouth vt-mouth-oh" />
          <ellipse cx="100" cy="113" rx="13" ry="8" className="vt-mouth-talk" />
        </g>
      </g>
    </svg>
  );
}
