"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CalendarClock, Loader2, Radio, UserRound, Video } from "lucide-react";

import Logo from "@/components/common/logo";
import { fmtDate } from "@/features/groups/components/ui";
import { useTranslation } from "@/lib/i18n/use-translation";

import { acceptInvitation, previewInvitation } from "../invitations-service";
import { inviteErrorKey } from "../invitation-utils";

/** What a recipient of a link sees: lesson, teacher, description, validity and the join button. The backend decides whether it works. */
export default function InvitationLanding({ token }: { token: string }) {
  const { t } = useTranslation();
  const router = useRouter();
  const qc = useQueryClient();
  const [error, setError] = useState<string | null>(null);
  const [accepted, setAccepted] = useState(false);
  const preview = useQuery({ queryKey: ["video-invite", token], queryFn: () => previewInvitation(token), retry: false, refetchInterval: 20_000 });
  const accept = useMutation({
    mutationFn: () => acceptInvitation(token),
    onSuccess: (result) => {
      setError(null);
      if (result.room_status === "live") router.push(`/video-room/${result.room_id}`);
      else {
        setAccepted(true);
        void qc.invalidateQueries({ queryKey: ["video-invite", token] });
      }
    },
    onError: (e) => setError(t(inviteErrorKey(e))),
  });
  const d = preview.data;

  return (
    <main className="flex min-h-screen items-center justify-center bg-surface-bg px-4 py-10">
      <div className="w-full max-w-md rounded-dialog bg-surface-card p-6 shadow-[var(--shadow-lg)] ring-1 ring-surface-border sm:p-8" data-testid="invite-page">
        <div className="mb-5 flex flex-col items-center text-center">
          <Logo size={44} showText={false} />
          <p className="mt-3 text-sm font-semibold text-accent-blue">{t("videoInvite.inviteTitle")}</p>
        </div>

        {preview.isLoading && (
          <p className="flex items-center justify-center gap-2 text-sm text-text-secondary"><Loader2 size={16} className="animate-spin" /> {t("videoInvite.loading")}</p>
        )}
        {preview.isError && <p role="alert" className="rounded-xl bg-danger/10 p-4 text-center text-sm text-danger" data-testid="invite-invalid">{t(inviteErrorKey(preview.error))}</p>}

        {d && (
          <div className="space-y-4">
            <h1 className="text-center text-xl font-bold text-text-primary" data-testid="invite-title">{d.title}</h1>
            <dl className="space-y-2 text-sm">
              <div className="flex items-center gap-2 text-text-secondary"><UserRound size={16} /> <dt>{t("videoInvite.teacher")}:</dt>
                <dd className="font-semibold text-text-primary" data-testid="invite-teacher">{d.teacher}</dd></div>
              <div className="flex items-center gap-2 text-text-secondary">
                {d.room_status === "live" ? <Radio size={16} className="text-danger" /> : <CalendarClock size={16} />}
                <span>{d.room_status === "live" ? t("videoInvite.liveNow") : d.scheduled_at ? t("videoInvite.startsAt", { time: fmtDate(d.scheduled_at, true) }) : "—"}</span>
              </div>
              <div className="text-text-muted" data-testid="invite-validity">{t("videoInvite.validUntil", { date: fmtDate(d.expires_at, true) })} · {t(`videoInvite.status_${d.status}`)}</div>
            </dl>
            {d.description && <p className="whitespace-pre-wrap rounded-xl bg-surface-hover/60 p-3 text-sm text-text-secondary" data-testid="invite-description">{d.description}</p>}

            {d.status !== "ACTIVE" ? (
              <p role="alert" className="rounded-xl bg-danger/10 p-3 text-center text-sm text-danger" data-testid="invite-unusable">{t(`videoInvite.err_INVITATION_${d.status}`)}</p>
            ) : d.room_id && d.room_status === "live" ? (
              <Link href={`/video-room/${d.room_id}`} data-testid="invite-open-room"
                    className="flex w-full items-center justify-center gap-2 rounded-xl bg-accent-blue px-5 py-3 text-sm font-bold text-white hover:opacity-90">
                <Video size={17} /> {t("videoInvite.openRoom")}
              </Link>
            ) : (
              <>
                {d.room_status !== "live" && <p className="text-center text-xs text-text-muted">{t("videoInvite.notStarted")}</p>}
                {(d.room_status === "live" || !d.already_joined) && (
                  <button type="button" disabled={accept.isPending} onClick={() => accept.mutate()} data-testid="invite-join"
                          className="flex w-full items-center justify-center gap-2 rounded-xl bg-accent-blue px-5 py-3 text-sm font-bold text-white hover:opacity-90 disabled:opacity-60">
                    <Video size={17} /> {accept.isPending ? t("videoInvite.joining") : t(d.room_status === "live" ? "videoInvite.join" : "videoInvite.acceptLater")}
                  </button>
                )}
              </>
            )}
            {(accepted || (d.already_joined && d.room_status !== "live" && d.status === "ACTIVE")) && (
              <p role="status" className="text-center text-sm font-semibold text-success" data-testid="invite-accepted">{t("videoInvite.accepted")}</p>
            )}
            {error && <p role="alert" className="text-center text-sm text-danger">{error}</p>}
          </div>
        )}

        <Link href="/dashboard" className="mt-6 block text-center text-sm font-medium text-text-secondary hover:text-accent-blue">{t("videoInvite.toDashboard")}</Link>
      </div>
    </main>
  );
}
