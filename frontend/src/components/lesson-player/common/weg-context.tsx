"use client";

import { createContext, useContext } from "react";

/** Mein-Weg lesson view (A4 sheets, /weg/[lessonId]): the sheet asks the lesson-player sections for a two-column layout (task / text on
 * the left, questions / answer field on the right) and hears about a final "Yuborish" of a Schreiben / Sprechen answer (to tell the
 * teachers). Outside the Mein-Weg view the default applies: no split, no callback — the sections look and work as before. */
export interface WegLayout {
  split: boolean;
  /** Slide look (Mein Weg): the section keeps no card chrome and no title of its own (the sheet header already shows it). */
  slide?: boolean;
  onSubmitted?: (kind: "schreiben" | "sprechen") => void;
}

const WegLayoutContext = createContext<WegLayout>({ split: false });

export const WegLayoutProvider = WegLayoutContext.Provider;

export function useWegLayout(): WegLayout {
  return useContext(WegLayoutContext);
}
