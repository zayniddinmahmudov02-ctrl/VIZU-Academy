"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Loader2, UserRound, Users, UsersRound } from "lucide-react";

import Logo from "@/components/common/logo";
import { useTranslation } from "@/lib/i18n/use-translation";

import { acceptInvite, previewInvite } from "../groups-service";
import { LevelPill, useErrorText } from "./ui";

const primary = "flex w-full items-center justify-center gap-2 rounded-xl bg-accent-blue px-5 py-3 text-sm font-bold text-white hover:opacity-90 disabled:opacity-60";

/** What the recipient of a group invite link sees: the group, its teacher and the join button. The backend decides whether the link works. */
export default function GroupInviteLanding({ token }: { token: string }) {
  const { t } = useTranslation();
  const router = useRouter();
  const qc = useQueryClient();
  const errorText = useErrorText();
  const [error, setError] = useState<string | null>(null);
  // a POST, so the token never lands in a request log
  const preview = useQuery({ queryKey: ["group-invite", token], queryFn: () => previewInvite(token), retry: false, refetchOnWindowFocus: false });
  const join = useMutation({
    mutationFn: () => acceptInvite(token),
    onSuccess: async ({ group }) => {
      await qc.invalidateQueries({ queryKey: ["groups", "my"] });
      router.push(`/groups/${group.id}`);
    },
    onError: (e) => setError(errorText(e)),
  });
  const d = preview.data;

  return (
    <main className="flex min-h-screen items-center justify-center bg-surface-bg px-4 py-10">
      <div className="w-full max-w-md rounded-dialog bg-surface-card p-6 shadow-[var(--shadow-lg)] ring-1 ring-surface-border sm:p-8" data-testid="group-invite-page">
        <div className="mb-5 flex flex-col items-center text-center">
          <Logo size={44} showText={false} />
          <p className="mt-3 text-sm font-semibold text-accent-blue">{t("groups.inviteTitle")}</p>
        </div>

        {preview.isLoading && (
          <p className="flex items-center justify-center gap-2 text-sm text-text-secondary"><Loader2 size={16} className="animate-spin" /> {t("groups.loading")}</p>
        )}
        {preview.isError && <p role="alert" className="rounded-xl bg-danger/10 p-4 text-center text-sm text-danger" data-testid="group-invite-invalid">{errorText(preview.error)}</p>}

        {d && (
          <div className="space-y-4">
            <h1 className="text-center text-xl font-bold text-text-primary" data-testid="group-invite-name">{d.name}</h1>
            <div className="flex justify-center"><LevelPill level={d.level} /></div>
            <div className="space-y-2 text-sm text-text-secondary">
              <p className="flex items-center gap-2"><UserRound size={16} /> {t("groups.teacher")}: <span className="font-semibold text-text-primary">{d.teacher.name}</span></p>
              <p className="flex items-center gap-2"><Users size={16} /> {t("groups.students")}: {d.student_count}{d.capacity ? `/${d.capacity}` : ""}</p>
              {d.courses.length > 0 && <p className="flex items-center gap-2"><UsersRound size={16} /> {d.courses.map((c) => c.title).join(", ")}</p>}
            </div>
            {d.already_member || d.own_group ? (
              <>
                <p role="status" className="text-center text-sm font-semibold text-success">{t(d.own_group ? "groups.err_own_group" : "groups.alreadyMember")}</p>
                <Link href={d.own_group ? `/teacher/groups/${d.id}` : `/groups/${d.id}`} className={primary} data-testid="group-invite-open">{t("groups.open")}</Link>
              </>
            ) : (
              <button type="button" disabled={join.isPending || join.isSuccess} onClick={() => { setError(null); join.mutate(); }} className={primary} data-testid="group-invite-join">
                {join.isPending || join.isSuccess ? <Loader2 size={17} className="animate-spin" /> : <UsersRound size={17} />} {t("groups.joinButton")}
              </button>
            )}
            {error && <p role="alert" className="text-center text-sm text-danger" data-testid="group-invite-error">{error}</p>}
          </div>
        )}

        <Link href="/groups" className="mt-6 block text-center text-sm font-medium text-text-secondary hover:text-accent-blue">{t("groups.toGroups")}</Link>
      </div>
    </main>
  );
}
