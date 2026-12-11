import { api } from "@/src/services/api";
import { ensureArray } from "@/lib/ensure-array";

import type { AdminAttemptRow, AttemptSummary, ExamListItem } from "../types/multilevel-exam.types";

// Goethe A2 Modelltests (backend app/api/mock_exam/goethe_a2_router.py): only the overviews live here — a running attempt uses
// multilevel-exam-service (the same exam engine).
const BASE = "/api/v1/goethe-a2";
const ADMIN = "/api/v1/admin/goethe-a2";

export async function getGoetheA2Exams(): Promise<ExamListItem[]> {
  return ensureArray<ExamListItem>((await api.get(`${BASE}/exams`)).data);
}

export async function getGoetheA2History(): Promise<AttemptSummary[]> {
  return ensureArray<AttemptSummary>((await api.get(`${BASE}/history`)).data);
}

/** Footer texts of the material (disclaimer, credits) and the exam rules — no answers. */
export interface GoetheA2Info {
  disclaimer: string;
  credits: string;
  rule: { total: number; total_max: number; written: number; written_max: number; speaking: number; speaking_max: number };
  minutes: Record<string, number>;
}

export async function getGoetheA2Info(): Promise<GoetheA2Info> {
  return (await api.get<GoetheA2Info>(`${BASE}/info`)).data;
}

// ── staff ──
export interface GoetheA2AdminTest {
  model_test_id: string;
  title: string;
  number: number;
  status: string;
  level_id: string;
  provider_id: string;
  attempts: number;
  readiness: { ready: boolean; questions: number; keys_set: number; missing_audio: string[]; missing_sections: string[] };
}

export async function getGoetheA2AdminTests(): Promise<GoetheA2AdminTest[]> {
  return ensureArray<GoetheA2AdminTest>((await api.get(`${ADMIN}/tests`)).data);
}

export async function getGoetheA2AdminAttempts(): Promise<AdminAttemptRow[]> {
  return ensureArray<AdminAttemptRow>((await api.get(`${ADMIN}/attempts`)).data);
}
