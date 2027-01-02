"use client";

import { LogOut, X } from "lucide-react";

import Drawer from "@/components/ui/drawer";
import Logo from "@/components/common/logo";
import { backgroundStyle, EffectLayer, useEquipped } from "@/features/coin/components/cosmetics";
import { sidebarItems } from "@/constants/sidebar";
import { usePlayBuild } from "@/features/mobile-app/hooks/use-play-build";
import { isPlayHiddenPath } from "@/features/mobile-app/utils/play-build";
import { useLogout } from "@/features/auth/hooks/use-logout";
import { useTranslation } from "@/lib/i18n/use-translation";
import NavItem from "../navigation/nav-item";
import LanguageSwitcher from "./languages/language-switcher";

type Props = {
  open: boolean;
  onOpenChange: (open: boolean) => void;
};

export default function MobileNav({ open, onOpenChange }: Props) {
  const { t } = useTranslation();
  const play = usePlayBuild();
  const logout = useLogout();
  const { menu } = useEquipped(); // the menu background bought in the wallet shop

  return (
    <Drawer open={open} onOpenChange={onOpenChange} side="left" style={backgroundStyle(menu)}>
      <EffectLayer style={menu} />
      <div className="relative flex h-full flex-col">
        <div className="border-b border-white/10 p-3" data-testid="mobile-language">
          <LanguageSwitcher variant="drawer" />
        </div>
        <div className="flex h-20 items-center justify-between gap-2 border-b border-white/10 pl-4 pr-2">
          {/* the name stays on one line beside the 44 px close button */}
          <div className="min-w-0 whitespace-nowrap [&_h1]:text-lg">
            <Logo size={36} dark />
          </div>
          <button
            onClick={() => onOpenChange(false)}
            aria-label={t("sidebar.closeMenu")}
            className="flex size-[44px] shrink-0 items-center justify-center rounded-xl text-white/70 transition-colors hover:bg-white/[0.08] hover:text-white"
          >
            <X size={16} />
          </button>
        </div>

        <nav className="scrollbar-thin flex min-h-0 flex-1 flex-col gap-1 overflow-y-auto px-3 py-4" onClick={() => onOpenChange(false)}>
          {sidebarItems.filter((item) => !(play && isPlayHiddenPath(item.href))).map((item) => (
            <NavItem key={item.href} {...item} />
          ))}
        </nav>

        <div className="border-t border-white/10 p-3">
          <button
            type="button"
            onClick={() => {
              onOpenChange(false);
              logout();
            }}
            data-testid="mobile-logout"
            className="flex w-full items-center gap-3 rounded-2xl px-4 py-3 text-sm font-semibold text-red-300 transition-colors hover:bg-white/[0.08] hover:text-red-200"
          >
            <LogOut size={18} aria-hidden="true" />
            {t("header.logout")}
          </button>
        </div>
      </div>
    </Drawer>
  );
}
