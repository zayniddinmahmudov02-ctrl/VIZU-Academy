"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Link2, MessageCircle, Users, UsersRound } from "lucide-react";

import PageHeader from "@/components/dashboard/page-header";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";
import { getMyGroups } from "../groups-service";
import { card, ErrorBox, fmtDate, LevelPill, Loading } from "./ui";

/** Student → "Gruppen": own groups as cards (unread chat, last message,
 *  task status). A group is joined by opening the teacher's invite link. */
export default function StudentGroups() {
  const { t } = useTranslation();
  const groups = useQuery({ queryKey: ["groups", "my"], queryFn: getMyGroups, refetchInterval: 30_000 });

  return (
    <div className="space-y-6">
      <PageHeader icon={UsersRound} titleKey="groups.title" subtitleKey="groups.subtitle" gradient="from-brand-900 to-brand-600" />
      <p className={cn(card, "flex items-start gap-2 p-4 text-sm text-text-secondary")} data-testid="group-join-hint">
        <Link2 size={18} className="mt-0.5 shrink-0 text-accent-blue" /> {t("groups.joinHint")}
      </p>
      <h2 className="text-sm font-bold uppercase tracking-wide text-text-muted">{t("groups.myGroups")}</h2>
      {groups.isLoading ? <Loading /> : groups.isError ? <ErrorBox error={groups.error} onRetry={() => groups.refetch()} /> : (groups.data ?? []).length === 0 ? (
        <p className={cn(card, "p-8 text-center text-sm text-text-muted")}>{t("groups.noGroups")}</p>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {groups.data!.map((g) => (
            <Link key={g.id} href={`/groups/${g.id}`} className={cn(card, "block p-5 transition-colors hover:ring-accent-blue/40")} data-testid="group-card">
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <p className="truncate text-base font-bold text-text-primary">{g.name}</p>
                  <p className="text-sm text-text-secondary">{t("groups.teacher")}: {g.teacher.name}</p>
                </div>
                <div className="flex shrink-0 items-center gap-2">
                  {g.unread > 0 && <span className="rounded-full bg-accent-blue px-2 py-0.5 text-[11px] font-bold text-white">{t("groups.unread", { n: g.unread })}</span>}
                  <LevelPill level={g.level} />
                </div>
              </div>
              <p className="mt-2 flex items-center gap-1.5 text-xs text-text-muted"><Users size={12} /> {g.student_count} · {g.courses.map((c) => c.title).join(", ") || t("groups.noCourses")}</p>
              {g.last_message && (
                <p className="mt-2 flex items-start gap-1.5 truncate text-xs text-text-secondary">
                  <MessageCircle size={12} className="mt-0.5 shrink-0" />
                  <span className="truncate">{g.last_message.sender ? `${g.last_message.sender}: ` : ""}{g.last_message.body}</span>
                  <span className="shrink-0 text-text-muted">· {fmtDate(g.last_message.created_at)}</span>
                </p>
              )}
              {g.tasks.total > 0 && (
                <p className="mt-2 text-xs font-semibold text-text-secondary">
                  {t("groups.tasksDone", { done: g.tasks.done, total: g.tasks.total })}
                  {g.tasks.overdue > 0 && <span className="ml-2 text-danger">{t("groups.overdue", { n: g.tasks.overdue })}</span>}
                </p>
              )}
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
