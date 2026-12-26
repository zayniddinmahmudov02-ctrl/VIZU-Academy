"use client";

import { useRef, useState } from "react";
import { Minus, Plus } from "lucide-react";

import type { B1Block, B1Layout, B1SectionItem, B1SectionKey } from "@/features/b1-book/types";
import { useTranslation } from "@/lib/i18n/use-translation";

import { AudioBar, BookCrop, BookNotes, BookPage, LearnedTick } from "./book-blocks";
import { BookQuiz } from "./book-quiz";
import { ResponsePanel } from "./book-response";
import { SubmitBar } from "./book-submit";

const ZOOMS = [100, 150, 200] as const;

/** One sheet (Wortschatz, Grammatik, Lesen, ...) of a B1 lesson: the book pages with the cells on top, or the page on the left and a
 * small answer panel on the right (it drops under the page on phones). `zoom` widens the pages inside a scroll box for small screens. */
export default function B1BookSheet({ lessonId, layout, section }: { lessonId: string; layout: B1Layout; section: B1SectionKey }) {
  const { t } = useTranslation();
  const [zoom, setZoom] = useState<(typeof ZOOMS)[number]>(100);
  const items = layout.sections[section] ?? [];
  // added questions sit under all the book pages of the sheet: say so at the top and jump there
  const tasks = items.flatMap((it) => (it.layout === "stack" ? it.blocks : [])).reduce((n, b) => n + (b.type === "quiz" ? b.items.length : 0), 0);
  const sheet = useRef<HTMLDivElement>(null);
  const toTasks = () => sheet.current?.querySelector('[data-testid="b1-quiz"]')?.scrollIntoView({ behavior: "smooth", block: "start" });
  const ctx = { lessonId, size: layout.page_size };

  const block = (b: B1Block, i: number): React.ReactNode => {
    switch (b.type) {
      case "page": return <BookPage key={`${b.page}-${i}`} ctx={ctx} block={b} />;
      case "crop": return <BookCrop key={`${b.page}-${i}`} ctx={ctx} block={b} />;
      case "audio": return <AudioBar key={`${b.file}-${i}`} ctx={ctx} file={b.file} />;
      case "learned": return <LearnedTick key={b.id} block={b} />;
      case "notes": return <BookNotes key={b.id} block={b} />;
      case "quiz": return <BookQuiz key={b.id} block={b} />;
      case "response": return <ResponsePanel key={b.id} block={b} section={section} renderModel={(m) => m.map(block)} />;
      case "submit": return <SubmitBar key={`${b.section}-submit`} block={b} />;
    }
  };
  const run = (blocks: B1Block[] | undefined) => <div className="space-y-4">{(blocks ?? []).map(block)}</div>;
  const item = (it: B1SectionItem, i: number) =>
    it.layout === "stack" ? <div key={i}>{run(it.blocks)}</div> : (
      <div key={i} className="space-y-4">
        {it.head && it.head.length > 0 && run(it.head)}
        <div className="grid items-start gap-4 lg:grid-cols-[minmax(0,1.45fr)_minmax(0,1fr)]" data-testid="b1-side">
          <div className="min-w-0">{run(it.left)}</div>
          <div className="min-w-0 lg:sticky lg:top-20 lg:max-h-[calc(100vh-6rem)] lg:overflow-y-auto">{run(it.right)}</div>
        </div>
      </div>
    );

  if (items.length === 0) return null;
  return (
    <div ref={sheet} data-testid="b1-sheet" data-section={section} className="space-y-3">
      <div className="flex items-center justify-end gap-1 text-sm font-semibold text-[#41506f]" role="group" aria-label={t("weg.b1Zoom")}>
        {tasks > 0 && (
          <button type="button" onClick={toTasks} data-testid="b1-to-tasks" className="mr-auto min-h-10 rounded-lg bg-[var(--lv)] px-4 py-2 text-sm font-extrabold text-white shadow-sm">
            {t("weg.b1Tasks").replace("{n}", String(tasks))} ↓
          </button>
        )}
        <Minus className="h-4 w-4" aria-hidden />
        {ZOOMS.map((z) => (
          <button key={z} type="button" onClick={() => setZoom(z)} data-testid="b1-zoom" data-zoom={z} aria-pressed={zoom === z}
                  className={`rounded-md px-2 py-1 ${zoom === z ? "bg-[var(--lv)] text-white" : "bg-white text-[#41506f] ring-1 ring-[var(--lv)]/30"}`}>{z}%</button>
        ))}
        <Plus className="h-4 w-4" aria-hidden />
      </div>
      <div className="overflow-x-auto pb-2" data-testid="b1-scroll">
        <div className="space-y-6" style={{ width: `${zoom}%`, minWidth: "100%" }}>{items.map(item)}</div>
      </div>
    </div>
  );
}
