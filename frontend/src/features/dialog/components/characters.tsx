import type { Mood } from "@/features/dialog/lib/types";

/** VIZU-Bot, the friendly robot teacher. One SVG; the mood only changes `data-mood` (the animations live in dialog.css, CSS transforms only, switched off for `prefers-reduced-motion`). */
export function BotAvatar({ mood, className = "" }: { mood: Mood; className?: string }) {
  return (
    <svg className={`vd-bot ${className}`} data-mood={mood} data-testid="dialog-bot" viewBox="0 0 140 170" role="img" aria-label={`VIZU-Bot (${mood})`}>
      {/* thinking dots / waiting bubble / stars */}
      <g className="vd-fx vd-fx-think" aria-hidden="true">
        <circle cx="96" cy="14" r="5" className="vd-dot vd-dot-1" />
        <circle cx="112" cy="14" r="5" className="vd-dot vd-dot-2" />
        <circle cx="128" cy="14" r="5" className="vd-dot vd-dot-3" />
      </g>
      <g className="vd-fx vd-fx-stars" aria-hidden="true">
        <path d="M18 30l3 7 7 1-5 5 1 7-6-4-6 4 1-7-5-5 7-1z" className="vd-star vd-star-1" />
        <path d="M118 22l2.5 6 6 .8-4.4 4.2 1 6-5.1-3-5.1 3 1-6-4.4-4.2 6-.8z" className="vd-star vd-star-2" />
      </g>
      <g className="vd-body-wrap">
        {/* antenna */}
        <line x1="70" y1="22" x2="70" y2="38" className="vd-antenna" />
        <circle cx="70" cy="18" r="7" className="vd-bulb" />
        {/* arms */}
        <g className="vd-arm vd-arm-l">
          <rect x="16" y="104" width="14" height="40" rx="7" className="vd-metal" />
          <circle cx="23" cy="148" r="8" className="vd-hand" />
        </g>
        <g className="vd-arm vd-arm-r">
          <rect x="110" y="104" width="14" height="40" rx="7" className="vd-metal" />
          <circle cx="117" cy="148" r="8" className="vd-hand" />
        </g>
        {/* torso */}
        <rect x="34" y="96" width="72" height="58" rx="18" className="vd-torso" />
        <circle cx="70" cy="124" r="9" className="vd-badge" />
        <path d="M65 124l4 4 7-8" className="vd-badge-check" />
        {/* head */}
        <g className="vd-head">
          <rect x="22" y="38" width="96" height="62" rx="24" className="vd-face" />
          <rect x="32" y="48" width="76" height="42" rx="16" className="vd-screen" />
          <g className="vd-eyes">
            <ellipse cx="54" cy="66" rx="8" ry="10" className="vd-eye vd-eye-l" />
            <ellipse cx="86" cy="66" rx="8" ry="10" className="vd-eye vd-eye-r" />
          </g>
          <g className="vd-eyes-happy">
            <path d="M46 70q8-14 16 0" className="vd-eye-arc" />
            <path d="M78 70q8-14 16 0" className="vd-eye-arc" />
          </g>
          <path d="M56 80q14 10 28 0" className="vd-mouth vd-mouth-smile" />
          <ellipse cx="70" cy="81" rx="8" ry="5" className="vd-mouth vd-mouth-talk" />
          <path d="M58 83q12-6 24 0" className="vd-mouth vd-mouth-flat" />
          <path d="M44 54l14 4M96 54l-14 4" className="vd-brow" />
          <circle cx="40" cy="78" r="5" className="vd-cheek" />
          <circle cx="100" cy="78" r="5" className="vd-cheek" />
          <path d="M18 62a6 6 0 0 0 0 20M122 62a6 6 0 0 1 0 20" className="vd-ear" />
        </g>
      </g>
      {/* sound waves while speaking, listening rings */}
      <g className="vd-fx vd-fx-speak" aria-hidden="true">
        <path d="M126 56q10 12 0 24" className="vd-wave vd-wave-1" />
        <path d="M132 48q16 20 0 40" className="vd-wave vd-wave-2" />
      </g>
      <g className="vd-fx vd-fx-listen" aria-hidden="true">
        <circle cx="12" cy="72" r="6" className="vd-ring vd-ring-1" />
        <circle cx="12" cy="72" r="6" className="vd-ring vd-ring-2" />
      </g>
      <ellipse cx="70" cy="164" rx="36" ry="5" className="vd-shadow" />
    </svg>
  );
}

/** The student's avatar (a simple friendly figure, the same states). */
export function StudentAvatar({ mood, className = "" }: { mood: Mood; className?: string }) {
  return (
    <svg className={`vd-student ${className}`} data-mood={mood} data-testid="dialog-student" viewBox="0 0 140 170" role="img" aria-label={`Student (${mood})`}>
      <g className="vd-fx vd-fx-stars" aria-hidden="true">
        <path d="M22 26l2.5 6 6 .8-4.4 4.2 1 6-5.1-3-5.1 3 1-6-4.4-4.2 6-.8z" className="vd-star vd-star-1" />
      </g>
      <g className="vd-body-wrap">
        <g className="vd-arm vd-arm-l">
          <rect x="18" y="104" width="14" height="38" rx="7" className="vd-sleeve" />
          <circle cx="25" cy="146" r="8" className="vd-skin" />
        </g>
        <g className="vd-arm vd-arm-r">
          <rect x="108" y="104" width="14" height="38" rx="7" className="vd-sleeve" />
          <circle cx="115" cy="146" r="8" className="vd-skin" />
        </g>
        <rect x="34" y="94" width="72" height="62" rx="20" className="vd-shirt" />
        <rect x="58" y="84" width="24" height="16" rx="6" className="vd-skin" />
        <g className="vd-head">
          <circle cx="70" cy="56" r="34" className="vd-skin" />
          <path d="M36 54a34 34 0 0 1 68 0q-14-16-34-14t-34 14z" className="vd-hair" />
          <g className="vd-eyes">
            <ellipse cx="57" cy="60" rx="4.5" ry="6" className="vd-eye-dark vd-eye-l" />
            <ellipse cx="83" cy="60" rx="4.5" ry="6" className="vd-eye-dark vd-eye-r" />
          </g>
          <g className="vd-eyes-happy">
            <path d="M51 63q6-10 12 0" className="vd-eye-arc-dark" />
            <path d="M77 63q6-10 12 0" className="vd-eye-arc-dark" />
          </g>
          <path d="M60 74q10 8 20 0" className="vd-mouth vd-mouth-smile vd-mouth-dark" />
          <ellipse cx="70" cy="76" rx="6" ry="4.5" className="vd-mouth vd-mouth-talk vd-mouth-dark-fill" />
          <path d="M61 77q9-4 18 0" className="vd-mouth vd-mouth-flat vd-mouth-dark" />
          {/* headset + microphone */}
          <path d="M34 56a36 36 0 0 1 72 0" className="vd-headset" />
          <rect x="29" y="52" width="10" height="20" rx="5" className="vd-earcup" />
          <rect x="101" y="52" width="10" height="20" rx="5" className="vd-earcup" />
          <path d="M34 70q4 18 28 18" className="vd-headset" />
          <circle cx="64" cy="88" r="5" className="vd-mic" />
        </g>
      </g>
      <g className="vd-fx vd-fx-speak" aria-hidden="true">
        <path d="M10 64q-8 10 0 20" className="vd-wave vd-wave-1" />
        <path d="M4 56q-14 18 0 36" className="vd-wave vd-wave-2" />
      </g>
      <ellipse cx="70" cy="164" rx="36" ry="5" className="vd-shadow" />
    </svg>
  );
}
