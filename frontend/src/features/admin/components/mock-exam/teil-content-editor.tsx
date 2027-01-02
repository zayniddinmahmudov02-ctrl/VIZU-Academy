"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";

import { AdminButton, AdminInput, AdminLabel } from "@/components/admin/admin-ui";
import RichTextEditor from "@/components/admin/rich-text-editor";
import {
  getListeningContentByTeil,
  getReadingContentByTeil,
  getSpeakingTaskByTeil,
  getWritingTaskByTeil,
  mockExamListeningContentApi,
  mockExamSpeakingTasksApi,
  mockExamWritingTasksApi,
} from "@/features/admin/services/mock-exam-service";
import type { KompetenzType } from "@/features/admin/types/mock-exam.types";

import MediaUploadButton from "./media-upload-button";
import QuestionKeyEditor from "./question-key-editor";
import { tx } from "@/lib/i18n/tx";

export default function TeilContentEditor({
  teilId,
  kompetenzType,
  modelTestId,
}: {
  teilId: string;
  kompetenzType: KompetenzType;
  modelTestId: string;
}) {
  if (kompetenzType === "LESEN") return <ReadingTeilContent teilId={teilId} modelTestId={modelTestId} />;
  if (kompetenzType === "HOEREN") return <ListeningTeilContent teilId={teilId} modelTestId={modelTestId} />;
  if (kompetenzType === "SCHREIBEN") return <WritingTeilContent teilId={teilId} />;
  return <SpeakingTeilContent teilId={teilId} />;
}

// ============================================================
// Lesen — passages and questions are imported (app/scripts/multilevel_import.py); here: read-only text plus
// question texts and answer keys (QuestionKeyEditor).
// ============================================================

function ReadingTeilContent({ teilId, modelTestId }: { teilId: string; modelTestId: string }) {
  const { data: content, isLoading } = useQuery({
    queryKey: ["mock-exam-reading-content", teilId],
    queryFn: () => getReadingContentByTeil(teilId),
  });
  if (isLoading) return <p className="text-xs text-[var(--admin-text-muted)]">{tx("Wird geladen...")}</p>;
  if (!content) {
    return (
      <p className="rounded-lg bg-white/[0.02] p-3 text-xs text-[var(--admin-text-muted)] ring-1 ring-[var(--admin-border)]">
        {tx("Lesen-Inhalte werden nicht im Admin-Panel erstellt, sondern extern vorbereitet und direkt importiert.")}
      </p>
    );
  }
  return (
    <div className="space-y-4">
      {content.text && (
        <details className="rounded-lg p-3 ring-1 ring-[var(--admin-border)]">
          <summary className="cursor-pointer text-xs font-semibold text-[var(--admin-text-primary)]">{tx("Lesetext anzeigen")}</summary>
          <div className="mt-2 max-h-96 overflow-y-auto whitespace-pre-line break-words text-sm text-[var(--admin-text-secondary,var(--admin-text-muted))]">
            {content.text}
          </div>
        </details>
      )}
      <QuestionKeyEditor readingContentId={content.id} modelTestId={modelTestId} />
    </div>
  );
}

// ============================================================
// Hören — Listening content (audio upload stays; manual question
// authoring was removed from the admin panel, see mock-question-
// editor.tsx's removal — exam questions are now produced externally)
// ============================================================

