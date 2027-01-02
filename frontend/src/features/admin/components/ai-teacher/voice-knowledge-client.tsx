"use client";

import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, Save, Trash2 } from "lucide-react";

import { AdminButton, AdminCard, AdminInput, AdminLabel, AdminPageHeader, AdminTextarea } from "@/components/admin/admin-ui";
import ConfirmDialog from "@/components/admin/confirm-dialog";
import { apiErrorMessage } from "@/features/admin/services/lesson-skills-admin-service";
import {
  deleteVoiceKnowledge,
  getVoiceKnowledge,
  saveVoiceKnowledge,
  type VoiceKnowledgeEntry,
} from "@/features/admin/services/ai-teacher-voice-knowledge-service";
import { tx } from "@/lib/i18n/tx";

const EMPTY_ENTRY: VoiceKnowledgeEntry = {
  id: "",
  category: "grammar",
  title_de: "",
  title_uz: "",
  keywords: [],
  answer_de: "",
  answer_uz: "",
};

function Field({
  label,
  value,
  onChange,
  testId,
  disabled = false,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  testId: string;
  disabled?: boolean;
}) {
  return (
    <div>
      <AdminLabel>{label}</AdminLabel>
      <AdminInput
        value={value}
        onChange={(event) => onChange(event.target.value)}
        data-testid={testId}
        disabled={disabled}
      />
    </div>
  );
}

