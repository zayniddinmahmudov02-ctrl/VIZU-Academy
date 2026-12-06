import { useId } from "react";

import { cn } from "@/lib/utils";

/** Shashka game icon (a game icon, not the VIZU logo): a crowned gold draughts king on a navy disc. Same props as a lucide icon. */
export function ShashkaIcon({ size = 24, className }: { size?: number; className?: string; strokeWidth?: number }) {
  const id = useId().replace(/:/g, "");
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" className={cn("shrink-0", className)} aria-hidden="true" data-icon="shashka">
      <defs>
        <linearGradient id={`dg${id}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#FFF2C4" />
          <stop offset="50%" stopColor="#F2C45B" />
          <stop offset="100%" stopColor="#B07A16" />
        </linearGradient>
        <linearGradient id={`dn${id}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#2A4A80" />
          <stop offset="100%" stopColor="#0B1426" />
        </linearGradient>
      </defs>
      <ellipse cx="32" cy="46" rx="22" ry="11" fill="#07101f" opacity=".55" />
      <ellipse cx="32" cy="40" rx="22" ry="11" fill={`url(#dg${id})`} />
      <ellipse cx="32" cy="36" rx="22" ry="11" fill={`url(#dn${id})`} stroke={`url(#dg${id})`} strokeWidth="2.4" />
      <ellipse cx="32" cy="36" rx="14" ry="6.6" fill="none" stroke="#fff" strokeOpacity=".18" strokeWidth="1.6" />
      <path d="M21 33 24 21l5.5 6L32 17l2.5 10 5.5-6 3 12Z" fill={`url(#dg${id})`} stroke="#8A5B0C" strokeWidth="1.2" strokeLinejoin="round" />
    </svg>
  );
}
