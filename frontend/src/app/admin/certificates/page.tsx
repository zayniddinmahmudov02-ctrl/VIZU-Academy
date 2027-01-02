"use client";

import { Suspense, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { Plus } from "lucide-react";

import {
  AdminButton,
  AdminCheckbox,
  AdminInput,
  AdminLabel,
  AdminPageHeader,
  AdminSelect,
} from "@/components/admin/admin-ui";
import FormDialog from "@/components/admin/form-dialog";
import ZertifikateClient from "@/features/admin/components/certificates/zertifikate-client";
import { useCrudMutations } from "@/features/admin/hooks/use-crud";
import { certificatesApi } from "@/features/admin/services/certificates-service";
import type { CertificateSource } from "@/features/admin/types/certificate.types";
import { tx } from "@/lib/i18n/tx";

const SOURCE_OPTIONS: { value: CertificateSource; label: string }[] = [
  { value: "COURSE", get label() { return tx("Kursabschluss"); } },
  { value: "VORBEREITUNG", get label() { return tx("Vorbereitung"); } },
  { value: "VIZU_MULTILEVEL", get label() { return tx("Stufe Bestimmung"); } },
];

const EMPTY_FORM = {
  user_id: "",
  course_id: "",
  source: "COURSE" as CertificateSource,
  level: "",
  score: 0,
  lesen_score: 0,
  hoeren_score: 0,
  schreiben_score: 0,
  sprechen_score: 0,
  is_valid: true,
};

/** Admin -> Zertifikate: every student's certificates (course certificates +
 * VIZU-Multilevel) with filters, pagination and PDF; manual issuing below. */
export default function CertificatesPage() {
  const queryClient = useQueryClient();
  const [dialogOpen, setDialogOpen] = useState(false);
  const [form, setForm] = useState(EMPTY_FORM);
  const [error, setError] = useState<string | null>(null);

  const { create } = useCrudMutations("certificates", certificatesApi);

  async function handleSubmit() {
    setError(null);
    try {
      await create.mutateAsync({
        ...form,
        course_id: form.source === "COURSE" ? form.course_id : null,
      });
      setDialogOpen(false);
      setForm(EMPTY_FORM);
      await queryClient.invalidateQueries({ queryKey: ["admin-zertifikate"] });
    } catch {
      setError(tx("Zertifikat konnte nicht ausgestellt werden. Prüfe, ob Nutzer- und Kurs-ID korrekt sind."));
    }
  }

  return (
    <div>
      <AdminPageHeader
        title={tx("Zertifikate")}
        description={tx("Alle Zertifikate der Lernenden — Kursabschluss und Stufe Bestimmung — nach Niveau, Typ, Status und Datum.")}
        action={
          <AdminButton onClick={() => setDialogOpen(true)}>
            <Plus size={16} />
            {tx("Zertifikat ausstellen")}
          </AdminButton>
        }
      />

      <Suspense fallback={<p className="py-10 text-center text-sm text-[var(--admin-text-muted)]">{tx("Lädt …")}</p>}>
        <ZertifikateClient />
      </Suspense>

      <FormDialog
        open={dialogOpen}
        onOpenChange={setDialogOpen}
        title={tx("Zertifikat manuell ausstellen")}
        description={tx("Zertifikatsnummer und Verifizierungscode werden automatisch generiert.")}
        size="lg"
        footer={
          <>
            <AdminButton variant="ghost" onClick={() => setDialogOpen(false)}>
              {tx("Abbrechen")}
            </AdminButton>
            <AdminButton
              onClick={handleSubmit}
              disabled={
                create.isPending ||
                !form.user_id ||
                !form.level ||
                (form.source === "COURSE" && !form.course_id)
              }
            >
              {create.isPending ? tx("Wird ausgestellt...") : tx("Ausstellen")}
            </AdminButton>
          </>
        }
      >
        <div className="space-y-4">
          {error && <p className="text-sm text-[var(--admin-danger)]">{error}</p>}

          <div className="grid grid-cols-2 gap-3">
            <div>
              <AdminLabel>{tx("Nutzer-ID")}</AdminLabel>
              <AdminInput
                value={form.user_id}
                onChange={(e) => setForm({ ...form, user_id: e.target.value })}
                placeholder={tx("UUID des Nutzers")}
              />
            </div>
            <div>
              <AdminLabel>{tx("Quelle")}</AdminLabel>
              <AdminSelect
                value={form.source}
                onChange={(e) => setForm({ ...form, source: e.target.value as CertificateSource })}
              >
                {SOURCE_OPTIONS.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </AdminSelect>
            </div>
          </div>

          {form.source === "COURSE" && (
            <div>
              <AdminLabel>{tx("Kurs-ID")}</AdminLabel>
              <AdminInput
                value={form.course_id}
                onChange={(e) => setForm({ ...form, course_id: e.target.value })}
                placeholder={tx("UUID des Kurses")}
              />
            </div>
          )}

          <div>
            <AdminLabel>{tx("Level")}</AdminLabel>
            <AdminInput
              value={form.level}
              onChange={(e) => setForm({ ...form, level: e.target.value })}
              placeholder="B1"
            />
          </div>

          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            <div>
              <AdminLabel>{tx("Gesamt %")}</AdminLabel>
              <AdminInput
                type="number"
                value={form.score}
                onChange={(e) => setForm({ ...form, score: Number(e.target.value) })}
              />
            </div>
            <div>
              <AdminLabel>{tx("Lesen")}</AdminLabel>
              <AdminInput
                type="number"
                value={form.lesen_score}
                onChange={(e) => setForm({ ...form, lesen_score: Number(e.target.value) })}
              />
            </div>
            <div>
              <AdminLabel>{tx("Hören")}</AdminLabel>
              <AdminInput
                type="number"
                value={form.hoeren_score}
                onChange={(e) => setForm({ ...form, hoeren_score: Number(e.target.value) })}
              />
            </div>
            <div>
              <AdminLabel>{tx("Schreiben")}</AdminLabel>
              <AdminInput
                type="number"
                value={form.schreiben_score}
                onChange={(e) => setForm({ ...form, schreiben_score: Number(e.target.value) })}
              />
            </div>
          </div>

          <label className="flex cursor-pointer items-center gap-2.5">
            <AdminCheckbox
              checked={form.is_valid}
              onCheckedChange={(checked) => setForm({ ...form, is_valid: checked })}
            />
            <span className="text-sm text-[var(--admin-text-secondary)]">{tx("Gültig")}</span>
          </label>
        </div>
      </FormDialog>
    </div>
  );
}
