import { api } from "@/src/services/api";
import { ensureArray } from "@/lib/ensure-array";

const BASE = "/api/v1/admin/achievements";

export interface AchievementCategory {
  id: string;
  key: string;
  name_de: string;
  name_uz: string;
  order_index: number;
  is_active: boolean;
  achievement_count: number;
}

export interface AdminAchievement {
  id: string;
  key: string;
  category_id: string;
  category: { key: string; name_de: string; name_uz: string } | null;
  name_de: string;
  name_uz: string;
  description_de: string | null;
  description_uz: string | null;
  icon_preset: string;
  icon_color: string;
  image_url: string | null;
  condition_type: string;
  condition_params: Record<string, string | number>;
  condition_de: string;
  condition_uz: string;
  reward_type: "NONE" | "ORDER_DISCOUNT";
  reward_value: number;
  reward_offers: string[];
  reward_combine_with_promo: boolean;
  is_active: boolean;
  order_index: number;
  awarded_count: number;
  reward_counts: Record<string, number>;
}

export interface AchievementMeta {
  conditions: { type: string; label_de: string; label_uz: string; params: string[]; levels: string[] }[];
  icon_presets: string[];
  icon_colors: string[];
  reward_types: string[];
  offers: { code: string; label: string }[];
  max_reward: number;
}

export interface AchievementAward {
  id: string;
  user_id: string;
  email: string;
  name: string;
  awarded_at: string;
  reward_type: string;
  reward_value: number;
  reward_status: string;
  reward_used_at: string | null;
  order: { id: string; plan: string; status: string; final_amount: number } | null;
}

export type AchievementPayload = Partial<Omit<AdminAchievement, "id" | "category" | "condition_de" | "condition_uz" | "awarded_count" | "reward_counts">>;

export const getAchievementMeta = async () => (await api.get<AchievementMeta>(`${BASE}/meta`)).data;
export const listAchievementCategories = async () => ensureArray<AchievementCategory>((await api.get(`${BASE}/categories`)).data);
export const createAchievementCategory = async (data: { key: string; name_de: string; name_uz: string; order_index?: number }) =>
  (await api.post<AchievementCategory>(`${BASE}/categories`, data)).data;
export const listAchievements = async (categoryId?: string) =>
  ensureArray<AdminAchievement>((await api.get(BASE, { params: categoryId ? { category_id: categoryId } : {} })).data);
export const createAchievement = async (data: AchievementPayload) => (await api.post<AdminAchievement>(BASE, data)).data;
export const updateAchievement = async (id: string, data: AchievementPayload) => (await api.put<AdminAchievement>(`${BASE}/${id}`, data)).data;
export const listAchievementAwards = async (id: string) => ensureArray<AchievementAward>((await api.get(`${BASE}/${id}/awards`)).data);

// ---- Free Mock Modelltest rewards for completed course levels (Super Admin only) ----
const MR = `${BASE}/mock-rewards`;

export interface MockRewardRule {
  course_level: string;
  is_enabled: boolean;
  grant_existing: boolean;
  enabled_at: string | null;
  product: string | null;
  product_label: string | null;
  valid_days: number | null;
  published_tests: number;
  medal: { id: string; key: string; name_de: string; name_uz: string; is_active: boolean; condition_type: string; owners: number } | null;
  active: number;
  revoked: number;
}

export interface MockRewardRules {
  rules: MockRewardRule[];
  medals: { id: string; key: string; name_de: string; condition_type: string; condition_params: Record<string, string | number>; is_active: boolean }[];
  products: { code: string; label: string }[];
}

export interface MockRewardEntitlementItem {
  id: string;
  user_id: string;
  name: string;
  email: string | null;
  course_level: string;
  product: string | null;
  product_label: string | null;
  status: "ACTIVE" | "REVOKED";
  effective: boolean;
  source: "AUTO" | "BACKFILL" | "ADMIN";
  granted_at: string;
  expires_at: string | null;
  revoked_at: string | null;
  revocation_reason: string | null;
  medal: { key: string; name_de: string } | null;
}

export interface MockRewardEvent {
  action: string;
  source: string;
  reason: string | null;
  actor_id: string | null;
  at: string;
}

export interface MockRewardUserView {
  user: { id: string; name: string; email: string | null };
  medals: { key: string; name_de: string; awarded_at: string }[];
  rewards: MockRewardEntitlementItem[];
  unlocked_levels: string[];
  events: MockRewardEvent[];
}

export interface MockRewardBackfillPlan {
  plan_id: string;
  total_eligible: number;
  levels: { course_level: string; product: string | null; medal_holders: number; already_rewarded: number; eligible: number; medal_but_course_incomplete: number }[];
}

export type MockRewardRuleUpdate = Partial<{ is_enabled: boolean; achievement_id: string | null; product: string | null; grant_existing: boolean; valid_days: number | null }>;

export const getMockRewardRules = async () => (await api.get<MockRewardRules>(`${MR}/rules`)).data;
export const updateMockRewardRule = async (level: string, data: MockRewardRuleUpdate) => (await api.put<MockRewardRule>(`${MR}/rules/${level}`, data)).data;
export const listMockRewardEntitlements = async (params: { q?: string; level?: string; status?: string; page?: number; size?: number }) =>
  (await api.get<{ total: number; page: number; size: number; items: MockRewardEntitlementItem[] }>(`${MR}/entitlements`, { params })).data;
export const getMockRewardUser = async (userId: string) => (await api.get<MockRewardUserView>(`${MR}/users/${userId}`)).data;
export const grantMockReward = async (data: { user_id: string; course_level: string; reason: string; expires_in_days?: number | null }) =>
  (await api.post<MockRewardEntitlementItem>(`${MR}/grant`, data)).data;
export const revokeMockReward = async (id: string, reason: string) => (await api.post<MockRewardEntitlementItem>(`${MR}/entitlements/${id}/revoke`, { reason })).data;
export const getMockRewardHistory = async (id: string) => ensureArray<MockRewardEvent>((await api.get(`${MR}/entitlements/${id}/history`)).data);
export const getMockRewardBackfillPlan = async () => (await api.get<MockRewardBackfillPlan>(`${MR}/backfill/plan`)).data;
export const applyMockRewardBackfill = async (data: { plan_id: string; reason: string }) =>
  (await api.post<{ plan_id: string; eligible: number; granted: number }>(`${MR}/backfill/apply`, data)).data;
