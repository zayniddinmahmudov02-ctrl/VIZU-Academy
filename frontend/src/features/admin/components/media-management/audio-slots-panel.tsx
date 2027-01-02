"use client";

import { useRef, useState } from "react";
import { AlertTriangle, Pencil, Play, Plus, Scissors, Trash2, Upload, X } from "lucide-react";

import { AdminButton, AdminInput } from "@/components/admin/admin-ui";
import ConfirmDialog from "@/components/admin/confirm-dialog";
import AudioTrimmerDialog from "@/features/admin/components/audio/audio-trimmer-dialog";
import { getAudioFileBlob } from "@/features/admin/services/audio-files-service";
import {
  addAudioTrack, apiErrorMessage, clearAudioTrackFile, deleteAudioTrack, deleteListeningAudio, getAudioTrackBlobUrl, setMainAudioLabel, updateAudioTrack,
  uploadListeningAudio, type AudioSlot,
} from "@/features/admin/services/lesson-skills-admin-service";
import { tx } from "@/lib/i18n/tx";

const AUDIO_ACCEPT = ".mp3,.wav,.m4a,audio/mpeg,audio/wav,audio/x-wav,audio/mp4,audio/x-m4a";
const AUDIO_MAX = 100 * 1024 * 1024; // backend MAX_AUDIO_BYTES
const STATUS: Record<AudioSlot["file_status"], string> = { get ok() { return tx("Datei vorhanden"); }, get missing() { return tx("Datei fehlt auf dem Server"); }, get external() { return tx("Externer Link"); }, get none() { return tx("Keine Datei"); } };

function size(bytes: number | null) {
  if (!bytes) return "—";
  const mb = bytes / 1048576;
  return mb >= 1 ? `${mb.toFixed(1)} MB` : `${Math.max(1, Math.round(bytes / 1024))} KB`;
}

function readDuration(file: File): Promise<number | null> {
  return new Promise((resolve) => {
    const url = URL.createObjectURL(file);
    const el = document.createElement("audio");
    const done = (v: number | null) => { URL.revokeObjectURL(url); resolve(v); };
    el.preload = "metadata";
    el.onloadedmetadata = () => done(Number.isFinite(el.duration) ? Math.round(el.duration) : null);
    el.onerror = () => done(null);
    el.src = url;
  });
}

/** Every audio file of one Hören task as its own slot: the task's main audio
 * and labelled extra tracks (e.g. A1 Lektion 14 „Text von Alisa“ /
 * „Text von Alex“). Upload, replace, listen and rename per slot; the trash
 * button removes only the FILE — the slot stays for a new upload. An empty
 * extra slot can be removed with ✕. */
