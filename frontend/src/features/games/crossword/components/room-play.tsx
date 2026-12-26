"use client";

import { useMemo, useRef, useState } from "react";
import Link from "next/link";
import { useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, ArrowLeftRight, CheckCheck, Delete, Lightbulb, RotateCcw, Trophy } from "lucide-react";

import { GlassPanel } from "@/features/battle/components/battle-ui";
import CompletionPanel from "@/features/games/crossword/components/completion-panel";
import CrosswordGrid from "@/features/games/crossword/components/crossword-grid";
import SoundControls from "@/features/games/crossword/components/sound-controls";
import type { useCrosswordSound } from "@/features/games/crossword/hooks/use-crossword-sound";
import {
  type Dir, type Entry, activeEntry, advance, buildCells, effectiveDir, entriesByDir, entryById, entryCells, entryWord, firstOpenCell, moveFocus, pending, percentSolved,
  stepInEntry, toggleDir,
} from "@/features/games/crossword/lib/grid";
import { checkCells, errorCode, requestHint, type CheckResponse, type StartResponse } from "@/features/games/crossword/services/crossword-service";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

import "@/features/games/crossword/crossword.css";

type Note = { kind: "ok" | "err" | "info"; text: string } | null;

/** One running attempt: the grid, the clues and the server-verified state. The client only sends the letters it typed; what is right, what it scores and when the
 * room is finished is always the server's answer. Remount (key = attempt id) to start from a fresh attempt. */