function ListeningTeilContent({ teilId, modelTestId }: { teilId: string; modelTestId: string }) {
  const queryClient = useQueryClient();
  const queryKey = ["mock-exam-listening-content", teilId];
  const { data: content, isLoading } = useQuery({
    queryKey,
    queryFn: () => getListeningContentByTeil(teilId),
  });

  async function handleCreate() {
    await mockExamListeningContentApi.create({ teil_id: teilId, audio_url: "", image_url: null, transcript: null });
    queryClient.invalidateQueries({ queryKey });
  }

  if (isLoading) return <p className="text-xs text-[var(--admin-text-muted)]">{tx("Wird geladen...")}</p>;

  if (!content) {
    return (
      <AdminButton variant="secondary" size="sm" onClick={handleCreate}>
        {tx("Hörverstehen-Inhalt anlegen")}
      </AdminButton>
    );
  }

  async function patch(data: Partial<{ audio_url: string; image_url: string | null; transcript: string | null }>) {
    await mockExamListeningContentApi.update(content!.id, data);
    queryClient.invalidateQueries({ queryKey });
  }

  return (
    <div className="space-y-4">
      <MediaUploadButton
        value={content.audio_url || null}
        onChange={(url) => patch({ audio_url: url ?? "" })}
        folder="audio"
        label={tx("Audiodatei (MP3, WAV, M4A)")}
        accept="audio/*"
      />

      {content.audio_url && (
        <audio controls src={content.audio_url} className="w-full">
          <track kind="captions" />
        </audio>
      )}

      <MediaUploadButton
        value={content.image_url}
        onChange={(url) => patch({ image_url: url })}
        folder="images"
        label={tx("Bild (optional)")}
        accept="image/*"
      />

      <div>
        <AdminLabel>{tx("Transkript (optional)")}</AdminLabel>
        <RichTextEditor
          value={content.transcript ?? ""}
          onChange={(html) => patch({ transcript: html })}
          placeholder={tx("Transkript des Audios...")}
        />
      </div>

      <QuestionKeyEditor listeningContentId={content.id} modelTestId={modelTestId} />
    </div>
  );
}

// ============================================================
// Schreiben — Writing task + AI evaluation config
// ============================================================

function WritingTeilContent({ teilId }: { teilId: string }) {
  const queryClient = useQueryClient();
  const queryKey = ["mock-exam-writing-task", teilId];
  const { data: task, isLoading } = useQuery({ queryKey, queryFn: () => getWritingTaskByTeil(teilId) });

  async function handleCreate() {
    await mockExamWritingTasksApi.create({
      teil_id: teilId,
      task_text: "",
      image_url: null,
      reference_document_url: null,
      word_limit: 200,
      time_limit_minutes: 30,
      points: 0,
      difficulty: null,
      max_points: 100,
      evaluation_rubric: null,
      passing_score: 60,
    });
    queryClient.invalidateQueries({ queryKey });
  }

  if (isLoading) return <p className="text-xs text-[var(--admin-text-muted)]">{tx("Wird geladen...")}</p>;

  if (!task) {
    return (
      <AdminButton variant="secondary" size="sm" onClick={handleCreate}>
        {tx("Schreibaufgabe anlegen")}
      </AdminButton>
    );
  }

  async function patch(data: Record<string, unknown>) {
    await mockExamWritingTasksApi.update(task!.id, data);
    queryClient.invalidateQueries({ queryKey });
  }

  return (
    <div className="space-y-4">
      <div>
        <AdminLabel>{tx("Aufgabenstellung")}</AdminLabel>
        <RichTextEditor
          value={task.task_text}
          onChange={(html) => patch({ task_text: html })}
          placeholder={tx("Schreiben Sie einen Brief an...")}
        />
      </div>

      <MediaUploadButton
        value={task.image_url}
        onChange={(url) => patch({ image_url: url })}
        folder="images"
        label={tx("Bild (optional)")}
        accept="image/*"
      />

      <MediaUploadButton
        value={task.reference_document_url}
        onChange={(url) => patch({ reference_document_url: url })}
        folder="documents"
        label={tx("Referenzdokument (optional)")}
        accept=".pdf,.doc,.docx"
      />

      <div className="grid grid-cols-2 gap-3">
        <div>
          <AdminLabel>{tx("Wortlimit")}</AdminLabel>
          <AdminInput
            type="number"
            defaultValue={task.word_limit ?? ""}
            onBlur={(e) => patch({ word_limit: e.target.value ? Number(e.target.value) : null })}
          />
        </div>
        <div>
          <AdminLabel>{tx("Zeitlimit (Min.)")}</AdminLabel>
          <AdminInput
            type="number"
            defaultValue={task.time_limit_minutes ?? ""}
            onBlur={(e) => patch({ time_limit_minutes: e.target.value ? Number(e.target.value) : null })}
          />
        </div>
        <div>
          <AdminLabel>{tx("Punkte (Teil)")}</AdminLabel>
          <AdminInput
            type="number"
            defaultValue={task.points}
            onBlur={(e) => patch({ points: Number(e.target.value) })}
          />
        </div>
        <div>
          <AdminLabel>{tx("Schwierigkeit")}</AdminLabel>
          <AdminInput
            defaultValue={task.difficulty ?? ""}
            onBlur={(e) => patch({ difficulty: e.target.value || null })}
            placeholder={tx("mittel")}
          />
        </div>
      </div>

      <div className="rounded-lg bg-white/[0.02] p-3 ring-1 ring-[var(--admin-border)]">
        <p className="mb-3 text-xs font-semibold uppercase tracking-wide text-[var(--admin-text-muted)]">
          {tx("KI-Bewertung (Gemini)")}
        </p>
        <div className="grid grid-cols-2 gap-3">
          <div>
            <AdminLabel>{tx("Max. Punkte")}</AdminLabel>
            <AdminInput
              type="number"
              defaultValue={task.max_points}
              onBlur={(e) => patch({ max_points: Number(e.target.value) })}
            />
          </div>
          <div>
            <AdminLabel>{tx("Bestehensgrenze")}</AdminLabel>
            <AdminInput
              type="number"
              defaultValue={task.passing_score}
              onBlur={(e) => patch({ passing_score: Number(e.target.value) })}
            />
          </div>
        </div>
        <div className="mt-3">
          <AdminLabel>{tx("Bewertungsrichtlinie (Rubric, optional)")}</AdminLabel>
          <RichTextEditor
            value={task.evaluation_rubric ?? ""}
            onChange={(html) => patch({ evaluation_rubric: html })}
            placeholder={tx("Kriterien für Grammatik, Wortschatz, Aufgabenerfüllung...")}
          />
        </div>
      </div>
    </div>
  );
}

