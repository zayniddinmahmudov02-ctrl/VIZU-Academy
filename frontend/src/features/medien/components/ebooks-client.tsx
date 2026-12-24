"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, BookOpen, Hammer, Lock } from "lucide-react";

import { useTranslation } from "@/lib/i18n/use-translation";
import { usePlayBuild } from "@/features/mobile-app/hooks/use-play-build";

import { getEbooksShelf, getOverview } from "../services/medien-service";
import type { EbookSlot } from "../types";
import { Cover } from "./media-ui";

/** One level on the shelf: the book standing on its board (SOON = a "Tayyorlovda" dummy, LOCKED = the cover behind a lock, OPEN = readable). */
function Slot({ slot }: { slot: EbookSlot }) {
  const { t } = useTranslation();
  const play = usePlayBuild(); // Google Play build: a closed level book only shows the lock
  const { level, state, book } = slot;
  const body = (
    <div className="relative mx-auto w-full max-w-[150px]">
      {book ? (
        <Cover src={book.cover_url} kind="BOOK" alt={book.title} className={`aspect-[3/4] w-full rounded-r-lg rounded-l-[4px] shadow-[6px_8px_16px_rgba(0,0,0,0.5)] ${state === "LOCKED" ? "brightness-50" : ""}`} />
      ) : (
        <div className="flex aspect-[3/4] w-full flex-col items-center justify-center gap-2 rounded-r-lg rounded-l-[4px] border-2 border-dashed border-amber-200/40 bg-amber-950/40 text-amber-100/80" data-testid={`ebook-soon-${level}`}>
          <span className="text-3xl font-extrabold">{level}</span>
          <Hammer size={18} aria-hidden />
        </div>
      )}
      {state === "LOCKED" && <span className="absolute inset-0 flex items-center justify-center text-white" aria-hidden><Lock size={30} /></span>}
      {state === "SOON" && (
        <span className="absolute inset-x-0 top-1/2 -translate-y-1/2 -rotate-6 bg-accent-gold px-1 py-1 text-center text-[11px] font-extrabold uppercase tracking-wide text-amber-950 shadow" data-testid={`ebook-ribbon-${level}`}>
          {t("ebooks.soon")}
        </span>
      )}
      <span className="absolute left-1.5 top-1.5 rounded bg-black/70 px-1.5 py-0.5 text-[11px] font-extrabold text-white">{level}</span>
    </div>
  );
  return (
    <li className="flex min-w-0 flex-col" data-testid={`ebook-slot-${level}`} data-state={state}>
      <div className="px-2 pt-5 sm:px-4">
        {book ? <Link href={`/medien/bibliothek/${book.id}`} aria-label={book.title} data-testid={`ebook-link-${level}`}>{body}</Link> : body}
      </div>
      <div className="h-3.5 rounded-[3px] bg-gradient-to-b from-amber-600 via-amber-800 to-amber-950 shadow-[0_8px_14px_rgba(0,0,0,0.45)]" aria-hidden="true" />
      <div className="px-2 pb-1 pt-2.5 text-center sm:px-4">
        <p className="line-clamp-2 text-xs font-semibold leading-snug text-amber-50 sm:text-[13px]">{book ? book.title : t("ebooks.levelBook", { level })}</p>
        {state === "SOON" && <p className="mt-0.5 text-[11px] text-amber-100/60">{t("ebooks.soonHint")}</p>}
        {state === "OPEN" && book && (
          <p className="mt-0.5 text-[11px] text-amber-100/60">{book.page_count ? t("ebooks.pages", { n: book.page_count }) : t("ebooks.open")}</p>
        )}
        {state === "LOCKED" && play && (
          <span className="mt-1.5 inline-flex items-center gap-1 text-[11px] font-semibold text-amber-100/70"><Lock size={11} /> {t("weg.playLocked")}</span>
        )}
        {state === "LOCKED" && !play && (
          <Link href={`/purchases/video-courses?offer=${encodeURIComponent(level)}`} data-testid={`ebook-buy-${level}`}
                className="mt-1.5 inline-flex items-center gap-1 rounded-lg bg-accent-gold px-2.5 py-1 text-[11px] font-bold text-amber-950 hover:opacity-90">
            <Lock size={11} /> {t("ebooks.buyCourse", { level })}
          </Link>
        )}
      </div>
    </li>
  );
}