export default function RoomPlay({ data, sound, onRestart, restarting }: {
  data: StartResponse;
  sound: ReturnType<typeof useCrosswordSound>;
  onRestart: () => void;
  restarting: boolean;
}) {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const { puzzle, attempt, room } = data;
  const cells = useMemo(() => buildCells(puzzle), [puzzle]);
  const first = useMemo(() => firstOpenCell(puzzle, attempt.solved), [puzzle, attempt.solved]);

  const [solved, setSolved] = useState<Record<string, string>>(attempt.solved);
  const [hinted, setHinted] = useState<Set<string>>(() => new Set(attempt.hinted));
  const [typed, setTyped] = useState<Record<string, string>>({});
  const [wrong, setWrong] = useState<Set<string>>(() => new Set());
  const [doneWords, setDoneWords] = useState<Set<string>>(() => new Set(attempt.solved_words));
  const [selected, setSelected] = useState<string | null>(first?.key ?? null);
  const [dir, setDir] = useState<Dir>(first?.dir ?? "across");
  const [score, setScore] = useState(attempt.score);
  const [mistakes, setMistakes] = useState(attempt.mistakes);
  const [hintsLeft, setHintsLeft] = useState(attempt.hints_left);
  const [result, setResult] = useState<CheckResponse | null>(null);
  const [note, setNote] = useState<Note>(null);
  const [busy, setBusy] = useState(false);
  const [confirmReset, setConfirmReset] = useState(false);
  const sending = useRef(false);
  const queued = useRef<Record<string, string>>({});
  const completedRef = useRef(false);
  const gridInput = useRef<HTMLInputElement>(null);

  const current = selected ? activeEntry(puzzle, cells, selected, dir) : null;
  const finished = result !== null;
  const settings = data.settings;

  function fail(err: unknown) {
    const code = errorCode(err);
    if (completedRef.current) return; // the room is finished: a late request of ours is simply ignored
    if (code === "ATTEMPT_STALE" || code === "ATTEMPT_NOT_ACTIVE") {
      setNote({ kind: "info", text: t("games.cwStale") });
      window.setTimeout(onRestart, 900);
      return;
    }
    const known = ["HINT_LIMIT", "TOO_MANY_CHECKS", "CELL_ALREADY_SOLVED", "ROOM_UNAVAILABLE", "GAME_DISABLED"].includes(code);
    setNote({ kind: "err", text: known ? t(`games.cwErr_${code}`) : t("games.cwErrGeneric") });
  }

  function apply(res: Omit<CheckResponse, "correct" | "wrong"> & Partial<Pick<CheckResponse, "correct" | "wrong">>) {
    setSolved(res.solved);
    setDoneWords(new Set(res.solved_words));
    setScore(res.score);
    setMistakes(res.mistakes);
    setHintsLeft(res.hints_left);
    setTyped((prev) => Object.fromEntries(Object.entries(prev).filter(([k]) => !res.solved[k])));
    if (res.completed) {
      completedRef.current = true;
      setResult(res as CheckResponse);
      void qc.invalidateQueries({ queryKey: ["crossword-home"] });
    }
  }

  async function runCheck(toSend: Record<string, string>, manual = false) {
    if (completedRef.current || Object.keys(toSend).length === 0) return;
    if (sending.current) {
      Object.assign(queued.current, toSend); // another word was completed while a check is running: send it right after
      return;
    }
    sending.current = true;
    setBusy(true);
    let known = solved;
    try {
      const res = await checkCells(attempt.id, toSend);
      known = res.solved;
      apply(res);
      setWrong((prev) => {
        const next = new Set([...prev].filter((k) => !res.correct.includes(k)));
        res.wrong.forEach((k) => next.add(k));
        return next;
      });
      if (res.wrong.length) sound.play("wrong");
      else if (res.correct.length && !res.completed_words.length) sound.play("correct");
      if (res.completed_words.length && !res.completed) window.setTimeout(() => sound.play("word"), 60);
      if (res.completed) window.setTimeout(() => sound.play("complete"), 120);
      if (manual) {
        setNote({ kind: res.wrong.length ? "err" : "ok", text: t("games.cwCheckResult", { ok: res.correct.length, bad: res.wrong.length }) });
      } else if (res.completed_words.length && !res.completed) {
        setNote({ kind: "ok", text: t("games.cwWordDone", { n: res.solved_words.length, total: puzzle.entries.length }) });
      } else if (res.wrong.length) {
        setNote({ kind: "err", text: t("games.cwWrongWord") });
      }
    } catch (err) {
      fail(err);
    } finally {
      sending.current = false;
      setBusy(false);
    }
    const waiting = Object.fromEntries(Object.entries(queued.current).filter(([k]) => !known[k]));
    queued.current = {};
    if (Object.keys(waiting).length) void runCheck(waiting);
  }

  function select(key: string) {
    if (finished) return;
    if (key === selected) {
      setDir(toggleDir(cells, key, dir));
    } else {
      setSelected(key);
      setDir(effectiveDir(cells, key, dir));
    }
    sound.play("select");
  }

  function selectEntry(entry: Entry) {
    const open = entryCells(entry).find((k) => !solved[k]) ?? entryCells(entry)[0];
    setSelected(open);
    setDir(entry.dir);
    sound.play("select");
    gridInput.current?.focus({ preventScroll: true });
  }

  function onLetter(letter: string) {
    if (finished || !selected) return;
    if (solved[selected]) {
      if (current) setSelected(advance(current, selected, solved));
      return;
    }
    const nextTyped = { ...typed, [selected]: letter };
    setTyped(nextTyped);
    setWrong((prev) => {
      if (!prev.has(selected)) return prev;
      const next = new Set(prev);
      next.delete(selected);
      return next;
    });
    sound.play("type");
    if (current) setSelected(advance(current, selected, solved));
    // a word that is completely filled goes to the server (both words through this cell)
    const cell = cells.get(selected);
    const toSend: Record<string, string> = {};
    for (const id of [cell?.across, cell?.down]) {
      const entry = entryById(puzzle, id);
      if (entry && entryWord(entry, solved, nextTyped) !== null) Object.assign(toSend, pending(entryCells(entry), solved, nextTyped));
    }
    void runCheck(toSend);
  }

  function onBackspace() {
    if (finished || !selected) return;
    const clear = (key: string) => {
      setTyped((prev) => {
        const next = { ...prev };
        delete next[key];
        return next;
      });
      setWrong((prev) => {
        const next = new Set(prev);
        next.delete(key);
        return next;
      });
    };
    if ((typed[selected] || wrong.has(selected)) && !solved[selected]) {
      clear(selected);
      return;
    }
    const prevKey = current ? stepInEntry(current, selected, -1) : null;
    if (prevKey) {
      setSelected(prevKey);
      if (!solved[prevKey]) clear(prevKey);
    }
  }

  function onDelete() {
    if (finished || !selected || solved[selected]) return;
    setTyped((prev) => {
      const next = { ...prev };
      delete next[selected];
      return next;
    });
    setWrong((prev) => {
      const next = new Set(prev);
      next.delete(selected);
      return next;
    });
  }

  function onArrow(dRow: number, dCol: number) {
    if (finished || !selected) return;
    const next = moveFocus(puzzle, cells, selected, dRow, dCol);
    setSelected(next);
    const wanted: Dir = dCol !== 0 ? "across" : "down";
    setDir(effectiveDir(cells, next, wanted));
  }

  function onNextWord(back: boolean) {
    if (finished) return;
    const order = [...entriesByDir(puzzle, "across"), ...entriesByDir(puzzle, "down")].sort((a, b) => a.number - b.number || (a.dir === "across" ? -1 : 1));
    if (!order.length) return;
    const at = Math.max(0, order.findIndex((e) => e.id === current?.id));
    const entry = order[(at + (back ? order.length - 1 : 1)) % order.length];
    selectEntry(entry);
  }

  function onCheck() {
    const toSend = pending([...cells.keys()], solved, typed);
    if (Object.keys(toSend).length === 0) {
      setNote({ kind: "info", text: t("games.cwNothingToCheck") });
      return;
    }
    sound.play("click");
    void runCheck(toSend, true);
  }

  async function onHint() {
    if (finished || sending.current) return;
    if (hintsLeft <= 0) {
      setNote({ kind: "err", text: t("games.cwErr_HINT_LIMIT") });
      return;
    }
    let target = selected && !solved[selected] ? selected : null;
    if (!target && current) target = entryCells(current).find((k) => !solved[k]) ?? null;
    if (!target) target = firstOpenCell(puzzle, solved)?.key ?? null;
    if (!target) return;
    sending.current = true;
    setBusy(true);
    try {
      const [row, col] = target.split(",").map(Number);
      const res = await requestHint(attempt.id, row, col);
      apply(res);
      setHinted((prev) => new Set(prev).add(res.cell));
      setWrong((prev) => {
        const next = new Set(prev);
        next.delete(res.cell);
        return next;
      });
      sound.play("hint");
      if (res.completed_words.length && !res.completed) window.setTimeout(() => sound.play("word"), 200);
      if (res.completed) window.setTimeout(() => sound.play("complete"), 250);
      if (!res.completed) setNote({ kind: "info", text: t("games.cwHintUsed", { left: res.hints_left, cost: settings.hint_penalty }) });
      if (current) setSelected(advance(current, res.cell, res.solved));
    } catch (err) {
      fail(err);
    } finally {
      sending.current = false;
      setBusy(false);
    }
  }

  const progress = percentSolved(cells, solved);
  const across = entriesByDir(puzzle, "across");
  const down = entriesByDir(puzzle, "down");

  return (
    <div className="space-y-4" data-testid="cw-room-play" data-room={room.number}>
      <div className="flex flex-wrap items-center gap-3">
        <Link href="/spiele/kreuzwortraetsel" prefetch={false} data-testid="cw-back-map"
              className="inline-flex h-10 items-center gap-1.5 rounded-xl bg-white/10 px-3 text-sm font-bold text-white ring-1 ring-white/20 hover:bg-white/15">
          <ArrowLeft size={16} aria-hidden="true" /> {t("games.cwBackToMap")}
        </Link>
        <div className="min-w-0 flex-1">
          <h1 className="truncate text-xl font-black leading-tight sm:text-3xl" data-testid="cw-room-title">{room.number}. {room.city}</h1>
          <p className="truncate text-xs text-white/70 sm:text-sm">{room.title}</p>
        </div>
        <SoundControls prefs={sound.prefs} onToggleSfx={sound.toggleSfx} onToggleMusic={sound.toggleMusic} musicAvailable={data.music.tracks.length > 0} />
      </div>

      <div className="grid grid-cols-3 gap-2 text-center text-xs sm:text-sm" data-testid="cw-stats">
        <Stat icon={<Trophy size={14} aria-hidden="true" />} label={t("games.cwScore")} value={String(score)} testid="cw-score" />
        <Stat icon={<Lightbulb size={14} aria-hidden="true" />} label={t("games.cwHintsLeft")} value={String(hintsLeft)} testid="cw-hints-left" />
        <Stat icon={<CheckCheck size={14} aria-hidden="true" />} label={t("games.cwWords")} value={`${doneWords.size}/${puzzle.entries.length}`} testid="cw-words" />
      </div>
      <div className="h-2 overflow-hidden rounded-full bg-white/10" role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={progress} aria-label={t("games.cwProgress")}>
        <div className="h-full rounded-full bg-[var(--bt-gold)] transition-[width] duration-300" style={{ width: `${progress}%` }} />
      </div>

      <div className="cw-scene bt-on-color p-3 sm:p-5">
        {/* eslint-disable-next-line @next/next/no-img-element -- admin uploads and SVG scenes: the image is decoration, served as is */}
        {room.background && <img src={room.background} alt="" className="cw-scene-img" fetchPriority="high" decoding="async" data-testid="cw-scene" />}
        <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_minmax(0,22rem)] lg:items-start">
          <div className="space-y-3">
            <div className="rounded-xl bg-[#0b1530]/80 px-3 py-2 text-sm text-white backdrop-blur" data-testid="cw-active-clue" aria-live="polite">
              {current ? (
                <>
                  <p><span className="mr-1 font-black text-[var(--bt-gold)]">{current.number} {current.dir === "across" ? t("games.cwAcrossShort") : t("games.cwDownShort")}</span>{current.clue}
                    <span className="ml-1 text-white/55">({current.length})</span></p>
                  {current.hint && <p className="mt-0.5 text-xs italic text-white/70"><Lightbulb size={12} className="mr-1 inline text-[var(--bt-gold)]" aria-hidden="true" />{current.hint}</p>}
                </>
              ) : <p className="text-white/70">{t("games.cwPickCell")}</p>}
            </div>

            <CrosswordGrid puzzle={puzzle} cells={cells} solved={solved} typed={typed} hinted={hinted} wrong={wrong} selected={selected} dir={dir} active={current}
                           disabled={finished} inputRef={gridInput} label={t("games.cwGridLabel")} onSelect={select} onLetter={onLetter} onBackspace={onBackspace} onDelete={onDelete}
                           onArrow={onArrow} onToggleDir={() => selected && setDir(toggleDir(cells, selected, dir))} onNextWord={onNextWord} />

            <div className="flex flex-wrap items-center justify-center gap-1.5" data-testid="cw-keypad" aria-label={t("games.cwKeypad")}>
              {["Ä", "Ö", "Ü", "ß"].map((ch) => (
                <button key={ch} type="button" className="cw-key" data-testid={`cw-key-${ch}`} disabled={finished} onPointerDown={(e) => e.preventDefault()} onClick={() => onLetter(ch)}>{ch}</button>
              ))}
              <button type="button" className="cw-key" data-testid="cw-key-back" disabled={finished} aria-label={t("games.cwBackspace")} onPointerDown={(e) => e.preventDefault()} onClick={onBackspace}>
                <Delete size={18} aria-hidden="true" />
              </button>
              <button type="button" className="cw-key" data-testid="cw-key-dir" disabled={finished} aria-label={t("games.cwDirection")} title={t("games.cwDirection")} onPointerDown={(e) => e.preventDefault()}
                      onClick={() => selected && setDir(toggleDir(cells, selected, dir))}>
                <ArrowLeftRight size={18} aria-hidden="true" />
              </button>
            </div>

            <div className="grid grid-cols-3 gap-2">
              <button type="button" onClick={onCheck} disabled={finished || busy} data-testid="cw-check"
                      className="bt-btn-start inline-flex h-11 items-center justify-center gap-1.5 rounded-xl text-sm font-black uppercase tracking-wide disabled:opacity-50">
                <CheckCheck size={16} aria-hidden="true" /> {t("games.cwCheck")}
              </button>
              <button type="button" onClick={() => void onHint()} disabled={finished || busy || hintsLeft <= 0} data-testid="cw-hint"
                      className="inline-flex h-11 items-center justify-center gap-1.5 rounded-xl bg-white/10 text-sm font-bold text-white ring-1 ring-white/25 hover:bg-white/15 disabled:opacity-50">
                <Lightbulb size={16} aria-hidden="true" /> {t("games.cwHint")} <span className="text-white/60">−{settings.hint_penalty}</span>
              </button>
              <button type="button" onClick={() => setConfirmReset(true)} disabled={restarting} data-testid="cw-reset"
                      className="inline-flex h-11 items-center justify-center gap-1.5 rounded-xl bg-white/10 text-sm font-bold text-white ring-1 ring-white/25 hover:bg-white/15 disabled:opacity-50">
                <RotateCcw size={16} aria-hidden="true" /> {t("games.cwReset")}
              </button>
            </div>

            <p className={cn("min-h-6 text-center text-sm font-bold", note?.kind === "err" ? "text-red-300" : note?.kind === "ok" ? "text-emerald-300" : "text-white/80")}
               role="status" aria-live="polite" data-testid="cw-note">{note?.text ?? ""}</p>
            <p className="text-center text-[11px] text-white/55" data-testid="cw-mistakes">{t("games.cwMistakes", { n: mistakes })}</p>
          </div>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-1">
            <ClueList title={t("games.cwAcross")} entries={across} current={current} done={doneWords} onPick={selectEntry} testid="cw-clues-across" />
            <ClueList title={t("games.cwDown")} entries={down} current={current} done={doneWords} onPick={selectEntry} testid="cw-clues-down" />
          </div>
        </div>
      </div>

      {confirmReset && (
        <div className="fixed inset-0 z-50 grid place-items-center bg-black/70 p-4" role="dialog" aria-modal="true" aria-labelledby="cw-reset-title" data-testid="cw-reset-dialog">
          <GlassPanel strong className="cw-pop w-full max-w-sm space-y-4 p-5">
            <h2 id="cw-reset-title" className="text-xl font-black">{t("games.cwResetTitle")}</h2>
            <p className="text-sm text-white/80">{t("games.cwResetBody")}</p>
            <div className="grid grid-cols-2 gap-2">
              <button type="button" onClick={() => setConfirmReset(false)} data-testid="cw-reset-cancel"
                      className="h-11 rounded-xl bg-white/10 text-sm font-bold ring-1 ring-white/25 hover:bg-white/15">{t("games.cwCancel")}</button>
              <button type="button" data-testid="cw-reset-confirm" disabled={restarting}
                      onClick={() => { setConfirmReset(false); sound.play("reset"); onRestart(); }}
                      className="bt-btn-start h-11 rounded-xl text-sm font-black uppercase tracking-wide disabled:opacity-50">{t("games.cwResetYes")}</button>
            </div>
          </GlassPanel>
        </div>
      )}

      {result && <CompletionPanel result={result} room={room} attempt={{ mistakes, hintsUsed: settings.max_hints - hintsLeft }} onReplay={onRestart} replaying={restarting} sound={sound} />}
    </div>
  );
}

