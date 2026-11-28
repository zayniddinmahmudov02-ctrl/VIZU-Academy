import { api } from "@/src/services/api";

import type {
  AdminAnnouncement, AdminCourse, AdminCourseInput, AdminStudents, Material, MaterialInput, OnlineCard, OnlineDetail, SaleStatus,
  TeacherOption,
} from "../types";

// Students / everyone: get_current_user server-side. Enrolling and paying use the My Teacher endpoints (market-service).
const OC = "/api/v1/online-courses";
// Admin: require_super_admin. Teacher materials: require_teacher_panel_access (own course).
const AD = "/api/v1/admin/online-courses";
const TM = "/api/v1/teacher/market/courses";
// the shared axios instance defaults to JSON: uploads must say multipart (axios then adds the boundary)
const MULTIPART = { headers: { "Content-Type": "multipart/form-data" } };

export async function getOnlineCourses() {
  return (await api.get<{ items: OnlineCard[] }>(OC)).data.items;
}

export async function getOnlineCourse(id: string) {
  return (await api.get<OnlineDetail>(`${OC}/${id}`)).data;
}

/** Course files are protected: fetched with the session and shown from a blob URL. */
export async function materialBlob(fileUrl: string) {
  return (await api.get<Blob>(fileUrl, { responseType: "blob" })).data;
}

// ---------- materials (teacher: own course, admin: any course) ----------

export type MaterialScope = "teacher" | "admin";
const base = (scope: MaterialScope, courseId: string) => `${scope === "admin" ? AD : TM}/${courseId}/materials`;

export async function getMaterials(scope: MaterialScope, courseId: string) {
  return (await api.get<Material[]>(base(scope, courseId))).data;
}

export async function addMaterial(scope: MaterialScope, courseId: string, input: MaterialInput) {
  const form = new FormData();
  form.append("kind", input.kind);
  form.append("title", input.title);
  if (input.url) form.append("url", input.url);
  if (input.body) form.append("body", input.body);
  if (input.file) form.append("file", input.file);
  return (await api.post<Material>(base(scope, courseId), form, MULTIPART)).data;
}

export async function updateMaterial(scope: MaterialScope, courseId: string, id: string, input: { is_published?: boolean }) {
  return (await api.patch<Material>(`${base(scope, courseId)}/${id}`, input)).data;
}

export async function deleteMaterial(scope: MaterialScope, courseId: string, id: string) {
  return (await api.delete(`${base(scope, courseId)}/${id}`)).data;
}

// ---------- admin ----------

export async function adminList(status?: SaleStatus, q?: string) {
  return (await api.get<AdminCourse[]>(AD, { params: { ...(status ? { status } : {}), ...(q ? { q } : {}) } })).data;
}

export async function adminGet(id: string) {
  return (await api.get<AdminCourse>(`${AD}/${id}`)).data;
}

export async function adminCreate(input: AdminCourseInput) {
  return (await api.post<AdminCourse>(AD, input)).data;
}

export async function adminUpdate(id: string, input: AdminCourseInput) {
  return (await api.patch<AdminCourse>(`${AD}/${id}`, input)).data;
}

export async function adminImage(id: string, file: Blob, crop: { x: number; y: number; w: number } | null) {
  const form = new FormData();
  form.append("file", file, (file as File).name || "course.jpg");
  if (crop) {
    form.append("x", String(crop.x));
    form.append("y", String(crop.y));
    form.append("w", String(crop.w));
  }
  return (await api.post<{ image_url: string }>(`${AD}/${id}/image`, form, MULTIPART)).data;
}

export async function adminAction(id: string, action: "publish" | "close" | "archive") {
  return (await api.post<AdminCourse>(`${AD}/${id}/${action}`)).data;
}

export async function adminDelete(id: string) {
  return (await api.delete(`${AD}/${id}`)).data;
}

export async function adminTeacherOptions() {
  return (await api.get<TeacherOption[]>(`${AD}/teachers`)).data;
}

export async function adminAnnouncements() {
  return (await api.get<AdminAnnouncement[]>(`${AD}/announcements`)).data;
}

export async function adminLink(courseId: string, announcementId: string, on: boolean) {
  const url = `${AD}/${courseId}/announcements/${announcementId}`;
  return (await (on ? api.put<AdminAnnouncement[]>(url) : api.delete<AdminAnnouncement[]>(url))).data;
}

export async function adminStudents(id: string) {
  return (await api.get<AdminStudents>(`${AD}/${id}/students`)).data;
}

export async function adminAssign(id: string, login: string, reason: string) {
  return (await api.post<AdminStudents>(`${AD}/${id}/students`, { login, reason })).data;
}

export async function adminCancelEnrollment(enrollmentId: string, reason: string, confirmPaid: boolean) {
  return (await api.post<AdminStudents>(`${AD}/enrollments/${enrollmentId}/cancel`, { reason, confirm_paid: confirmPaid })).data;
}
