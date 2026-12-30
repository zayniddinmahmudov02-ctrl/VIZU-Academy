"use client";

import Link from "next/link";

import { useTranslation } from "@/lib/i18n/use-translation";

import { useWithNext } from "./auth-links";

/** The switch at the top of the sign-in pages: Kirish | Ro'yxatdan o'tish (two separate pages; ?next= is kept). */
export default function AuthTabs({ active }: { active: "login" | "register" }) {
  const { t } = useTranslation();
  const login = useWithNext("/login");
  const register = useWithNext("/register");
  const tabs = [
    { id: "login", href: login, label: t("auth.login") },
    { id: "register", href: register, label: t("auth.register") },
  ] as const;

  return (
    <nav aria-label={t("auth.tabsLabel")} className="grid grid-cols-2 gap-1 rounded-2xl bg-surface-hover p-1 ring-1 ring-surface-border">
      {tabs.map((tab) => (
        <Link
          key={tab.id}
          href={tab.href}
          aria-current={tab.id === active ? "page" : undefined}
          data-testid={`auth-tab-${tab.id}`}
          className={`flex min-h-11 items-center justify-center rounded-xl px-2 text-center transition focus-visible:outline-2 focus-visible:outline-accent-blue ${
            tab.id === active ? "bg-surface-card shadow-sm ring-1 ring-surface-border" : "hover:bg-surface-card/60"
          }`}
        >
          <span className={`text-sm font-bold ${tab.id === active ? "text-accent-blue" : "text-text-secondary"}`}>{tab.label}</span>
        </Link>
      ))}
    </nav>
  );
}
