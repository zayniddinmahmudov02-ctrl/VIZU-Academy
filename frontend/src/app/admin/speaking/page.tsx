"use client";

import { AdminPageHeader } from "@/components/admin/admin-ui";
import SpeakingManager from "@/features/admin/components/managers/speaking-manager";
import { tx } from "@/lib/i18n/tx";

export default function SpeakingPage() {
  return (
    <div>
      <AdminPageHeader title={tx("Speaking (Sprechen)")} description={tx("Alle Sprechübungen, plattformweit.")} />
      <SpeakingManager />
    </div>
  );
}
