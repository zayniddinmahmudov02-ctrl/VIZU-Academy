"use client";

import { useParams } from "next/navigation";

import AdminOnlineCourse from "@/features/online-courses/components/admin-detail";

export default function AdminOnlineCoursePage() {
  const { courseId } = useParams<{ courseId: string }>();
  return <AdminOnlineCourse key={courseId} courseId={courseId} />;
}
