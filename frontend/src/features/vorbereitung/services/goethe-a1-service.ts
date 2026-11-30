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