// ============================================================
// Sprechen — Speaking task + AI evaluation
// ============================================================

function SpeakingTeilContent({ teilId }: { teilId: string }) {
  const queryClient = useQueryClient();
  const queryKey = ["mock-exam-speaking-task", teilId];
  const { data: task, isLoading } = useQuery({ queryKey, queryFn: () => getSpeakingTaskByTeil(teilId) });

  async function handleCreate() {
    await mockExamSpeakingTasksApi.create({
      teil_id: teilId,
      task_text: "",
      image_url: null,
      preparation_time_seconds: 60,
      speaking_time_seconds: 90,
      max_recording_duration_seconds: 120,
    });
    queryClient.invalidateQueries({ queryKey });
  }

  if (isLoading) return <p className="text-xs text-[var(--admin-text-muted)]">{tx("Wird geladen...")}</p>;

  if (!task) {
    return (
      <AdminButton variant="secondary" size="sm" onClick={handleCreate}>
        {tx("Sprechaufgabe anlegen")}
      </AdminButton>
    );
  }

  async function patch(data: Record<string, unknown>) {
    await mockExamSpeakingTasksApi.update(task!.id, data);
    queryClient.invalidateQueries({ queryKey });
  }

  return (
    <div className="space-y-4">
      <div>
        <AdminLabel>{tx("Aufgabenstellung")}</AdminLabel>
        <RichTextEditor
          value={task.task_text}
          onChange={(html) => patch({ task_text: html })}
          placeholder={tx("Beschreiben Sie das Bild und...")}
        />
      </div>

      <MediaUploadButton
        value={task.image_url}
        onChange={(url) => patch({ image_url: url })}
        folder="images"
        label={tx("Bild (optional)")}
        accept="image/*"
      />

      <div className="grid grid-cols-3 gap-3">
        <div>
          <AdminLabel>{tx("Vorbereitungszeit (Sek.)")}</AdminLabel>
          <AdminInput
            type="number"
            defaultValue={task.preparation_time_seconds}
            onBlur={(e) => patch({ preparation_time_seconds: Number(e.target.value) })}
          />
        </div>
        <div>
          <AdminLabel>{tx("Sprechzeit (Sek.)")}</AdminLabel>
          <AdminInput
            type="number"
            defaultValue={task.speaking_time_seconds}
            onBlur={(e) => patch({ speaking_time_seconds: Number(e.target.value) })}
          />
        </div>
        <div>
          <AdminLabel>{tx("Max. Aufnahme (Sek.)")}</AdminLabel>
          <AdminInput
            type="number"
            defaultValue={task.max_recording_duration_seconds}
            onBlur={(e) => patch({ max_recording_duration_seconds: Number(e.target.value) })}
          />
        </div>
      </div>

      <p className="text-xs text-[var(--admin-text-muted)]">
        {tx("Bewertung erfolgt automatisch per Gemini Speech-to-Text nach Einreichung durch den Schüler (Transkript, Punktzahl, Feedback).")}
      </p>
    </div>
  );
}
