/** The student dashboard's card: same surface, radius, padding, border and hover (4 px lift, deeper shadow, blue border, 200 ms). */
export const dashboardTile =
  "group flex h-full min-w-0 flex-col rounded-card bg-surface-card p-5 shadow-[var(--shadow-card)] ring-1 ring-surface-border transition-[translate,scale,box-shadow] duration-200 ease-out hover:shadow-[var(--shadow-card-hover)] hover:ring-accent-blue/45 motion-safe:hover:-translate-y-1 motion-safe:active:scale-[0.98]";

export const tileIcon =
  "flex size-[44px] shrink-0 items-center justify-center rounded-xl transition-colors duration-200";

export const tileAction = "mt-auto inline-flex min-h-[32px] w-fit max-w-full items-center gap-2 pt-3 text-sm font-semibold text-accent-blue";