function Stat({ icon, label, value, testid }: { icon: React.ReactNode; label: string; value: string; testid: string }) {
  return (
    <div className="rounded-xl bg-white/10 px-2 py-1.5 ring-1 ring-white/15">
      <div className="flex items-center justify-center gap-1 text-[10px] font-bold uppercase tracking-wide text-white/60"><span className="text-[var(--bt-gold)]">{icon}</span>{label}</div>
      <div className="text-lg font-black leading-tight text-white" data-testid={testid}>{value}</div>
    </div>
  );
}

function ClueList({ title, entries, current, done, onPick, testid }: {
  title: string; entries: Entry[]; current: Entry | null; done: ReadonlySet<string>; onPick: (e: Entry) => void; testid: string;
}) {
  if (!entries.length) return null;
  return (
    <section className="rounded-xl bg-[#0b1530]/80 p-3 text-white backdrop-blur" data-testid={testid}>
      <h2 className="mb-1.5 text-xs font-black uppercase tracking-wider text-[var(--bt-gold)]">{title}</h2>
      <ol className="space-y-1">
        {entries.map((e) => (
          <li key={e.id}>
            <button type="button" onClick={() => onPick(e)} data-testid={`cw-clue-${e.dir}-${e.number}`} data-done={done.has(e.id) ? "1" : undefined}
                    aria-current={current?.id === e.id ? "true" : undefined}
                    className={cn("flex w-full gap-2 rounded-lg px-2 py-1.5 text-left text-sm transition-colors",
                      current?.id === e.id ? "bg-[var(--bt-gold)]/20 ring-1 ring-[var(--bt-gold)]/50" : "hover:bg-white/10", done.has(e.id) && "text-emerald-300")}>
              <span className="w-5 shrink-0 font-black text-[var(--bt-gold)]">{e.number}</span>
              <span className={cn("min-w-0 flex-1", done.has(e.id) && "line-through decoration-emerald-300/60")}>{e.clue} <span className="text-white/45">({e.length})</span></span>
              {done.has(e.id) && <CheckCheck size={14} className="mt-0.5 shrink-0" aria-label="✓" />}
            </button>
          </li>
        ))}
      </ol>
    </section>
  );
}
