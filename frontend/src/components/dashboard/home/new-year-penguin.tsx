"use client";

import { useEffect, useRef, useState } from "react";

import { useTranslation } from "@/lib/i18n/use-translation";

import styles from "./new-year-penguin.module.css";

/** New Year promo: a transparent, layered vector penguin (Santa hat, "Deutsch B1" certificate) that rises from BEHIND the
 * dashboard Werbung banner, waves, blinks and sinks back again (loop ~10.7 s, ~5 s pause). The lower part of the box lies
 * behind the opaque banner (this overlay is z-0, the banner wrapper z-10). The promo line is plain HTML, not part of the
 * artwork. No background of any kind; pure CSS transforms; pupils follow the pointer (rAF-throttled). Mounted lazily after
 * idle by advertisement-banner.tsx; frozen while the tab is hidden or the overlay is off screen. */
export default function NewYearPenguin() {
  const { t } = useTranslation();
  const rootRef = useRef<HTMLDivElement>(null);
  const [ready, setReady] = useState(false);
  const [wide, setWide] = useState(false);

  // tablets and desktops only (>= 640 px): on a phone the welcome text has no room beside the banner
  useEffect(() => {
    const mq = window.matchMedia("(min-width: 640px)");
    const sync = () => setWide(mq.matches);
    sync();
    mq.addEventListener("change", sync);
    return () => mq.removeEventListener("change", sync);
  }, []);

  // do not compete with the first paint: start after idle
  useEffect(() => {
    if (!wide) return;
    const w = window as Window & {
      requestIdleCallback?: (cb: () => void, o?: { timeout: number }) => number;
      cancelIdleCallback?: (id: number) => void;
    };
    if (w.requestIdleCallback) {
      const id = w.requestIdleCallback(() => setReady(true), { timeout: 2500 });
      return () => w.cancelIdleCallback?.(id);
    }
    const id = window.setTimeout(() => setReady(true), 1200);
    return () => window.clearTimeout(id);
  }, [wide]);

  useEffect(() => {
    const root = rootRef.current;
    if (!ready || !wide || !root) return;
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    // pause when the tab is hidden or the overlay scrolled out of view
    let visible = true;
    const syncPause = () => root.setAttribute("data-paused", String(document.hidden || !visible));
    const io = new IntersectionObserver((entries) => {
      visible = entries.some((e) => e.isIntersecting);
      syncPause();
    });
    io.observe(root);
    document.addEventListener("visibilitychange", syncPause);

    // the penguin looks at the visitor: pupils follow the pointer
    let frame = 0;
    let px = 0;
    let py = 0;
    const apply = () => {
      frame = 0;
      const r = root.getBoundingClientRect();
      const cx = r.right - r.width * 0.05 - 70;
      const cy = r.top - 60;
      const dx = Math.max(-1, Math.min(1, (px - cx) / 360));
      const dy = Math.max(-1, Math.min(1, (py - cy) / 260));
      root.style.setProperty("--pg-x", (dx * 3).toFixed(2));
      root.style.setProperty("--pg-y", (dy * 2.2).toFixed(2));
    };
    const onMove = (e: PointerEvent) => {
      px = e.clientX;
      py = e.clientY;
      if (!frame) frame = requestAnimationFrame(apply);
    };
    if (!reduced) window.addEventListener("pointermove", onMove, { passive: true });

    return () => {
      io.disconnect();
      document.removeEventListener("visibilitychange", syncPause);
      window.removeEventListener("pointermove", onMove);
      if (frame) cancelAnimationFrame(frame);
    };
  }, [ready, wide]);

  if (!wide) return null;
  if (!ready) return <div ref={rootRef} className={styles.root} aria-hidden="true" />;

  return (
    <div ref={rootRef} className={styles.root} aria-hidden="true" data-testid="new-year-penguin">
      <p className={styles.text} data-testid="new-year-penguin-text">
        {t("dashboard.newYearPromoA")} <span className={styles.gold}>{t("dashboard.newYearPromoGold")}</span>{" "}
        {t("dashboard.newYearPromoB")}
      </p>
      <div className={styles.stage}>
        <div className={styles.rise}>
          <svg className={styles.svg} viewBox="0 0 210 204" xmlns="http://www.w3.org/2000/svg" focusable="false">
            <defs>
              <radialGradient id="pgn-body" cx="0.35" cy="0.3" r="0.9">
                <stop offset="0" stopColor="#4c63ab" />
                <stop offset="0.5" stopColor="#25346a" />
                <stop offset="1" stopColor="#101838" />
              </radialGradient>
              <radialGradient id="pgn-belly" cx="0.4" cy="0.3" r="0.85">
                <stop offset="0" stopColor="#ffffff" />
                <stop offset="0.65" stopColor="#eaeff8" />
                <stop offset="1" stopColor="#c6d1e6" />
              </radialGradient>
              <radialGradient id="pgn-eye" cx="0.4" cy="0.35" r="0.8">
                <stop offset="0" stopColor="#ffffff" />
                <stop offset="1" stopColor="#dfe6f3" />
              </radialGradient>
              <linearGradient id="pgn-beak" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0" stopColor="#ffc94d" />
                <stop offset="1" stopColor="#ee8a00" />
              </linearGradient>
              <linearGradient id="pgn-hat" x1="0.1" y1="0" x2="0.9" y2="1">
                <stop offset="0" stopColor="#ff6f6f" />
                <stop offset="0.5" stopColor="#d3141f" />
                <stop offset="1" stopColor="#8b0a14" />
              </linearGradient>
              <radialGradient id="pgn-fur" cx="0.4" cy="0.3" r="0.9">
                <stop offset="0" stopColor="#ffffff" />
                <stop offset="1" stopColor="#d9e1ef" />
              </radialGradient>
              <linearGradient id="pgn-cert" x1="0" y1="0" x2="1" y2="1">
                <stop offset="0" stopColor="#fffef8" />
                <stop offset="1" stopColor="#f3e7c6" />
              </linearGradient>
              <linearGradient id="pgn-gold" x1="0" y1="0" x2="1" y2="1">
                <stop offset="0" stopColor="#ffe08a" />
                <stop offset="1" stopColor="#c8901a" />
              </linearGradient>
              <linearGradient id="pgn-flip" x1="0" y1="0" x2="1" y2="0">
                <stop offset="0" stopColor="#3a4e92" />
                <stop offset="1" stopColor="#141c40" />
              </linearGradient>
            </defs>

            <g className={styles.sway}>
              {/* body + belly */}
              <ellipse cx="105" cy="160" rx="60" ry="82" fill="url(#pgn-body)" />
              <ellipse cx="105" cy="182" rx="42" ry="58" fill="url(#pgn-belly)" />

              {/* waving flipper (the free one) */}
              <g transform="translate(150 142)">
                <g className={styles.wave}>
                  <path d="M-10 0 C-17 22 -14 46 -3 62 C10 54 16 26 10 0 Z" fill="url(#pgn-flip)" />
                  <path d="M-4 6 C-8 22 -7 38 -2 50" fill="none" stroke="#6b7fc4" strokeOpacity="0.45" strokeWidth="2" strokeLinecap="round" />
                </g>
              </g>

              {/* head */}
              <g className={styles.head}>
                <ellipse cx="105" cy="88" rx="58" ry="50" fill="url(#pgn-body)" />
                <ellipse cx="62" cy="96" rx="7" ry="20" fill="#ffffff" opacity="0.1" />
                {/* white face (two lobes) */}
                <ellipse cx="89" cy="98" rx="25" ry="27" fill="url(#pgn-belly)" />
                <ellipse cx="121" cy="98" rx="25" ry="27" fill="url(#pgn-belly)" />
                <ellipse cx="105" cy="110" rx="26" ry="20" fill="url(#pgn-belly)" />
                {/* cheeks */}
                <circle cx="73" cy="108" r="6.5" fill="#ff8fa3" opacity="0.5" />
                <circle cx="137" cy="108" r="6.5" fill="#ff8fa3" opacity="0.5" />
                {/* eyes */}
                <circle cx="90" cy="92" r="11" fill="url(#pgn-eye)" stroke="#9fb0d2" strokeWidth="0.8" />
                <circle cx="120" cy="92" r="11" fill="url(#pgn-eye)" stroke="#9fb0d2" strokeWidth="0.8" />
                <g className={styles.pupils}>
                  <circle cx="90" cy="93" r="6.6" fill="#111a33" />
                  <circle cx="120" cy="93" r="6.6" fill="#111a33" />
                  <circle cx="92.6" cy="90.4" r="2.3" fill="#ffffff" />
                  <circle cx="122.6" cy="90.4" r="2.3" fill="#ffffff" />
                  <circle cx="88" cy="95.5" r="1.1" fill="#ffffff" opacity="0.8" />
                  <circle cx="118" cy="95.5" r="1.1" fill="#ffffff" opacity="0.8" />
                </g>
                {/* eyelids (blink) */}
                <g className={styles.lids}>
                  <ellipse cx="90" cy="92" rx="11.6" ry="11.6" fill="#dfe6f3" />
                  <ellipse cx="120" cy="92" rx="11.6" ry="11.6" fill="#dfe6f3" />
                  <path d="M80 94 Q90 99 100 94 M110 94 Q120 99 130 94" fill="none" stroke="#2a3563" strokeWidth="1.6" strokeLinecap="round" />
                </g>
                {/* beak */}
                <path d="M94 104 Q105 97 116 104 Q113 119 105 121 Q97 119 94 104 Z" fill="url(#pgn-beak)" />
                <path d="M96 109 Q105 113 114 109" fill="none" stroke="#c46a00" strokeWidth="1.3" strokeLinecap="round" opacity="0.6" />
                <ellipse cx="102" cy="104" rx="4" ry="1.8" fill="#fff3c4" opacity="0.7" />

                {/* Santa hat */}
                <path d="M48 70 C46 40 78 12 112 13 C142 14 162 34 167 60 L156 72 Z" fill="url(#pgn-hat)" />
                <path d="M60 64 C64 44 84 26 108 24 C96 36 90 50 92 66 Z" fill="#ffffff" opacity="0.12" />
                <path d="M130 30 C146 36 158 48 160 62" fill="none" stroke="#7a0811" strokeOpacity="0.35" strokeWidth="3" strokeLinecap="round" />
                <ellipse cx="104" cy="68" rx="58" ry="12" transform="rotate(-6 104 68)" fill="url(#pgn-fur)" />
                <ellipse cx="96" cy="64" rx="28" ry="3.4" transform="rotate(-6 96 64)" fill="#ffffff" opacity="0.75" />
                <circle cx="166" cy="63" r="11" fill="url(#pgn-fur)" />
                <circle cx="163" cy="60" r="4" fill="#ffffff" opacity="0.8" />
              </g>

              {/* certificate "Deutsch B1" */}
              <g className={styles.cert}>
                <rect x="53" y="126" width="104" height="66" rx="4" fill="#0a1f52" opacity="0.18" transform="translate(2 3)" />
                <rect x="53" y="126" width="104" height="66" rx="4" fill="url(#pgn-cert)" stroke="url(#pgn-gold)" strokeWidth="3" />
                <rect x="58" y="131" width="94" height="56" rx="2" fill="none" stroke="#d9a521" strokeWidth="0.9" />
                <text x="105" y="142" textAnchor="middle" fontFamily="Georgia, 'Times New Roman', serif" fontSize="7" fontWeight="700" letterSpacing="1.6" fill="#0a1f52">
                  ZERTIFIKAT
                </text>
                <text x="105" y="162" textAnchor="middle" fontFamily="'Segoe UI', Arial, Helvetica, sans-serif" fontSize="18" fontWeight="800" fill="#0a1f52">
                  Deutsch
                </text>
                <text x="105" y="183" textAnchor="middle" fontFamily="'Segoe UI', Arial, Helvetica, sans-serif" fontSize="23" fontWeight="900" fill="#c1121f">
                  B1
                </text>
                <g transform="translate(139 175)">
                  <path d="M-6 4 L-9 17 L-4 14 L-1 18 L1 5 Z" fill="#c1121f" />
                  <path d="M6 4 L9 17 L4 14 L1 18 L-1 5 Z" fill="#9d0d18" />
                  <circle r="8" fill="url(#pgn-gold)" stroke="#a87408" strokeWidth="0.8" />
                  <path d="M0 -4.2 L1.3 -1.3 L4.4 -1 L2.1 1.1 L2.8 4.2 L0 2.6 L-2.8 4.2 L-2.1 1.1 L-4.4 -1 L-1.3 -1.3 Z" fill="#fff6d0" />
                </g>
              </g>

              {/* the flipper that holds the certificate */}
              <g transform="translate(51 143) rotate(-7) scale(0.86)">
                <path d="M-10 0 C-17 22 -14 46 -3 62 C10 54 16 26 10 0 Z" fill="url(#pgn-flip)" />
                <path d="M-4 6 C-8 22 -7 38 -2 50" fill="none" stroke="#6b7fc4" strokeOpacity="0.45" strokeWidth="2" strokeLinecap="round" />
              </g>
            </g>
          </svg>
        </div>
      </div>
    </div>
  );
}
