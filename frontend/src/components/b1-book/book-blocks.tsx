"use client";

import { useEffect, useRef, useState } from "react";
import { Check } from "lucide-react";

import { useB1Blob } from "@/features/b1-book/hooks/use-b1-book";
import type { B1Block, B1Layout } from "@/features/b1-book/types";
import { useTranslation } from "@/lib/i18n/use-translation";

import { useB1Answers } from "./b1-answers";
import { PageCell } from "./book-cells";
import { GermanChars } from "./german-chars";

interface Ctx { lessonId: string; size: B1Layout["page_size"] }

/** true once the element is (nearly) on screen: the 559-page book is never loaded as a whole. */
function useNear<T extends HTMLElement>() {
  const ref = useRef<T | null>(null);
  const [near, setNear] = useState(false);
  useEffect(() => {
    const el = ref.current;
    if (!el || near) return;
    const io = new IntersectionObserver((entries) => { if (entries.some((e) => e.isIntersecting)) { setNear(true); io.disconnect(); } }, { rootMargin: "700px 0px" });
    io.observe(el);
    return () => io.disconnect();
  }, [near]);
  return { ref, near };
}

function Img({ lessonId, page, className, style, alt }: { lessonId: string; page: number; className?: string; style?: React.CSSProperties; alt: string }) {
  const { t } = useTranslation();
  const { ref, near } = useNear<HTMLDivElement>();
  const { data, isError } = useB1Blob(lessonId, "pages", page, near);
  return (
    <div ref={ref} className="absolute inset-0">
      {/* eslint-disable-next-line @next/next/no-img-element -- a protected blob URL, not optimisable by next/image */}
      {data ? <img src={data} alt={alt} draggable={false} className={className} style={style} />
        : <span className="absolute inset-0 grid place-items-center text-sm text-[#6b7694]">{isError ? t("weg.b1PageError") : t("weg.b1Loading")}</span>}
    </div>
  );
}

/** One whole book page with its cells on top. */
export function BookPage({ ctx, block }: { ctx: Ctx; block: Extract<B1Block, { type: "page" }> }) {
  const { size } = ctx;
  return (
    <div className="relative w-full select-none overflow-hidden rounded-lg bg-white shadow-md ring-1 ring-[var(--lv)]/25 [container-type:inline-size]"
         style={{ aspectRatio: `${size.w} / ${size.h}` }} data-testid="b1-page" data-page={block.page}>
      <Img lessonId={ctx.lessonId} page={block.page} alt={`Seite ${block.page}`} className="absolute inset-0 h-full w-full" />
      {block.cells.map((c) => <PageCell key={c.id} cell={c} size={size} />)}
    </div>
  );
}

/** A cut-out of a page (the task of Schreiben, the model answer): CSS crop of the same image, nothing is redrawn. */
export function BookCrop({ ctx, block }: { ctx: Ctx; block: Extract<B1Block, { type: "crop" }> }) {
  const { w, h, x, y } = block.rect;
  // the server cuts the piece out: the rest of the page (it also holds the Musterlösung) never reaches the browser
  const spec = `${block.page}/${Math.round(x)}/${Math.round(y)}/${Math.round(w)}/${Math.round(h)}`;
  const { t } = useTranslation();
  const { ref, near } = useNear<HTMLDivElement>();
  const { data, isError } = useB1Blob(ctx.lessonId, "crops", spec, near);
  return (
    <div className="relative w-full overflow-hidden rounded-lg bg-white shadow-md ring-1 ring-[var(--lv)]/25" style={{ aspectRatio: `${w} / ${h}` }}
         data-testid="b1-crop" data-page={block.page}>
      <div ref={ref} className="absolute inset-0">
        {/* eslint-disable-next-line @next/next/no-img-element -- a protected blob URL, not optimisable by next/image */}
        {data ? <img src={data} alt={`Seite ${block.page}`} draggable={false} className="h-full w-full" />
          : <span className="absolute inset-0 grid place-items-center text-sm text-[#6b7694]">{isError ? t("weg.b1PageError") : t("weg.b1Loading")}</span>}
      </div>
    </div>
  );
}

export function AudioBar({ ctx, file }: { ctx: Ctx; file: string }) {
  const { t } = useTranslation();
  const { ref, near } = useNear<HTMLDivElement>();
  const { data, isError } = useB1Blob(ctx.lessonId, "audio", file, near);
  return (
    <div ref={ref} className="flex flex-wrap items-center gap-3 rounded-xl border border-[var(--lv)]/30 bg-white px-4 py-3 shadow-sm" data-testid="b1-audio" data-file={file}>
      <b className="text-[var(--lv)]">{t("weg.b1Audio")} {file.replace(/^B1-|\.mp3$/g, "")}</b>
      {isError ? <span className="text-sm text-red-600">{t("weg.b1AudioError")}</span>
        : data ? <audio controls preload="metadata" src={data} className="h-10 min-w-[220px] flex-1" controlsList="nodownload" />
        : <span className="text-sm text-[#6b7694]">{t("weg.b1Loading")}</span>}
    </div>
  );
}

/** A free answer box under pages whose cells could not be placed exactly: the student types the answers here (saved like every cell). */
export function BookNotes({ block }: { block: Extract<B1Block, { type: "notes" }> }) {
  const { t } = useTranslation();
  const { answers, setAnswer, locked } = useB1Answers();
  const field = useRef<HTMLTextAreaElement>(null);
  return (
    <label className="block rounded-xl border border-[var(--lv)]/30 bg-white p-3 shadow-sm" data-testid="b1-notes">
      <span className="mb-1 block text-sm font-bold text-[var(--lv)]">{t("weg.b1NotesTitle")}</span>
      {!locked.has(block.id) && <GermanChars target={field} value={answers[block.id] ?? ""} onChange={(v) => setAnswer(block.id, v)} maxLength={4000} className="mb-2 flex-wrap" />}
      <textarea ref={field} value={answers[block.id] ?? ""} onChange={(e) => setAnswer(block.id, e.target.value)} readOnly={locked.has(block.id)} rows={5} maxLength={4000}
                data-cell={block.id} className="w-full rounded-lg border border-[#d5ddee] p-2 text-base text-[#14203f] focus:outline-none focus:ring-2 focus:ring-[var(--lv)]/40" />
    </label>
  );
}

export function LearnedTick({ block }: { block: Extract<B1Block, { type: "learned" }> }) {
  const { answers, setAnswer } = useB1Answers();
  const on = answers[block.id] === "1";
  return (
    <label className="flex cursor-pointer items-center gap-3 rounded-xl border-2 border-[var(--lv)]/40 bg-white px-4 py-3 text-lg font-bold text-[#14203f] shadow-sm" data-testid="b1-learned">
      <input type="checkbox" className="sr-only" checked={on} onChange={(e) => setAnswer(block.id, e.target.checked ? "1" : "")} />
      <span className={`grid h-7 w-7 place-items-center rounded-md border-2 border-[var(--lv)] ${on ? "bg-[var(--lv)] text-white" : "bg-white"}`} aria-hidden>{on && <Check className="h-5 w-5" strokeWidth={4} />}</span>
      {block.label}
    </label>
  );
}
