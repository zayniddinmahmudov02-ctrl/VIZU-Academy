"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { AArrowDown, AArrowUp, ChevronLeft, ChevronRight, Loader2, X } from "lucide-react";

import { useActivityStore } from "@/features/activity/store/activity-store";
import { useTranslation } from "@/lib/i18n/use-translation";

import { errorCode, getEpubChapter, openEpub, saveProgress, saveProgressKeepalive } from "../services/medien-service";
import DownloadPdfButton from "./download-pdf-button";

const SIZES = [15, 17, 19, 21, 24];
const SIZE_KEY = "vizu.reader.epubSize";
/** the look of the sanitised chapter HTML (it carries no classes or styles of its own) */
const PROSE =
  "break-words font-serif leading-relaxed [&_p]:mb-3 [&_h1]:mb-4 [&_h1]:text-[1.5em] [&_h1]:font-bold [&_h2]:mb-3 [&_h2]:mt-5 [&_h2]:text-[1.3em] [&_h2]:font-bold " +
  "[&_h3]:mb-2 [&_h3]:mt-4 [&_h3]:font-bold [&_h4]:font-bold [&_blockquote]:my-3 [&_blockquote]:border-l-4 [&_blockquote]:border-stone-300 [&_blockquote]:pl-4 " +
  "[&_ul]:mb-3 [&_ul]:list-disc [&_ul]:pl-6 [&_ol]:mb-3 [&_ol]:list-decimal [&_ol]:pl-6 [&_img]:mx-auto [&_img]:my-3 [&_img]:h-auto [&_img]:max-w-full " +
  "[&_table]:my-3 [&_table]:w-full [&_td]:border [&_td]:border-stone-300 [&_td]:px-2 [&_th]:border [&_th]:border-stone-300 [&_th]:px-2 [&_pre]:whitespace-pre-wrap";

const clamp01 = (n: number) => Math.min(1, Math.max(0, n));

/** the stored font step; the reader is mounted on a click only, so the browser is there */
function storedSize(): number {
  try {
    const value = window.localStorage.getItem(SIZE_KEY);
    const n = Number(value);
    if (value !== null && Number.isInteger(n) && n >= 0 && n < SIZES.length) return n;
  } catch { /* storage may be blocked */ }
  return 1;
}

/** Reader of an EPUB book: one chapter at a time as reflowing text (the server sanitises it), a contents list, two font buttons; the chapter and the
 * place in it are saved as the reading progress (position = chapter number, total = number of chapters). */
