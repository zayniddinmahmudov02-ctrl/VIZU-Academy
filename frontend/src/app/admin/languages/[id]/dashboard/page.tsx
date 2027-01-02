"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import {
  Award,
  BookOpen,
  ClipboardCheck,
  FileText,
  FolderOpen,
  Gauge,
  Headphones,
  HelpCircle,
  Layers3,
  Mic,
  PenLine,
  SpellCheck,
  UserCheck,
  Users,
  Video,
  type LucideIcon,
} from "lucide-react";

import { AdminCard, AdminPageHeader } from "@/components/admin/admin-ui";
import {
  getLanguage,
  getLanguageStatistics,
} from "@/features/admin/services/language-management-service";
import type { LanguageStatistics } from "@/features/admin/types/language.types";
import { tx } from "@/lib/i18n/tx";

const STAT_DEFS: { key: keyof LanguageStatistics; label: string; icon: LucideIcon }[] = [
  { key: "learners", get label() { return tx("Learners"); }, icon: Users },
  { key: "active_learners", get label() { return tx("Active Learners"); }, icon: UserCheck },
  { key: "levels", get label() { return tx("Levels"); }, icon: Gauge },
  { key: "modules", get label() { return tx("Modules"); }, icon: Layers3 },
  { key: "lessons", get label() { return tx("Lessons"); }, icon: BookOpen },
  { key: "videos", get label() { return tx("Videos"); }, icon: Video },
  { key: "vocabulary", get label() { return tx("Vocabulary"); }, icon: SpellCheck },
  { key: "grammar", get label() { return tx("Grammar"); }, icon: FileText },
  { key: "reading", get label() { return tx("Reading"); }, icon: BookOpen },
  { key: "listening", get label() { return tx("Listening"); }, icon: Headphones },
  { key: "writing", get label() { return tx("Writing"); }, icon: PenLine },
  { key: "speaking", get label() { return tx("Speaking"); }, icon: Mic },
  { key: "homework", get label() { return tx("Homework"); }, icon: FolderOpen },
  { key: "quiz", get label() { return tx("Quiz"); }, icon: HelpCircle },
  { key: "mock_tests", get label() { return tx("Mock Tests"); }, icon: ClipboardCheck },
  { key: "certificates", get label() { return tx("Certificates"); }, icon: Award },
];

export default function LanguageDashboardPage() {
  const { id } = useParams<{ id: string }>();

  const { data: language } = useQuery({ queryKey: ["language", id], queryFn: () => getLanguage(id) });
  const { data: stats, isLoading, isError } = useQuery({
    queryKey: ["language-statistics", id],
    queryFn: () => getLanguageStatistics(id),
  });

  return (
    <div>
      <Link
        href="/admin/languages"
        className="mb-4 inline-flex items-center gap-1.5 text-sm text-[var(--admin-text-muted)] hover:text-[var(--admin-text-primary)]"
      >
        {tx("← Languages")}
      </Link>

      <AdminPageHeader
        title={tx("Dashboard — {0}", language?.name ?? "")}
        description={tx("Live-Statistiken direkt aus PostgreSQL.")}
      />

      {isError && (
        <AdminCard>
          <p className="text-sm text-[var(--admin-danger)]">{tx("Statistiken konnten nicht geladen werden.")}</p>
        </AdminCard>
      )}

      {isLoading && <p className="text-sm text-[var(--admin-text-muted)]">{tx("Wird geladen...")}</p>}

      {stats && (
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4">
          {STAT_DEFS.map((def) => {
            const Icon = def.icon;
            return (
              <AdminCard key={def.key} className="flex items-center gap-3.5">
                <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-[var(--admin-primary)]/15 text-[var(--admin-primary)]">
                  <Icon size={19} />
                </div>
                <div className="min-w-0">
                  <p className="truncate text-[11px] font-medium uppercase tracking-wide text-[var(--admin-text-muted)]">
                    {def.label}
                  </p>
                  <p className="mt-0.5 text-lg font-bold text-[var(--admin-text-primary)]">{stats[def.key]}</p>
                </div>
              </AdminCard>
            );
          })}
        </div>
      )}
    </div>
  );
}
