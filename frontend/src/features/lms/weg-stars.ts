import { useSyncExternalStore } from "react";

import { WEG_BOOK_LEVELS, wegUnits, type WegUnit } from "./weg";

/** Wiederholung / Abschluss-Wiederholung markers on the "Mein Weg" map. They sit next to the lesson dot they follow, do not count as lessons
 * and open that lesson's "Wiederholung" sheet. Only levels with book pages have them; the student can switch them off in the settings. */
export const WEG_STARS: Record<string, WegUnit[]> = Object.fromEntries(WEG_BOOK_LEVELS.map((level) => [level, wegUnits(level)]));

const KEY = "vizu-weg-stars";
const EVENT = "vizu-weg-stars-change";

const subscribe = (cb: () => void) => {
  window.addEventListener("storage", cb);
  window.addEventListener(EVENT, cb);
  return () => {
    window.removeEventListener("storage", cb);
    window.removeEventListener(EVENT, cb);
  };
};
const read = () => {
  try {
    return window.localStorage.getItem(KEY) !== "off";
  } catch {
    return true;
  }
};

/** true = show the stars (default); the choice is kept in this browser. */
export function useWegStars(): [boolean, (on: boolean) => void] {
  const on = useSyncExternalStore(subscribe, read, () => true);
  const set = (value: boolean) => {
    try {
      window.localStorage.setItem(KEY, value ? "on" : "off");
    } catch {
      /* private mode: the switch just does not stick */
    }
    window.dispatchEvent(new Event(EVENT));
  };
  return [on, set];
}
