"use client";

import { useEffect, useRef, useState } from "react";

import { countUpValue } from "../lib/results-format";

/** Counts from 0 to `target` the first time the element is visible (IntersectionObserver + requestAnimationFrame).
 * No animation, just the final number, when the browser has no IntersectionObserver or the visitor prefers reduced motion. */
export function useCountUp<T extends HTMLElement>(target: number, durationMs = 1100) {
  const ref = useRef<T | null>(null);
  const [visible, setVisible] = useState(false);
  const [animated, setAnimated] = useState(0);
  const instant =
    typeof window === "undefined" ||
    typeof IntersectionObserver === "undefined" ||
    window.matchMedia?.("(prefers-reduced-motion: reduce)").matches === true;

  useEffect(() => {
    if (instant) return;
    const node = ref.current;
    if (!node) return;
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries.some((entry) => entry.isIntersecting)) {
          setVisible(true);
          observer.disconnect();
        }
      },
      { threshold: 0.3 },
    );
    observer.observe(node);
    return () => observer.disconnect();
  }, [instant]);

  useEffect(() => {
    if (instant || !visible) return;
    let frame = 0;
    const start = performance.now();
    const tick = (now: number) => {
      const progress = Math.min((now - start) / durationMs, 1);
      setAnimated(countUpValue(target, progress));
      if (progress < 1) frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [instant, visible, target, durationMs]);

  return { ref, value: instant ? Math.max(0, Math.round(target)) : animated };
}
