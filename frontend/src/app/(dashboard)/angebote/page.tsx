import { Suspense } from "react";

import VizuPayPage from "@/features/vizu-pay/pages/vizu-pay-page";

/** "Angebote" — course offers and payments (formerly VIZU-Pay). Suspense: the page reads ?offer= from the router. */
export default function AngebotePage() {
  return (
    <Suspense>
      <VizuPayPage />
    </Suspense>
  );
}
