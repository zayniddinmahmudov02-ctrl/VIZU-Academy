"use client";

import { Suspense } from "react";
import { useParams, useSearchParams } from "next/navigation";

import OnlineCourseView from "@/features/online-courses/components/online-course-view";

function Course() {
  const { courseId } = useParams<{ courseId: string }>();
  // "Kursga yozilish" on a card opens the payment form of the course at once
  const startPaying = useSearchParams().get("enroll") === "1";
  return <OnlineCourseView key={courseId} courseId={courseId} startPaying={startPaying} />;
}

export default function OnlineCoursePage() {
  return (
    <Suspense>
      <Course />
    </Suspense>
  );
}
