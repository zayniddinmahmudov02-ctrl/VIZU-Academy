/** Teacher Panel → Prüfungen (backend app/services/teacher/exams.py). Dates are ISO strings. A value that is not available is null — never 0. */
import type { AiEvaluationView, ScoreHistoryEntry } from "../../vorbereitung/types/multilevel-exam.types";

export type ExamKind = "MULTILEVEL" | "GOETHE_A1" | "GOETHE_A2" | "GOETHE_B1" | "VIZU_LEVEL_CHECK";
export type ExamSectionType = "LESEN" | "HOEREN" | "SCHREIBEN" | "SPRECHEN";
export type AttemptStatus = "IN_PROGRESS" | "SUBMITTED" | "AWAITING_EVALUATION" | "EVALUATED";
export type SectionStatus = "NOT_STARTED" | AttemptStatus;
export type ScoreSource = "AUTO" | "AI" | "MANUAL";

export const EXAM_SECTIONS: readonly ExamSectionType[] = ["LESEN", "HOEREN", "SCHREIBEN", "SPRECHEN"];
export const ATTEMPT_STATUSES: readonly AttemptStatus[] = ["IN_PROGRESS", "SUBMITTED", "AWAITING_EVALUATION", "EVALUATED"];
export const SECTION_STATUSES: readonly SectionStatus[] = ["NOT_STARTED", ...ATTEMPT_STATUSES];

// ---- overview

export interface SectionOverview {
  type: ExamSectionType;
  started: number;
  in_progress: number;
  awaiting: number;
  evaluated: number;
  average: number | null;
  max: number;
}

export interface ExamTypeOverview {
  key: string;
  kind: ExamKind;
  name: string;
  provider: string;
  level: string;
  students: number;
  attempts: number;
  in_progress: number;
  submitted: number;
  awaiting: number;
  evaluated: number;
  completed: number;
  average_score: number | null;
  average_max: number | null;
  average_percentage: number | null;
  sections: SectionOverview[];
}

export interface ExamOverview {
  exam_types: ExamTypeOverview[];
  totals: { attempts: number; awaiting: number; evaluated: number; in_progress: number };
  /** ALL = Super Admin (every student), TEACHER = the students of the teacher's groups and courses */
  scope: "ALL" | "TEACHER";
  sections: ExamSectionType[];
}

// ---- list

export interface StudentRef {
  id: string;
  name: string;
  username: string | null;
  email: string | null;
}

export interface AttemptListSection {
  status: SectionStatus;
  score: number | null;
  max: number;
  source: ScoreSource | null;
}

export interface AttemptListItem {
  attempt_id: string;
  kind: ExamKind;
  exam_key: string;
  exam_name: string;
  test_title: string | null;
  attempt_number: number;
  student: StudentRef;
  started_at: string | null;
  submitted_at: string | null;
  attempt_status: string;
  status: AttemptStatus;
  total_score: number | null;
  max_score: number | null;
  result_level: string | null;
  sections: Record<ExamSectionType, AttemptListSection>;
  pending_sections: ExamSectionType[];
  evaluators: string[];
}

export interface AttemptList {
  items: AttemptListItem[];
  total: number;
  page: number;
  page_size: number;
  counts: Record<AttemptStatus, number>;
  exam: { key: string; name: string; kind: ExamKind };
}

export type AttemptSort = "newest" | "oldest" | "name" | "score";

export interface AttemptFilters {
  exam: string;
  status?: AttemptStatus | "";
  section?: ExamSectionType | "";
  section_status?: SectionStatus | "";
  search?: string;
  date_from?: string;
  date_to?: string;
  sort?: AttemptSort;
  page?: number;
  page_size?: number;
}

// ---- profile ("Profil öffnen")

export interface Evaluator {
  kind: "PERSON" | "AI" | "AUTO";
  name: string | null;
  role?: string | null;
  at: string | null;
}

export interface QuestionResult {
  id: string;
  text: string;
  type: string;
  answered: boolean;
  student_answer: string[];
  /** null = the question has no answer key */
  correct_answer: string[] | null;
  is_correct: boolean | null;
  points: number | null;
  points_earned: number | null;
}

