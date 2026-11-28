"use client";

import { useEffect } from "react";
import { createPortal } from "react-dom";
import { X } from "lucide-react";

import { useTranslation } from "@/lib/i18n/use-translation";

import InvitationManager from "./invitation-manager";

/** Invitations of one video lesson, opened from the group's lesson list (portal: the page transition clips fixed overlays). */
export default function InvitationDialog({ roomId, onClose }: { roomId: string; onClose: () => void }) {
  const { t } = useTranslation();

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    document.addEventListener("keydown", onKey);
    const overflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", onKey);
      document.body.style.overflow = overflow;
    };
  }, [onClose]);

  return createPortal(
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-black/50 sm:items-center sm:p-4" onClick={onClose}>
      <div role="dialog" aria-modal="true" aria-label={t("videoInvite.button")} onClick={(e) => e.stopPropagation()} data-testid="invite-dialog"
           className="max-h-[90vh] w-full max-w-xl overflow-y-auto rounded-t-dialog bg-surface-bg p-5 shadow-[var(--shadow-lg)] ring-1 ring-surface-border sm:rounded-dialog">
        <div className="mb-4 flex items-center justify-between gap-3">
          <h2 className="text-lg font-bold text-text-primary">{t("videoInvite.button")}</h2>
          <button type="button" onClick={onClose} aria-label="×" className="flex h-9 w-9 items-center justify-center rounded-full text-text-secondary hover:bg-surface-hover">
            <X size={18} />
          </button>
        </div>
        <InvitationManager roomId={roomId} />
      </div>
    </div>,
    document.body,
  );
}
