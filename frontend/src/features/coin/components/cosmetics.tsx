"use client";

import type { CSSProperties, ReactNode } from "react";
import { useQuery } from "@tanstack/react-query";

import { backgroundCss, backgroundTone, cosmeticEffect, frameStyle } from "@/features/coin/lib/cosmetics";
import { getEquipped, type CosmeticStyle } from "@/features/coin/services/coin-service";
import { cn } from "@/lib/utils";

/** The profile background, frame and menu background the student switched on (null while loading / when nothing is equipped). Style tokens are validated in lib/cosmetics.ts. */
export function useEquipped() {
  const query = useQuery({ queryKey: ["coin-equipped"], queryFn: getEquipped, retry: false, staleTime: 5 * 60_000 });
  return { background: query.data?.background?.style ?? null, frame: query.data?.frame?.style ?? null, menu: query.data?.menu?.style ?? null };
}

/** The moving light / diamond sparkles over a background. The parent is `relative`, its content sits above (`relative`). */
export function EffectLayer({ style }: { style: CosmeticStyle | null }) {
  const effect = cosmeticEffect(style);
  return effect ? <span aria-hidden="true" className={`cosmetic-fx cosmetic-fx-${effect}`} data-testid="cosmetic-effect" /> : null;
}

/** A round ring (conic gradient) around an avatar; renders the children unchanged when there is no valid frame. `maxWidth` keeps a ring proportionate on small avatars. */
export function FramedAvatar({ frame, children, maxWidth = 8, className }: { frame: CosmeticStyle | null; children: ReactNode; maxWidth?: number; className?: string }) {
  const ring = frameStyle(frame);
  if (!ring) return <>{children}</>;
  const style: CSSProperties = { ...ring, padding: Math.min(ring.padding, maxWidth) };
  return <span className={cn("relative inline-flex shrink-0 rounded-full", cosmeticEffect(frame) === "diamond" && "cosmetic-gem", className)} style={style} data-testid="framed-avatar">{children}</span>;
}

/** Inline style of a profile / menu background (or undefined to keep the default look). */
export function backgroundStyle(style: CosmeticStyle | null): CSSProperties | undefined {
  const css = backgroundCss(style);
  return css ? { background: css } : undefined;
}

/** "Preview before you buy": the frame around a sample avatar, a sample profile header, or a sample menu. */
export function CosmeticPreview({ category, style }: { category: string; style: CosmeticStyle | null }) {
  if (category === "FRAME") {
    return (
      <div className="flex h-24 items-center justify-center rounded-xl bg-white ring-1 ring-slate-200" data-testid="cosmetic-preview" data-kind="frame">
        <FramedAvatar frame={style}>
          <span className="flex size-14 items-center justify-center rounded-full bg-gradient-to-br from-accent-blue to-accent-purple text-lg font-bold text-white">VZ</span>
        </FramedAvatar>
      </div>
    );
  }
  if (category === "MENU_BACKGROUND") {
    return (
      <div className="relative h-24 overflow-hidden rounded-xl" style={backgroundStyle(style)} data-testid="cosmetic-preview" data-kind="menu">
        <EffectLayer style={style} />
        <div className="relative flex h-full flex-col justify-center gap-2 px-3" aria-hidden="true">
          <span className="flex items-center gap-2 rounded-md bg-white/15 px-2 py-1"><span className="size-2.5 rounded-full bg-accent-gold" /><span className="h-1.5 w-3/5 rounded-full bg-white" /></span>
          {["w-1/2", "w-2/3"].map((w) => (
            <span key={w} className="flex items-center gap-2 px-2"><span className="size-2.5 rounded-full bg-white/50" /><span className={cn("h-1.5 rounded-full bg-white/60", w)} /></span>
          ))}
        </div>
      </div>
    );
  }
  const light = backgroundTone(style) === "light";
  return (
    <div className="relative h-24 overflow-hidden rounded-xl ring-1 ring-slate-200" style={backgroundStyle(style)} data-testid="cosmetic-preview" data-kind="background">
      <EffectLayer style={style} />
      <div className="relative flex h-full items-center gap-2 px-3" aria-hidden="true">
        <span className="flex size-10 shrink-0 items-center justify-center rounded-full bg-white/20 text-sm font-bold text-white ring-2 ring-white/40">VZ</span>
        <span className="min-w-0 flex-1 space-y-1.5">
          <span className={cn("block h-2 w-4/5 rounded-full", light ? "bg-slate-900/70" : "bg-white")} />
          <span className={cn("block h-1.5 w-3/5 rounded-full", light ? "bg-slate-900/40" : "bg-white/60")} />
        </span>
      </div>
    </div>
  );
}
