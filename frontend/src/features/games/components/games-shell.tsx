"use client";

import type { ReactNode } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Gamepad2, Trophy } from "lucide-react";

import BattleIcon from "@/components/icons/battle-icon";
import BackButton from "@/features/games/components/back-button";
import { CrosswordIcon, ShashkaIcon } from "@/features/games/components/game-icons";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

const ITEMS = [
  { href: "/spiele", key: "navHub", icon: Gamepad2 },
  { href: "/battle", key: "navBattle", icon: BattleIcon },
  { href: "/spiele/shashka", key: "navShashka", icon: ShashkaIcon },
  { href: "/spiele/kreuzwortraetsel", key: "navCrossword", icon: CrosswordIcon },
  { href: "/spiele/shashka/rangliste", key: "navLeaderboard", icon: Trophy },
] as const;

function isActive(pathname: string, href: string) {
  if (href === "/spiele") return pathname === "/spiele";
  if (href === "/spiele/shashka") return pathname === "/spiele/shashka" || pathname.startsWith("/spiele/shashka/match") || pathname.startsWith("/spiele/shashka/verlauf");
  return pathname === href || pathname.startsWith(`${href}/`);
}

/** Frame of the Spiele pages: a plain light page (follows the site theme) with its own navigation between the games — top bar on desktop, thumb tab bar on phones.
 * Pages inside a running game hide the tab bar to leave room for the board. */
export default function GamesShell({ children }: { children: ReactNode }) {
  const { t } = useTranslation();
  const pathname = usePathname() ?? "";
  const inMatch = pathname.startsWith("/spiele/shashka/match");

  return (
    <div className="battle-root bt-plain games-root relative isolate" data-testid="games-root">
      <header className="sticky top-0 z-40 px-3 pt-3 sm:px-5">
        <div className="bt-glass-strong mx-auto flex h-14 max-w-[1440px] items-center gap-3 rounded-2xl px-3 sm:h-16 sm:px-4">
          <BackButton />
          <Link href="/dashboard" prefetch={false} className="flex shrink-0 items-center gap-2" aria-label="VIZU DEUTSCH Dashboard" data-testid="games-logo">
            <Gamepad2 className="text-[var(--bt-gold)]" size={26} aria-hidden="true" />
            <span className="hidden text-sm font-black leading-none tracking-wider sm:block">
              VIZU <span className="text-[var(--bt-gold)]">SPIELE</span>
            </span>
          </Link>
          <nav className="ml-2 hidden items-center gap-1 md:flex" aria-label="Spiele" data-testid="games-nav">
            {ITEMS.map(({ href, key, icon: Icon }) => {
              const active = isActive(pathname, href);
              return (
                <Link key={href} href={href} prefetch={false} aria-current={active ? "page" : undefined} data-testid={`games-nav-${key}`}
                      className={cn("flex items-center gap-1.5 rounded-xl px-3 py-2 text-sm font-bold transition-colors",
                        active ? "bg-[var(--bt-gold)]/15 text-[var(--bt-gold)] ring-1 ring-[var(--bt-gold)]/40" : "text-white/75 hover:bg-white/10 hover:text-white")}>
                  <Icon size={16} aria-hidden="true" /> <span className="max-lg:sr-only">{t(`games.${key}`)}</span>
                </Link>
              );
            })}
          </nav>
        </div>
      </header>

      <main className="relative mx-auto w-full max-w-[1440px] px-3 pb-28 pt-4 sm:px-5 md:pb-10">{children}</main>

      {!inMatch && (
        <nav className="bt-glass-strong fixed inset-x-2 bottom-2 z-40 grid grid-cols-5 rounded-2xl px-1 py-1.5 md:hidden" aria-label="Spiele mobil" data-testid="games-tabbar"
             style={{ paddingBottom: "max(0.375rem, env(safe-area-inset-bottom))" }}>
          {ITEMS.map(({ href, key, icon: Icon }) => {
            const active = isActive(pathname, href);
            return (
              <Link key={href} href={href} prefetch={false} aria-current={active ? "page" : undefined}
                    className={cn("flex min-h-12 flex-col items-center justify-center gap-0.5 rounded-xl text-[10px] font-bold", active ? "text-[var(--bt-gold)]" : "text-white/70")}>
                <Icon size={20} aria-hidden="true" />
                <span className="max-w-full truncate px-0.5">{t(`games.${key}`)}</span>
              </Link>
            );
          })}
        </nav>
      )}
    </div>
  );
}
