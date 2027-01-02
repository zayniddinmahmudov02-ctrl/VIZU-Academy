"use client";

import { useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Loader2, Play, RefreshCw, Trash2, Upload } from "lucide-react";

import { AdminButton, AdminCard, AdminLabel, AdminSelect } from "@/components/admin/admin-ui";
import ConfirmDialog from "@/components/admin/confirm-dialog";
import {
  deleteVizuMultilevelHoerenAudio,
  getVizuMultilevelHoerenDiagnostics,
  importVizuMultilevelHoerenJson,
  getVizuMultilevelHoerenAudioPreviewUrl,
  listVizuMultilevelHoerenAudio,
  replaceVizuMultilevelHoerenAudio,
  uploadVizuMultilevelHoerenAudio,
} from "@/features/admin/vizu-multilevel/services/vizu-multilevel-admin-service";
import type { VizuMultilevelHoerenAudioSlot } from "@/features/admin/vizu-multilevel/types/vizu-multilevel-admin.types";
import { tx } from "@/lib/i18n/tx";

const QUERY_KEY = ["vizu-multilevel-admin-hoeren-audio"];
const AUFGABEN = [1, 2, 3, 4, 5];

function errorMessage(error: unknown): string {
  const data = (error as { response?: { data?: { message?: unknown } } }).response?.data;
  return typeof data?.message === "string" ? data.message : tx("Upload fehlgeschlagen. Bitte Datei prüfen.");
}

function formatDuration(seconds: number | null): string {
  if (seconds === null) return "—";
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
}

/** Reads the duration from the file itself (best effort — null if the
 * browser cannot decode it). */
function readDuration(file: File): Promise<number | null> {
  return new Promise((resolve) => {
    const url = URL.createObjectURL(file);
    const audio = new Audio();
    const done = (value: number | null) => {
      URL.revokeObjectURL(url);
      resolve(value);
    };
    audio.preload = "metadata";
    audio.onloadedmetadata = () => done(Number.isFinite(audio.duration) ? Math.round(audio.duration) : null);
    audio.onerror = () => done(null);
    audio.src = url;
  });
}

