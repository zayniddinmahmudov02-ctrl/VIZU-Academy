/** The student dashboard's card: same surface, radius, padding, border and hover (4 px lift, deeper shadow, blue border, 200 ms).
 * It is a size container, so its contents follow the card's own width, not the screen's. */
export const dashboardTile =
  "@container group flex h-full min-w-0 flex-col rounded-card bg-surface-card p-4 shadow-[var(--shadow-card)] ring-1 ring-surface-border transition-[translate,scale,box-shadow] duration-200 ease-out hover:shadow-[var(--shadow-card-hover)] hover:ring-accent-blue/45 motion-safe:hover:-translate-y-1 motion-safe:active:scale-[0.98] desk-short:p-3 3xl:p-6";

/** Icon beside the title; above it when the card is narrow (two columns on a phone) or the screen very wide and tall. The `wide-tall`
 * classes need the extra `@min-[1px]:` to win over the container rules. */
export const tileHead =
  "flex flex-col items-start gap-2 @min-[168px]:flex-row @min-[168px]:items-center @min-[168px]:gap-2.5 3xl:gap-4 wide-tall:@min-[1px]:flex-col wide-tall:@min-[1px]:items-start";

export const tileIcon = "flex size-[44px] shrink-0 items-center justify-center rounded-xl 3xl:size-[60px] wide-tall:size-[80px]";

export const tileTitle = "hyphens-manual break-words text-[15px] font-bold leading-tight text-text-primary 3xl:text-2xl";

export const tileText = "mt-2 text-[13px] leading-snug text-text-secondary 3xl:mt-4 3xl:text-lg";

/** The card's call to action (a span styled as the 44 px button, always at the bottom). */
export const tileCta = "mt-auto flex w-full pt-3 desk-short:pt-2 3xl:pt-5";
