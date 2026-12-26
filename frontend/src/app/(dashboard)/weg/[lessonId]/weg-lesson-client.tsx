"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";
import Link from "next/link";
import { useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, ArrowRight, Check, LayoutList } from "lucide-react";

import { WegLayoutProvider } from "@/components/lesson-player/common/weg-context";
import LmsCompetencyContent from "@/components/lms/lms-competency-content";
import LmsErrorCard from "@/components/lms/lms-error-card";
import LmsLessonLock from "@/components/lms/lms-lesson-lock";
import LmsSkeleton from "@/components/lms/lms-skeleton";
import LmsVideos from "@/components/lms/lms-video";
import { B1AnswersProvider } from "@/components/b1-book/b1-answers";
import B1BookSheet from "@/components/b1-book/b1-book-sheet";
import { useExercises } from "@/components/lesson-player/skill-test/exercise-sets";
import WegResultSheet from "@/components/weg/weg-result-sheet";
import WegWortschatzTest from "@/components/weg/weg-wortschatz-test";
import { useB1Layout } from "@/features/b1-book/hooks/use-b1-book";
import type { B1SectionKey } from "@/features/b1-book/types";
import { lessonHref } from "@/features/lms/competencies";
import { lmsKeys, useLmsLesson } from "@/features/lms/hooks/use-lms";
import { useLmsLessonSync } from "@/features/lms/hooks/use-lms-sync";
import { notifyWegTeacher, visitCompetency } from "@/features/lms/services/lms-service";
import type { LmsLesson } from "@/features/lms/types";
import { SHEET_KIND, SHEET_TITLE, WEG_BOOK_LEVELS, isClassicOff, wegHref, wegSheets, wegStyle, wegUnits, type WegSheet } from "@/features/lms/weg";
import { useTranslation } from "@/lib/i18n/use-translation";

const HINT: Record<WegSheet, string> = {
  video: "weg.videoHint",
  frage: "weg.frageHint",
  wortschatz: "weg.wortschatzHint",
  wtest: "weg.wtestHint",
  grammatik: "weg.grammatikHint",
  lesen: "weg.lesenHint",
  hoeren: "weg.hoerenHint",
  schreiben: "weg.schreibenHint",
  sprechen: "weg.sprechenHint",
  natijalar: "weg.resultHint",
  wiederholung: "weg.wiederholungHint",
};
// the two-column sheets: task / text on the left, questions / answer on the right
const SPLIT: WegSheet[] = ["lesen", "hoeren", "schreiben", "sprechen"];

/** "Mein Weg" lesson view: A4-landscape sheets (header, body, footer) in the level colour. Every sheet shows the existing lesson-player
 * section of its competency (same APIs: answers are checked and saved on the server), so nothing is graded in the browser. */
