"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, LogOut } from "lucide-react";

import GroupTeacherRating from "@/features/teacher-market/components/group-teacher-rating";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";
import { getGroup, getMembers, getMyProgress, leaveGroup } from "../groups-service";
import Announcements from "./announcements";
import GroupChat from "./group-chat";
import { StudentMultilevelTab } from "./multilevel-results";
import ProgressDetail from "./progress-detail";
import { card, ErrorBox, fmtDate, LevelPill, Loading, Tabs, TaskBadge } from "./ui";
import VideoLessonsTab, { LiveBanner } from "@/features/video-rooms/components/video-lessons-tab";

type Tab = "overview" | "multilevel" | "video" | "chat" | "announcements" | "tasks" | "progress" | "members";
const TABS: Tab[] = ["overview", "multilevel", "video", "chat", "announcements", "tasks", "progress", "members"];
const LABEL: Record<Tab, string> = { overview: "groups.tabOverview", multilevel: "groups.tabMultilevel", video: "videoRoom.tabStudent", chat: "groups.tabChat",
  announcements: "groups.tabAnnouncements", tasks: "groups.tabTasks", progress: "groups.tabProgress", members: "groups.tabMembers" };

/** A student's view of one group. Everything is loaded through
 *  membership-checked endpoints; a non-member gets "not found". */
