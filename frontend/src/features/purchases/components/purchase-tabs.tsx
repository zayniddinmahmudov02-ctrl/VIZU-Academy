"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { MonitorPlay, PlayCircle, ClipboardCheck, Ticket } from "lucide-react";

import { useSaleAction } from "@/features/vizu-pay/hooks/use-sale-action";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

const TABS = [
  { href: "/purchases/video-courses", key: "buy.tabVideo", icon: PlayCircle, id: "video" },
  { href: "/purchases/mock-tests", key: "buy.tabMock", icon: ClipboardCheck, id: "mock" },
  { href: "/purchases/online-courses", key: "buy.tabOnline", icon: MonitorPlay, id: "online" },
  { href: "/purchases/promo-code", key: "buy.tabPromo", icon: Ticket, id: "promo" },
] as const;

/** The sub-pages of the purchase center. While a time-limited offer runs no promo code is entered: its tab is left out. */
export default function PurchaseTabs() {
  const { t } = useTranslation();
  const path = usePathname();
  const { data: action } = useSaleAction();
  return (
    <nav aria-label={t("buy.navLabel")} data-testid="purchase-tabs" className="mx-auto mb-6 flex w-full max-w-5xl flex-wrap gap-2 pb-1">
      {TABS.filter((tab) => !(action && tab.id === "promo")).map(({ href, key, icon: Icon, id }) => {
        const active = path === href || path?.startsWith(`${href}/`);
        return (
          <Link key={href} href={href} data-testid={`purchase-tab-${id}`} aria-current={active ? "page" : undefined}
            className={cn("inline-flex min-h-[44px] shrink-0 items-center gap-2 rounded-xl px-4 text-sm font-bold ring-1 transition-colors",
              active ? "bg-brand-600 !text-white ring-brand-600" : "bg-surface-card text-text-secondary ring-surface-border hover:bg-surface-hover")}>
            <Icon size={16} aria-hidden="true" /> {t(key)}
          </Link>
        );
      })}
    </nav>
  );
}
