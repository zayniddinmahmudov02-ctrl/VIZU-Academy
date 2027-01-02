"use client";

import { useId, useState } from "react";
import { Popover as PopoverPrimitive } from "@base-ui/react/popover";
import { Check, ChevronDown, Globe } from "lucide-react";

import { languages } from "@/constants/languages";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

/** The sidebar's "change language" button (every panel, owner 2027-01-01): it opens the list of the interface
 * languages. tone = the surface it sits on; collapsed = the narrow student sidebar (the list opens beside it). */
export type LanguageMenuTone = "navy" | "panel" | "admin";

const TONES: Record<LanguageMenuTone, { button: string; list: string; item: string; active: string; muted: string }> = {
  navy: {
    button: "bg-white/[0.06] text-white ring-1 ring-white/10 hover:bg-white/10",
    list: "bg-white/[0.04] ring-1 ring-white/10",
    item: "text-sidebar-muted hover:bg-white/10 hover:text-white",
    active: "bg-white text-brand-900 hover:bg-white hover:text-brand-900",
    muted: "text-sidebar-muted",
  },
  panel: {
    button: "bg-surface-hover text-text-primary ring-1 ring-surface-border hover:text-accent-blue",
    list: "bg-surface-card ring-1 ring-surface-border",
    item: "text-text-secondary hover:bg-surface-hover hover:text-text-primary",
    active: "bg-accent-blue/10 text-accent-blue hover:bg-accent-blue/10 hover:text-accent-blue",
    muted: "text-text-muted",
  },
  admin: {
    button: "bg-[var(--admin-hover)] text-[var(--admin-text-primary)] ring-1 ring-[var(--admin-border)]",
    list: "ring-1 ring-[var(--admin-border)]",
    item: "text-[var(--admin-text-secondary)] hover:bg-[var(--admin-hover)] hover:text-[var(--admin-text-primary)]",
    active: "bg-[var(--admin-primary)]/15 text-[var(--admin-primary)] hover:bg-[var(--admin-primary)]/15 hover:text-[var(--admin-primary)]",
    muted: "text-[var(--admin-text-muted)]",
  },
};

function Flag({ src }: { src: string }) {
  // eslint-disable-next-line @next/next/no-img-element -- tiny local SVG flag
  return <img src={src} alt="" width={20} height={14} className="h-3.5 w-5 shrink-0 rounded-[3px] object-cover shadow-sm" />;
}

function Options({ tone, onDone }: { tone: LanguageMenuTone; onDone: () => void }) {
  const { language, setLanguage } = useTranslation();
  const style = TONES[tone];
  return (
    <>
      {languages.map((item) => {
        const active = language === item.code;
        return (
          <button
            key={item.code}
            type="button"
            lang={item.code}
            data-lang={item.code}
            aria-pressed={active}
            onClick={() => {
              setLanguage(item.code);
              onDone();
            }}
            className={cn("flex min-h-[44px] w-full items-center gap-2.5 rounded-xl px-3 text-left text-sm font-semibold transition-colors", style.item, active && style.active)}
          >
            <Flag src={item.flagSrc} />
            <span className="min-w-0 flex-1 truncate">{item.name}</span>
            {active && <Check size={15} className="shrink-0" aria-hidden="true" />}
          </button>
        );
      })}
    </>
  );
}

export default function LanguageMenu({ tone = "panel", collapsed = false }: { tone?: LanguageMenuTone; collapsed?: boolean }) {
  const { t, language } = useTranslation();
  const [open, setOpen] = useState(false);
  const listId = useId();
  const current = languages.find((item) => item.code === language) ?? languages[0];
  const label = t("sidebar.changeLanguage");
  const style = TONES[tone];

  if (collapsed) {
    return (
      <PopoverPrimitive.Root open={open} onOpenChange={(next) => setOpen(next)}>
        <PopoverPrimitive.Trigger
          data-testid="language-menu-button"
          data-lang={language}
          aria-label={`${label}: ${current.name}`}
          title={`${label}: ${current.name}`}
          className="mx-auto flex h-11 w-12 flex-col items-center justify-center gap-0.5 rounded-xl bg-white text-[10px] font-bold uppercase tracking-wide text-brand-900 shadow-md transition-transform hover:scale-105"
        >
          <Globe size={15} aria-hidden="true" />
          {language}
        </PopoverPrimitive.Trigger>
        <PopoverPrimitive.Portal>
          <PopoverPrimitive.Positioner side="right" align="start" sideOffset={14} className="z-50 outline-none">
            <PopoverPrimitive.Popup data-testid="language-menu-list" aria-label={label} className="w-52 space-y-0.5 rounded-2xl bg-surface-card p-2 shadow-[var(--shadow-lg)] ring-1 ring-surface-border">
              <Options tone="panel" onDone={() => setOpen(false)} />
            </PopoverPrimitive.Popup>
          </PopoverPrimitive.Positioner>
        </PopoverPrimitive.Portal>
      </PopoverPrimitive.Root>
    );
  }

  return (
    <div data-testid="language-menu" onKeyDown={(e) => { if (e.key === "Escape" && open) { e.stopPropagation(); setOpen(false); } }}>
      <button
        type="button"
        data-testid="language-menu-button"
        data-lang={language}
        aria-expanded={open}
        aria-controls={listId}
        onClick={() => setOpen((value) => !value)}
        className={cn("flex min-h-[44px] w-full items-center gap-2.5 rounded-xl px-3 py-1.5 text-left transition-colors", style.button)}
      >
        <Globe size={17} className="shrink-0" aria-hidden="true" />
        <span className="min-w-0 flex-1">
          <span className="block truncate text-[13px] font-semibold leading-tight">{label}</span>
          <span className={cn("block truncate text-[11px] leading-tight", style.muted)}>{current.name}</span>
        </span>
        <Flag src={current.flagSrc} />
        <ChevronDown size={15} className={cn("shrink-0 transition-transform", open && "rotate-180")} aria-hidden="true" />
      </button>
      {open && (
        <div id={listId} data-testid="language-menu-list" role="group" aria-label={label} className={cn("mt-1.5 space-y-0.5 rounded-2xl p-1", style.list)}>
          <Options tone={tone} onDone={() => setOpen(false)} />
        </div>
      )}
    </div>
  );
}
