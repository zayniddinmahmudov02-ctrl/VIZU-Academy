/** Online Kurslar — shapes of /api/v1/online-courses, /admin/online-courses and the material endpoints. An online course is a
 * teacher course (features/teacher-market/types). */
import type { CourseItem, EnrollmentStatus, TeacherCourseItem } from "@/features/teacher-market/types";

export type SaleStatus = "DRAFT" | "PUBLISHED" | "CLOSED" | "ARCHIVED";
export const SALE_STATUSES: SaleStatus[] = ["DRAFT", "PUBLISHED", "CLOSED", "ARCHIVED"];
export type MaterialKind = "file" | "link" | "text";

export interface Material {
  id: string;
  kind: MaterialKind;
  title: string;
  url: string | null;
  body: string | null;
  file_type: "pdf" | "image" | "audio" | null;
  file_size: number | null;
  /** protected endpoint: fetched with the session, never a public link */
  file_url: string | null;
  position: number;
  is_published: boolean;
  created_at: string;
}

export interface OnlineCard extends CourseItem {
  on_sale: boolean;
  announcement: { id: string; title: string; description: string | null } | null;
  materials_count: number;
}

export interface OnlineDetail extends OnlineCard {
  access: boolean;
  materials: Material[] | null;
}

export interface AdminCourse extends TeacherCourseItem {
  sale_status: SaleStatus;
  teacher_listed: boolean;
  teacher_materials_allowed: boolean;
  revenue: number;
  announcement_count: number;
  materials_count: number;
}

export interface TeacherOption {
  id: string;
  name: string;
  listed: boolean;
}

export interface AdminStudentRow {
  id: string;
  student: { id: string; first_name: string | null; last_name: string | null; username: string; name: string };
  status: EnrollmentStatus;
  source: "free" | "payment" | "admin";
  access: boolean;
  enrolled_at: string;
  activated_at: string | null;
  ended_at: string | null;
  price: number;
  payment: { status: string; amount: number; date: string | null; order_id: string | null };
}

export interface AdminStudents {
  course: AdminCourse;
  items: AdminStudentRow[];
  summary: { active: number; pending: number; total: number; paid_amount: number };
}

export interface AdminAnnouncement {
  id: string;
  title: string;
  description: string | null;
  image_url: string | null;
  is_active: boolean;
  current: boolean;
  starts_at: string | null;
  ends_at: string | null;
  course: { id: string; title: string; sale_status: SaleStatus } | null;
}

export interface AdminCourseInput {
  teacher_id?: string;
  title?: string;
  description?: string;
  level?: string;
  language?: string;
  price?: number;
  start_date?: string | null;
  end_date?: string | null;
  enrollment_deadline?: string | null;
  duration_weeks?: number | null;
  lesson_count?: number | null;
  lessons_per_week?: number | null;
  lesson_time?: string | null;
  lesson_minutes?: number | null;
  weekdays?: string[];
  max_students?: number;
  teacher_materials_allowed?: boolean;
  advertisement_id?: string;
}

export interface MaterialInput {
  kind: MaterialKind;
  title: string;
  url?: string;
  body?: string;
  file?: File | null;
}