function AudioSlotRow({ slot }: { slot: VizuMultilevelHoerenAudioSlot }) {
  const queryClient = useQueryClient();
  const replaceInput = useRef<HTMLInputElement>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const invalidate = () => queryClient.invalidateQueries({ queryKey: QUERY_KEY });

  const previewMutation = useMutation({
    mutationFn: () => getVizuMultilevelHoerenAudioPreviewUrl(slot.audio_id!),
    onSuccess: (url) => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      setPreviewUrl(url);
    },
    onError: () => setError(tx("Vorschau konnte nicht geladen werden.")),
  });

  const replaceMutation = useMutation({
    mutationFn: async (file: File) => replaceVizuMultilevelHoerenAudio(slot.audio_id!, file, await readDuration(file)),
    onSuccess: () => {
      setError(null);
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      setPreviewUrl(null);
      invalidate();
    },
    onError: (e) => setError(errorMessage(e)),
  });

  const deleteMutation = useMutation({
    mutationFn: () => deleteVizuMultilevelHoerenAudio(slot.audio_id!),
    onSuccess: () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      setPreviewUrl(null);
      setConfirmDelete(false);
      invalidate();
    },
  });

  return (
    <AdminCard>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <p className="text-sm font-semibold text-[var(--admin-text-primary)]">{tx("Aufgabe {0}", slot.aufgabe_number)}</p>
          {slot.has_audio ? (
            <p className="mt-0.5 text-xs text-[var(--admin-text-muted)]">
              {tx("Audio: {0} · Dauer {1} · {2}{3}Speicher: geschützter Server-Speicher (kein öffentlicher Link) · wird dem Studenten von Aufgabe {4} automatisch angezeigt", <span className="font-medium text-[var(--admin-text-secondary)]">{slot.file_name}</span>, formatDuration(slot.duration_seconds), slot.content_type, <br />, slot.aufgabe_number)}
            </p>
          ) : (
            <p className="mt-0.5 text-xs text-[var(--admin-warning,#f59e0b)]">{tx("Noch kein Audio hochgeladen")}</p>
          )}
        </div>
        <span
          className={
            slot.has_audio
              ? "rounded-full bg-[var(--admin-success,#22c55e)]/15 px-2 py-0.5 text-[10px] font-semibold text-[var(--admin-success,#22c55e)]"
              : "rounded-full bg-[var(--admin-text-muted)]/15 px-2 py-0.5 text-[10px] font-semibold text-[var(--admin-text-muted)]"
          }
        >
          {slot.has_audio ? tx("Aktiv") : tx("Kein Audio vorhanden")}
        </span>
      </div>

      {slot.has_audio && (
        <div className="mt-3 space-y-3">
          <div className="flex flex-wrap gap-1.5">
            <AdminButton size="sm" variant="secondary" onClick={() => previewMutation.mutate()} disabled={previewMutation.isPending}>
              <Play size={13} />
              {previewMutation.isPending ? tx("Wird geladen...") : tx("Preview")}
            </AdminButton>
            <AdminButton size="sm" variant="secondary" onClick={() => replaceInput.current?.click()} disabled={replaceMutation.isPending}>
              <RefreshCw size={13} />
              {replaceMutation.isPending ? tx("Wird ersetzt...") : tx("Ersetzen")}
            </AdminButton>
            <AdminButton size="sm" variant="ghost" onClick={() => setConfirmDelete(true)}>
              <Trash2 size={13} />
              {tx("Löschen")}
            </AdminButton>
            <input
              ref={replaceInput}
              type="file"
              accept="audio/*"
              className="hidden"
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (file) replaceMutation.mutate(file);
                e.target.value = "";
              }}
            />
          </div>
          {previewUrl && <audio controls autoPlay src={previewUrl} className="h-9 w-full" />}
        </div>
      )}

      {error && <p className="mt-2 text-xs text-[var(--admin-danger)]">{error}</p>}

      <ConfirmDialog
        open={confirmDelete}
        onOpenChange={setConfirmDelete}
        title={tx("Audio löschen")}
        description={tx("Möchten Sie das Audio für Aufgabe {0} wirklich löschen? Die Tests bleiben erhalten.", slot.aufgabe_number)}
        onConfirm={() => deleteMutation.mutate()}
        isPending={deleteMutation.isPending}
      />
    </AdminCard>
  );
}

/** What is REALLY in the database for Hören — and a one-click repair. */
function HoerenDiagnosticsCard() {
  const queryClient = useQueryClient();
  const { data } = useQuery({ queryKey: ["vizu-multilevel-admin-hoeren-diagnostics"], queryFn: getVizuMultilevelHoerenDiagnostics });
  const repair = useMutation({
    mutationFn: importVizuMultilevelHoerenJson,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["vizu-multilevel-admin-hoeren-diagnostics"] });
      queryClient.invalidateQueries({ queryKey: ["vizu-multilevel-admin-hoeren-content"] });
      queryClient.invalidateQueries({ queryKey: QUERY_KEY });
    },
  });
  if (!data) return null;

  return (
    <AdminCard>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="text-sm font-semibold text-[var(--admin-text-primary)]">
          {tx("Aufgaben {0}/{1} · Tests {2}/{3} · Optionen {4}/{5} · Audio {6}/{7}", data.tasks, data.expected_tasks, data.questions, data.expected_questions, data.options, data.expected_options, data.audio, data.expected_tasks)}
        </p>
        {!data.complete && (
          <AdminButton size="sm" onClick={() => repair.mutate()} disabled={repair.isPending}>
            {repair.isPending ? tx("Wird importiert...") : tx("Tests jetzt importieren (hoeren.json)")}
          </AdminButton>
        )}
      </div>
      {!data.complete && (
        <p className="mt-2 text-xs text-[var(--admin-warning,#f59e0b)]">
          {tx("Hören-Inhalt unvollständig — Aufgaben ohne Tests:")}{" "}
          {data.aufgaben.filter((a) => a.questions < a.expected_questions).map((a) => a.aufgabe_number).join(", ") || "—"}{tx(". Hochgeladene Audios bleiben beim Import erhalten.")}
        </p>
      )}
    </AdminCard>
  );
}

