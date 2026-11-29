import { Suspense } from "react";

import WoerterbuchView from "@/features/woerterbuch/components/woerterbuch-view";

// the view reads ?q= / ?word= (links of the header search)
export default function WoerterbuchPage() {
  return (
    <Suspense>
      <WoerterbuchView />
    </Suspense>
  );
}
