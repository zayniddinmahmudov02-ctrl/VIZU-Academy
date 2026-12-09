import { api } from "@/services/api";

const BASE = "/api/v1/admin/public-statistics";

export interface PublicStatisticsDefinition {
  label: string;
  rule: string;
  tables: string[];
}

export interface PublicStatisticsSnapshot {
  generated_at: string;
  activity_period_days: number;
  certificates_by_category: Record<string, number>;
  enabled_optional: string[];
  [metric: string]: unknown;
}

export interface PublicStatisticsAdmin {
  settings: { activity_period_days: number; optional: Record<string, boolean> };
  snapshot: PublicStatisticsSnapshot | null;
  last_refresh: string | null;
  snapshot_stored_at: string | null;
  cache_seconds: number;
  period_range: [number, number];
  headline_keys: string[];
  optional_keys: string[];
  definitions: Record<string, PublicStatisticsDefinition>;
  exclusions: string[];
}

export interface PublicStatisticsSettingsUpdate {
  activity_period_days?: number;
  optional?: Record<string, boolean>;
}

export async function getPublicStatisticsAdmin(): Promise<PublicStatisticsAdmin> {
  return (await api.get(BASE)).data;
}

export async function updatePublicStatisticsSettings(body: PublicStatisticsSettingsUpdate): Promise<PublicStatisticsAdmin> {
  return (await api.put(`${BASE}/settings`, body)).data;
}

export async function refreshPublicStatistics(): Promise<PublicStatisticsAdmin> {
  return (await api.post(`${BASE}/refresh`)).data;
}
