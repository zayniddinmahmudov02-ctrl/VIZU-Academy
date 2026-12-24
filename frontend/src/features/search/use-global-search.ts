"use client";

import { useQueries, useQuery } from "@tanstack/react-query";

import { lmsKeys } from "@/features/lms/hooks/use-lms";
import { getLmsLevel } from "@/features/lms/services/lms-service";
import { getBooks, getFilms, getSongs } from "@/features/medien/services/medien-service";
import { getOnlineCourses } from "@/features/online-courses/services/online-service";
import { getCatalog } from "@/features/teacher-market/services/market-service";
import { useDebouncedValue } from "@/features/woerterbuch/hooks/use-debounced-value";
import { searchWords } from "@/features/woerterbuch/woerterbuch-service";
import { useTranslation } from "@/lib/i18n/use-translation";

import { usePlayBuild } from "@/features/mobile-app/hooks/use-play-build";
import { isPlayHiddenPath } from "@/features/mobile-app/utils/play-build";
import { matchesSearch, SEARCH_SECTIONS } from "./search-index";

export const SEARCH_GROUPS = ["sections", "courses", "online", "words", "books", "films", "songs", "teachers"] as const;
export type SearchGroup = (typeof SEARCH_GROUPS)[number];

export interface SearchResult {
  key: string;
  group: SearchGroup;
  title: string;
  subtitle?: string;
  href: string;
}

const LEVELS = ["A1", "A2", "B1", "B2", "C1"];
const PER_GROUP = 4;
/** content is asked from the server from this many letters on; pages are found from the first one */
export const MIN_REMOTE = 2;

/** Everything a signed-in student can already list, asked from the existing student endpoints (the server decides what each one may
 * show). Nothing is requested until the search is open; one source failing leaves the others. */
export function useGlobalSearch(query: string, open: boolean) {
  const { t } = useTranslation();
  const play = usePlayBuild(); // Google Play build: the purchase / shop pages are not searchable
  const typed = query.trim();
  const q = useDebouncedValue(typed, 250);
  const remote = open && q.length >= MIN_REMOTE;
  // server answers are only shown for exactly what is in the field, so Enter never opens a result of an older word
  const settled = remote && q === typed;
  const options = { enabled: remote, staleTime: 60_000, retry: false } as const;

  const words = useQuery({ queryKey: ["global-search", "words", q], queryFn: ({ signal }) => searchWords({ q }, signal), ...options });
  const books = useQuery({ queryKey: ["global-search", "books", q], queryFn: () => getBooks({ q, page_size: PER_GROUP }), ...options });
  const films = useQuery({ queryKey: ["global-search", "films", q], queryFn: () => getFilms({ q, page_size: PER_GROUP }), ...options });
  const songs = useQuery({ queryKey: ["global-search", "songs", q], queryFn: () => getSongs({ q, page_size: PER_GROUP }), ...options });
  const teachers = useQuery({ queryKey: ["global-search", "teachers", q], queryFn: () => getCatalog({ q, page_size: PER_GROUP }), ...options });
  // no search endpoint for these two: the lists are loaded once and filtered here
  const online = useQuery({ queryKey: ["global-search", "online"], queryFn: getOnlineCourses, ...options });
  const levels = useQueries({
    queries: LEVELS.map((level) => ({ queryKey: lmsKeys.level(level), queryFn: () => getLmsLevel(level), ...options, staleTime: 5 * 60_000 })),
  });

  const results: SearchResult[] = [];
  const add = (group: SearchGroup, rows: Omit<SearchResult, "group" | "key">[], limit = PER_GROUP) =>
    rows.slice(0, limit).forEach((row) => results.push({ ...row, group, key: `${group}:${row.href}` }));

  if (typed) {
    add("sections", SEARCH_SECTIONS.filter((s) => !(play && isPlayHiddenPath(s.href))).map((s) => ({ href: s.href, title: s.titleKey ? t(s.titleKey) : s.title!, keywords: s.keywords }))
      .filter((s) => matchesSearch(typed, s.title, s.keywords))
      .map(({ href, title }) => ({ href, title })), 5);

    const courseRows = LEVELS.filter((level) => level.toLowerCase() === typed.toLowerCase())
      .map((level) => ({ href: `/kurse/${level}`, title: `${level} · ${t("sidebar.courses")}`, subtitle: undefined as string | undefined }));
    if (typed.length >= MIN_REMOTE) {
      levels.forEach(({ data }) => {
        data?.lessons.filter((l) => l.is_published && matchesSearch(typed, data.level, l.title))
          .forEach((l) => courseRows.push({ href: `/lektion/${l.id}`, title: l.title, subtitle: `${data.level} · ${l.number}` }));
      });
    }
    add("courses", courseRows, 5);

    if (typed.length >= MIN_REMOTE) {
      add("online", (online.data ?? []).filter((c) => matchesSearch(typed, c.title, c.level))
        .map((c) => ({ href: `/online-kurse/${c.id}`, title: c.title, subtitle: c.level })));
    }
  }
  if (settled) {
    add("words", (words.data?.items ?? []).map((w) => ({
      href: `/woerterbuch?${new URLSearchParams({ q: w.lemma, word: w.id })}`,
      title: [w.article, w.lemma].filter(Boolean).join(" "),
      subtitle: `${w.translation} · ${w.level}`,
    })), 5);
    add("books", (books.data?.items ?? []).map((b) => ({ href: `/medien/bibliothek/${b.id}`, title: b.title, subtitle: b.author ?? undefined })));
    add("films", (films.data?.items ?? []).map((f) => ({ href: `/medien/filme/${f.id}`, title: f.title, subtitle: f.level ?? undefined })));
    add("songs", (songs.data?.items ?? []).map((s) => ({
      href: `/medien/musik?${new URLSearchParams({ q: s.title })}`, title: s.title, subtitle: s.artist ?? undefined,
    })));
    add("teachers", (teachers.data?.items ?? []).map((p) => ({ href: `/my-teacher/${p.id}`, title: p.name })));
  }

  const sources = [words, books, films, songs, teachers, online, ...levels];
  const loading = typed.length >= MIN_REMOTE && (q !== typed || sources.some((s) => s.isLoading));
  const failed = settled && sources.some((s) => s.isError);

  return { typed, results, loading, failed };
}
