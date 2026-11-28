"use client";

/* eslint-disable @next/next/no-img-element -- course / banner images are our own files in /uploads */
import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus } from "lucide-react";

import { AdminButton, AdminCard, AdminInput, AdminPageHeader, AdminSelect } from "@/components/admin/admin-ui";
import { formatPrice, useErrorText } from "@/features/teacher-market/components/ui";
import { resolveMediaUrl } from "@/lib/media";

import { SALE_LABEL } from "../labels";
import { adminAnnouncements, adminLink, adminList } from "../services/online-service";
import { SALE_STATUSES, type AdminAnnouncement, type AdminCourse, type AdminCourseInput, type SaleStatus } from "../types";
import AdminCourseForm from "./admin-course-form";

const muted = "text-[var(--admin-text-secondary)]";

/** One existing Werbung-Banner announcement: linked to a course (it opens that course while on sale), or linkable / convertible. */
function AnnouncementRow({ ad, courses, onCreate }: { ad: AdminAnnouncement; courses: AdminCourse[]; onCreate: (preset: AdminCourseInput) => void }) {
  const errorText = useErrorText();
  const qc = useQueryClient();
  const [courseId, setCourseId] = useState("");
  const link = useMutation({
    mutationFn: (on: boolean) => adminLink(ad.course?.id ?? courseId, ad.id, on),
    onSuccess: (rows) => { qc.setQueryData(["admin-online-announcements"], rows); void qc.invalidateQueries({ queryKey: ["admin-online-courses"] }); },
  });
  const img = resolveMediaUrl(ad.image_url);
  return (
    <li className="flex flex-wrap items-center gap-3 border-t border-[var(--admin-border)] py-3" data-testid="admin-announcement">
      {img ? <img src={img} alt="" className="h-12 w-20 rounded-md object-cover" /> : <span className="h-12 w-20 rounded-md bg-[var(--admin-hover)]" />}
      <div className="min-w-0 flex-1">
        <p className="break-words font-semibold text-[var(--admin-text-primary)]">{ad.title}</p>
        <p className={`text-xs ${muted}`}>{ad.current ? "Banner wird gerade angezeigt" : ad.is_active ? "Aktiv, außerhalb des Zeitraums" : "Inaktiv"}
          {ad.course ? ` · Kurs: ${ad.course.title} (${SALE_LABEL[ad.course.sale_status]})` : " · nicht verknüpft"}</p>
        {link.isError && <p className="text-xs text-[var(--admin-danger)]" role="alert">{errorText(link.error)}</p>}
      </div>
      {ad.course ? (
        <>
          <Link href={`/admin/online-kurse/${ad.course.id}`} className="text-sm font-semibold text-[var(--admin-primary)]">Kurs öffnen</Link>
          <AdminButton type="button" size="sm" variant="secondary" disabled={link.isPending} onClick={() => link.mutate(false)} data-testid="announcement-unlink">Verknüpfung lösen</AdminButton>
        </>
      ) : (
        <>
          <div className="w-52">
            <AdminSelect value={courseId} onChange={(e) => setCourseId(e.target.value)} aria-label="Kurs wählen" data-testid="announcement-course">
              <option value="">Kurs wählen…</option>
              {courses.filter((c) => c.sale_status !== "ARCHIVED").map((c) => <option key={c.id} value={c.id}>{c.title} ({c.level})</option>)}
            </AdminSelect>
          </div>
          <AdminButton type="button" size="sm" variant="secondary" disabled={!courseId || link.isPending} onClick={() => link.mutate(true)} data-testid="announcement-link">Verknüpfen</AdminButton>
          <AdminButton type="button" size="sm" onClick={() => onCreate({ title: ad.title, description: ad.description ?? "", advertisement_id: ad.id })}
                       data-testid="announcement-create">Kurs daraus anlegen</AdminButton>
        </>
      )}
    </li>
  );
}

