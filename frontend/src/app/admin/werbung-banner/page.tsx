"use client";

import { AdminPageHeader } from "@/components/admin/admin-ui";
import WerbungBannerManager from "@/features/admin/advertisements/werbung-banner-manager";
import { tx } from "@/lib/i18n/tx";

export default function WerbungBannerPage() {
  return (
    <div>
      <AdminPageHeader
        title={tx("Werbung-Banner")}
        description={tx("Werbung oben im Studenten-Dashboard verwalten — mit Vorschau, Zeitraum, Priorität und echter Auswertung (Aufrufe, Klicks, CTR).")}
      />
      <WerbungBannerManager />
    </div>
  );
}
