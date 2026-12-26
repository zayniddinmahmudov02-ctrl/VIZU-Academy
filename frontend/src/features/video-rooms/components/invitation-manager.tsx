"use client";

import { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, Copy, Send, Users } from "lucide-react";

import { card, fmtDate, input, primaryBtn, secondaryBtn } from "@/features/groups/components/ui";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

import {
  createInvitation, listInvitableRooms, listInvitations, listInvitedParticipants, revokeInvitation, type Invitation,
} from "../invitations-service";
import { EXPIRY_CHOICES_HOURS, inviteErrorKey, inviteUrl, telegramShareUrl, whatsappShareUrl } from "../invitation-utils";

const TONE: Record<string, string> = {
  ACTIVE: "bg-success/15 text-success", FULL: "bg-warning/15 text-warning", REVOKED: "bg-danger/15 text-danger",
};

/** Host side of the video lesson invitations (teacher, Super Admin): create a link for a lesson, copy / share it, see who accepted it,
 * revoke. `roomId` fixes the lesson (group page); without it the host picks one. Every rule is enforced by the backend. */
export default function InvitationManager({ roomId }: { roomId?: string }) {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const [picked, setPicked] = useState("");
  const [hours, setHours] = useState<number>(72);
  const [max, setMax] = useState("");
  const [error, setError] = useState<string | null>(null);
  const rooms = useQuery({ queryKey: ["video-invitations", "rooms"], queryFn: listInvitableRooms, enabled: !roomId });
  const invitations = useQuery({ queryKey: ["video-invitations", "list", roomId ?? "all"], queryFn: () => listInvitations(roomId) });
  const selected = roomId ?? (picked || rooms.data?.[0]?.id || "");
  const refresh = () => qc.invalidateQueries({ queryKey: ["video-invitations"] });

  const create = useMutation({
    mutationFn: () => createInvitation(selected, { expires_in_hours: hours, max_participants: max ? Number(max) : null }),
    onSuccess: () => { setError(null); setMax(""); void refresh(); },
    onError: (e) => setError(t(inviteErrorKey(e))),
  });

  return (
    <div className="space-y-5" data-testid="invitation-manager">
      <form className={cn(card, "space-y-3 p-5")} onSubmit={(e) => { e.preventDefault(); if (selected) create.mutate(); }}>
        {!roomId && (
          rooms.data && rooms.data.length === 0 ? (
            <p className="text-sm text-text-secondary" data-testid="invite-no-rooms">
              {t("videoInvite.noRooms")} <Link href="/teacher/groups" className="font-semibold text-accent-blue">{t("videoInvite.toGroups")}</Link>
            </p>
          ) : (
            <label className="block text-sm font-medium text-text-primary">
              {t("videoInvite.lesson")}
              <select className={cn(input, "mt-1")} value={selected} onChange={(e) => setPicked(e.target.value)} data-testid="invite-room">
                {(rooms.data ?? []).map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.title}{r.group_name ? ` — ${r.group_name}` : ""}{r.status === "live" ? " · LIVE" : r.scheduled_at ? ` · ${fmtDate(r.scheduled_at, true)}` : ""}
                  </option>
                ))}
              </select>
            </label>
          )
        )}
        <div className="grid gap-3 sm:grid-cols-2">
          <label className="block text-sm font-medium text-text-primary">
            {t("videoInvite.validFor")}
            <select className={cn(input, "mt-1")} value={hours} onChange={(e) => setHours(Number(e.target.value))} data-testid="invite-hours">
              {EXPIRY_CHOICES_HOURS.map((h) => (
                <option key={h} value={h}>{h < 48 ? t("videoInvite.hours", { n: h }) : t("videoInvite.days", { n: h / 24 })}</option>
              ))}
            </select>
          </label>
          <label className="block text-sm font-medium text-text-primary">
            {t("videoInvite.maxPeople")}
            <input type="number" min={1} max={500} className={cn(input, "mt-1")} value={max} onChange={(e) => setMax(e.target.value)} data-testid="invite-max" />
          </label>
        </div>
        {error && <p role="alert" className="text-sm text-danger" data-testid="invite-error">{error}</p>}
        <button type="submit" className={primaryBtn} disabled={!selected || create.isPending} data-testid="invite-create">
          {create.isPending ? t("videoInvite.creating") : t("videoInvite.create")}
        </button>
      </form>

      <section className="space-y-2">
        <h3 className="text-sm font-bold text-text-primary">{t("videoInvite.links")}</h3>
        {invitations.isError && <p role="alert" className="text-sm text-danger">{t(inviteErrorKey(invitations.error))}</p>}
        {invitations.data && invitations.data.length === 0 && <p className="text-sm text-text-muted">{t("videoInvite.noLinks")}</p>}
        <ul className="space-y-3">
          {(invitations.data ?? []).map((inv) => <InvitationRow key={inv.id} invitation={inv} onChanged={refresh} />)}
        </ul>
      </section>
    </div>
  );
}

