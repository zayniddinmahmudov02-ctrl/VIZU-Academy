"use client";

import { useState } from "react";
import { motion } from "framer-motion";
import { ChevronLeft, ChevronRight } from "lucide-react";

import Logo from "@/components/common/logo";
import LanguageMenu from "./languages/language-menu";
import { backgroundStyle, EffectLayer, useEquipped } from "@/features/coin/components/cosmetics";
import { sidebarItems } from "@/constants/sidebar";
import { usePlayBuild } from "@/features/mobile-app/hooks/use-play-build";
import { isPlayHiddenPath } from "@/features/mobile-app/utils/play-build";
import { useHasMounted, useStoredBoolean } from "@/hooks/use-mounted";
import { useTranslation } from "@/lib/i18n/use-translation";
import NavItem from "../navigation/nav-item";

const STORAGE_KEY = "vizu-sidebar-collapsed";

export default function Sidebar() {
  const ready = useHasMounted();
  const storedCollapsed = useStoredBoolean(STORAGE_KEY);
  const [override, setOverride] = useState<boolean | null>(null);
  const collapsed = override ?? storedCollapsed;
  const { t } = useTranslation();
  const play = usePlayBuild();
  const { menu } = useEquipped(); // the menu background bought in the wallet shop

  function toggle() {
    const next = !collapsed;
    localStorage.setItem(STORAGE_KEY, next ? "1" : "0");
    setOverride(next);
  }

  return (
    <motion.aside
      animate={{ width: collapsed ? 76 : 252 }}
      transition={{ duration: ready ? 0.22 : 0, ease: "easeOut" }}
      className="sticky top-0 z-30 hidden h-screen shrink-0 lg:block"
    >
      <div className="relative flex h-full flex-col py-3 pl-3">
        {/* Collapse toggle: on the card's edge (outside it, the card clips its content); the hit area is 44 px */}
        <button
          type="button"
          onClick={toggle}
          aria-label={collapsed ? t("sidebar.expand") : t("sidebar.collapse")}
          className="absolute -right-3 top-[76px] z-20 flex size-[28px] items-center justify-center rounded-full bg-surface-card text-text-secondary shadow-md ring-1 ring-surface-border transition-[color,scale] duration-200 after:absolute after:-inset-2 hover:text-accent-blue"
        >
          {collapsed ? <ChevronRight size={14} /> : <ChevronLeft size={14} />}
        </button>

        <div className="pattern-accent-corner relative flex h-full flex-col overflow-hidden rounded-card bg-surface-sidebar shadow-[var(--shadow-card)] ring-1 ring-accent-gold/15" style={backgroundStyle(menu)} data-testid="sidebar-card" data-background={menu ? "1" : "0"}>
          <EffectLayer style={menu} />
          {/* "Change language": the very top of the sidebar, always visible (collapsed: an icon button, the list opens beside it) */}
          <div className={`relative z-10 border-b border-white/10 ${collapsed ? "px-2 py-3" : "p-3"}`} data-testid="sidebar-language">
            <LanguageMenu tone="navy" collapsed={collapsed} />
          </div>

          {/* Logo: stacked on tall screens; on lower ones mark and name share one row, so the whole menu stays visible */}
          <div
            className={`relative z-10 flex shrink-0 items-center border-b border-white/10 ${
              collapsed
                ? "h-20 justify-center px-2 [@media(max-height:960px)]:h-14"
                : "flex-col justify-center gap-2 px-4 py-5 [@media(max-height:960px)]:py-2.5 [@media(max-height:960px)]:[&>div]:flex-row [@media(max-height:960px)]:[&>div]:gap-2.5 [@media(max-height:960px)]:[&_h1]:text-base [@media(max-height:960px)]:[&_p]:hidden"
            }`}
          >
            <Logo
              size={collapsed ? 36 : 46}
              showText={!collapsed}
              orientation={collapsed ? "row" : "stack"}
              dark
              tagline
            />
          </div>

          {/* Navigation */}
          <nav className="scrollbar-thin relative z-10 flex min-h-0 flex-1 flex-col gap-1 overflow-y-auto overflow-x-hidden px-2.5 py-2.5 [@media(max-height:900px)]:gap-0.5 [@media(max-height:900px)]:py-1.5 [@media(max-height:820px)]:[&_a]:h-[38px]">
            {sidebarItems.filter((item) => !(play && isPlayHiddenPath(item.href))).map((item) => (
              <NavItem key={item.href} {...item} collapsed={collapsed} />
            ))}
          </nav>

          {/* Brand card — mini replica of the header lockup, sits directly below the nav (tall screens only) */}
          <div
            className="relative z-10 mt-auto shrink-0 border-t border-white/10 px-3.5 pb-3.5 pt-3.5 [@media(max-height:1100px)]:hidden"
          >
            <div
              className={`flex flex-col items-center gap-2 rounded-2xl border border-accent-gold/30 bg-gradient-to-b from-white/[0.05] to-transparent py-4 shadow-[var(--shadow-3d-soft)] ${
                collapsed ? "px-0" : "px-3"
              }`}
            >
              <Logo size={collapsed ? 28 : 36} showText={false} />
              {!collapsed && (
                <div className="text-center">
                  <p className="text-xs font-extrabold leading-tight tracking-tight">
                    <span className="text-white">VIZU</span> <span className="text-accent-gold">ACADEMY</span>
                  </p>
                  <p className="mt-0.5 text-[9px] font-medium uppercase tracking-wide text-sidebar-muted/70">
                    © {new Date().getFullYear()}
                  </p>
                </div>
              )}
            </div>
          </div>


        </div>
      </div>
    </motion.aside>
  );
}