/** E-books: the Bibliothek card (moved here from Medien) and the shelf "VIZU-BOOKS JAVONI" with one book per level A1–C1.
 * A level without an uploaded book says "Tayyorlovda"; an uploaded one opens only for students of that level's course. */
export default function EbooksClient() {
  const { t } = useTranslation();
  const overview = useQuery({ queryKey: ["medien-overview"], queryFn: getOverview });
  const shelf = useQuery({ queryKey: ["ebooks-shelf"], queryFn: getEbooksShelf });

  return (
    <div className="space-y-8" data-testid="ebooks-page">
      <header className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-brand-900 via-[#0b1d4a] to-[#12306e] p-7 text-white shadow-[var(--shadow-md)] sm:p-10">
        <div className="pointer-events-none absolute -right-16 -top-20 h-72 w-72 rounded-full bg-accent-blue/30 blur-3xl" />
        <p className="text-xs font-semibold uppercase tracking-[0.3em] text-white/60">VIZU Academy</p>
        <h1 className="mt-2 text-3xl font-extrabold tracking-tight sm:text-5xl" data-testid="ebooks-title">{t("ebooks.title")}</h1>
        <p className="mt-3 max-w-xl text-base text-white/80 sm:text-lg">{t("ebooks.sub")}</p>
      </header>

      <Link href="/medien/bibliothek" data-testid="ebooks-card-library"
            className="group relative flex min-h-[170px] flex-col justify-between overflow-hidden rounded-3xl bg-gradient-to-br from-amber-600/90 via-amber-800 to-stone-950 p-6 text-white shadow-[var(--shadow-md)] transition hover:-translate-y-1 hover:shadow-[var(--shadow-lg)]">
        <BookOpen className="absolute -bottom-6 -right-4 text-white/10 transition group-hover:scale-110" size={150} aria-hidden />
        <div className="relative flex h-12 w-12 items-center justify-center rounded-2xl bg-white/15 backdrop-blur"><BookOpen size={24} /></div>
        <div className="relative">
          <p className="text-2xl font-extrabold">{t("medien.library")}</p>
          <p className="mt-1 text-sm text-white/80">{t("medien.libraryDesc")}</p>
          <p className="mt-3 inline-flex items-center gap-2 text-sm font-semibold">
            {overview.data ? t("medien.booksCount", { n: overview.data.counts.books }) : "…"} <ArrowRight size={14} className="transition group-hover:translate-x-1" />
          </p>
        </div>
      </Link>

      <section aria-labelledby="vizu-books-title" data-testid="ebooks-shelf" className="overflow-hidden rounded-3xl bg-gradient-to-b from-stone-900 via-amber-950 to-stone-950 p-4 shadow-[var(--shadow-md)] sm:p-7">
        <div className="mb-2 px-1">
          <h2 id="vizu-books-title" className="inline-block rounded-md bg-gradient-to-b from-amber-200 to-amber-400 px-3 py-1 text-base font-extrabold text-amber-950 shadow-[inset_0_1px_0_rgba(255,255,255,0.6),0_2px_6px_rgba(0,0,0,0.4)] sm:text-lg">{t("ebooks.shelfTitle")}</h2>
          <p className="mt-2 max-w-2xl text-xs text-amber-100/70 sm:text-sm">{t("ebooks.shelfSub")}</p>
        </div>
        {shelf.isError ? (
          <p className="py-8 text-center text-sm text-amber-100/80" data-testid="ebooks-error">{t("ebooks.error")}</p>
        ) : (
          <ul className="grid grid-cols-2 gap-x-0 gap-y-6 sm:grid-cols-3 lg:grid-cols-5">
            {(shelf.data?.items ?? []).map((slot) => <Slot key={slot.level} slot={slot} />)}
          </ul>
        )}
      </section>
    </div>
  );
}
