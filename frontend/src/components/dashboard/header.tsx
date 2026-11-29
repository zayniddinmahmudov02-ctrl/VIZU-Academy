"use client";

import { useEffect, useRef } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ChevronDown, Crown, LogOut, Menu, Search, Settings } from "lucide-react";

import { LogoMark } from "@/components/common/logo";
import { BRAND_NAME } from "@/constants/brand";
import Avatar from "@/components/ui/avatar";
import DropdownMenu from "@/components/ui/dropdown-menu";
import { iconChip } from "@/components/ui/icon-chip";
import ThemeToggle from "@/components/ui/theme-toggle";
import InstallAppButton from "@/components/pwa/install-app-button";
import CalendarDropdown from "@/features/calendar/components/calendar-dropdown";
import { useCurrentUser } from "@/features/auth/hooks/use-current-user";
import { useLogout } from "@/features/auth/hooks/use-logout";
import { usePanelSwitcher } from "@/features/auth/hooks/use-panel-switcher";
import NotificationDropdown from "@/features/notifications/components/notification-dropdown";
import { useTranslation } from "@/lib/i18n/use-translation";
import { resolveMediaUrl } from "@/lib/media";

type Props = {
  onMenuClick?: () => void;
};

export default function Header({ onMenuClick }: Props) {
  const router = useRouter();
  const { t } = useTranslation();
  const { user } = useCurrentUser();
  // Same shared hook Admin/Teacher headers use (panel-switcher-menu.tsx)
  // — a plain STUDENT gets an empty `options` array here, so no extra
  // items are added and the dropdown is completely unchanged for them.
  const { options: panelOptions, visible: panelSwitcherVisible, current: currentPanel, go: goToPanel } =
    usePanelSwitcher();

  const handleLogout = useLogout();

  // Ctrl + K (⌘ K) puts the cursor into the search field, Escape leaves it
  const search = useRef<HTMLInputElement>(null);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        search.current?.focus();
        search.current?.select();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const name = [user?.firstName, user?.lastName].filter(Boolean).join(" ").trim() || user?.username || "";
  const role = user?.role === "SUPER_ADMIN" ? t("settings.panelAdmin") : user?.role === "TEACHER" ? t("settings.panelTeacher") : t("header.learner");

  return (
    <header className="glass sticky top-3 z-20 mx-3 mt-3 flex h-[64px] items-center justify-between gap-2 rounded-card px-2.5 shadow-sm ring-1 ring-surface-border sm:top-4 sm:mx-4 sm:mt-4 sm:gap-3 sm:px-4">
      {/* Left */}
      <div className="flex min-w-0 flex-1 items-center gap-2 sm:gap-3">
        <button type="button" onClick={onMenuClick} aria-label={t("header.menuOpen")} data-testid="header-menu" className={`${iconChip} lg:hidden`}>
          <Menu size={18} />
        </button>

        {/* Official logo in the header where there is no sidebar (phones / tablets) */}
        <Link href="/dashboard" aria-label={BRAND_NAME} className="shrink-0 lg:hidden" data-testid="header-logo">
          <LogoMark size={36} decorative />
        </Link>

        {/* Search. Below 400 px there is no room beside the logo and the buttons: an icon, which opens over the header when tapped. */}
        <label className="group/search flex h-[44px] w-full min-w-0 max-w-sm items-center gap-2.5 rounded-xl bg-surface-hover px-3.5 ring-1 ring-transparent transition-[background-color,box-shadow] duration-200 focus-within:bg-surface-card focus-within:ring-2 focus-within:ring-accent-blue max-[399px]:w-[44px] max-[399px]:shrink-0 max-[399px]:justify-center max-[399px]:gap-0 max-[399px]:px-0 max-[399px]:focus-within:absolute max-[399px]:focus-within:inset-x-2 max-[399px]:focus-within:z-10 max-[399px]:focus-within:w-auto max-[399px]:focus-within:justify-start max-[399px]:focus-within:gap-2 max-[399px]:focus-within:px-3">
          <Search size={16} aria-hidden="true" className="shrink-0 text-text-muted" />
          <input
            ref={search}
            type="search"
            aria-label={t("header.searchPlaceholder")}
            aria-keyshortcuts="Control+K Meta+K"
            placeholder={t("header.searchPlaceholder")}
            onKeyDown={(e) => { if (e.key === "Escape") e.currentTarget.blur(); }}
            className="w-full min-w-0 bg-transparent text-sm text-text-primary outline-none placeholder:text-text-muted max-[399px]:w-0 max-[399px]:group-focus-within/search:w-full"
          />
          <kbd className="hidden shrink-0 items-center rounded-md bg-surface-card px-1.5 py-0.5 text-[10px] font-semibold text-text-muted ring-1 ring-surface-border md:flex">
            Ctrl + K
          </kbd>
        </label>
      </div>

      {/* Right */}
      <div className="flex shrink-0 items-center gap-1.5 sm:gap-2">
        <div className="hidden sm:block">
          <CalendarDropdown />
        </div>

        <NotificationDropdown />

        <InstallAppButton />

        <ThemeToggle variant="icon" className="hidden sm:flex" />

        <DropdownMenu
          align="end"
          trigger={
            <span className="flex h-[44px] items-center gap-2.5 rounded-xl px-0.5 transition-colors duration-200 hover:bg-surface-hover lg:pl-1.5 lg:pr-2.5">
              <Avatar src={resolveMediaUrl(user?.profileImage) ?? undefined} name={name || BRAND_NAME} size={36} />
              <span className="sr-only lg:hidden">{t("header.profileMenu")}: {name}</span>
              <span className="hidden max-w-[160px] text-left lg:block">
                <span className="block truncate text-xs font-semibold text-text-primary" data-testid="header-user-name">{name}</span>
                <span className="flex items-center gap-1 text-[11px] text-text-secondary">
                  <Crown size={11} aria-hidden="true" className="text-accent-gold" /> {role}
                </span>
              </span>
              <ChevronDown size={14} aria-hidden="true" className="hidden text-text-muted lg:block" />
            </span>
          }
          items={[
            { label: t("sidebar.settings"), icon: Settings, onClick: () => router.push("/settings") },
            ...(panelSwitcherVisible
              ? panelOptions.map((option) => ({
                  label: `${option.panel === currentPanel ? "✓ " : ""}${t(option.labelKey)}`,
                  icon: option.icon,
                  onClick: () => goToPanel(option),
                }))
              : []),
            { label: t("header.logout"), icon: LogOut, onClick: handleLogout, danger: true },
          ]}
        />
      </div>
    </header>
  );
}
