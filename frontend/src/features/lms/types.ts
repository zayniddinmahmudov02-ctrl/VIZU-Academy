/** VIZU LMS (A1–C1) — response shapes of the student API
 * (backend: app/api/lms/router.py, app/services/lms/progress.py). */

export type CompetencyKind =
  | "EINFUEHRUNG"
  | "WORTSCHATZ"
  | "GRAMMATIK"
  | "LESEN"
  | "HOEREN"
  | "SPRECHEN"
  | "SCHREIBEN"
  | "UEBUNGEN"
  | "ABSCHLUSSTEST"
  | "ZUSAMMENFASSUNG";

/** Real progress state (`progress_status`) plus the two display-only states
 * the backend overlays: "locked" (lesson locked) and "not_available". */
export type CompetencyStatus = "not_started" | "in_progress" | "completed" | "locked" | "not_available";
export type LessonStatus = "not_started" | "in_progress" | "completed" | "locked";
export type LockReason =
  | "DRAFT"
  | "ADMIN_LOCKED"
  | "PREMIUM_REQUIRED"
  | "PREVIOUS_LESSON_NOT_COMPLETED"
  | "LEVEL_COMING_SOON"
  /** available level (free lessons open), not approved for sale yet */
  | "LEVEL_SALES_CLOSED";

/** An Angebote offer as the LMS level API describes it (prices from the
 * backend configuration, Admin -> Angebote). */
export interface LmsSaleOffer {
  code: string;
  kind: "LEVEL" | "PACKAGE";
  label: string;
  levels: string[];
  available_levels: string[];
  sales_levels?: string[];
  original_price: number | null;
  sale_price: number | null;
  discount_percent: number | null;
  purchasable: boolean;
  currency: string;
}

export interface LmsLevelSale {
  available: boolean;
  coming_soon: boolean;
  /** approved for sale (Admin -> Angebote); false: buying shows "Tez orada" */
  sales_enabled?: boolean;
  sales_closed?: boolean;
  owned: boolean;
  /** end of the student's own active purchase of this level (ISO), null: none / staff / legacy Premium */
  access_until?: string | null;
  /** not owned, but a purchase of this level ran out on this date (ISO): "access ended" + renew instead of "buy" */
  expired_at?: string | null;
  /** the latest payment request for this level that has not opened it (null: none) */
  payment?: { status: "PENDING" | "REJECTED" | "FAILED" | "EXPIRED" | "CANCELLED" | "REFUNDED"; order_id: string } | null;
  free_lessons: number;
  offer: LmsSaleOffer | null;
  packages: LmsSaleOffer[];
}

export interface LmsLevelSummary {
  level: string;
  course_id: string | null;
  title: string;
  sequential_unlock: boolean;
  lessons_target: number;
  lessons_published: number;
  lessons_completed: number;
  percent: number;
  last_lesson_id: string | null;
  continue_lesson_id: string | null;
  sale?: LmsLevelSale;
}

export interface LmsLevels {
  total_lessons_target: number;
  levels: LmsLevelSummary[];
}

export interface LmsLessonCard {
  id: string;
  number: number;
  title: string;
  description: string | null;
  duration: number;
  is_published: boolean;
  has_video: boolean;
  status: LessonStatus;
  lock_reason: LockReason | null;
  /** one of the course's free lessons (the same rule as the server's access gate) */
  free?: boolean;
  completed: boolean;
  percent: number;
  competencies_total: number | null;
  competencies_completed: number | null;
  completed_at: string | null;
  last_activity_at: string | null;
}

export interface LmsLevel extends LmsLevelSummary {
  lessons: LmsLessonCard[];
}

export interface LmsCompetency {
  kind: CompetencyKind;
  position: number;
  is_published: boolean;
  /** Admin text — HTML sanitised on the server (allow-list). */
  body: string | null;
  available: boolean;
  tracked: boolean;
  counts_for_completion: boolean;
  status: CompetencyStatus;
  progress_status: Exclude<CompetencyStatus, "locked">;
  /** e.g. "pending_evaluation" while a teacher / the AI grades a submission */
  detail: string | null;
  score: number | null;
  videos: number;
  resources: number;
  visited_at: string | null;
  completed_at: string | null;
}

export interface LmsVideo {
  id: string;
  title: string;
  description: string | null;
  competency: CompetencyKind;
  duration_seconds: number;
  thumbnail_url: string | null;
  order_index: number;
  /** signed, short-lived — relative to the API origin */
  stream_url: string;
  subtitle_url: string | null;
  progress: { last_position: number; watch_percent: number; completed: boolean } | null;
}

export type ResourceType = "AUDIO" | "PDF" | "IMAGE" | "DOCUMENT" | "LINK";

export interface LmsResource {
  id: string;
  lesson_id: string;
  competency: CompetencyKind | null;
  resource_type: ResourceType;
  title: string;
  description: string | null;
  mime_type: string | null;
  size_bytes: number | null;
  duration_seconds: number | null;
  order_index: number;
  external_url: string | null;
  /** signed, short-lived — relative to the API origin (null for links) */
  file_url: string | null;
}

export interface LmsLessonRef {
  id: string;
  number: number;
  title: string;
}

export interface LmsLesson {
  lesson: {
    id: string;
    number: number;
    title: string;
    description: string | null;
    duration: number;
    level: string | null;
    course_id: string | null;
  };
  navigation: { previous: LmsLessonRef | null; next: LmsLessonRef | null };
  competency_order: CompetencyKind[];
  lesson_id: string;
  access: { unlocked: boolean; reason: LockReason | null };
  status: LessonStatus;
  progress_status: Exclude<LessonStatus, "locked">;
  completed: boolean;
  competencies_total: number;
  competencies_completed: number;
  percent: number;
  competencies: LmsCompetency[];
  videos: LmsVideo[];
  resources: LmsResource[];
}

/** Mein-Weg lesson result (GET /lms/lessons/{id}/weg/result): points per section, computed on the server (Video 5, Wortschatz 10,
 * Grammatik 15, Lesen 15, Hören 15, Schreiben 20, Sprechen 20); Schreiben / Sprechen only from the teacher's grade. */
export type WegSectionKey = "video" | "wortschatz" | "grammatik" | "lesen" | "hoeren" | "schreiben" | "sprechen";

export interface WegSection {
  key: WegSectionKey;
  available: boolean;
  status: "completed" | "not_started" | "pending_teacher" | "not_available";
  max: number;
  points: number;
  score?: number | null;
}

export interface WegResult {
  lesson_id: string;
  sections: WegSection[];
  max_available: number;
  points: number;
  /** points rescaled to 100 over the sections this lesson has; null when it has none */
  total: number | null;
  status: "final" | "interim" | "not_available";
  pending_teacher: WegSectionKey[];
  repeat: WegSectionKey[];
  feedback: { stars: number | null; comment: string | null; sent_at: string | null };
}

export interface LmsVisitResult {
  lesson_id: string;
  status: LessonStatus;
  completed: boolean;
  percent: number;
  competencies_total: number;
  competencies_completed: number;
  competencies: LmsCompetency[];
}