function InvitationRow({ invitation: inv, onChanged }: { invitation: Invitation; onChanged: () => void }) {
  const { t } = useTranslation();
  const [copied, setCopied] = useState(false);
  const [open, setOpen] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const url = typeof window === "undefined" ? inv.path : inviteUrl(inv.path, window.location.origin);
  const text = t("videoInvite.shareText", { title: inv.room.title });
  const people = useQuery({ queryKey: ["video-invitations", "participants", inv.id], queryFn: () => listInvitedParticipants(inv.id), enabled: open });
  const revoke = useMutation({ mutationFn: () => revokeInvitation(inv.id), onSuccess: onChanged, onError: (e) => setError(t(inviteErrorKey(e))) });
  const usable = inv.status === "ACTIVE" || inv.status === "FULL";

  async function copy() {
    try {
      await navigator.clipboard.writeText(url);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      window.prompt(t("videoInvite.copy"), url);
    }
  }

  return (
    <li className={cn(card, "space-y-3 p-4")} data-testid="invite-row" data-status={inv.status}>
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0">
          <p className="truncate text-sm font-bold text-text-primary">{inv.room.title}{inv.room.group_name ? ` — ${inv.room.group_name}` : ""}</p>
          <p className="text-xs text-text-muted">
            {t("videoInvite.validUntil", { date: fmtDate(inv.expires_at, true) })} · {t("videoInvite.createdBy", { name: inv.created_by })} ·{" "}
            {inv.max_participants ? t("videoInvite.countMax", { n: inv.accepted_count, max: inv.max_participants }) : t("videoInvite.count", { n: inv.accepted_count })}
          </p>
        </div>
        <span className={cn("shrink-0 rounded-full px-2.5 py-0.5 text-xs font-bold", TONE[inv.status] ?? "bg-surface-hover text-text-muted")} data-testid="invite-status">
          {t(`videoInvite.status_${inv.status}`)}
        </span>
      </div>
      {usable && (
        <div className="flex flex-wrap items-center gap-2">
          <input readOnly value={url} onFocus={(e) => e.currentTarget.select()} aria-label={t("videoInvite.links")}
                 className={cn(input, "min-w-0 flex-1 basis-56 text-xs")} data-testid="invite-link" />
          <button type="button" className={secondaryBtn} onClick={() => void copy()} data-testid="invite-copy">
            {copied ? <Check size={15} /> : <Copy size={15} />} {t(copied ? "videoInvite.copied" : "videoInvite.copy")}
          </button>
          <a className={secondaryBtn} href={telegramShareUrl(url, text)} target="_blank" rel="noopener noreferrer" data-testid="invite-telegram">
            <Send size={15} /> {t("videoInvite.telegram")}
          </a>
          <a className={secondaryBtn} href={whatsappShareUrl(url, text)} target="_blank" rel="noopener noreferrer" data-testid="invite-whatsapp">
            {t("videoInvite.whatsapp")}
          </a>
        </div>
      )}
      <div className="flex flex-wrap gap-2">
        <button type="button" className={secondaryBtn} onClick={() => setOpen((v) => !v)} aria-expanded={open} data-testid="invite-participants-toggle">
          <Users size={15} /> {t("videoInvite.participants", { n: inv.accepted_count })}
        </button>
        {usable && (
          <button type="button" className={cn(secondaryBtn, "text-danger")} disabled={revoke.isPending} data-testid="invite-revoke"
                  onClick={() => { if (window.confirm(t("videoInvite.revokeConfirm"))) revoke.mutate(); }}>
            {t("videoInvite.revoke")}
          </button>
        )}
      </div>
      {error && <p role="alert" className="text-xs text-danger">{error}</p>}
      {open && people.data && (
        people.data.length ? (
          <ul className="space-y-1 text-sm" data-testid="invite-participants">
            {people.data.map((p) => (
              <li key={p.user_id} className="flex flex-wrap justify-between gap-2 text-text-secondary">
                <span className="font-medium text-text-primary">{p.name}</span>
                <span className="text-xs">{fmtDate(p.accepted_at, true)} · {t(p.joined_at ? "videoInvite.joinedLesson" : "videoInvite.acceptedOnly")}</span>
              </li>
            ))}
          </ul>
        ) : <p className="text-sm text-text-muted">{t("videoInvite.noParticipants")}</p>
      )}
    </li>
  );
}
