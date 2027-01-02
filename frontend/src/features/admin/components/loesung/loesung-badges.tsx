import type { AudioState, KeyStatus } from "@/features/admin/services/loesung-service";
import { tx } from "@/lib/i18n/tx";

const base = "rounded-full px-2.5 py-1 text-[11px] font-semibold whitespace-nowrap";
const tone = {
  ok: "bg-[var(--admin-success)]/15 text-[var(--admin-success)]",
  warn: "bg-[var(--admin-warning)]/15 text-[var(--admin-warning)]",
  bad: "bg-[var(--admin-danger)]/15 text-[var(--admin-danger)]",
  info: "bg-[var(--admin-primary)]/15 text-[var(--admin-primary)]",
  muted: "bg-[var(--admin-hover)] text-[var(--admin-text-secondary)]",
};

export function KeyStatusBadge({ status }: { status: KeyStatus }) {
  const [label, cls] = status === "complete" ? [tx("Vollständig & geprüft"), tone.ok] : status === "missing" ? [tx("Lösung fehlt"), tone.bad] : [tx("Prüfung nötig"), tone.warn];
  return <span className={`${base} ${cls}`} data-testid="badge-key">{label}</span>;
}

export function AudioBadge({ audio }: { audio: AudioState }) {
  const [label, cls] = audio === "ok" ? [tx("Audio vorhanden"), tone.ok] : audio === "external" ? [tx("Externer Audio-Link"), tone.info]
    : audio === "file_missing" ? [tx("Audiodatei fehlt"), tone.bad] : [tx("Kein Audio"), tone.bad];
  return <span className={`${base} ${cls}`} data-testid="badge-audio">{label}</span>;
}

export function PublishBadge({ published, ready }: { published: boolean; ready: boolean }) {
  const [label, cls] = published ? [tx("Veröffentlicht"), tone.ok] : ready ? [tx("Bereit zur Veröffentlichung"), tone.info] : [tx("Entwurf"), tone.muted];
  return <span className={`${base} ${cls}`} data-testid="badge-publish">{label}</span>;
}