export default function AudioSlotsPanel({ listeningId, slots, onChanged }: { listeningId: string; slots: AudioSlot[]; onChanged: () => void | Promise<unknown> }) {
  const input = useRef<HTMLInputElement>(null);
  const pending = useRef<{ slot: string | null; label: string | null; trim: boolean }>({ slot: null, label: null, trim: false });
  const [trimming, setTrimming] = useState<{ file: File; slot: string | null; label: string | null } | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [percent, setPercent] = useState<number | null>(null);
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [playing, setPlaying] = useState<{ id: string; url: string } | null>(null);
  const [editing, setEditing] = useState<{ id: string; label: string } | null>(null);
  const [adding, setAdding] = useState<string | null>(null);
  const [deleting, setDeleting] = useState<{ slot: AudioSlot; mode: "file" | "slot" } | null>(null);

  async function run(id: string, action: () => Promise<unknown>, ok: string, fallback: string) {
    setBusy(id);
    setMsg(null);
    try {
      await action();
      setMsg({ ok: true, text: ok });
      await onChanged();
    } catch (err) {
      setMsg({ ok: false, text: apiErrorMessage(err, fallback) });
    } finally {
      setBusy(null);
      setPercent(null);
    }
  }

  function pick(slot: string | null, label: string | null = null, trim = false) {
    pending.current = { slot, label, trim };
    input.current?.click();
  }

  async function onFile(file: File | undefined) {
    if (input.current) input.current.value = "";
    const { slot, label, trim } = pending.current;
    if (!file) return;
    if (!/\.(mp3|wav|m4a)$/i.test(file.name)) return setMsg({ ok: false, text: tx("Nur MP3, WAV oder M4A.") });
    if (file.size > AUDIO_MAX) return setMsg({ ok: false, text: tx("Die Datei ist größer als 100 MB.") });
    if (trim) return setTrimming({ file, slot, label }); // upload + trim dialog (reusable AudioTrimmerDialog)
    await upload(file, slot, label, await readDuration(file));
  }

  async function upload(file: File, slot: string | null, label: string | null, duration: number | null) {
    setPercent(0);
    if (slot === null) {
      await run("new", () => addAudioTrack(listeningId, label ?? "", file, duration, setPercent), tx("„{0}“ hochgeladen.", label), tx("Upload fehlgeschlagen."));
      setAdding(null);
    } else if (slot === "main") {
      await run("main", () => uploadListeningAudio(listeningId, file, duration, setPercent), tx("Audio ersetzt."), tx("Upload fehlgeschlagen."));
    } else {
      await run(slot, () => updateAudioTrack(listeningId, slot, { file, durationSeconds: duration }, setPercent), tx("Audio ersetzt."), tx("Upload fehlgeschlagen."));
    }
  }

  async function play(slot: AudioSlot) {
    if (playing) URL.revokeObjectURL(playing.url);
    setPlaying(null);
    try {
      setPlaying({ id: slot.id, url: await getAudioTrackBlobUrl(listeningId, slot.id) });
    } catch (err) {
      setMsg({ ok: false, text: apiErrorMessage(err, tx("Audio konnte nicht geladen werden.")) });
    }
  }

  async function saveLabel() {
    if (!editing) return;
    const { id, label } = editing;
    await run(id, () => (id === "main" ? setMainAudioLabel(listeningId, label.trim() || null) : updateAudioTrack(listeningId, id, { label: label.trim() })),
      tx("Bezeichnung gespeichert."), tx("Speichern fehlgeschlagen."));
    setEditing(null);
  }

  return (
    <div className="space-y-2" data-testid="audio-slots">
      <input ref={input} type="file" accept={AUDIO_ACCEPT} className="hidden" onChange={(e) => onFile(e.target.files?.[0])} data-testid="audio-slot-file" />
      {slots.map((s) => {
        const ok = s.file_status === "ok";
        return (
          <div key={s.id} className="rounded-xl bg-[var(--admin-hover)] p-2.5" data-testid="audio-slot" data-slot={s.id} data-file={s.file_status}>
            <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5">
              {editing?.id === s.id ? (
                <span className="flex items-center gap-1.5">
                  <AdminInput className="h-8 w-48" value={editing.label} maxLength={120} placeholder={tx("z. B. Audio von Alisa")} autoFocus
                              onChange={(e) => setEditing({ id: s.id, label: e.target.value })} onKeyDown={(e) => e.key === "Enter" && saveLabel()} />
                  <AdminButton size="sm" onClick={saveLabel} disabled={busy === s.id}>{tx("OK")}</AdminButton>
                  <AdminButton size="sm" variant="ghost" onClick={() => setEditing(null)}>✕</AdminButton>
                </span>
              ) : (
                <span className="min-w-[8rem] font-semibold text-[var(--admin-text-primary)]">{s.label ?? (s.id === "main" ? tx("Audio") : tx("Audio-Spur"))}</span>
              )}
              <span className="max-w-[14rem] truncate text-xs text-[var(--admin-text-secondary)]" title={s.file_name ?? ""}>{s.file_name ?? "—"}</span>
              <span className="text-xs text-[var(--admin-text-secondary)]">{size(s.size_bytes)}</span>
              {s.uploaded_at && <span className="text-xs text-[var(--admin-text-muted)]">{new Date(s.uploaded_at).toLocaleDateString("de-DE")}</span>}
              <span className={`text-xs ${ok ? "text-[var(--admin-success)]" : "text-[var(--admin-warning)]"}`}>
                {!ok && <AlertTriangle size={11} className="mr-1 inline" />}{STATUS[s.file_status]}
              </span>
              <span className="ml-auto flex flex-wrap gap-1">
                <AdminButton size="sm" variant="secondary" disabled={!ok} onClick={() => play(s)} title={tx("Anhören")} aria-label={tx("{0} anhören", s.label ?? tx("Audio"))}><Play size={13} /></AdminButton>
                <AdminButton size="sm" variant="secondary" disabled={busy !== null || percent !== null} onClick={() => pick(s.id)} title={ok ? tx("Datei ersetzen") : tx("Datei hochladen")}
                             aria-label={`${s.label ?? tx("Audio")} ${ok ? tx("ersetzen") : tx("hochladen")}`} data-testid="audio-slot-replace"><Upload size={13} /></AdminButton>
                <AdminButton size="sm" variant="secondary" disabled={busy !== null || percent !== null} onClick={() => pick(s.id, null, true)} title={tx("Hochladen und kürzen")}
                             aria-label={tx("{0}: hochladen und kürzen", s.label ?? tx("Audio"))} data-testid="audio-slot-trim"><Scissors size={13} /></AdminButton>
                <AdminButton size="sm" variant="secondary" disabled={busy !== null} onClick={() => setEditing({ id: s.id, label: s.label ?? "" })} title={tx("Bezeichnung ändern")}
                             aria-label={tx("Bezeichnung ändern")}><Pencil size={13} /></AdminButton>
                <AdminButton size="sm" variant="danger" disabled={busy !== null || s.file_status === "none" || s.file_status === "external"}
                             onClick={() => setDeleting({ slot: s, mode: "file" })} title={tx("Datei entfernen (Slot bleibt)")} aria-label={tx("{0}: Datei entfernen", s.label ?? tx("Audio"))}
                             data-testid="audio-slot-delete"><Trash2 size={13} /></AdminButton>
                {s.id !== "main" && s.file_status === "none" && (
                  <AdminButton size="sm" variant="ghost" disabled={busy !== null} onClick={() => setDeleting({ slot: s, mode: "slot" })} title={tx("Leeren Slot entfernen")}
                               aria-label={tx("Slot {0} entfernen", s.label ?? "")} data-testid="audio-slot-remove"><X size={13} /></AdminButton>
                )}
              </span>
            </div>
            {playing?.id === s.id && <audio src={playing.url} controls autoPlay className="mt-2 w-full" />}
          </div>
        );
      })}
      {adding !== null ? (
        <div className="flex flex-wrap items-center gap-2">
          <AdminInput className="h-8 w-56" value={adding} maxLength={120} placeholder={tx("Bezeichnung, z. B. Audio von Alex")} autoFocus onChange={(e) => setAdding(e.target.value)} />
          <AdminButton size="sm" disabled={!adding.trim() || percent !== null} onClick={() => pick(null, adding.trim())} data-testid="audio-slot-add-file"><Upload size={13} />{" "}{tx("Datei wählen")}</AdminButton>
          <AdminButton size="sm" variant="secondary" disabled={!adding.trim() || percent !== null} onClick={() => pick(null, adding.trim(), true)} data-testid="audio-slot-add-trim"><Scissors size={13} />{" "}{tx("Wählen und kürzen")}</AdminButton>
          <AdminButton size="sm" variant="ghost" onClick={() => setAdding(null)}>{tx("Abbrechen")}</AdminButton>
        </div>
      ) : (
        <AdminButton size="sm" variant="ghost" onClick={() => setAdding("")} disabled={busy !== null} data-testid="audio-slot-add"><Plus size={13} />{" "}{tx("Weitere Audiodatei (Spur) hinzufügen")}</AdminButton>
      )}
      {trimming && (
        <AudioTrimmerDialog
          key={`${trimming.file.name}-${trimming.file.size}`}
          file={trimming.file}
          title={tx("Audio hochladen und kürzen")}
          applyLabel={tx("In Slot speichern")}
          onCancel={() => setTrimming(null)}
          onDone={async (info) => {
            // the cut (or the original, uncut) goes through the existing slot upload — nothing else changes
            const blob = await getAudioFileBlob(info.id);
            const next = new File([blob], info.original_name ?? trimming.file.name, { type: info.content_type });
            const { slot, label } = trimming;
            setTrimming(null);
            await upload(next, slot, label, info.duration_ms ? Math.round(info.duration_ms / 1000) : null);
          }}
        />
      )}
      {percent !== null && <p className="text-xs text-[var(--admin-text-secondary)]">{tx("Wird hochgeladen … {0}%", percent)}</p>}
      {msg && <p role="status" className={`text-xs ${msg.ok ? "text-[var(--admin-success)]" : "text-[var(--admin-danger)]"}`}>{msg.text}</p>}
      <ConfirmDialog
        open={!!deleting}
        onOpenChange={(open) => !open && setDeleting(null)}
        title={deleting?.mode === "slot" ? tx("Leeren Slot entfernen") : tx("Datei aus „{0}“ entfernen", deleting?.slot.label ?? tx("Audio"))}
        description={deleting?.mode === "slot"
          ? tx("Der leere Slot „{0}“ wird entfernt. Die übrigen Audiodateien und die Fragen bleiben.", deleting?.slot.label)
          : tx("Die Datei von „{0}“ wird entfernt; der Slot bleibt für eine neue Datei. Fragen und Lösungen bleiben.", deleting?.slot.label ?? tx("Audio")) + " "
            + tx("Solange ein Slot leer ist, ist die Aufgabe für Lernende nicht sichtbar.")}
        isPending={!!deleting && busy === deleting.slot.id}
        onConfirm={async () => {
          const d = deleting;
          if (!d) return;
          const id = d.slot.id;
          const action = d.mode === "slot" ? () => deleteAudioTrack(listeningId, id)
            : id === "main" ? () => deleteListeningAudio(listeningId) : () => clearAudioTrackFile(listeningId, id);
          await run(id, action, d.mode === "slot" ? tx("Slot entfernt.") : tx("Datei entfernt — Slot bleibt."), tx("Löschen fehlgeschlagen."));
          setDeleting(null);
        }}
      />
    </div>
  );
}
