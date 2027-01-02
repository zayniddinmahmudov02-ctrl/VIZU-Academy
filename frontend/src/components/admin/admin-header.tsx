"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { LayoutGrid, LogOut, Menu } from "lucide-react";

import { LogoMark } from "@/components/common/logo";
import { BRAND_NAME } from "@/constants/brand";
import Avatar from "@/components/ui/avatar";
import { logoutService } from "@/features/auth/services/auth.service";
import { CURRENT_USER_QUERY_KEY, useCurrentUser } from "@/features/auth/hooks/use-current-user";
import PanelSwitcherMenu from "@/features/auth/components/panel-switcher-menu";
import { setActivePanel } from "@/lib/active-panel";
import { getRefreshToken, removeRefreshToken, removeToken } from "@/lib/token";
import { tx } from "@/lib/i18n/tx";

interface Props {
  onMenuClick?: () => void;
}

export default function AdminHeader({ onMenuClick }: Props) {
  const router = useRouter();
  const { user } = useCurrentUser();
  const [menuOpen, setMenuOpen] = useState(false);
  const queryClient = useQueryClient();
  const displayName = user ? [user.firstName, user.lastName].filter(Boolean).join(" ") || user.username : "";

  async function handleLogout() {
    const refreshToken = getRefreshToken();

    removeToken();
    removeRefreshToken();
    queryClient.removeQueries({ queryKey: CURRENT_USER_QUERY_KEY });
    router.push("/login");

    if (refreshToken) {
      try {
        await logoutService(refreshToken);
      } catch {
        // Local session is already cleared regardless.
      }
    }
  }

  return (
    <header className="sticky top-0 z-20 flex h-16 items-center justify-between gap-3 border-b border-[var(--admin-border)] bg-[var(--admin-bg)]/95 px-4 backdrop-blur-md sm:px-6">
      <div className="flex items-center gap-2 lg:hidden">
        <button
          onClick={onMenuClick}
          aria-label={tx("Menü öffnen")}
          data-testid="admin-menu-button"
          className="flex h-9 w-9 items-center justify-center rounded-lg text-[var(--admin-text-secondary)] hover:bg-[var(--admin-hover)]"
        >
          <Menu size={18} />
        </button>
        {/* official logo in the header where there is no sidebar (phones / tablets) */}
        <Link href="/admin" aria-label={BRAND_NAME} className="shrink-0" data-testid="admin-header-logo">
          <LogoMark size={34} decorative />
        </Link>
      </div>

      <div className="hidden lg:block" />

      <div className="relative flex items-center gap-2">
        <button
          onClick={() => {
            // Without this, AuthGuard's "SUPER_ADMIN always bounces to
            // /admin" rule immediately sends them right back here — see
            // components/auth/auth-guard.tsx / lib/active-panel.ts.
            setActivePanel("student");
            router.push("/dashboard");
          }}
          className="hidden items-center gap-1.5 rounded-lg px-3 py-2 text-xs font-medium text-[var(--admin-text-secondary)] transition hover:bg-[var(--admin-hover)] hover:text-[var(--admin-text-primary)] sm:flex"
        >
          <LayoutGrid size={14} />
          {tx("Student-Ansicht")}
        </button>

        <button
          onClick={() => setMenuOpen((v) => !v)}
          className="flex items-center gap-2 rounded-lg px-2 py-1.5 transition hover:bg-[var(--admin-hover)]"
        >
          <Avatar src={user?.profileImage ?? undefined} name={displayName} size={32} />
          <span className="hidden text-sm font-medium text-[var(--admin-text-primary)] sm:block">
            {user?.username ?? tx("Admin")}
          </span>
        </button>

        {menuOpen && (
          <>
            <div className="fixed inset-0 z-10" onClick={() => setMenuOpen(false)} />
            <div className="absolute right-0 top-12 z-20 w-48 overflow-hidden rounded-xl bg-[var(--admin-card)] py-1.5 shadow-[var(--admin-shadow-card)] ring-1 ring-[var(--admin-border-strong)]">
              <div className="flex items-center gap-2.5 border-b border-[var(--admin-border)] px-3.5 py-2.5">
                <Avatar src={user?.profileImage ?? undefined} name={displayName} size={32} />
                <div className="min-w-0">
                  <p className="truncate text-sm font-medium text-[var(--admin-text-primary)]">
                    {user?.username}
                  </p>
                  <p className="truncate text-xs text-[var(--admin-text-muted)]">{user?.email}</p>
                </div>
              </div>
              <PanelSwitcherMenu theme="admin" />

              <button
                onClick={handleLogout}
                className="flex w-full items-center gap-2 px-3.5 py-2.5 text-sm text-[var(--admin-danger)] transition hover:bg-[var(--admin-hover)]"
              >
                <LogOut size={14} />
                {tx("Abmelden")}
              </button>
            </div>
          </>
        )}
      </div>
    </header>
  );
}
