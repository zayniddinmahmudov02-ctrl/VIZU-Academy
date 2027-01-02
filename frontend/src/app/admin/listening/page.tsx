"use client";

import { AdminPageHeader } from "@/components/admin/admin-ui";
import ListeningManager from "@/features/admin/components/managers/listening-manager";
import { tx } from "@/lib/i18n/tx";

export default function ListeningPage() {
  return (
    <div>
      <AdminPageHeader title={tx("Listening (Hören)")} description={tx("Alle Hörübungen, plattformweit.")} />
      <ListeningManager />
    </div>
  );
}
