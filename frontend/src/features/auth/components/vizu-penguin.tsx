/** The VIZU penguin of the sign-in pages: the owner's sample penguin (scarf in the German flag colours), "VIZU" on its chest, holding a
 * pretzel (sign in) or a certificate (registration). Decorative. The brand logo stays the owner's file (constants/brand.ts). */

export type PenguinItem = "pretzel" | "certificate";

const PRETZEL = "M-24 45 C-6 28 8 6 22 -18 C38 -46 80 -40 76 -4 C72 32 38 52 0 52 C-38 52 -72 32 -76 -4 C-80 -40 -38 -46 -22 -18 C-8 6 6 28 24 45";

export default function VizuPenguin({ holding, className = "" }: { holding: PenguinItem; className?: string }) {
  return (
    <svg viewBox="30 12 500 586" className={className} aria-hidden="true" focusable="false" data-testid="vizu-penguin" data-holding={holding}>
      <ellipse cx="300" cy="582" rx="190" ry="13" fill="#7C2D12" opacity=".22" />
      <path d="M190 350 C120 345 58 285 46 212 C41 181 70 168 88 192 C110 238 142 262 196 282Z" fill="#1E2F57" />
      <g fill="#FF9A1F">
        <path d="M188 562 C188 538 214 528 244 532 C280 534 296 548 292 564 C288 578 270 570 262 566 C256 580 232 580 226 568 C214 580 188 578 188 562Z" />
        <path d="M412 562 C412 538 386 528 356 532 C320 534 304 548 308 564 C312 578 330 570 338 566 C344 580 368 580 374 568 C386 580 412 578 412 562Z" />
      </g>
      <path d="M300 58 C414 58 464 150 468 252 C494 318 506 392 488 446 C466 522 390 550 300 550 C210 550 134 522 112 446 C94 392 106 318 132 252 C136 150 186 58 300 58Z" fill="#1E2F57" />
      <path d="M386 82 C440 120 466 180 468 252 C494 318 506 392 488 446 C470 508 418 538 352 547 C440 500 462 420 448 330 C436 240 452 150 386 82Z" fill="#17254A" />
      <path d="M282 62 C280 38 298 22 322 24 C310 32 306 40 308 48 C318 38 336 38 346 46 C330 48 322 56 318 66Z" fill="#1E2F57" />
      <path d="M300 152 C332 108 416 116 416 194 C416 264 362 292 300 292 C238 292 184 264 184 194 C184 116 268 108 300 152Z" fill="#fff" />
      <path d="M300 262 C392 262 430 336 430 416 C430 500 372 536 300 536 C228 536 170 500 170 416 C170 336 208 262 300 262Z" fill="#fff" />
      <g fill="none" stroke="#1E2F57" strokeWidth="7" strokeLinecap="round">
        <path d="M230 144 Q250 132 272 142" />
        <path d="M328 142 Q350 132 370 144" />
      </g>
      <g>
        <ellipse cx="252" cy="184" rx="23" ry="28" fill="#101828" />
        <ellipse cx="348" cy="184" rx="23" ry="28" fill="#101828" />
        <circle cx="260" cy="172" r="9" fill="#fff" />
        <circle cx="356" cy="172" r="9" fill="#fff" />
        <circle cx="244" cy="197" r="4" fill="#fff" />
        <circle cx="340" cy="197" r="4" fill="#fff" />
      </g>
      <ellipse cx="214" cy="226" rx="19" ry="11" fill="#FF9E9E" opacity=".7" />
      <ellipse cx="386" cy="226" rx="19" ry="11" fill="#FF9E9E" opacity=".7" />
      <path d="M266 226 Q300 282 334 226Z" fill="#8C2B1F" />
      <path d="M266 228 Q300 246 334 228 Q322 260 300 261 Q278 260 266 228Z" fill="#EE7A10" />
      <path d="M256 222 C272 208 288 200 300 200 C312 200 328 208 344 222 C330 238 314 244 300 244 C286 244 270 238 256 222Z" fill="#FFA726" />
      {/* the German flag around the neck: the loose end, then the three stripes of the scarf */}
      <g transform="rotate(9 214 350)">
        <rect x="186" y="340" width="19" height="112" fill="#17181D" />
        <rect x="205" y="340" width="19" height="118" fill="#D7141A" />
        <rect x="224" y="340" width="19" height="112" fill="#FFC400" />
      </g>
      <path d="M151 258 Q300 332 449 258 L456 287 Q300 364 144 287Z" fill="#17181D" />
      <path d="M144 287 Q300 364 456 287 L461 315 Q300 394 139 315Z" fill="#D7141A" />
      <path d="M139 315 Q300 394 461 315 L465 342 Q300 424 135 342Z" fill="#FFC400" />
      <text x="312" y="452" textAnchor="middle" textLength="146" lengthAdjust="spacingAndGlyphs" fontSize="60" fontWeight="900" fill="#EA580C" fontFamily="Arial Black, Arial, sans-serif">
        VIZU
      </text>
      {holding === "pretzel" ? (
        <g transform="translate(428 488) scale(.8)" fill="none" strokeLinecap="round">
          <path d={PRETZEL} stroke="#7E3F0C" strokeWidth="28" />
          <path d={PRETZEL} stroke="#C26E1C" strokeWidth="21" />
          <path d="M-68 4h1 M-50 -30h1 M-30 -20h1 M-4 18h1 M10 2h1 M36 -28h1 M64 -20h1 M68 12h1 M48 34h1 M18 50h1 M-22 48h1 M-56 28h1" stroke="#FFF8EC" strokeWidth="7" strokeLinecap="square" />
        </g>
      ) : (
        <g transform="translate(438 486) rotate(9)">
          <rect x="-60" y="-46" width="120" height="92" rx="8" fill="#FFF8EC" stroke="#EA580C" strokeWidth="7" />
          <path d="M-36 -18H36 M-40 -1H40 M-40 16H4" stroke="#B89F85" strokeWidth="6" strokeLinecap="round" />
          <path d="M20 26 L12 56 L24 48 L32 58 L36 30Z" fill="#D7141A" />
          <circle cx="28" cy="22" r="15" fill="#FFC400" stroke="#C2410C" strokeWidth="4" />
        </g>
      )}
      <path d="M446 306 C498 346 510 432 456 466 C428 484 394 476 396 454 C398 436 420 440 428 428 C438 402 430 362 404 332Z" fill="#1E2F57" stroke="#101B38" strokeWidth="4" strokeLinejoin="round" />
    </svg>
  );
}