/** VIZU-Multilevel → Hören → Audio: the admin explicitly picks the Aufgabe
 * (1-5) and uploads its audio; each Aufgabe holds exactly one audio, which
 * is stored in protected storage and streamed only to authorised users. */
export default function VizuMultilevelHoerenAudioManager() {
  const queryClient = useQueryClient();
  const fileInput = useRef<HTMLInputElement>(null);
  const [aufgabe, setAufgabe] = useState(1);
  const [file, setFile] = useState<File | null>(null);
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null);

  const { data: slots, isLoading } = useQuery({ queryKey: QUERY_KEY, queryFn: listVizuMultilevelHoerenAudio });

  const uploadMutation = useMutation({
    mutationFn: async () => uploadVizuMultilevelHoerenAudio(aufgabe, file!, await readDuration(file!)),
    onSuccess: () => {
      setMessage({ ok: true, text: tx("Audio für Aufgabe {0} wurde hochgeladen.", aufgabe) });
      setFile(null);
      if (fileInput.current) fileInput.current.value = "";
      queryClient.invalidateQueries({ queryKey: QUERY_KEY });
    },
    onError: (e) => setMessage({ ok: false, text: errorMessage(e) }),
  });

  return (
    <div className="space-y-4">
      <HoerenDiagnosticsCard />
      <AdminCard>
        <h3 className="text-sm font-semibold text-[var(--admin-text-primary)]">{tx("HÖREN AUDIO")}</h3>
        <p className="mt-1 text-xs text-[var(--admin-text-secondary)]">
          {tx("Wähle die Aufgabe und lade die passende Audio-Datei hoch (MP3, WAV, M4A, WebM, OGG). Ein erneuter Upload für dieselbe Aufgabe ersetzt das vorhandene Audio.")}
        </p>
        <div className="mt-4 grid gap-4 sm:grid-cols-[160px_1fr_auto] sm:items-end">
          <div>
            <AdminLabel>{tx("Aufgabe auswählen")}</AdminLabel>
            <AdminSelect value={aufgabe} onChange={(e) => setAufgabe(Number(e.target.value))}>
              {AUFGABEN.map((n) => (
                <option key={n} value={n}>
                  {tx("Aufgabe {0}", n)}
                </option>
              ))}
            </AdminSelect>
          </div>
          <div>
            <AdminLabel>{tx("Audio-Datei")}</AdminLabel>
            <input
              ref={fileInput}
              type="file"
              accept="audio/*"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
              className="w-full text-sm text-[var(--admin-text-secondary)]"
            />
          </div>
          <AdminButton onClick={() => uploadMutation.mutate()} disabled={!file || uploadMutation.isPending}>
            <Upload size={15} />
            {uploadMutation.isPending ? tx("Wird hochgeladen...") : tx("Audio hochladen")}
          </AdminButton>
        </div>
        {message && (
          <p className={`mt-3 text-sm ${message.ok ? "text-[var(--admin-success,#22c55e)]" : "text-[var(--admin-danger)]"}`}>{message.text}</p>
        )}
      </AdminCard>

      {isLoading && (
        <div className="flex h-24 items-center justify-center">
          <Loader2 size={20} className="animate-spin text-[var(--admin-primary)]" />
        </div>
      )}
      <div className="grid gap-4 lg:grid-cols-2">
        {slots?.map((slot) => <AudioSlotRow key={slot.aufgabe_number} slot={slot} />)}
      </div>
    </div>
  );
}
