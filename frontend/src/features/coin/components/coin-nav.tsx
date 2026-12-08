"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { PackageCheck, Store, Wallet, Landmark } from "lucide-react";

import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

const TABS = [
  { href: "/wallet", key: "coin.navWallet", icon: Wallet, exact: true },
  { href: "/wallet?tab=shop", key: "coin.navShop", icon: Store, exact: true }, // the Shop is a tab of the wallet since 2026-12-07
  { href: "/my-products", key: "coin.myProductsTitle", icon: PackageCheck, exact: true },
  { href: "/wallet/withdraw", key: "coin.navWithdraw", icon: Landmark, exact: false },
] as const;

/** Tabs shared by the three VIZU Coin pages. */
export default function CoinNav() {
  const { t } = useTranslation();
  const pathname = usePathname();
  return (
    <nav className="mx-auto mb-6 flex w-full max-w-3xl gap-1 overflow-x-auto rounded-xl bg-surface-card p-1 ring-1 ring-surface-border" aria-label="VIZU Coin" data-testid="coin-nav">
      {TABS.map(({ href, key, icon: Icon, exact }) => {
        const active = exact ? pathname === href : pathname.startsWith(href);
        return (
          <Link key={href} href={href} data-testid={`coin-nav-${href.replaceAll("/", "-").slice(1)}`} aria-current={active ? "page" : undefined}
                className={cn("flex shrink-0 items-center gap-2 rounded-lg px-4 py-2 text-sm font-semibold transition-colors", active ? "bg-accent-blue text-white" : "text-text-secondary hover:bg-surface-hover")}>
            <Icon size={16} /> {t(key)}
          </Link>
        );
      })}
    </nav>
  );
}
