import { useSyncExternalStore } from "react";

/** Wiederholung / Abschluss-Wiederholung markers on the "Mein Weg" map. They sit next to the lesson dot they follow, do not count as lessons
 * and open that lesson's "Wiederholung" sheet. Only B1 has them so far (its book units); the student can switch them off in the settings. */
export interface WegStar {
  id: string;
  /** the lesson number the marker follows (the unit lives inside that lesson) */
  after: number;
  final?: boolean;
}

export const WEG_STARS: Record<string, WegStar[]> = {
  B1: [
    { id: "W1", after: 3 }, { id: "W2", after: 6 }, { id: "W3", after: 9 }, { id: "W4", after: 12 }, { id: "W5", after: 15 }, { id: "W6", after: 18 },
    { id: "Y", after: 20, final: true },
  ],
};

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