export default function AdminOnlineCourses() {
  const router = useRouter();
  const errorText = useErrorText();
  const qc = useQueryClient();
  const [status, setStatus] = useState<SaleStatus | "">("");
  const [q, setQ] = useState("");
  const [creating, setCreating] = useState<AdminCourseInput | null>(null);
  const all = useQuery({ queryKey: ["admin-online-courses"], queryFn: () => adminList() });
  const ads = useQuery({ queryKey: ["admin-online-announcements"], queryFn: adminAnnouncements });
  const rows = (all.data ?? []).filter((c) => (!status || c.sale_status === status) && c.title.toLowerCase().includes(q.trim().toLowerCase()));

  return (
    <div data-testid="admin-online-courses">
      <AdminPageHeader title="Online Kurslar" description="Online-Kurse mit Lehrkraft: anlegen, verkaufen, Teilnehmer und Zahlungen. Zahlungen werden unter VIZU Pay / Zahlungen bestätigt."
        action={<AdminButton type="button" onClick={() => setCreating({})} data-testid="admin-course-new"><Plus size={16} /> Neuer Kurs</AdminButton>} />

      {creating && (
        <AdminCard className="mb-6">
          <div className="mb-4 flex items-center justify-between gap-3">
            <h2 className="text-lg font-bold text-[var(--admin-text-primary)]">{creating.advertisement_id ? "Kurs aus Ankündigung anlegen" : "Neuer Online-Kurs"}</h2>
            <AdminButton type="button" size="sm" variant="ghost" onClick={() => setCreating(null)}>Schließen</AdminButton>
          </div>
          <AdminCourseForm key={creating.advertisement_id ?? "new"} course={null} preset={creating} onSaved={(c) => {
            void qc.invalidateQueries({ queryKey: ["admin-online-courses"] });
            router.push(`/admin/online-kurse/${c.id}`);
          }} />
        </AdminCard>
      )}

      <div className="mb-4 flex flex-wrap items-center gap-2">
        {(["", ...SALE_STATUSES] as const).map((s) => (
          <AdminButton key={s || "all"} type="button" size="sm" variant={status === s ? "primary" : "secondary"} onClick={() => setStatus(s)} data-testid={`sale-filter-${s || "ALL"}`}>
            {s ? SALE_LABEL[s] : "Alle"} ({s ? all.data?.filter((c) => c.sale_status === s).length ?? 0 : all.data?.length ?? 0})
          </AdminButton>
        ))}
        <div className="w-full sm:w-64"><AdminInput placeholder="Kurs suchen…" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Kurs suchen" /></div>
      </div>

      <AdminCard className="mb-6 overflow-x-auto">
        {all.isLoading ? <p className={muted}>Lädt…</p> : all.isError ? <p className="text-[var(--admin-danger)]" role="alert">{errorText(all.error)}</p>
          : !rows.length ? <p className={muted}>Keine Kurse.</p> : (
            <table className="w-full min-w-[760px] text-left text-sm">
              <thead className={`text-xs uppercase ${muted}`}><tr>
                <th className="py-2 pr-3">Kurs</th><th className="py-2 pr-3">Lehrkraft</th><th className="py-2 pr-3">Preis</th>
                <th className="py-2 pr-3">Teilnehmer</th><th className="py-2 pr-3">Umsatz</th><th className="py-2">Status</th>
              </tr></thead>
              <tbody>
                {rows.map((c) => (
                  <tr key={c.id} className="border-t border-[var(--admin-border)]" data-testid="admin-course-row">
                    <td className="py-2.5 pr-3"><Link href={`/admin/online-kurse/${c.id}`} className="font-semibold text-[var(--admin-primary)]">{c.title}</Link>
                      <span className={`block text-xs ${muted}`}>{c.level}{c.lesson_count ? ` · ${c.lesson_count} Lektionen` : ""}{c.duration_weeks ? ` · ${c.duration_weeks} Wochen` : ""}
                        {c.announcement_count ? ` · ${c.announcement_count} Ankündigung` : ""}</span></td>
                    <td className="py-2.5 pr-3 text-[var(--admin-text-primary)]">{c.teacher.name}</td>
                    <td className="py-2.5 pr-3 text-[var(--admin-text-primary)]">{c.course_type === "PAID" ? `${formatPrice(c.price)} so'm` : c.course_type === "FREE" ? "kostenlos" : "—"}</td>
                    <td className="py-2.5 pr-3 text-[var(--admin-text-primary)]">{c.enrolled} / {c.max_students}</td>
                    <td className="py-2.5 pr-3 text-[var(--admin-text-primary)]">{formatPrice(c.revenue)} so&apos;m</td>
                    <td className="py-2.5 text-[var(--admin-text-primary)]" data-testid="admin-course-status">{SALE_LABEL[c.sale_status]}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
      </AdminCard>

      <AdminCard>
        <h2 className="text-lg font-bold text-[var(--admin-text-primary)]">Kurs-Ankündigungen (Werbung-Banner)</h2>
        <p className={`mb-2 text-sm ${muted}`}>Bestehende Banner bleiben unverändert (bearbeiten unter Marketing → Werbung-Banner). Ein verknüpftes Banner öffnet den Kurs, solange er im Verkauf ist.</p>
        {ads.isLoading ? <p className={muted}>Lädt…</p> : ads.isError ? <p className="text-[var(--admin-danger)]" role="alert">{errorText(ads.error)}</p>
          : !ads.data?.length ? <p className={muted}>Keine Ankündigungen.</p>
            : <ul>{ads.data.map((ad) => <AnnouncementRow key={ad.id} ad={ad} courses={all.data ?? []} onCreate={(preset) => { setCreating(preset); window.scrollTo({ top: 0, behavior: "smooth" }); }} />)}</ul>}
      </AdminCard>
    </div>
  );
}
