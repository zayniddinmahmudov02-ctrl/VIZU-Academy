"use client";

/* eslint-disable @next/next/no-img-element -- course images are our own files in /uploads */
import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft } from "lucide-react";

import { AdminButton, AdminCard, AdminCheckbox, AdminInput, AdminPageHeader } from "@/components/admin/admin-ui";
import RatioCropper from "@/features/teacher-market/components/ratio-cropper";
import { formatDateTime, formatPrice, useErrorText } from "@/features/teacher-market/components/ui";
import { useTranslation } from "@/lib/i18n/use-translation";
import { resolveMediaUrl } from "@/lib/media";

import { ENROLLMENT_LABEL, PAYMENT_LABEL, SALE_LABEL } from "../labels";
import { adminAction, adminAssign, adminCancelEnrollment, adminDelete, adminImage, adminStudents } from "../services/online-service";
import type { AdminStudentRow, AdminStudents } from "../types";
import AdminCourseForm from "./admin-course-form";
import MaterialsManager from "./materials-manager";
import { tx } from "@/lib/i18n/tx";

const muted = "text-[var(--admin-text-secondary)]";
const primary = "text-[var(--admin-text-primary)]";
const TABS = [
  ["students", () => tx("Teilnehmer & Zahlungen")],
  ["edit", () => tx("Kurs bearbeiten")],
  ["materials", () => tx("Materialien")],
] as const;