export interface AutoTeil {
  key: string;
  title: string;
  points: number | null;
  max: number | null;
  percentage: number | null;
  questions: QuestionResult[];
}

export interface WritingTeil {
  key: string;
  title: string;
  task: string | null;
  word_limit: number | null;
  answer: string | null;
  word_count: number | null;
  answered: boolean;
  score: number | null;
  max: number | null;
  percentage: number | null;
  explanation: string | null;
  criteria: { name: string; score?: number | null; max?: number; status?: string; comment?: string }[];
  mistakes: { original: string; correction: string; explanation?: string }[];
  teacher_score: number | null;
  teacher_feedback: string | null;
}

export interface SpeakingTeil {
  key: string;
  title: string;
  task: string | null;
  recording: { submission_id: string; submitted_at: string | null } | null;
  transcript: string | null;
  score: number | null;
  max: number | null;
  percentage: number | null;
  feedback: string | null;
  evaluated_by: Evaluator | null;
  answered: boolean;
}

export interface SectionBase {
  type: ExamSectionType;
  title: string;
  status: SectionStatus;
  score: number | null;
  max: number;
  percentage: number | null;
  level: string | null;
  source: ScoreSource | null;
  raw_points: number | null;
  raw_max: number | null;
  feedback: string | null;
  ai_status: string | null;
  started_at: string | null;
  submitted_at: string | null;
  no_key: boolean;
  evaluated_by: Evaluator | null;
  /** VIZU level check only: the counts / feedback / review page of the section */
  details?: { correct?: number | null; wrong?: number | null; unanswered?: number | null; feedback?: string | null; review_path?: string; submitted_at?: string | null };
}

export interface AutoSection extends SectionBase {
  type: "LESEN" | "HOEREN";
  teile: AutoTeil[];
}

export interface WritingSection extends SectionBase {
  type: "SCHREIBEN";
  teile: WritingTeil[];
  evaluation?: AiEvaluationView | null;
}

export interface SpeakingSection extends SectionBase {
  type: "SPRECHEN";
  teile: SpeakingTeil[];
  evaluation?: AiEvaluationView | null;
  /** "TEIL_V2" = scored Teil by Teil (1.1 / 1.2 / 2 / 3 = 5 / 5 / 5 / 6); null = a former structure or not scored */
  scheme?: string | null;
  legacy_teile?: { teil: string; title?: string; score: number; max: number }[] | null;
  recordings?: number;
  /** scored in a former structure: shown as it was, marked for the manual Teil evaluation */
  needs_teil_review?: boolean;
  can_evaluate?: boolean;
  evaluate_blocked?: "NOT_CLOSED" | "OTHER_EVALUATOR" | "GOETHE_A1" | null;
  /** the official raw → 0–75 table (index = raw × 2); null for Goethe A1 */
  conversion_table?: number[] | null;
  history?: ScoreHistoryEntry[];
}

export type SectionDetail = AutoSection | WritingSection | SpeakingSection;

export interface AttemptDetail {
  kind: ExamKind;
  exam: { key: string; name: string; provider: string; level: string };
  attempt: {
    id: string;
    number: number;
    test_title: string | null;
    started_at: string | null;
    submitted_at: string | null;
    duration_seconds: number | null;
    attempt_status: string;
    status: AttemptStatus;
    total_score: number | null;
    max_score: number | null;
    percentage: number | null;
    result_level: string | null;
    final_score: number | null;
    final_max: number | null;
    cefr_level: string | null;
    passed: boolean | null;
    pass_points: number | null;
  };
  student: StudentRef & { groups: { id: string; name: string; level: string }[] };
  sections: SectionDetail[];
  evaluation: { status: AttemptStatus; pending_sections: ExamSectionType[]; evaluators: string[] };
}

// ---- Sprechen evaluation

export interface SpeakingEvaluationBody {
  points: Record<string, number>;
  feedback?: string | null;
  teil_feedback?: Record<string, string> | null;
}

export interface SpeakingEvaluationResult {
  result: { attempt_id: string; section_id: string; raw: number; raw_max: number; converted: number; score: number; attempt_status: string; total_score: number | null };
  attempt: AttemptDetail;
}