export default function StudentGroupView({ groupId }: { groupId: string }) {
  const { t } = useTranslation();
  const router = useRouter();
  const qc = useQueryClient();
  const params = useSearchParams();
  const initial = params.get("tab") as Tab | null;
  const [picked, setTab] = useState<Tab | null>(initial && TABS.includes(initial) ? initial : null);
  const group = useQuery({ queryKey: ["groups", groupId], queryFn: () => getGroup(groupId), retry: false });
  // a Multilevel group opens on its Modelltests; course groups have no such tab
  const tabs = TABS.filter((id) => id !== "multilevel" || !!group.data?.multilevel);
  const tab: Tab = picked && tabs.includes(picked) ? picked : group.data?.multilevel ? "multilevel" : "overview";
  const progress = useQuery({ queryKey: ["groups", groupId, "me"], queryFn: () => getMyProgress(groupId), enabled: group.isSuccess && (tab === "tasks" || tab === "progress" || tab === "overview") });
  const members = useQuery({ queryKey: ["groups", groupId, "members"], queryFn: () => getMembers(groupId), enabled: group.isSuccess && tab === "members" });

  if (group.isLoading) return <Loading />;
  if (group.isError || !group.data) return <ErrorBox error={group.error} />;
  const g = group.data;

  async function leave() {
    if (!window.confirm(t("groups.leaveConfirm"))) return;
    await leaveGroup(groupId);
    await qc.invalidateQueries({ queryKey: ["groups", "my"] });
    router.push("/groups");
  }

  return (
    <div className="space-y-5">
      <Link href="/groups" className="inline-flex items-center gap-1 text-sm font-semibold text-text-secondary hover:text-text-primary"><ArrowLeft size={14} /> {t("groups.back")}</Link>
      <div className={cn(card, "flex flex-col gap-2 p-5 sm:flex-row sm:items-start sm:justify-between")}>
        <div className="min-w-0">
          <h1 className="text-xl font-bold text-text-primary">{g.name}</h1>
          <p className="text-sm text-text-secondary">{t("groups.teacher")}: {g.teacher.name} · {g.student_count} {t("groups.members")}</p>
          <GroupTeacherRating teacherId={g.teacher.id} />
          {g.description && <p className="mt-1 whitespace-pre-wrap text-sm text-text-muted">{g.description}</p>}
        </div>
        <LevelPill level={g.level} />
      </div>

      {tab !== "video" && <LiveBanner groupId={groupId} />}

      <Tabs tabs={tabs.map((id) => ({ id, label: t(LABEL[id]), badge: id === "chat" ? g.viewer.unread : undefined }))} active={tab} onChange={setTab} />

      {tab === "multilevel" && <StudentMultilevelTab groupId={groupId} />}

      {tab === "overview" && (
        <div className="grid gap-4 md:grid-cols-2">
          {g.multilevel ? (
            <div className={cn(card, "space-y-1 p-5 text-sm")}>
              <p className="font-bold text-text-primary">{t("groups.ml_link")}</p>
              <p className="text-text-secondary">{g.multilevel.title}</p>
              <Link href="/vorbereitung/multilevel" className="inline-block pt-2 text-sm font-semibold text-accent-blue">{t("groups.ml_start")} →</Link>
            </div>
          ) : (
            <div className={cn(card, "space-y-1 p-5 text-sm")}>
              <p className="font-bold text-text-primary">{t("groups.courses")}</p>
              {g.courses.length ? g.courses.map((c) => <p key={c.id} className="text-text-secondary">{c.title} ({c.level})</p>) : <p className="text-text-muted">{t("groups.noCourses")}</p>}
              <Link href="/kurse" className="inline-block pt-2 text-sm font-semibold text-accent-blue">{t("sidebar.courses")} →</Link>
            </div>
          )}
          <div className={cn(card, "space-y-2 p-5")}>
            <p className="text-sm font-bold text-text-primary">{t("groups.tabTasks")}</p>
            {progress.data?.tasks.filter((x) => !["completed", "completed_late"].includes(x.status)).slice(0, 5).map((x) => (
              <div key={x.id} className="flex items-center justify-between gap-2 text-sm">
                <span className="truncate text-text-secondary">{x.title} {x.due_at && <span className="text-xs text-text-muted">· {fmtDate(x.due_at, true)}</span>}</span>
                <TaskBadge status={x.status} />
              </div>
            ))}
            {progress.data && progress.data.tasks.length === 0 && <p className="text-sm text-text-muted">{t("groups.noTasks")}</p>}
          </div>
        </div>
      )}
      {tab === "video" && <VideoLessonsTab groupId={groupId} manager={false} />}
      {tab === "chat" && <GroupChat groupId={groupId} onRead={() => qc.invalidateQueries({ queryKey: ["groups", "my"] })} />}
      {tab === "announcements" && <Announcements groupId={groupId} manager={false} />}
      {(tab === "tasks" || tab === "progress") && (
        progress.isLoading ? <Loading /> : progress.isError ? <ErrorBox error={progress.error} onRetry={() => progress.refetch()} /> : progress.data ? (
          tab === "tasks" ? (
            <ul className="space-y-2">
              {progress.data.tasks.length === 0 && <p className={cn(card, "p-6 text-center text-sm text-text-muted")}>{t("groups.noTasks")}</p>}
              {progress.data.tasks.map((x) => (
                <li key={x.id} className={cn(card, "flex flex-col gap-2 p-4 sm:flex-row sm:items-center sm:justify-between")}>
                  <div className="min-w-0">
                    <p className="text-sm font-bold text-text-primary">{x.title}</p>
                    <p className="text-xs text-text-muted">{x.module} · {x.lesson_title} · {x.due_at ? `${t("groups.due")}: ${fmtDate(x.due_at, true)}` : t("groups.noDue")}</p>
                    {x.note && <p className="mt-1 text-xs text-text-secondary">{x.note}</p>}
                  </div>
                  <TaskBadge status={x.status} />
                </li>
              ))}
            </ul>
          ) : <ProgressDetail detail={progress.data} />
        ) : null
      )}
      {tab === "members" && (
        members.isLoading ? <Loading /> : (
          <ul className={cn(card, "divide-y divide-surface-border")}>
            {(members.data ?? []).map((m) => (
              <li key={m.user_id} className="flex items-center justify-between gap-2 px-5 py-3 text-sm">
                <span className="font-semibold text-text-primary">{m.name}</span>
                {m.role === "teacher" && <span className="text-xs font-semibold text-accent-blue">{t("groups.teacher")}</span>}
              </li>
            ))}
          </ul>
        )
      )}

      <button type="button" onClick={leave} className="inline-flex items-center gap-1.5 text-xs font-semibold text-text-muted hover:text-danger">
        <LogOut size={13} /> {t("groups.leave")}
      </button>
    </div>
  );
}
