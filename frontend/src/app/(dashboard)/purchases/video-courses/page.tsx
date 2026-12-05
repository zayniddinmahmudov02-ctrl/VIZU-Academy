import { Suspense } from "react";

import VideoCoursesList from "@/features/purchases/components/video-courses-list";

/** Suspense: the list reads ?offer= from the router (a course card's "buy" link opens that checkout). */
export default function PurchaseVideoCoursesPage() {
  return (
    <Suspense>
      <VideoCoursesList />
    </Suspense>
  );
}
