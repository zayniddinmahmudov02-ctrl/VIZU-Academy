"use client";

import { useState } from "react";

import { AdminButton, AdminLabel, AdminSelect, AdminTextarea } from "@/components/admin/admin-ui";
import FormDialog from "@/components/admin/form-dialog";
import type { AdminOrderItem } from "@/features/admin/types/vizu-pay.types";
import { tx } from "@/lib/i18n/tx";

const REASON_PRESETS = [
  "Beleg ist unklar",
  "Zahlungsbetrag ist falsch",
  "Falsche Karte",
  "Doppelte Zahlung",
  "Ungültiger Beleg",
  "Zahlung konnte nicht verifiziert werden",
  "Andere",
] as const;

interface Props {
  order: AdminOrderItem | null;
  onClose: () => void;
  onConfirm: (reason: string) => void;
  isPending: boolean;
}

export default function RejectDialog({ order, onClose, onConfirm, isPending }: Props) {
  const [preset, setPreset] = useState<string>(REASON_PRESETS[0]);
  const [customReason, setCustomReason] = useState("");

  const approved = order?.status === "APPROVED";
  // an already approved payment always needs a written reason (min. 3 characters, the backend checks it too)
  const reason = approved || preset === "Andere" ? customReason.trim() : preset;
  const valid = approved ? reason.length >= 3 : !!reason;
  const buyerName = order ? [order.user_first_name, order.user_last_name].filter(Boolean).join(" ") || order.user_username : "";

  function handleClose(open: boolean) {
    if (!open) {
      setPreset(REASON_PRESETS[0]);
      setCustomReason("");
      onClose();
    }
  }

  return (
    <FormDialog
      open={!!order}
      onOpenChange={handleClose}
      title={approved ? tx("Genehmigte Zahlung ablehnen — {0}", buyerName) : tx("Zahlung ablehnen — {0}", buyerName)}
      footer={
        <>
          <AdminButton variant="ghost" onClick={() => handleClose(false)}>
            {tx("Abbrechen")}
          </AdminButton>
          <AdminButton variant="danger" onClick={() => onConfirm(reason)} disabled={!valid || isPending} data-testid="reject-confirm">
            {isPending ? tx("Wird abgelehnt...") : approved ? tx("Rad etish") : tx("Ablehnen")}
          </AdminButton>
        </>
      }
    >
      <div className="space-y-4">
        {approved && order && (
          <div className="space-y-3" data-testid="reject-approved-info">
            <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-sm text-[var(--admin-text-secondary)]">
              <dt>{tx("Zahlungs-ID")}</dt>
              <dd className="break-all text-[var(--admin-text-primary)]" data-testid="reject-order-id">{order.id}</dd>
              <dt>{tx("Student")}</dt>
              <dd className="text-[var(--admin-text-primary)]">{buyerName} · {order.user_email}</dd>
              <dt>{tx("Produkt")}</dt>
              <dd className="text-[var(--admin-text-primary)]">{order.plan_label}</dd>
              <dt>{tx("Betrag")}</dt>
              <dd className="text-[var(--admin-text-primary)]">{order.final_amount.toLocaleString()} {order.currency}</dd>
            </dl>
            <p className="rounded-lg bg-[var(--admin-warning)]/10 px-3 py-2 text-xs font-semibold text-[var(--admin-warning)]" data-testid="reject-approved-warning">
              {tx("Diese Zahlung wurde bereits genehmigt. Beim Ablehnen wird nur der Zugang zu diesem Produkt beendet (Lernfortschritt bleibt erhalten), bezahlte VIZU Coins gehen über das Wallet-Ledger zurück. Es wird keine Rückzahlung bei Bank oder Zahlungsanbieter ausgelöst.")}
            </p>
          </div>
        )}

        {!approved && (
          <div>
            <AdminLabel>{tx("Ablehnungsgrund")}</AdminLabel>
            <AdminSelect value={preset} onChange={(e) => setPreset(e.target.value)}>
              {REASON_PRESETS.map((r) => (
                <option key={r} value={r}>
                  {tx(r)}
                </option>
              ))}
            </AdminSelect>
          </div>
        )}

        {(approved || preset === "Andere") && (
          <div>
            <AdminLabel>{tx("Grund (erforderlich)")}</AdminLabel>
            <AdminTextarea
              rows={3}
              value={customReason}
              onChange={(e) => setCustomReason(e.target.value)}
              placeholder={tx("Grund beschreiben...")}
              data-testid="reject-reason"
            />
          </div>
        )}
      </div>
    </FormDialog>
  );
}
