"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { ArrowLeft, ChevronLeft, ChevronRight, Loader2, Pause, Play, RotateCcw, RotateCw, ScrollText } from "lucide-react";

import { useActivityStore } from "@/features/activity/store/activity-store";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

import { loadPdf } from "../lib/pdf";
import { chapterAt, clockText, highlight, readLines, wordAtPoint, type Box } from "../lib/readalong";
import { errorCode, mediaUrl, openBook, openReadalong, saveProgress } from "../services/medien-service";
import { usePlayerStore } from "../store/player-store";
import type { ReadalongInfo } from "../types";
import { PageView } from "./pdf-reader";

type PdfDoc = import("pdfjs-dist").PDFDocumentProxy;

const RATES = [1, 1.25, 1.5, 0.75];
const RATE_KEY = "vizu.readalong.rate";
const timeKey = (bookId: string) => `vizu.readalong.${bookId}`;
/** widest page on a big screen (px) */
const MAX_WIDTH = 760;
/** below this width the white margins are cut off, so the text is larger */
const NARROW = 640;
/** "lighten" over the scanned page: the black letters turn blue, the white paper stays white */
const SUNG = "pointer-events-none absolute bg-blue-600 mix-blend-lighten";

const store = (key: string, value: string) => { try { window.localStorage.setItem(key, value); } catch { /* storage may be blocked */ } };
const stored = (key: string) => { try { return window.localStorage.getItem(key); } catch { return null; } };

function place(el: HTMLDivElement | null, box: Box | null) {
  if (!el) return;
  el.hidden = !box;
  if (box) Object.assign(el.style, { left: `${box.left}%`, top: `${box.top}%`, width: `${box.width}%`, height: `${box.height}%` });
}

/** The read-along audio book, like karaoke: on the PDF page the letters turn blue as they are spoken (what was read stays blue until the page
 * turns) and the word being said has a soft mark. The pages turn with the voice; a tap on a word plays from there. The place in the audio is kept
 * per device, the page with the book. */
