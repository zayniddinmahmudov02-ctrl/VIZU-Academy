/** `GET /public/statistics/about` — aggregate counts only (backend: services/about_statistics.py). A disabled optional metric is null. */
export const EXTRA_RESULT_KEYS = [
  "total_registered_users",
  "total_video_courses",
  "total_online_courses",
  "completed_model_tests",
  "completed_lessons",
  "total_teachers",
  "learned_words",
] as const;

export type ExtraResultKey = (typeof EXTRA_RESULT_KEYS)[number];

export interface AboutStatistics {
  active_students: number;
  certificates_issued: number;
  video_course_completers: number;
  active_online_students: number;
  certificates_by_category: Record<string, number>;
  activity_period_days: number;
  enabled_optional: string[];
  generated_at: string;
  definitions: Record<string, { label: string; rule: string }>;
  total_registered_users: number | null;
  total_video_courses: number | null;
  total_online_courses: number | null;
  completed_model_tests: number | null;
  completed_lessons: number | null;
  total_teachers: number | null;
  learned_words: number | null;
}
