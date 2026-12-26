import { api } from "@/src/services/api";
import { ensureArray } from "@/lib/ensure-array";

import type { AttemptSummary, ExamListItem } from "../types/multilevel-exam.types";

// Goethe B1 Modelltests (backend app/api/mock_exam/goethe_b1_router.py): only the overviews live here — a running attempt uses
// multilevel-exam-service (the same exam engine).
const BASE = "/api/v1/goethe-b1";

export async function getGoetheB1Exams(): Promise<ExamListItem[]> {
  return ensureArray<ExamListItem>((await api.get(`${BASE}/exams`)).data);
}

export async function getGoetheB1History(): Promise<AttemptSummary[]> {
  return ensureArray<AttemptSummary>((await api.get(`${BASE}/history`)).data);
}

/** Footer texts of the material (disclaimer, credits) — no answers. */
export interface GoetheB1Info {
  disclaimer: string;
  credits: string;
  rule: { module: number; module_max: number; items: number; items_needed: number };
  minutes: Record<string, number>;
}

export async function getGoetheB1Info(): Promise<GoetheB1Info> {
  return (await api.get<GoetheB1Info>(`${BASE}/info`)).data;
}
