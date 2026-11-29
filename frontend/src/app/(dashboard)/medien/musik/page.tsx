import { Suspense } from "react";

import MusikClient from "@/features/medien/components/musik-client";

// the page reads ?q= (links of the header search)
export default function MusikPage() {
  return (
    <Suspense>
      <MusikClient />
    </Suspense>
  );
}