"use client";

import { useState } from "react";
import { Check, Copy, Send } from "lucide-react";

import { inviteUrl, telegramShareUrl, whatsappShareUrl } from "@/features/video-rooms/invitation-utils";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

import { input, secondaryBtn } from "./ui";

const fullUrl = (path: string) => (typeof window === "undefined" ? path : inviteUrl(path, window.location.origin));

export function CopyLinkButton({ path, className, testId = "group-link-copy" }: { path: string; className?: string; testId?: string }) {
  const { t } = useTranslation();
  const [copied, setCopied] = useState(false);

  async function copy() {
    try {
      await navigator.clipboard.writeText(fullUrl(path));
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      window.prompt(t("groups.copyLink"), fullUrl(path));
    }
  }

  return (
    <button type="button" className={cn(secondaryBtn, className)} onClick={() => void copy()} data-testid={testId}>
      {copied ? <Check size={15} /> : <Copy size={15} />} {t(copied ? "groups.copied" : "groups.copyLink")}
    </button>
  );
}

/** A group's invite link with copy and share buttons (managers only). */
export default function InviteLink({ path, name }: { path: string; name: string }) {
  const { t } = useTranslation();
  const url = fullUrl(path);
  const text = t("groups.inviteShareText", { name });
  return (
    <div className="flex flex-wrap items-center gap-2">
      <input readOnly value={url} onFocus={(e) => e.currentTarget.select()} aria-label={t("groups.inviteLink")}
             className={cn(input, "min-w-0 flex-1 basis-56 text-xs")} data-testid="group-link" />
      <CopyLinkButton path={path} />
      <a className={secondaryBtn} href={telegramShareUrl(url, text)} target="_blank" rel="noopener noreferrer"><Send size={15} /> Telegram</a>
      <a className={secondaryBtn} href={whatsappShareUrl(url, text)} target="_blank" rel="noopener noreferrer">WhatsApp</a>
    </div>
  );
}
