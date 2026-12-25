"use client";

import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from "react";

/** The student's answers of one B1 lesson, by cell id. Stage 1 keeps them in the page; the server save comes with the answers API. */
interface B1AnswersValue {
  answers: Record<string, string>;
  setAnswer: (id: string, value: string) => void;
  submitted: Record<string, boolean>;
  markSubmitted: (id: string) => void;
  check: boolean;
}

const Ctx = createContext<B1AnswersValue | null>(null);

/** `?koordinata=1` in the URL draws a red border round every cell (the owner's coordinate check of a new lesson). */
export function B1AnswersProvider({ children }: { children: ReactNode }) {
  const [check] = useState(() => typeof window !== "undefined" && new URLSearchParams(window.location.search).has("koordinata"));
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [submitted, setSubmitted] = useState<Record<string, boolean>>({});
  const setAnswer = useCallback((id: string, value: string) => setAnswers((a) => ({ ...a, [id]: value })), []);
  const markSubmitted = useCallback((id: string) => setSubmitted((s) => ({ ...s, [id]: true })), []);
  const value = useMemo(() => ({ answers, setAnswer, submitted, markSubmitted, check }), [answers, setAnswer, submitted, markSubmitted, check]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useB1Answers(): B1AnswersValue {
  const v = useContext(Ctx);
  if (!v) throw new Error("useB1Answers outside B1AnswersProvider");
  return v;
}