export default function WegLessonClient({ lessonId }: { lessonId: string }) {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  // /weg/<id>?sheet=wiederholung: the star of the map opens that lesson on its Wiederholung tab (a client navigation changes the hash too late)
  const initialSheet = useSearchParams().get("sheet");
  const { data, isLoading, error, refetch } = useLmsLesson(lessonId);
  useLmsLessonSync(lessonId);
  // A1 / A2 / B1 / B2 lessons that have a book-page edition show the scanned book pages with the cells on top (the layout endpoint answers 404 -> null
  // for the others, which keep the existing sheets)
  const { data: b1 } = useB1Layout(lessonId, WEG_BOOK_LEVELS.includes(data?.lesson.level ?? "") && Boolean(data?.access.unlocked));
  // a Wiederholung that follows this lesson (book edition) is one more tab after the results; a book with a "Frage des Themas" page gets
  // that sheet even on a level whose plain lesson has none (A1)
  const { data: wordSets } = useExercises(lessonId, "wortschatz", Boolean(data?.access.unlocked));
  const hasWordTest = Boolean(wordSets?.length);
  const hasRepeat = Boolean(b1?.sections.wiederholung?.length);
  const hasFrage = Boolean(b1?.sections.frage?.length);
  const sheets = useMemo(() => {
    const base = wegSheets(data?.lesson.level).filter((s) => s !== "wtest" || hasWordTest);
    if (hasFrage && !base.includes("frage")) base.splice(base.indexOf("wortschatz") + (hasWordTest ? 2 : 1), 0, "frage");
    return hasRepeat ? [...base, "wiederholung" as WegSheet] : base;
  }, [data?.lesson.level, hasRepeat, hasFrage, hasWordTest]);
  // the sheet is kept in the URL hash (#lesen) so a reload or a shared link opens the same sheet; the page is data-driven, so the first
  // render is the skeleton and reading the hash here causes no hydration difference
  const [wanted, setCurrent] = useState<WegSheet>(() => (typeof window === "undefined" ? "video" : (window.location.hash.replace("#", "") as WegSheet) || (initialSheet as WegSheet) || "video"));
  const current = sheets.includes(wanted) ? wanted : "video";
  const go = useCallback((s: WegSheet) => {
    setCurrent(s);
    window.history.replaceState(null, "", `#${s}`);
    window.scrollTo({ top: 0 });
  }, []);

  const kind = SHEET_KIND[current];
  const competency = data && kind ? data.competencies.find((c) => c.kind === kind) : undefined;
  const visitable = Boolean(data?.access.unlocked && competency?.available);

  // opening a sheet is recorded like opening a competency in the classic view (the server decides what that completes)
  useEffect(() => {
    if (!visitable || !kind) return;
    let cancelled = false;
    visitCompetency(lessonId, kind)
      .then((res) => {
        if (cancelled) return;
        queryClient.setQueryData<LmsLesson>(lmsKeys.lesson(lessonId), (old) =>
          old ? { ...old, status: res.status, completed: res.completed, percent: res.percent, competencies_total: res.competencies_total,
                  competencies_completed: res.competencies_completed, competencies: res.competencies } : old);
        queryClient.invalidateQueries({ queryKey: ["lms", "level"] });
        queryClient.invalidateQueries({ queryKey: lmsKeys.levels });
      })
      .catch((err) => console.warn("Failed to record sheet visit:", err));
    return () => { cancelled = true; };
  }, [visitable, kind, lessonId, queryClient]);

  // "Yuborish" of Schreiben / Sprechen: tell the teachers (best effort — the answer itself is already saved)
  const layout = useMemo(() => ({
    split: SPLIT.includes(current),
    slide: true,
    onSubmitted: (k: "schreiben" | "sprechen") => { notifyWegTeacher(lessonId, k).catch(() => undefined); },
  }), [current, lessonId]);

  if (isLoading) return <LmsSkeleton variant="lesson" />;
  if (error || !data) return <LmsErrorCard error={error} onRetry={() => refetch()} backHref="/kurse" backLabelKey="lms.levelsTitle" />;

  const level = data.lesson.level;
  const idx = sheets.indexOf(current);
  // the tab after the results is named like in the book: "Wiederholung 2", or the closing test after the last lesson
  const unit = wegUnits(level).find((u) => u.after === data.lesson.number);
  const titleOf = (s: WegSheet) => (s === "wiederholung" && unit ? `★ ${t(unit.final ? "weg.finalTest" : "weg.unitName", { n: unit.id.slice(1) })}` : SHEET_TITLE[s]);
  const reloadVideos = async () => (await refetch()).data?.videos;
  const reloadResources = async () => (await refetch()).data?.resources;
  const done = (s: WegSheet) => {
    if (s === "wtest") return hasWordTest && (wordSets ?? []).every((set) => set.summary.best_score !== null);
    const k = SHEET_KIND[s];
    return k ? data.competencies.find((c) => c.kind === k)?.progress_status === "completed" : s === "video" ? data.videos.length > 0 && data.videos.every((v) => v.progress?.completed) : false;
  };

  const b1Book = Boolean(data.access.unlocked && b1 && b1.sections[current as B1SectionKey]?.length);
  let body;
  if (!data.access.unlocked) body = <LmsLessonLock data={data} />;
  else if (current === "natijalar") body = <WegResultSheet lessonId={lessonId} />;
  else if (current === "wtest") body = <WegWortschatzTest lessonId={lessonId} sets={wordSets ?? []} />;
  else if (current === "video") {
    body = data.videos.length ? <div data-testid="lms-video-lesson"><LmsVideos lessonId={lessonId} videos={data.videos} onReload={reloadVideos} /></div>
      : level === "B2" // the B2 book is online before its videos
        ? <p className="rounded-xl border border-[color-mix(in_srgb,var(--lv)_35%,#fff)] bg-[color-mix(in_srgb,var(--lv)_8%,#fff)] px-4 py-6 text-center font-semibold text-[var(--lv)]" data-testid="weg-video-soon">{t("weg.videoSoon")}</p>
        : <p className="text-[#6b7694]" data-testid="weg-empty">{t("weg.noVideo")}</p>;
  } else if (b1 && b1.sections[current as B1SectionKey]?.length) {
    body = <B1BookSheet lessonId={lessonId} layout={b1} section={current as B1SectionKey} />;
  } else if (competency && competency.available) {
    body = <LmsCompetencyContent data={data} competency={competency} reloadVideos={reloadVideos} reloadResources={reloadResources} />;
  } else {
    body = <p className="text-[#6b7694]" data-testid="weg-empty">{t("weg.notAvailable")}</p>;
  }

  return (
    <B1AnswersProvider lessonId={lessonId} layout={b1 ?? null}>
    <div className="-mx-1 space-y-4 rounded-card p-1 sm:-mx-2 sm:p-2" style={{ ...wegStyle(level), background: "color-mix(in srgb, var(--lv) 12%, #fff)" }} data-testid="weg-lesson" data-lesson-id={lessonId} data-level={level ?? ""}>
      <nav className="sticky top-0 z-20 flex flex-wrap items-center gap-1.5 rounded-xl bg-[var(--lv)] p-2.5 shadow" aria-label="Mein Weg">
        <Link href="/kurse" data-testid="weg-back" className="rounded-[9px] border border-[#d5ddee] bg-white px-3 py-2 text-[13px] font-semibold text-[#141c36]">{t("weg.back")}</Link>
        {sheets.map((s, i) => (
          <button key={s} type="button" onClick={() => go(s)} data-testid="weg-tab" data-sheet={s} aria-current={s === current ? "page" : undefined}
                  className={`inline-flex items-center gap-1 rounded-[9px] border px-3 py-2 text-[13px] font-semibold ${s === current ? "border-white bg-[var(--lv)] text-white ring-2 ring-inset ring-white" : "border-[#d5ddee] bg-white text-[#141c36]"}`}>
            {i + 1}. {titleOf(s)}{done(s) && <Check size={13} aria-hidden />}
          </button>
        ))}
        <span className="flex-1" />
        {!isClassicOff(level) && (
          <Link href={lessonHref(lessonId)} data-testid="weg-classic" className="inline-flex items-center gap-1 rounded-[9px] border border-[#d5ddee] bg-white px-3 py-2 text-[13px] font-semibold text-[#141c36]">
            <LayoutList size={14} aria-hidden /> {t("weg.allTasks")}
          </Link>
        )}
      </nav>

      <section className={`mx-auto flex w-full ${b1Book ? "max-w-[1500px]" : "max-w-[1123px]"} flex-col overflow-hidden bg-white text-[#141c36] shadow-[0_8px_30px_#1b2a5520] lg:min-h-[794px]`} style={{ borderBottom: "8px solid var(--lv)" }}
               data-testid="weg-sheet" data-sheet={current}>
        <header className="flex flex-wrap items-center justify-between gap-2 bg-[var(--lv)] px-4 py-4 text-white sm:px-9 sm:py-5">
          <div><b className="mr-4 text-2xl sm:text-4xl">{titleOf(current)}</b><i className="text-base not-italic opacity-85 sm:text-lg">{t(current === "wiederholung" && unit?.final ? "weg.finalHint" : HINT[current])}</i></div>
          <em className="text-sm not-italic sm:text-base">{t("weg.lessonDot", { n: data.lesson.number })} · {data.lesson.title} · {level}</em>
        </header>
        <div className="lms-paper min-w-0 flex-1 !rounded-none !shadow-none sm:!p-8">
          <div className={b1Book ? undefined : "weg-slide"} data-sheet={current} data-b1={b1Book ? "1" : undefined}>
            <WegLayoutProvider value={layout}>{body}</WegLayoutProvider>
          </div>
          <div className="mt-8 flex flex-wrap justify-between gap-3">
            {idx > 0 ? (
              <button type="button" onClick={() => go(sheets[idx - 1])} data-testid="weg-prev" className="inline-flex items-center gap-1.5 rounded-[9px] border border-[#d5ddee] bg-white px-3.5 py-2 text-sm font-semibold"><ArrowLeft size={14} /> {titleOf(sheets[idx - 1])}</button>
            ) : <span />}
            {idx < sheets.length - 1 ? (
              <button type="button" onClick={() => go(sheets[idx + 1])} data-testid="weg-next" className="inline-flex items-center gap-1.5 rounded-[9px] bg-[var(--lv)] px-3.5 py-2 text-sm font-semibold text-white">{titleOf(sheets[idx + 1])} <ArrowRight size={14} /></button>
            ) : data.navigation.next ? (
              <Link href={wegHref(data.navigation.next.id)} data-testid="weg-next-lesson" className="inline-flex items-center gap-1.5 rounded-[9px] bg-[var(--lv)] px-3.5 py-2 text-sm font-semibold text-white">{t("weg.nextLesson")}</Link>
            ) : <span />}
          </div>
        </div>
        <footer className="flex justify-between border-t border-[#e3e8f4] px-4 py-2 text-[11px] text-[#7a849c] sm:px-9"><span>{t("weg.school")}</span><span>{idx + 1}</span></footer>
      </section>
    </div>
    </B1AnswersProvider>
  );
}
