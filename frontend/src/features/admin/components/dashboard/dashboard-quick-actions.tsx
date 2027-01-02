"use client";

import Link from "next/link";
import { Award, BookOpen, ClipboardCheck, Layers3, type LucideIcon, Megaphone, UserPlus, Video } from "lucide-react";

import { AdminCard } from "@/components/admin/admin-ui";
import { tx } from "@/lib/i18n/tx";

interface QuickAction {
  label: string;
  href?: string;
  icon: LucideIcon;
}

const QUICK_ACTIONS: QuickAction[] = [
  { get label() { return tx("New Course"); }, href: "/admin/levels", icon: BookOpen },
  { get label() { return tx("New Lesson"); }, href: "/admin/lessons", icon: Video },
  { get label() { return tx("New Module"); }, href: "/admin/modules", icon: Layers3 },
  { get label() { return tx("New Mock Test"); }, href: "/admin/mock-exams", icon: ClipboardCheck },
  { get label() { return tx("New User"); }, href: "/admin/users", icon: UserPlus },
  { get label() { return tx("New Certificate"); }, href: "/admin/certificates", icon: Award },
  { get label() { return tx("Broadcast Message"); }, icon: Megaphone },
];

export default function DashboardQuickActions() {
  return (
    <AdminCard>
      <h3 className="mb-4 text-sm font-semibold text-[var(--admin-text-primary)]">{tx("Quick Actions")}</h3>
      <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-3 lg:grid-cols-4">
        {QUICK_ACTIONS.map((action) => {
          const Icon = action.icon;
          const content = (
            <>
              <Icon size={17} />
              <span>{action.label}</span>
            </>
          );
          if (!action.href) {
            return (
              <div
                key={action.label}
                title={tx("Coming soon")}
                className="flex cursor-not-allowed items-center gap-2 rounded-lg bg-white/[0.02] px-3.5 py-2.5 text-sm font-medium text-[var(--admin-text-muted)] opacity-50"
              >
                {content}
              </div>
            );
          }
          return (
            <Link
              key={action.label}
              href={action.href}
              className="flex items-center gap-2 rounded-lg bg-[var(--admin-card)] px-3.5 py-2.5 text-sm font-medium text-[var(--admin-text-primary)] ring-1 ring-[var(--admin-border-strong)] transition hover:bg-[var(--admin-card-hover)] hover:text-[var(--admin-primary)]"
            >
              {content}
            </Link>
          );
        })}
      </div>
    </AdminCard>
  );
}