export default function ReadalongReader({ bookId, title, onClose }: { bookId: string; title: string; onClose: () => void }) {
  const { t } = useTranslation();
  const audio = useRef<HTMLAudioElement>(null);
  const scroller = useRef<HTMLDivElement>(null);
  const pageEl = useRef<HTMLDivElement | null>(null);
  const lineEl = useRef<HTMLDivElement>(null);
  const wordEl = useRef<HTMLDivElement>(null);
  const pageRef = useRef(1);
  const spokenPage = useRef(0); // the page the voice was on: pages turn when it moves on, not when the student leafs ahead
  const startAt = useRef(0);
  const savedAt = useRef(0);
  const retried = useRef(false);
  const followRef = useRef(true);

  const [status, setStatus] = useState<"loading" | "ready" | "locked" | "error">("loading");
  const [doc, setDoc] = useState<PdfDoc | null>(null);
  const [info, setInfo] = useState<ReadalongInfo | null>(null);
  const [page, setPage] = useState(1);
  const [ratio, setRatio] = useState(0.69);
  const [avail, setAvail] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [ms, setMs] = useState(0);
  const [rate, setRate] = useState(1);
  const [follow, setFollow] = useState(true);
  const [readTo, setReadTo] = useState(-1); // the first word of the line being read; the lines before it are done

  const done = useMemo(() => (info && info.words[readTo]?.[0] === page ? readLines(info.words, readTo) : []), [info, readTo, page]);
  const pages = doc?.numPages ?? 0;
  // stable for the page view: a new function there would start drawing the page again at every tick of the audio
  const onMeasured = useCallback((_: number, r: number) => setRatio(r), []);
  const setSheet = useCallback((_: number, el: HTMLDivElement | null) => { pageEl.current = el; }, []);

  const showPage = useCallback((n: number) => {
    pageRef.current = n;
    setPage(n);
    scroller.current?.scrollTo({ top: 0 });
  }, []);

  useEffect(() => {
    let cancelled = false;
    let loaded: PdfDoc | null = null;
    (async () => {
      try {
        const [sync, opened] = await Promise.all([openReadalong(bookId), openBook(bookId)]);
        loaded = await loadPdf(mediaUrl(opened.url));
        const el = audio.current;
        if (cancelled || !el) { void loaded.destroy(); return; }
        const kept = Number(stored(timeKey(bookId))) || 0;
        startAt.current = kept < sync.duration_ms - 5000 ? kept : 0;
        const speed = Number(stored(RATE_KEY));
        if (RATES.includes(speed)) setRate(speed);
        showPage(highlight(sync.words, startAt.current)?.page ?? sync.words[0][0]);
        setDoc(loaded);
        setInfo(sync);
        setMs(startAt.current);
        setStatus("ready");
        el.src = mediaUrl(sync.audio_url);
        usePlayerStore.getState().pause(); // never two voices
        void el.play().catch(() => undefined); // a browser that wants a tap first: the play button waits
      } catch (err) {
        if (!cancelled) setStatus(errorCode(err) === "PURCHASE_REQUIRED" ? "locked" : "error");
      }
    })();
    return () => { cancelled = true; void loaded?.destroy(); };
  }, [bookId, showPage]);

  useEffect(() => { followRef.current = follow; }, [follow]);
  useEffect(() => { if (audio.current) audio.current.playbackRate = rate; }, [rate, playing]);

  useEffect(() => {
    const before = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => { document.body.style.overflow = before; };
  }, []);

  useEffect(() => {
    const el = scroller.current;
    if (!el) return;
    const observer = new ResizeObserver(() => setAvail(el.clientWidth));
    observer.observe(el);
    return () => observer.disconnect();
  }, []);

  // reading time counts while the book is open
  useEffect(() => {
    if (status !== "ready") return;
    useActivityStore.getState().setMedia({ area: "BOOK", refId: bookId });
    return () => useActivityStore.getState().clearMedia(bookId);
  }, [bookId, status]);

  // the page is kept with the book ("continue"), a moment after it was reached
  useEffect(() => {
    if (status !== "ready" || !pages) return;
    const timer = window.setTimeout(() => void saveProgress("BOOK", bookId, page, pages).catch(() => undefined), 1500);
    return () => window.clearTimeout(timer);
  }, [bookId, page, pages, status]);

  // the mark follows the voice frame by frame (outside React: nothing re-renders for it)
  useEffect(() => {
    if (!info) return;
    let frame = 0;
    let lineTop = -1;
    const paint = () => {
      const el = audio.current;
      const at = el && el.readyState > 0 ? el.currentTime * 1000 : startAt.current;
      const mark = highlight(info.words, at);
      if (mark && mark.page !== spokenPage.current) {
        spokenPage.current = mark.page;
        if (followRef.current && mark.page !== pageRef.current) showPage(mark.page);
      }
      const here = mark && mark.page === pageRef.current ? mark : null;
      place(lineEl.current, here?.line ?? null);
      place(wordEl.current, here?.word ?? null);
      setReadTo(here?.first ?? -1); // the same number again renders nothing
      if (!here) lineTop = -1;
      else if (here.line.top !== lineTop) { // a new line: keep it in view
        lineTop = here.line.top;
        const box = scroller.current;
        const sheet = pageEl.current;
        if (box && sheet && followRef.current) {
          const y = sheet.getBoundingClientRect().top - box.getBoundingClientRect().top + box.scrollTop + (here.line.top / 100) * sheet.clientHeight;
          if (y < box.scrollTop + 24 || y > box.scrollTop + box.clientHeight * 0.7) box.scrollTo({ top: Math.max(0, y - box.clientHeight * 0.3), behavior: "smooth" });
        }
      }
      frame = window.requestAnimationFrame(paint);
    };
    frame = window.requestAnimationFrame(paint);
    return () => window.cancelAnimationFrame(frame);
  }, [info, showPage]);

  const keep = useCallback(() => {
    const el = audio.current;
    if (el && el.readyState > 0) store(timeKey(bookId), String(Math.round(el.currentTime * 1000)));
  }, [bookId]);

  const toggle = useCallback(() => {
    const el = audio.current;
    if (!el || !el.src) return;
    if (el.paused) {
      usePlayerStore.getState().pause();
      spokenPage.current = 0; // back to the page of the voice
      void el.play().catch(() => undefined);
    } else el.pause();
  }, []);

  const seek = useCallback((to: number) => {
    const el = audio.current;
    if (!el || !info) return;
    const next = Math.min(Math.max(0, to), info.duration_ms);
    startAt.current = next;
    spokenPage.current = 0;
    el.currentTime = next / 1000;
    setMs(next);
  }, [info]);

  const go = useCallback((n: number) => { if (n >= 1 && n <= pages) showPage(n); }, [pages, showPage]);

  const close = useCallback(() => { keep(); onClose(); }, [keep, onClose]);

  useEffect(() => {
    window.addEventListener("pagehide", keep);
    return () => window.removeEventListener("pagehide", keep);
  }, [keep]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement)?.tagName;
      if (e.key === "Escape") close();
      else if (tag === "INPUT" || tag === "SELECT" || tag === "BUTTON") return;
      else if (e.key === " ") { e.preventDefault(); toggle(); }
      else if (e.key === "ArrowRight") go(pageRef.current + 1);
      else if (e.key === "ArrowLeft") go(pageRef.current - 1);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  /** an expired address of the audio: a new one, once, and on from the same place */
  async function renew() {
    const el = audio.current;
    if (!el || retried.current) { setStatus("error"); return; }
    retried.current = true;
    try {
      const sync = await openReadalong(bookId);
      startAt.current = ms;
      el.src = mediaUrl(sync.audio_url);
    } catch {
      setStatus("error");
    }
  }

  function tap(e: React.MouseEvent<HTMLDivElement>) {
    const sheet = pageEl.current;
    if (!sheet || !info) return;
    const rect = sheet.getBoundingClientRect();
    const i = wordAtPoint(info.words, page, ((e.clientX - rect.left) / rect.width) * 10_000, ((e.clientY - rect.top) / rect.height) * 10_000);
    if (i < 0) return;
    seek(info.words[i][6] + 1);
    if (audio.current?.paused) toggle();
  }

  // the text column of this page, for narrow screens
  const column = useMemo(() => {
    const own = info?.words.filter((w) => w[0] === page) ?? [];
    if (!own.length) return { left: 0, width: 1 };
    const left = Math.max(0, Math.min(...own.map((w) => w[2])) / 10_000 - 0.035);
    const right = Math.min(1, Math.max(...own.map((w) => w[2] + w[4])) / 10_000 + 0.035);
    return { left, width: Math.max(0.6, right - left) };
  }, [info, page]);

  const frameWidth = Math.max(160, Math.min(avail - 16, MAX_WIDTH));
  const crop = avail < NARROW ? column : { left: 0, width: 1 };
  const pageWidth = Math.round(frameWidth / crop.width);
  const chapter = info ? chapterAt(info.chapters, ms) : -1;
  const btn = "flex h-11 w-11 shrink-0 items-center justify-center rounded-full text-text-secondary transition hover:bg-surface-hover disabled:opacity-40";

  // portal to <body>, like the PDF reader
  return createPortal(
    <div className="fixed inset-0 z-[70] flex h-dvh flex-col bg-black/85 backdrop-blur-sm" role="dialog" aria-modal="true" aria-label={title} data-testid="readalong-reader">
      <audio ref={audio} preload="auto" data-testid="readalong-audio"
             onLoadedMetadata={(e) => { e.currentTarget.currentTime = startAt.current / 1000; e.currentTarget.playbackRate = rate; }}
             onPlay={() => setPlaying(true)} onPause={() => { setPlaying(false); keep(); }} onEnded={() => store(timeKey(bookId), "0")}
             onSeeked={(e) => setMs(e.currentTarget.currentTime * 1000)} onError={() => void renew()}
             onTimeUpdate={(e) => {
               const now = e.currentTarget.currentTime * 1000;
               setMs(now);
               if (Math.abs(now - savedAt.current) > 5000) { savedAt.current = now; keep(); }
             }} />

      <div className="flex items-center gap-2 bg-surface-card px-2 py-2 shadow-md sm:px-3">
        <button type="button" onClick={close} data-testid="readalong-close" aria-label={t("medien.close")}
                className="inline-flex h-11 shrink-0 items-center gap-1.5 rounded-xl bg-accent-blue px-3 text-sm font-semibold text-white shadow-sm transition hover:opacity-90">
          <ArrowLeft size={17} />
        </button>
        <p className="min-w-0 flex-1 truncate text-sm font-semibold text-text-primary">{title}</p>
        {info && info.chapters.length > 1 && (
          <select value={Math.max(0, chapter)} aria-label={t("medien.readalongChapter")} data-testid="readalong-chapter"
                  onChange={(e) => seek(info.chapters[Number(e.target.value)].start_ms)}
                  className="h-10 max-w-[9rem] shrink-0 rounded-lg bg-surface-hover px-2 text-sm text-text-primary ring-1 ring-surface-border">
            {info.chapters.map((c, i) => <option key={c.start_ms} value={i}>{c.title}</option>)}
          </select>
        )}
      </div>

      <div ref={scroller} className="relative min-h-0 flex-1 overflow-auto overscroll-contain bg-stone-800 py-2">
        {status === "loading" && <div className="flex h-full items-center justify-center text-sm text-white/80"><Loader2 className="mr-2 animate-spin" size={18} /> {t("medien.loading")}</div>}
        {status === "locked" && <div className="flex h-full items-center justify-center p-6 text-center text-white">{t("medien.err.PURCHASE_REQUIRED")}</div>}
        {status === "error" && <div className="flex h-full items-center justify-center p-6 text-center text-white" role="alert">{t("medien.err.GENERIC")}</div>}
        {status === "ready" && doc && avail > 0 && (
          <div className="mx-auto cursor-pointer overflow-hidden" style={{ width: frameWidth }} onClick={tap} title={t("medien.readalongHint")}>
            <div style={{ width: pageWidth, marginLeft: -Math.round(crop.left * pageWidth) }}>
              <PageView key={page} doc={doc} n={page} width={pageWidth} ratio={ratio} active onMeasured={onMeasured} setEl={setSheet}>
                {done.map((b) => <div key={`${b.left}-${b.top}`} data-testid="readalong-read" className={SUNG} style={{ left: `${b.left}%`, top: `${b.top}%`, width: `${b.width}%`, height: `${b.height}%` }} />)}
                <div ref={lineEl} hidden data-testid="readalong-line" className={SUNG} />
                <div ref={wordEl} hidden data-testid="readalong-word" className="pointer-events-none absolute rounded-[3px] bg-blue-400/25 mix-blend-multiply shadow-[0_2px_0_0_#2563eb]" />
              </PageView>
            </div>
          </div>
        )}
      </div>

      <div className="space-y-1 bg-surface-card px-3 pb-[max(0.5rem,env(safe-area-inset-bottom))] pt-2">
        <div className="mx-auto flex max-w-3xl items-center gap-2 text-xs tabular-nums text-text-muted">
          <span data-testid="readalong-time">{clockText(ms)}</span>
          <input type="range" min={0} max={info?.duration_ms ?? 1} step={1000} value={Math.min(ms, info?.duration_ms ?? 0)} disabled={!info}
                 onChange={(e) => seek(Number(e.target.value))} aria-label={t("medien.readalongSeek")} data-testid="readalong-seek" className="h-8 min-w-0 flex-1 accent-blue-600" />
          <span>{clockText(info?.duration_ms ?? 0)}</span>
        </div>
        <div className="mx-auto flex max-w-3xl items-center justify-between gap-1">
          <button type="button" className={cn(btn, "text-xs font-bold")} aria-label={t("medien.readalongSpeed")} data-testid="readalong-speed"
                  onClick={() => { const next = RATES[(RATES.indexOf(rate) + 1) % RATES.length]; setRate(next); store(RATE_KEY, String(next)); }}>{rate}×</button>
          <div className="flex items-center">
            <button type="button" className={btn} aria-label={t("medien.readerPrev")} disabled={page <= 1} onClick={() => go(page - 1)} data-testid="readalong-prev"><ChevronLeft size={20} /></button>
            <span className="min-w-[3.5rem] text-center text-xs font-semibold tabular-nums text-text-secondary" data-testid="readalong-page">{page} / {pages || "–"}</span>
            <button type="button" className={btn} aria-label={t("medien.readerNext")} disabled={page >= pages} onClick={() => go(page + 1)} data-testid="readalong-next"><ChevronRight size={20} /></button>
          </div>
          <div className="flex items-center gap-1">
            <button type="button" className={cn(btn, "hidden sm:flex")} aria-label={t("medien.readalongBack")} title={t("medien.readalongBack")} disabled={!info} onClick={() => seek(ms - 10_000)}><RotateCcw size={18} /></button>
            <button type="button" disabled={!info} onClick={toggle} data-testid="readalong-play" aria-label={t(playing ? "medien.readalongPause" : "medien.readalongPlay")}
                    className="flex h-14 w-14 shrink-0 items-center justify-center rounded-full bg-accent-blue text-white shadow-lg transition hover:opacity-90 disabled:opacity-50">
              {playing ? <Pause size={24} /> : <Play size={24} className="ml-0.5" />}
            </button>
            <button type="button" className={cn(btn, "hidden sm:flex")} aria-label={t("medien.readalongForward")} title={t("medien.readalongForward")} disabled={!info} onClick={() => seek(ms + 10_000)}><RotateCw size={18} /></button>
          </div>
          <button type="button" className={cn(btn, follow && "bg-accent-blue/15 text-accent-blue")} aria-pressed={follow} aria-label={t("medien.readalongFollow")} title={t("medien.readalongFollow")}
                  onClick={() => { spokenPage.current = 0; setFollow((f) => !f); }} data-testid="readalong-follow"><ScrollText size={18} /></button>
        </div>
      </div>
    </div>,
    document.body,
  );
}