export default function EpubReader({ bookId, title, onClose }: { bookId: string; title: string; onClose: () => void }) {
  const { t } = useTranslation();
  const scroller = useRef<HTMLDivElement>(null);
  const restore = useRef(0);
  const saveTimer = useRef<number | null>(null);
  const place = useRef({ position: 1, total: 0, scroll: 0, ready: false });
  const [chapters, setChapters] = useState<{ title: string | null }[] | null>(null);
  const [index, setIndex] = useState(0);
  const [html, setHtml] = useState<{ index: number; html: string } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [size, setSize] = useState(storedSize);
  const [notice, setNotice] = useState<string | null>(null);

  const fail = useCallback((err: unknown) => {
    const code = errorCode(err);
    setError(t(code && ["PURCHASE_REQUIRED", "FILE_MISSING", "FILE_UNREADABLE", "NOT_FOUND"].includes(code) ? `medien.err.${code}` : "medien.err.GENERIC"));
  }, [t]);

  const persist = useCallback((keepalive = false) => {
    if (saveTimer.current) window.clearTimeout(saveTimer.current);
    saveTimer.current = null;
    const p = place.current;
    if (!p.ready) return;
    if (keepalive) saveProgressKeepalive("BOOK", bookId, p.position, p.total, null, p.scroll);
    else void saveProgress("BOOK", bookId, p.position, p.total, null, p.scroll).catch(() => undefined);
  }, [bookId]);

  useEffect(() => {
    let cancelled = false;
    openEpub(bookId)
      .then((info) => {
        if (cancelled) return;
        const start = Math.min(Math.max(1, info.progress?.position ?? 1), info.chapters.length) - 1;
        restore.current = info.progress?.position === start + 1 ? clamp01(info.progress.scroll ?? 0) : 0;
        place.current = { position: start + 1, total: info.chapters.length, scroll: restore.current, ready: true };
        setChapters(info.chapters);
        setIndex(start);
      })
      .catch((err) => { if (!cancelled) fail(err); });
    return () => { cancelled = true; };
  }, [bookId, fail]);

  const ready = chapters !== null;
  useEffect(() => {
    if (!ready) return;
    let cancelled = false;
    getEpubChapter(bookId, index)
      .then((data) => { if (!cancelled) setHtml(data); })
      .catch((err) => { if (!cancelled) fail(err); });
    return () => { cancelled = true; };
  }, [bookId, index, ready, fail]);

  // a new chapter starts at the top, the reopened one where the student was
  useEffect(() => {
    const el = scroller.current;
    if (!el || !html) return;
    el.scrollTop = restore.current * Math.max(0, el.scrollHeight - el.clientHeight);
    restore.current = 0;
  }, [html]);

  // reading time counts while the reader is open
  useEffect(() => {
    if (!ready) return;
    useActivityStore.getState().setMedia({ area: "BOOK", refId: bookId });
    return () => useActivityStore.getState().clearMedia(bookId);
  }, [bookId, ready]);

  useEffect(() => {
    const before = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const hidden = () => persist(true);
    window.addEventListener("pagehide", hidden);
    return () => {
      document.body.style.overflow = before;
      window.removeEventListener("pagehide", hidden);
      persist();
    };
  }, [persist]);

  const go = useCallback((next: number) => {
    const total = place.current.total;
    if (next < 0 || next >= total) return;
    place.current = { ...place.current, position: next + 1, scroll: 0 };
    restore.current = 0;
    setError(null);
    setIndex(next);
    persist();
  }, [persist]);

  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
      if (e.target instanceof HTMLSelectElement) return;
      if (e.key === "ArrowLeft") go(index - 1);
      if (e.key === "ArrowRight") go(index + 1);
    };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, [go, index, onClose]);

  function onScroll() {
    const el = scroller.current;
    if (!el || html?.index !== index) return;
    place.current.scroll = clamp01(el.scrollTop / Math.max(1, el.scrollHeight - el.clientHeight));
    if (saveTimer.current) window.clearTimeout(saveTimer.current);
    saveTimer.current = window.setTimeout(() => persist(), 1200);
  }

  const resize = (step: number) => setSize((s) => {
    const next = Math.min(SIZES.length - 1, Math.max(0, s + step));
    try { window.localStorage.setItem(SIZE_KEY, String(next)); } catch { /* storage may be blocked */ }
    return next;
  });

  const label = (i: number) => chapters?.[i]?.title || t("medien.epubChapter", { n: i + 1 });
  const button = "flex h-9 w-9 shrink-0 items-center justify-center rounded-lg text-text-secondary transition hover:bg-surface-hover disabled:opacity-40";
  const loading = !error && (!html || html.index !== index);

  return createPortal(
    <div className="fixed inset-0 z-[80] flex flex-col bg-surface-card" role="dialog" aria-modal="true" aria-label={title} data-testid="epub-reader">
      <div className="flex items-center gap-1 border-b border-surface-border px-2 py-1.5">
        <button type="button" onClick={onClose} className={button} aria-label={t("medien.readerExit")} title={t("medien.readerExit")} data-testid="epub-close"><X size={18} /></button>
        <select value={index} onChange={(e) => go(Number(e.target.value))} aria-label={t("medien.epubContents")} data-testid="epub-contents"
                className="min-w-0 flex-1 truncate rounded-lg bg-surface-hover px-2 py-1.5 text-sm text-text-primary">
          {(chapters ?? []).map((_, i) => <option key={i} value={i}>{label(i)}</option>)}
        </select>
        <button type="button" onClick={() => resize(-1)} disabled={size === 0} className={button} aria-label={t("medien.epubSmaller")} title={t("medien.epubSmaller")}><AArrowDown size={18} /></button>
        <button type="button" onClick={() => resize(1)} disabled={size === SIZES.length - 1} className={button} aria-label={t("medien.epubLarger")} title={t("medien.epubLarger")} data-testid="epub-larger"><AArrowUp size={18} /></button>
        <DownloadPdfButton bookId={bookId} format="epub" compact onError={setNotice} />
      </div>
      {notice && <p role="alert" className="bg-surface-hover px-3 py-1 text-center text-xs text-danger">{notice}</p>}
      <div ref={scroller} onScroll={onScroll} className="min-h-0 flex-1 overflow-y-auto overscroll-contain bg-[#fbf7ee] text-stone-900" data-testid="epub-scroll">
        {error ? (
          <p role="alert" className="p-10 text-center text-sm text-stone-600">{error}</p>
        ) : loading ? (
          <p className="flex justify-center p-10 text-stone-400"><Loader2 className="animate-spin" size={24} /></p>
        ) : (
          // the HTML is sanitised by the server (services/medien/epub.py): formatting tags only, images as data URIs
          <article className={`mx-auto max-w-[42rem] px-5 py-6 sm:px-8 ${PROSE}`} style={{ fontSize: SIZES[size] }} data-testid="epub-chapter" dangerouslySetInnerHTML={{ __html: html!.html }} />
        )}
      </div>
      <div className="flex items-center justify-between gap-2 border-t border-surface-border px-3 py-2 text-sm">
        <button type="button" onClick={() => go(index - 1)} disabled={index === 0} className="inline-flex items-center gap-1 rounded-lg px-3 py-1.5 font-semibold text-text-primary hover:bg-surface-hover disabled:opacity-40" data-testid="epub-prev"><ChevronLeft size={16} /> {t("medien.epubPrev")}</button>
        <span className="text-xs text-text-muted">{chapters ? `${index + 1} / ${chapters.length}` : ""}</span>
        <button type="button" onClick={() => go(index + 1)} disabled={!chapters || index >= chapters.length - 1} className="inline-flex items-center gap-1 rounded-lg px-3 py-1.5 font-semibold text-text-primary hover:bg-surface-hover disabled:opacity-40" data-testid="epub-next">{t("medien.epubNext")} <ChevronRight size={16} /></button>
      </div>
    </div>,
    document.body,
  );
}
