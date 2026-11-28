"use client";

import AdminOnlineCourses from "@/features/online-courses/components/admin-list";

/** Admin -> Online Kurslar: SUPER_ADMIN only (the backend enforces it for reads and changes). */
export default function AdminOnlineCoursesPage() {
  return <AdminOnlineCourses />;
}
