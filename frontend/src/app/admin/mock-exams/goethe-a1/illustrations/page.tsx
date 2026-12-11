"use client";

import { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { AdminButton, AdminCard, AdminInput, AdminPageHeader } from "@/components/admin/admin-ui";
import { apiErrorMessage } from "@/features/admin/services/lesson-skills-admin-service";
import {
  decideGoetheIllustration,
  fetchGoetheIllustrationBlob,
  getGoetheIllustrations,
  type GoetheIllustration,
  type IllustrationStatus,
} from "@/features/vorbereitung/services/goethe-a1-service";
import { resolveMediaUrl } from "@/lib/media";

const KEY = ["goethe-a1-illustrations"];
const STATUS_DE: Record<IllustrationStatus, string> = { PENDING: "Offen", APPROVED: "Freigegeben", REJECTED: "Abgelehnt" };
const STATUS_CLASS: Record<IllustrationStatus, string> = {
  PENDING: "text-[var(--admin-text-muted)]",
  APPROVED: "text-[var(--admin-accent)]",
  REJECTED: "text-[var(--admin-danger)]",
};
const muted = "text-xs text-[var(--admin-text-muted)]";

// The files need the staff token (private, no-store), so they are loaded as blobs.
function StaffImage({ kind, name, className, testId }: { kind: "image" | "composite"; name: string; className: string; testId: string }) {
  // the object URL lives in the query cache (a handful of small PNGs per visit; the cache drops it with the page)
  const file = useQuery({
    queryKey: ["goethe-a1-illustration-file", kind, name],
    queryFn: async () => URL.createObjectURL(await fetchGoetheIllustrationBlob(kind, name)),
    staleTime: Infinity,
  });
  if (file.isError) return <p className="text-xs text-[var(--admin-danger)]">Bild konnte nicht geladen werden.</p>;
  // eslint-disable-next-line @next/next/no-img-element
  return file.data ? <img src={file.data} alt="" className={className} data-testid={testId} /> : <div className={`${className} animate-pulse bg-[var(--admin-hover)]`} />;
}

// Admin → Vorbereitung → Goethe A1 → Illustrationen: the new pilot pictures next to the exam they would replace. A decision is only recorded;
// no Modelltest changes (a later, separately confirmed publish step is needed).
export default function GoetheIllustrationsPage() {
  const data = useQuery({ queryKey: KEY, queryFn: getGoetheIllustrations });
  const summary = data.data?.summary;

  return (
    <div className="space-y-6" data-testid="goethe-illustrations-admin">
      <AdminPageHeader
        title="Goethe A1 · neue Illustrationen (Modelltests 1–10)"
        description="Neue Originalbilder für Hören Teil 1 und die Sprechen-Teil-3-Karten. Die Bilder sind vom Besitzer freigegeben; ein Ablehnen hier verhindert die Veröffentlichung der betroffenen Seite. Eine Entscheidung speichert nur den Status: Fragen, Antworten, Audio, Punkte und die aktuellen Prüfungsbilder bleiben unverändert, bis die Veröffentlichung separat bestätigt wird."
      />
      <Link href="/admin/mock-exams/goethe-a1" className="text-sm text-[var(--admin-accent)] hover:underline">← Goethe A1 Modelltests</Link>

      {data.isError && <p className="text-sm text-[var(--admin-danger)]">{apiErrorMessage(data.error, "Illustrationen konnten nicht geladen werden.")}</p>}

      {summary && (
        <AdminCard>
          <p className="text-sm text-[var(--admin-text-primary)]" data-testid="illustration-summary">
            {summary.total} Bilder ·{summary.APPROVED} freigegeben · {summary.REJECTED} abgelehnt · {summary.PENDING} offen
          </p>
          <p className={muted} data-testid="illustration-live-unchanged">
            Prüfungsinhalt live unverändert: {data.data?.live_exam_changed ? "NEIN" : "ja"}
          </p>
        </AdminCard>
      )}

      {data.data?.composites.map((c) => (
        <AdminCard key={c.name}>
          <h2 className="mb-1 text-sm font-semibold text-[var(--admin-text-primary)]">Vollständige Ersatzseite für {c.replaces ?? c.name} ({c.covers.length} Bilder)</h2>
          {c.note && <p className={`${muted} mb-2`}>{c.note}</p>}
          <StaffImage kind="composite" name={c.name} testId="illustration-composite" className="h-auto w-full max-w-2xl rounded-xl ring-1 ring-[var(--admin-border)]" />
        </AdminCard>
      ))}

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {data.data?.items.map((item) => <IllustrationCard key={item.asset_id} item={item} />)}
      </div>
    </div>
  );
}

function IllustrationCard({ item }: { item: GoetheIllustration }) {
  const queryClient = useQueryClient();
  const [note, setNote] = useState(item.note ?? "");
  const decide = useMutation({
    mutationFn: (status: IllustrationStatus) => decideGoetheIllustration(item.asset_id, status, note.trim()),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: KEY }),
  });

  return (
    <AdminCard>
      <div className="space-y-3" data-testid={`illustration-${item.asset_id}`} data-status={item.status}>
        <StaffImage kind="image" name={item.asset_id} testId={`illustration-image-${item.asset_id}`} className="aspect-[4/3] w-full rounded-xl object-cover ring-1 ring-[var(--admin-border)]" />
        <div>
          <p className="text-sm font-semibold text-[var(--admin-text-primary)]">
            {item.kind === "sprechen_card"
              ? `Modelltest ${item.model_test_number} · Sprechen Teil ${item.teil} · Karte ${item.card} (${item.mark === "?" ? "Frage ?" : "Bitte !"})`
              : `Modelltest ${item.model_test_number} · Hören Teil ${item.teil} · Aufgabe ${item.question_no} · Bild ${item.option}`}
          </p>
          {item.kind === "hoeren_option" ? (
            <>
              <p className={muted}>{item.question_text} <span className="font-medium">{item.option}) {item.option_text}</span></p>
              <p className={muted}>Frage-ID {item.question_id}</p>
            </>
          ) : (
            <p className={muted}>{item.concept}</p>
          )}
          {item.contains_text && <p className={muted}>Enthält Text: {item.contains_text}</p>}
          <p className={`text-xs font-medium ${STATUS_CLASS[item.status]}`} data-testid={`illustration-status-${item.asset_id}`}>{STATUS_DE[item.status]}</p>
        </div>
        <a href={resolveMediaUrl(item.old_image_url) ?? "#"} target="_blank" rel="noreferrer" className="text-xs text-[var(--admin-accent)] hover:underline">
          Bisheriges Bild ansehen ({item.old_image}, {item.old_position})
        </a>
        <AdminInput value={note} maxLength={300} onChange={(e) => setNote(e.target.value)} placeholder="Notiz (optional)" aria-label={`Notiz ${item.asset_id}`} />
        <div className="flex flex-wrap gap-2">
          <AdminButton size="sm" disabled={decide.isPending || item.status === "APPROVED"} onClick={() => decide.mutate("APPROVED")} data-testid={`illustration-approve-${item.asset_id}`}>Freigeben</AdminButton>
          <AdminButton size="sm" variant="danger" disabled={decide.isPending || item.status === "REJECTED"} onClick={() => decide.mutate("REJECTED")} data-testid={`illustration-reject-${item.asset_id}`}>Ablehnen</AdminButton>
          <AdminButton size="sm" variant="ghost" disabled={decide.isPending || item.status === "PENDING"} onClick={() => decide.mutate("PENDING")} data-testid={`illustration-reset-${item.asset_id}`}>Zurücksetzen</AdminButton>
        </div>
        {decide.isError && <p className="text-xs text-[var(--admin-danger)]">{apiErrorMessage(decide.error, "Fehlgeschlagen.")}</p>}
      </div>
    </AdminCard>
  );
}
