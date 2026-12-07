"use client";

import type { CSSProperties, ReactNode } from "react";
import { useQuery } from "@tanstack/react-query";

import { backgroundCss, backgroundTone, frameStyle } from "@/features/coin/lib/cosmetics";
import { getEquipped, type CosmeticStyle } from "@/features/coin/services/coin-service";
import { cn } from "@/lib/utils";

/** The profile background and frame the student switched on (null while loading / when the wallet is off / nothing is equipped). Style tokens are validated in lib/cosmetics.ts. */
export function useEquipped() {
  const query = useQuery({ queryKey: ["coin-equipped"], queryFn: getEquipped, retry: false, staleTime: 5 * 60_000 });
  return { background: query.data?.background?.style ?? null, frame: query.data?.frame?.style ?? null };
}

/** A round ring (conic gradient) around an avatar; renders the children unchanged when there is no valid frame. `maxWidth` keeps a ring proportionate on small avatars. */
export function FramedAvatar({ frame, children, maxWidth = 8, className }: { frame: CosmeticStyle | null; children: ReactNode; maxWidth?: number; className?: string }) {
  const ring = frameStyle(frame);
  if (!ring) return <>{children}</>;
  const style: CSSProperties = { ...ring, padding: Math.min(ring.padding, maxWidth) };
  return <span className={cn("inline-flex shrink-0 rounded-full", className)} style={style} data-testid="framed-avatar">{children}</span>;
}

/** Inline style of a profile background (or undefined to keep the default look). */
export function backgroundStyle(style: CosmeticStyle | null): CSSProperties | undefined {
  const css = backgroundCss(style);
  return css ? { background: css } : undefined;
}

/** "Preview before you buy": the background behind a sample name, or the frame around a sample avatar. */
export function CosmeticPreview({ category, style, name }: { category: string; style: CosmeticStyle | null; name: string }) {
  if (category === "FRAME") {
    return (
      <div className="flex h-24 items-center justify-center rounded-xl bg-surface-card ring-1 ring-surface-border" data-testid="cosmetic-preview" data-kind="frame">
        <FramedAvatar frame={style}>
          <span className="flex size-14 items-center justify-center rounded-full bg-gradient-to-br from-accent-blue to-accent-purple text-lg font-bold text-white">VZ</span>
        </FramedAvatar>
      </div>
    );
  }
  const css = backgroundCss(style);
  const light = backgroundTone(style) === "light";
  return (
    <div className="flex h-24 items-center gap-3 rounded-xl px-4 ring-1 ring-surface-border" style={css ? { background: css } : undefined} data-testid="cosmetic-preview" data-kind="background">
      <span className="flex size-12 items-center justify-center rounded-full bg-white/20 text-base font-bold text-white ring-2 ring-white/40">VZ</span>
      <span className={cn("min-w-0 truncate text-sm font-bold", light ? "text-slate-900" : "text-white")}>{name}</span>
    </div>
  );
}
