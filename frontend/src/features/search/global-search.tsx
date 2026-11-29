"use client";

import { useEffect, useId, useRef, useState, type KeyboardEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { BookOpen, BookText, Film, Library, Loader2, MonitorPlay, Music, Search, UserRoundSearch } from "lucide-react";

import { sidebarItems } from "@/constants/sidebar";
import { useTranslation } from "@/lib/i18n/use-translation";

import { MIN_REMOTE, useGlobalSearch, type SearchGroup, type SearchResult } from "./use-global-search";

const GROUPS: Record<SearchGroup, { label: string; icon: typeof Search }> = {
  sections: { label: "header.searchSections", icon: Search },
  courses: { label: "header.searchCourses", icon: BookOpen },
  online: { label: "header.searchOnline", icon: MonitorPlay },
  words: { label: "header.searchWords", icon: BookText },
  books: { label: "header.searchBooks", icon: Library },
  films: { label: "header.searchFilms", icon: Film },
  songs: { label: "header.searchSongs", icon: Music },
  teachers: { label: "header.searchTeachers", icon: UserRoundSearch },
};

/** The header search: results appear under the field while typing; ↑ / ↓ move, Enter opens, Escape leaves, Ctrl + K (⌘ K) comes back. */
export default function GlobalSearch() {
  const { t } = useTranslation();
  const router = useRouter();
  const listId = useId();
  const input = useRef<HTMLInputElement>(null);
  const [query, setQuery] = useState("");
  const [focused, setFocused] = useState(false);
  // the highlighted option belongs to one query: typing starts at the top again
  const [cursor, setCursor] = useState({ query: "", index: 0 });
  const { typed, results, loading, failed } = useGlobalSearch(query, focused);
  const open = focused && typed.length > 0;
  const active = cursor.query === typed ? Math.min(cursor.index, Math.max(results.length - 1, 0)) : 0;
  const setActive = (index: number) => setCursor({ query: typed, index });

  useEffect(() => {
    const onKey = (e: globalThis.KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        input.current?.focus();
        input.current?.select();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  useEffect(() => {
    if (open) document.getElementById(`${listId}-${active}`)?.scrollIntoView({ block: "nearest" });
  }, [open, active, listId]);

  function leave() {
    setQuery("");
    input.current?.blur();
  }

  function go(result: SearchResult) {
    leave();
    router.push(result.href);
  }

  function onKeyDown(e: KeyboardEvent<HTMLInputElement>) {
    if (e.key === "Escape") {
      e.preventDefault();
      e.currentTarget.blur();
    } else if (!open || !results.length || e.nativeEvent.isComposing) {
      return;
    } else if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      setActive((active + (e.key === "ArrowDown" ? 1 : results.length - 1)) % results.length);
    } else if (e.key === "Enter") {
      e.preventDefault();
      go(results[active]);
    }
  }

  return (
    // From 640 px the results hang under the field; on phones they use the header's width.
    <div className="h-[44px] w-full min-w-0 max-w-sm sm:relative max-[399px]:w-[44px] max-[399px]:shrink-0">
      {/* Below 400 px there is no room beside the logo and the buttons: an icon, which opens over the header when tapped. */}
      <label className="group/search flex h-[44px] w-full min-w-0 items-center gap-2.5 rounded-xl bg-surface-hover px-3.5 ring-1 ring-transparent transition-[background-color,box-shadow] duration-200 focus-within:bg-surface-card focus-within:ring-2 focus-within:ring-accent-blue max-[399px]:w-[44px] max-[399px]:justify-center max-[399px]:gap-0 max-[399px]:px-0 max-[399px]:focus-within:absolute max-[399px]:focus-within:inset-x-2 max-[399px]:focus-within:z-10 max-[399px]:focus-within:w-auto max-[399px]:focus-within:justify-start max-[399px]:focus-within:gap-2 max-[399px]:focus-within:px-3">
        <Search size={16} aria-hidden="true" className="shrink-0 text-text-muted" />
        <input
          ref={input}
          type="search"
          value={query}
          maxLength={80}
          autoComplete="off"
          autoCorrect="off"
          autoCapitalize="off"
          spellCheck={false}
          enterKeyHint="search"
          role="combobox"
          aria-expanded={open}
          aria-controls={listId}
          aria-autocomplete="list"
          aria-activedescendant={open && results.length ? `${listId}-${active}` : undefined}
          aria-label={t("header.searchPlaceholder")}
          aria-keyshortcuts="Control+K Meta+K"
          placeholder={t("header.searchPlaceholder")}
          data-testid="global-search"
          onChange={(e) => setQuery(e.target.value)}
          onFocus={() => setFocused(true)}
          onBlur={() => setFocused(false)}
          onKeyDown={onKeyDown}
          className="w-full min-w-0 bg-transparent text-sm text-text-primary outline-none placeholder:text-text-muted max-[399px]:w-0 max-[399px]:group-focus-within/search:w-full"
        />
        <kbd className="hidden shrink-0 items-center rounded-md bg-surface-card px-1.5 py-0.5 text-[10px] font-semibold text-text-muted ring-1 ring-surface-border md:flex">
          Ctrl + K
        </kbd>
      </label>

      {open && (
        <div
          // a press inside the panel must not take the focus from the field (that would close the panel before the click)
          onMouseDown={(e) => e.preventDefault()}
          data-testid="global-search-panel"
          className="absolute inset-x-0 top-full z-30 mt-2 max-h-[min(70dvh,520px)] overflow-y-auto overscroll-contain rounded-card bg-surface-card p-2 shadow-[var(--shadow-lg)] ring-1 ring-surface-border scrollbar-thin motion-safe:animate-[ui-pop_0.16s_ease-out] sm:right-auto sm:w-[min(440px,calc(100vw-2rem))]"
        >
          <div id={listId} role="listbox" aria-label={t("header.searchResults")}>
            {results.map((result, i) => {
              const { label, icon } = GROUPS[result.group];
              const Icon = (result.group === "sections" && sidebarItems.find((s) => s.href === result.href)?.icon) || icon;
              return (
                <div key={result.key} role="presentation">
                  {results[i - 1]?.group !== result.group && (
                    <p role="presentation" className="px-2.5 pb-1 pt-2.5 text-[11px] font-bold uppercase tracking-wide text-text-muted">{t(label)}</p>
                  )}
                  <Link
                    id={`${listId}-${i}`}
                    href={result.href}
                    prefetch={false}
                    role="option"
                    aria-selected={i === active}
                    tabIndex={-1}
                    data-testid="global-search-option"
                    data-group={result.group}
                    onMouseMove={() => i !== active && setActive(i)}
                    onClick={(e) => { if (!e.ctrlKey && !e.metaKey && !e.shiftKey) leave(); }}
                    className={`flex min-h-[44px] items-center gap-3 rounded-xl px-2.5 py-1.5 ${i === active ? "bg-surface-hover" : ""}`}
                  >
                    <Icon size={17} className="shrink-0 text-accent-blue" />
                    <span className="min-w-0 flex-1">
                      <span className="block truncate text-sm font-semibold text-text-primary">{result.title}</span>
                      {result.subtitle && <span className="block truncate text-xs text-text-secondary">{result.subtitle}</span>}
                    </span>
                  </Link>
                </div>
              );
            })}
          </div>

          <div role="status" aria-live="polite" className="text-sm text-text-secondary">
            {loading ? (
              <p className="flex items-center gap-2 px-2.5 py-3" data-testid="global-search-loading">
                <Loader2 size={15} aria-hidden="true" className="animate-spin" /> {t("header.searchLoading")}
              </p>
            ) : failed ? (
              <p className="px-2.5 py-3 text-xs" data-testid="global-search-error">{t("header.searchError")}</p>
            ) : !results.length ? (
              <p className="px-2.5 py-3" data-testid="global-search-empty">
                {typed.length < MIN_REMOTE ? t("header.searchHint") : t("header.searchEmpty", { q: typed })}
              </p>
            ) : null}
          </div>
        </div>
      )}
    </div>
  );
}