function Students({ data, onChange }: { data: AdminStudents; onChange: (d: AdminStudents) => void }) {
  const { language } = useTranslation();
  const errorText = useErrorText();
  const [login, setLogin] = useState("");
  const [reason, setReason] = useState("");
  const [ending, setEnding] = useState<AdminStudentRow | null>(null);
  const [endReason, setEndReason] = useState("");
  const [confirmPaid, setConfirmPaid] = useState(false);
  const assign = useMutation({ mutationFn: () => adminAssign(data.course.id, login, reason),
                               onSuccess: (d) => { setLogin(""); setReason(""); onChange(d); } });
  const cancel = useMutation({ mutationFn: () => adminCancelEnrollment(ending!.id, endReason, confirmPaid),
                               onSuccess: (d) => { setEnding(null); onChange(d); } });
  const paidRow = ending?.payment.status === "APPROVED" && ending.payment.amount > 0;

  return (
    <div className="space-y-4">
      <p className={`text-sm ${muted}`} data-testid="students-summary">{tx("Aktiv: {0} · Zahlung offen: {1} · Einträge: {2} · Bezahlt: {3} so'm", data.summary.active, data.summary.pending, data.summary.total, formatPrice(data.summary.paid_amount))}</p>
      <AdminCard className="overflow-x-auto">
        {!data.items.length ? <p className={muted}>{tx("Noch keine Anmeldungen.")}</p> : (
          <table className="w-full min-w-[880px] text-left text-sm" data-testid="admin-students">
            <thead className={`text-xs uppercase ${muted}`}><tr>
              <th className="py-2 pr-3">{tx("Vorname")}</th><th className="py-2 pr-3">{tx("Nachname")}</th><th className="py-2 pr-3">{tx("Zahlungsstatus")}</th>
              <th className="py-2 pr-3">{tx("Betrag")}</th><th className="py-2 pr-3">{tx("Zahlungsdatum")}</th><th className="py-2 pr-3">{tx("Angemeldet am")}</th>
              <th className="py-2 pr-3">{tx("Zugang")}</th><th className="py-2" />
            </tr></thead>
            <tbody>
              {data.items.map((r) => (
                <tr key={r.id} className={`border-t border-[var(--admin-border)] ${primary}`} data-testid="admin-student-row">
                  <td className="py-2.5 pr-3">{r.student.first_name || r.student.username}</td>
                  <td className="py-2.5 pr-3">{r.student.last_name || "—"}</td>
                  <td className="py-2.5 pr-3" data-testid="admin-student-payment">{PAYMENT_LABEL[r.payment.status] ?? r.payment.status}</td>
                  <td className="py-2.5 pr-3">{formatPrice(r.payment.amount)}</td>
                  <td className="py-2.5 pr-3">{formatDateTime(r.payment.date, language)}</td>
                  <td className="py-2.5 pr-3">{formatDateTime(r.enrolled_at, language)}</td>
                  <td className="py-2.5 pr-3" data-testid="admin-student-access">{r.access ? tx("Ja") : tx("Nein")} · {ENROLLMENT_LABEL[r.status]}</td>
                  <td className="py-2.5">
                    {r.access && <AdminButton type="button" size="sm" variant="secondary" data-testid="admin-student-end"
                      onClick={() => { setEnding(r); setEndReason(""); setConfirmPaid(false); cancel.reset(); }}>{tx("Zugang beenden")}</AdminButton>}
                    {r.status === "PENDING_PAYMENT" && <Link href="/admin/payments" className="text-sm font-semibold text-[var(--admin-primary)]">{tx("Zahlung prüfen")}</Link>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </AdminCard>

      {ending && (
        <AdminCard>
          <form className="space-y-3" onSubmit={(e) => { e.preventDefault(); cancel.mutate(); }} data-testid="end-form">
            <p className={`font-semibold ${primary}`}>{tx("Zugang beenden: {0}", ending.student.name)}</p>
            <AdminInput placeholder={tx("Grund (wird dem Schüler mitgeteilt und protokolliert)")} value={endReason} onChange={(e) => setEndReason(e.target.value)}
                        required minLength={3} maxLength={500} aria-label={tx("Grund")} data-testid="end-reason" />
            {paidRow && (
              <label className={`flex items-center gap-2 text-sm ${primary}`}>
                <AdminCheckbox checked={confirmPaid} onCheckedChange={setConfirmPaid} aria-label={tx("Bezahlte Anmeldung beenden")} />
                {tx("Bezahlt ({0} so'm): Zugang trotzdem beenden. Die Zahlung bleibt in der Historie; eine Erstattung erfolgt unter Zahlungen.", formatPrice(ending.payment.amount))}
              </label>
            )}
            {cancel.isError && <p className="text-sm text-[var(--admin-danger)]" role="alert">{errorText(cancel.error)}</p>}
            <div className="flex gap-2">
              <AdminButton type="submit" variant="danger" disabled={cancel.isPending || (paidRow && !confirmPaid)} data-testid="end-confirm">{tx("Zugang beenden")}</AdminButton>
              <AdminButton type="button" variant="ghost" onClick={() => setEnding(null)}>{tx("Abbrechen")}</AdminButton>
            </div>
          </form>
        </AdminCard>
      )}

      <AdminCard>
        <form className="space-y-3" onSubmit={(e) => { e.preventDefault(); assign.mutate(); }} data-testid="assign-form">
          <p className={`font-semibold ${primary}`}>{tx("Schüler manuell einschreiben (ohne Zahlung, wird protokolliert)")}</p>
          <div className="grid gap-3 sm:grid-cols-2">
            <AdminInput placeholder={tx("E-Mail, Benutzername oder Telefon")} value={login} onChange={(e) => setLogin(e.target.value)} required maxLength={255}
                        aria-label={tx("Schüler")} data-testid="assign-login" />
            <AdminInput placeholder={tx("Grund")} value={reason} onChange={(e) => setReason(e.target.value)} required minLength={3} maxLength={500} aria-label={tx("Grund der Einschreibung")} data-testid="assign-reason" />
          </div>
          {assign.isError && <p className="text-sm text-[var(--admin-danger)]" role="alert">{errorText(assign.error)}</p>}
          <AdminButton type="submit" disabled={assign.isPending} data-testid="assign-submit">{tx("Einschreiben")}</AdminButton>
        </form>
      </AdminCard>
    </div>
  );
}

export default function AdminOnlineCourse({ courseId }: { courseId: string }) {
  const router = useRouter();
  const errorText = useErrorText();
  const qc = useQueryClient();
  const key = ["admin-online-course", courseId];
  const q = useQuery({ queryKey: key, queryFn: () => adminStudents(courseId), retry: false });
  const [tab, setTab] = useState<(typeof TABS)[number][0]>("students");
  const [saved, setSaved] = useState("");
  const refresh = () => {
    for (const queryKey of [key, ["admin-online-courses"], ["admin-online-announcements"]]) void qc.invalidateQueries({ queryKey });
  };
  const action = useMutation({ mutationFn: (a: "publish" | "close" | "archive") => adminAction(courseId, a), onSuccess: refresh });
  const remove = useMutation({ mutationFn: () => adminDelete(courseId),
                               onSuccess: () => { void qc.invalidateQueries({ queryKey: ["admin-online-courses"] }); router.push("/admin/online-kurse"); } });
  const image = useMutation({ mutationFn: ({ file, crop }: { file: File; crop: { x: number; y: number; w: number } }) => adminImage(courseId, file, crop),
                              onSuccess: refresh });
  const back = <Link href="/admin/online-kurse" className={`mb-4 inline-flex items-center gap-2 text-sm font-semibold ${muted}`}><ArrowLeft size={16} />{" "}{tx("Online Kurslar")}</Link>;
  if (q.isLoading) return <div>{back}<p className={muted}>{tx("Lädt…")}</p></div>;
  if (!q.data) return <div>{back}<p className="text-[var(--admin-danger)]" role="alert">{errorText(q.error)}</p></div>;
  const c = q.data.course;
  const img = resolveMediaUrl(c.image_url);
  const failed = action.error ?? remove.error;
  const busy = action.isPending || remove.isPending;

  return (
    <div data-testid="admin-online-course">
      {back}
      <AdminPageHeader title={c.title} description={tx("{0} · {1} · {2} · {3}/{4} Plätze", c.level, c.teacher.name, c.course_type === "PAID" ? tx("{0} so'm", formatPrice(c.price)) : c.course_type === "FREE" ? tx("kostenlos") : tx("ohne Preis"), c.enrolled, c.max_students)}
        action={
          <div className="flex flex-wrap items-center gap-2">
            <span className={`rounded-full px-3 py-1 text-xs font-bold ring-1 ring-[var(--admin-border-strong)] ${primary}`} data-testid="course-sale-status">{SALE_LABEL[c.sale_status]}</span>
            {c.sale_status !== "PUBLISHED" && <AdminButton type="button" disabled={busy} onClick={() => action.mutate("publish")} data-testid="course-publish">{tx("Veröffentlichen")}</AdminButton>}
            {c.sale_status === "PUBLISHED" && <AdminButton type="button" variant="secondary" disabled={busy} onClick={() => action.mutate("close")} data-testid="course-close">{tx("Verkauf schließen")}</AdminButton>}
            {c.sale_status !== "ARCHIVED" && <AdminButton type="button" variant="secondary" disabled={busy} data-testid="course-archive"
              onClick={() => { if (window.confirm(tx("Kurs archivieren? Er ist dann nicht mehr sichtbar; angemeldete Schüler behalten den Zugang."))) action.mutate("archive"); }}>{tx("Archivieren")}</AdminButton>}
            <AdminButton type="button" variant="danger" disabled={busy} data-testid="course-delete"
              onClick={() => { if (window.confirm(tx("Kurs endgültig löschen? Nur möglich ohne Anmeldungen und Zahlungen."))) remove.mutate(); }}>{tx("Löschen")}</AdminButton>
          </div>
        } />
      {failed ? <p className="mb-4 text-sm text-[var(--admin-danger)]" role="alert" data-testid="course-action-error">{errorText(failed)}</p> : null}
      {!c.teacher_listed && <p className={`mb-4 text-sm ${muted}`}>{tx("Hinweis: Das Profil der Lehrkraft ist ausgeblendet oder deaktiviert — Schüler sehen den Kurs nicht.")}</p>}

      <div className="mb-4 flex flex-wrap gap-2" role="tablist">
        {TABS.map(([id, label]) => <AdminButton key={id} type="button" role="tab" aria-selected={tab === id} size="sm" variant={tab === id ? "primary" : "secondary"}
          onClick={() => setTab(id)} data-testid={`course-tab-${id}`}>{label()}</AdminButton>)}
      </div>

      {tab === "students" && <Students data={q.data} onChange={(d) => { qc.setQueryData(key, d); void qc.invalidateQueries({ queryKey: ["admin-online-courses"] }); }} />}
      {tab === "edit" && (
        <div className="space-y-4">
          <AdminCard>
            {saved && <p className={`mb-3 text-sm ${muted}`} role="status" data-testid="course-saved">{saved}</p>}
            <AdminCourseForm key={c.updated_at} course={c} onSaved={() => { setSaved(tx("Gespeichert.")); refresh(); }} />
          </AdminCard>
          <AdminCard>
            <p className={`mb-2 font-semibold ${primary}`}>{tx("Kursbild (16:9)")}</p>
            {img && <img src={img} alt="" className="mb-3 aspect-video w-full max-w-md rounded-xl object-cover" data-testid="course-image-preview" />}
            <RatioCropper ratio={16 / 9} busy={image.isPending} onSave={(file, crop) => image.mutate({ file, crop })} testId="course-image" />
            {image.isError && <p className="text-sm text-[var(--admin-danger)]" role="alert">{errorText(image.error)}</p>}
          </AdminCard>
        </div>
      )}
      {tab === "materials" && <AdminCard><MaterialsManager courseId={courseId} scope="admin" /></AdminCard>}
    </div>
  );
}
