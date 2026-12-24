"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, CheckCircle2 } from "lucide-react";

import Button from "@/components/ui/button";
import Input from "@/components/ui/input";
import { useTranslation } from "@/lib/i18n/use-translation";

import { deletionKeys, getDeletionStatus, requestOwnDeletion } from "../services/account-deletion-service";

/** Settings: "Akkauntni o‘chirish" (Google Play data-deletion requirement). Two steps: the button, then a confirmation with the password (not
 * for Telegram accounts, which have none) and a checkbox. The request deletes nothing at once; the team processes it (docs: account deletion). */
export default function DeleteAccountCard() {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const status = useQuery({ queryKey: deletionKeys.status, queryFn: getDeletionStatus, staleTime: 30_000, retry: false });
  const [open, setOpen] = useState(false);
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");
  const [sure, setSure] = useState(false);
  const send = useMutation({
    mutationFn: () => requestOwnDeletion({ confirm: sure, password: password || undefined, message: message.trim() || undefined }),
    onSuccess: () => { setOpen(false); setPassword(""); void qc.invalidateQueries({ queryKey: deletionKeys.status }); },
  });
  const code = (send.error as { response?: { status?: number } } | null)?.response?.status;
  const needsPassword = status.data?.needs_password ?? true;

  return (
    <section data-testid="settings-delete-account" className="rounded-card bg-surface-card p-7 shadow-[var(--shadow-md)] ring-1 ring-surface-border">
      <h2 className="flex items-center gap-2 text-lg font-bold text-text-primary"><AlertTriangle size={18} className="text-danger" />{t("account.cardTitle")}</h2>
      {status.data?.pending ? (
        <p className="mt-3 flex items-start gap-2 text-sm text-text-secondary" data-testid="delete-account-pending"><CheckCircle2 size={16} className="mt-0.5 shrink-0 text-success" />{t("account.cardPending")}</p>
      ) : !open ? (
        <>
          <p className="mt-3 text-sm text-text-secondary">{t("account.cardText")}</p>
          <button type="button" onClick={() => setOpen(true)} data-testid="delete-account-open"
                  className="mt-4 inline-flex min-h-11 items-center rounded-button border border-danger/40 px-5 text-sm font-semibold text-danger hover:bg-danger/10">
            {t("account.cardCta")}
          </button>
        </>
      ) : (
        <div className="mt-3 space-y-3" data-testid="delete-account-form">
          <p className="text-sm font-semibold text-text-primary">{t("account.confirmTitle")}</p>
          <p className="text-sm text-text-secondary">{t("account.confirmText")}</p>
          {needsPassword && (
            <Input type="password" autoComplete="current-password" placeholder={t("account.password")} aria-label={t("account.password")} value={password} onChange={(e) => setPassword(e.target.value)} data-testid="delete-account-password" />
          )}
          <Input placeholder={t("account.reason")} aria-label={t("account.reason")} value={message} maxLength={1000} onChange={(e) => setMessage(e.target.value)} data-testid="delete-account-reason" />
          <label className="flex min-h-11 items-center gap-2 text-sm text-text-primary">
            <input type="checkbox" checked={sure} onChange={(e) => setSure(e.target.checked)} data-testid="delete-account-check" className="size-5" />
            {t("account.confirmCheck")}
          </label>
          {send.isError && <p role="alert" className="text-sm text-danger" data-testid="delete-account-error">{code === 403 ? t("account.errPassword") : code === 429 ? t("account.errRate") : t("account.errGeneric")}</p>}
          <div className="flex flex-wrap gap-2">
            <Button variant="danger" onClick={() => send.mutate()} disabled={!sure || (needsPassword && !password) || send.isPending} data-testid="delete-account-send">{t("account.send")}</Button>
            <Button variant="secondary" onClick={() => { setOpen(false); send.reset(); }} data-testid="delete-account-cancel">{t("account.cancel")}</Button>
          </div>
        </div>
      )}
    </section>
  );
}
