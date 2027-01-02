"use client";

import { AdminPageHeader } from "@/components/admin/admin-ui";
import WritingManager from "@/features/admin/components/managers/writing-manager";
import { tx } from "@/lib/i18n/tx";

export default function WritingPage() {
  return (
    <div>
      <AdminPageHeader title={tx("Writing (Schreiben)")} description={tx("Alle Schreib-Themen, plattformweit.")} />
      <WritingManager />
    </div>
  );
}
