import { api } from "@/src/services/api";
import { ensureArray } from "@/lib/ensure-array";

import type { AdminAttemptRow, AttemptSummary, ExamListItem } from "../types/multilevel-exam.types";

// Goethe A1 Modelltests (backend app/api/mock_exam/goethe_a1_router.py): only the overviews live here — a running attempt uses
// multilevel-exam-service (the same exam engine).
const BASE = "/api/v1/goethe-a1";
const ADMIN = "/api/v1/admin/goethe-a1";

export async function getGoetheExams(): Promise<ExamListItem[]> {
  return ensureArray<ExamListItem>((await api.get(`${BASE}/exams`)).data);
}

export async function getGoetheHistory(): Promise<AttemptSummary[]> {
  return ensureArray<AttemptSummary>((await api.get(`${BASE}/history`)).data);
}

// ── staff ──
export interface GoetheAdminTest {
  model_test_id: string;
  title: string;
  number: number;
  status: string;
  level_id: string;
  provider_id: string;
  attempts: number;
  readiness: { ready: boolean; questions: number; keys_set: number; missing_audio: string[]; missing_sections: string[] };
}

export async function getGoetheAdminTests(): Promise<GoetheAdminTest[]> {
  return ensureArray<GoetheAdminTest>((await api.get(`${ADMIN}/tests`)).data);
}

export async function getGoetheAdminAttempts(): Promise<AdminAttemptRow[]> {
  return ensureArray<AdminAttemptRow>((await api.get(`${ADMIN}/attempts`)).data);
}

// ── new illustrations (pilot): staff review; a decision never changes a Modelltest (services/mock_exam/goethe_a1_illustrations.py) ──
export type IllustrationStatus = "PENDING" | "APPROVED" | "REJECTED";

export interface GoetheIllustration {
  asset_id: string;
  model_test_number: number;
  model_test_id: string;
  section: string;
  teil: number;
  kind: "hoeren_option" | "sprechen_card";
  question_no: number | null;
  question_id: string | null;
  question_text: string | null;
  option: string | null;
  option_text: string | null;
  card: number | null;
  mark: "?" | "!" | null;
  page: string | null;
  contains_text: string | null;
  old_image: string;
  old_image_url: string;
  old_position: string;
  concept: string;
  status: IllustrationStatus;
  decided_at: string | null;
  note: string | null;
}

export interface GoetheIllustrations {
  items: GoetheIllustration[];
  composites: { name: string; covers: string[]; replaces: string | null; note: string | null }[];
  summary: Record<IllustrationStatus | "total", number>;
  live_exam_changed: boolean;
}

export async function getGoetheIllustrations(): Promise<GoetheIllustrations> {
  return (await api.get(`${ADMIN}/illustrations`)).data;
}

export async function decideGoetheIllustration(assetId: string, status: IllustrationStatus, note: string | null): Promise<GoetheIllustration> {
  return (await api.put(`${ADMIN}/illustrations/${encodeURIComponent(assetId)}`, { status, note: note || null })).data;
}

/** The files need the staff token, so they are fetched as blobs (an <img src> cannot send it). */
export async function fetchGoetheIllustrationBlob(path: "image" | "composite", name: string): Promise<Blob> {
  const url = path === "image" ? `${ADMIN}/illustrations/${encodeURIComponent(name)}/image` : `${ADMIN}/illustrations/composite/${encodeURIComponent(name)}`;
  return (await api.get(url, { responseType: "blob" })).data;
}
