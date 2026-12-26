"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { useQueryClient } from "@tanstack/react-query";

import { b1Keys, useB1State } from "@/features/b1-book/hooks/use-b1-book";
import { putB1Answers } from "@/features/b1-book/services/b1-book-service";
import type { B1ClosedState, B1Layout, B1TaskState } from "@/features/b1-book/types";

/** The student's work in one B1 lesson. The cells are typed into the page state and saved to the server a moment later (a half-done lesson
 * resumes on any device); what was handed in, the tasks and the result of a closed section come from the server state. */
interface B1AnswersValue {
  lessonId: string;
  answers: Record<string, string>;
  setAnswer: (id: string, value: string) => void;
  /** closed section -> hand-in state (right / wrong per cell only for a confirmed key) */
  closed: Partial<Record<string, B1ClosedState>>;
  tasks: Record<string, B1TaskState>;
  /** cells that can no longer be changed (a handed-in closed section, the handed-in grammar sentences) */
  locked: Set<string>;
  /** the state changed on the server (a hand-in): reload it */
  refresh: () => void;
  /** sends what is still waiting and waits for it (before a hand-in); false while something could not be saved */
  saveNow: () => Promise<boolean>;
  saving: boolean;
  check: boolean;
}

const Ctx = createContext<B1AnswersValue | null>(null);
const SAVE_DELAY_MS = 700;

/** `?koordinata=1` in the URL draws a red border round every cell (the owner's coordinate check of a new lesson). */
export function B1AnswersProvider({ children, lessonId, layout }: { children: ReactNode; lessonId: string; layout: B1Layout | null }) {
  const queryClient = useQueryClient();
  const [check] = useState(() => typeof window !== "undefined" && new URLSearchParams(window.location.search).has("koordinata"));
  const { data: server } = useB1State(lessonId, Boolean(layout));
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [saving, setSaving] = useState(false);
  const hydrated = useRef(false);
  const dirty = useRef<Record<string, string>>({});
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const sending = useRef<Promise<void>>(Promise.resolve()); // the saves run one after another: waiting for the last waits for all

  // the saved cells fill the page once (a reload on another device continues where the student stopped)
  useEffect(() => {
    if (!server || hydrated.current) return;
    hydrated.current = true;
    setAnswers((local) => ({ ...server.answers, ...local }));
  }, [server]);

  const flush = useCallback(() => {
    timer.current = null;
    const batch = dirty.current;
    dirty.current = {};
    if (Object.keys(batch).length === 0) return sending.current;
    setSaving(true);
    sending.current = sending.current.then(async () => {
      try {
        await putB1Answers(lessonId, batch);
      } catch {
        dirty.current = { ...batch, ...dirty.current }; // try again with the next change
      } finally {
        setSaving(false);
      }
    });
    return sending.current;
  }, [lessonId]);

  const setAnswer = useCallback((id: string, value: string) => {
    setAnswers((a) => ({ ...a, [id]: value }));
    dirty.current[id] = value;
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(() => void flush(), SAVE_DELAY_MS);
  }, [flush]);

  // leaving the lesson saves what is still waiting
  useEffect(() => () => { if (timer.current) { clearTimeout(timer.current); void flush(); } }, [flush]);

  const refresh = useCallback(() => {
    void flush().then(() => queryClient.invalidateQueries({ queryKey: b1Keys.state(lessonId) }));
  }, [flush, queryClient, lessonId]);

  const saveNow = useCallback(async () => {
    if (timer.current) clearTimeout(timer.current);
    await flush();
    return Object.keys(dirty.current).length === 0;
  }, [flush]);

  const closed = useMemo(() => server?.closed ?? {}, [server]);
  const tasks = useMemo(() => server?.tasks ?? {}, [server]);
  const locked = useMemo(() => {
    const ids = new Set<string>();
    for (const sec of Object.keys(closed) as (keyof B1Layout["sections"])[]) {
      if (!closed[sec]?.submitted || !layout) continue;
      const walk = (n: unknown) => {
        if (Array.isArray(n)) n.forEach(walk);
        else if (n && typeof n === "object") {
          const o = n as { type?: string; cells?: { id: string; type: string }[]; items?: { id: string }[] } & Record<string, unknown>;
          // as on the server only the graded cells lock: a free sentence on the same page is handed in separately
          if (o.type === "page") (o.cells ?? []).filter((c) => c.type !== "text").forEach((c) => ids.add(c.id));
          else if (o.type === "quiz") (o.items ?? []).forEach((c) => ids.add(c.id));
          else Object.values(o).forEach(walk);
        }
      };
      walk(layout.sections[sec]);
    }
    for (const b of Object.values(layout?.sections ?? {}).flat().flatMap((i) => (i.layout === "stack" ? i.blocks : []))) {
      if (b.type === "submit" && b.task && tasks[b.task]?.submitted) (b.cells ?? []).forEach((c) => ids.add(c));
    }
    return ids;
  }, [closed, tasks, layout]);

  const value = useMemo(() => ({ lessonId, answers, setAnswer, closed, tasks, locked, refresh, saveNow, saving, check }),
    [lessonId, answers, setAnswer, closed, tasks, locked, refresh, saveNow, saving, check]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useB1Answers(): B1AnswersValue {
  const v = useContext(Ctx);
  if (!v) throw new Error("useB1Answers outside B1AnswersProvider");
  return v;
}