export default function AiTeacherVoiceKnowledgeClient() {
  const queryClient = useQueryClient();
  const query = useQuery({ queryKey: ["ai-teacher-voice-knowledge"], queryFn: getVoiceKnowledge });
  const [entry, setEntry] = useState<VoiceKnowledgeEntry>(EMPTY_ENTRY);
  const [isNew, setIsNew] = useState(true);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);

  function startNew() {
    setEntry(EMPTY_ENTRY);
    setIsNew(true);
    setMessage(null);
  }

  function selectEntry(item: VoiceKnowledgeEntry) {
    setEntry({ ...item });
    setIsNew(false);
    setMessage(null);
  }

  async function save() {
    setBusy(true);
    setMessage(null);
    try {
      const saved = await saveVoiceKnowledge(
        { ...entry, keywords: entry.keywords.map((word) => word.trim()).filter(Boolean) },
        isNew,
      );
      await queryClient.invalidateQueries({ queryKey: ["ai-teacher-voice-knowledge"] });
      setEntry(saved);
      setIsNew(false);
      setMessage({ ok: true, text: tx("Wissenseintrag gespeichert.") });
    } catch (error) {
      setMessage({ ok: false, text: apiErrorMessage(error, tx("Speichern fehlgeschlagen.")) });
    } finally {
      setBusy(false);
    }
  }

  async function remove() {
    setBusy(true);
    setMessage(null);
    try {
      await deleteVoiceKnowledge(entry.id);
      setConfirmDelete(false);
      startNew();
      await queryClient.invalidateQueries({ queryKey: ["ai-teacher-voice-knowledge"] });
      setMessage({ ok: true, text: tx("Wissenseintrag gelöscht.") });
    } catch (error) {
      setMessage({ ok: false, text: apiErrorMessage(error, tx("Löschen fehlgeschlagen.")) });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-5">
      <AdminPageHeader
        title={tx("AI Teacher · Wissensbasis")}
        description={tx("Geprüfte deutsche und usbekische Offline-Antworten verwalten.")}
        action={
          <AdminButton onClick={startNew} data-testid="voice-knowledge-new">
            <Plus size={16} />{" "}{tx("Neuer Eintrag")}
          </AdminButton>
        }
      />
      {message && (
        <p className={message.ok ? "text-sm text-emerald-400" : "text-sm text-[var(--admin-danger)]"} role="status">
          {message.text}
        </p>
      )}
      {query.isError && <p className="text-sm text-[var(--admin-danger)]">{tx("Wissensbasis konnte nicht geladen werden.")}</p>}
      <div className="grid gap-5 lg:grid-cols-[minmax(16rem,0.8fr)_minmax(0,1.5fr)]">
        <AdminCard className="max-h-[70vh] overflow-y-auto p-3">
          <p className="px-2 pb-2 text-sm text-[var(--admin-text-secondary)]">
            {tx("{0} Einträge", query.data?.length ?? 0)}
          </p>
          <div className="space-y-1">
            {(query.data ?? []).map((item) => (
              <button
                type="button"
                key={item.id}
                onClick={() => selectEntry(item)}
                data-testid={`voice-knowledge-item-${item.id}`}
                className={`w-full rounded-lg px-3 py-2 text-left transition ${
                  !isNew && item.id === entry.id
                    ? "bg-[var(--admin-primary)]/15 text-[var(--admin-text-primary)]"
                    : "text-[var(--admin-text-secondary)] hover:bg-[var(--admin-hover)]"
                }`}
              >
                <span className="block truncate text-sm font-medium">{item.title_de}</span>
                <span className="block truncate text-xs">{item.id}</span>
              </button>
            ))}
          </div>
        </AdminCard>
        <AdminCard className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label={tx("ID (Kleinbuchstaben, Zahlen, Bindestriche)")} value={entry.id} onChange={(id) => setEntry({ ...entry, id })} testId="voice-knowledge-id" disabled={!isNew} />
            <Field label={tx("Kategorie")} value={entry.category} onChange={(category) => setEntry({ ...entry, category })} testId="voice-knowledge-category" />
            <Field label={tx("Titel auf Deutsch")} value={entry.title_de} onChange={(title_de) => setEntry({ ...entry, title_de })} testId="voice-knowledge-title-de" />
            <Field label={tx("Titel auf Usbekisch")} value={entry.title_uz} onChange={(title_uz) => setEntry({ ...entry, title_uz })} testId="voice-knowledge-title-uz" />
          </div>
          <div>
            <AdminLabel>{tx("Schlüsselwörter (ein Begriff pro Zeile)")}</AdminLabel>
            <AdminTextarea
              className="min-h-24"
              value={entry.keywords.join("\n")}
              onChange={(event) => setEntry({ ...entry, keywords: event.target.value.split(/\r?\n/) })}
              data-testid="voice-knowledge-keywords"
            />
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <AdminLabel>{tx("Antwort auf Deutsch")}</AdminLabel>
              <AdminTextarea className="min-h-48" value={entry.answer_de} onChange={(event) => setEntry({ ...entry, answer_de: event.target.value })} data-testid="voice-knowledge-answer-de" />
            </div>
            <div>
              <AdminLabel>{tx("Antwort auf Usbekisch")}</AdminLabel>
              <AdminTextarea className="min-h-48" value={entry.answer_uz} onChange={(event) => setEntry({ ...entry, answer_uz: event.target.value })} data-testid="voice-knowledge-answer-uz" />
            </div>
          </div>
          <div className="flex flex-wrap justify-between gap-3">
            {!isNew && (
              <AdminButton variant="danger" onClick={() => setConfirmDelete(true)} disabled={busy} data-testid="voice-knowledge-delete">
                <Trash2 size={16} />{" "}{tx("Löschen")}
              </AdminButton>
            )}
            <AdminButton className="ml-auto" onClick={save} disabled={busy} data-testid="voice-knowledge-save">
              <Save size={16} />{" "}{tx("Speichern")}
            </AdminButton>
          </div>
        </AdminCard>
      </div>
      <ConfirmDialog
        open={confirmDelete}
        onOpenChange={setConfirmDelete}
        title={tx("Wissenseintrag löschen?")}
        description={tx("Der Eintrag wird aus den Antworten des AI Teacher entfernt.")}
        onConfirm={remove}
        isPending={busy}
      />
    </div>
  );
}
