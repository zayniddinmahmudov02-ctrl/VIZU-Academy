"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ComponentType } from "react";
import { motion } from "framer-motion";

import Tooltip from "@/components/ui/tooltip";
import { useTranslation } from "@/lib/i18n/use-translation";

interface Props {
  titleKey: string;
  href: string;
  icon: ComponentType<{ size?: number; strokeWidth?: number; className?: string }>;
  collapsed?: boolean;
}

/** A navy-sidebar link: quiet until hovered; the active page has a sliding highlight with a gold bar and a gold icon. */
export default function NavItem({
  titleKey,
  href,
  icon: Icon,
  collapsed,
}: Props) {
  const pathname = usePathname();
  const { t } = useTranslation();
  const title = t(titleKey);

  const active =
    pathname === href || pathname.startsWith(`${href}/`);

  return (
    <Tooltip label={title} disabled={!collapsed}>
      <Link
        href={href}
        // This link is part of the persistent sidebar/mobile nav, mounted
        // once and visible on every dashboard page. Next.js prefetches a
        // visible Link's full route+data, and re-prefetches it again each
        // time the router context it was cached against changes (i.e. on
        // every client-side navigation) — with ~9 always-visible nav links,
        // that adds up to hundreds of background requests during normal
        // browsing (measured: ~1370 req/min while navigating between
        // lesson sections). None of these links benefit meaningfully from
        // being prefetched milliseconds early, so it's not worth the cost.
        prefetch={false}
        aria-current={active ? "page" : undefined}
        aria-label={collapsed ? title : undefined}
        className={`group relative flex h-[44px] shrink-0 items-center gap-3 rounded-xl px-3.5 text-sm transition-colors duration-200 ease-out ${
          collapsed ? "justify-center" : ""
        } ${active ? "font-semibold" : "font-medium hover:bg-white/[0.07]"}`}
      >
        {active && (
          <motion.span
            layoutId="active-nav-pill"
            transition={{ duration: 0.22, ease: "easeOut" }}
            aria-hidden="true"
            className="absolute inset-0 rounded-xl bg-white/[0.1] ring-1 ring-inset ring-white/10"
          >
            <span className="absolute inset-y-2.5 left-0 w-[3px] rounded-r-full bg-accent-gold" />
          </motion.span>
        )}

        <Icon
          size={18}
          strokeWidth={2}
          className={`relative z-10 shrink-0 transition-colors duration-200 ${
            active ? "text-accent-gold" : "text-slate-400 group-hover:text-accent-gold"
          }`}
        />

        {/* the colour sits on the text itself: the global `a { color: inherit }` beats colour classes on the link */}
        {!collapsed && (
          <span className={`relative z-10 min-w-0 flex-1 truncate transition-colors duration-200 ${active ? "text-white" : "text-slate-300 group-hover:text-white"}`}>
            {title}
          </span>
        )}
      </Link>
    </Tooltip>
  );
}
