"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { ChevronDown, Crown, LogOut, Menu, Settings } from "lucide-react";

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
import GlobalSearch from "@/features/search/global-search";
import SiteStatsPanel from "@/features/site-stats/site-stats-panel";
import { FramedAvatar, useEquipped } from "@/features/coin/components/cosmetics";
import WalletChip from "@/features/coin/components/wallet-chip";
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
  const { frame: equippedFrame } = useEquipped(); // the profile frame the student bought in the wallet shop

  const name = [user?.firstName, user?.lastName].filter(Boolean).join(" ").trim() || user?.username || "";
  const role = user?.role === "SUPER_ADMIN" ? t("settings.panelAdmin") : user?.role === "TEACHER" ? t("settings.panelTeacher") : t("header.learner");

  return (
    <>
    <header className="glass sticky top-3 z-20 mx-3 mt-3 flex h-[62px] shrink-0 items-center justify-between gap-2 rounded-card px-2.5 shadow-sm ring-1 ring-surface-border sm:mx-4 sm:gap-3 sm:px-3">
      {/* Left */}
      <div className="flex min-w-0 flex-1 items-center gap-2 sm:gap-3">
        {/* phones / tablets: the three bars with the word "Menyu" beside them */}
        <button type="button" onClick={onMenuClick} aria-label={t("header.menuOpen")} data-testid="header-menu" className={`${iconChip} w-auto! gap-1.5 px-3 lg:hidden`}>
          <Menu size={18} aria-hidden="true" />
          <span className="text-sm font-bold max-[340px]:sr-only">{t("header.menu")}</span>
        </button>

        {/* Official logo in the header where there is no sidebar (phones / tablets) */}
        <Link href="/dashboard" aria-label={BRAND_NAME} className="shrink-0 lg:hidden" data-testid="header-logo">
          <LogoMark size={36} decorative />
        </Link>

        <GlobalSearch />
      </div>

      {/* Right */}
      <div className="flex shrink-0 items-center gap-1.5 sm:gap-2">
        <SiteStatsPanel className="hidden lg:flex" />

        <div className="hidden sm:block">
          <CalendarDropdown />
        </div>

        <WalletChip />

        <NotificationDropdown />

        <InstallAppButton />

        <ThemeToggle variant="icon" className="hidden sm:flex" />

        <DropdownMenu
          align="end"
          trigger={
            <span className="flex h-[44px] items-center gap-2.5 rounded-xl px-0.5 transition-colors duration-200 hover:bg-surface-hover lg:pl-1.5 lg:pr-2.5">
              <FramedAvatar frame={equippedFrame} maxWidth={3}><Avatar src={resolveMediaUrl(user?.profileImage) ?? undefined} name={name || BRAND_NAME} size={36} /></FramedAvatar>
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
    {/* phones and tablets: the same panel as a slim line under the header (the header itself has no room) */}
    <SiteStatsPanel className="mx-3 mt-2 w-fit lg:hidden sm:mx-4" />
    </>
  );
}
