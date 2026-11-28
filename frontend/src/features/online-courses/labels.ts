/** German labels of the admin area (the admin panel is German). */
import type { EnrollmentStatus } from "@/features/teacher-market/types";

import type { SaleStatus } from "./types";

export const SALE_LABEL: Record<SaleStatus, string> = {
  DRAFT: "Entwurf", PUBLISHED: "Im Verkauf", CLOSED: "Verkauf geschlossen", ARCHIVED: "Archiviert",
};

export const ENROLLMENT_LABEL: Record<EnrollmentStatus, string> = {
  PENDING_PAYMENT: "Zahlung offen", ACTIVE: "Aktiv", COMPLETED: "Abgeschlossen", CANCELLED: "Beendet", REJECTED: "Abgelehnt",
  REFUNDED: "Erstattet",
};

export const PAYMENT_LABEL: Record<string, string> = {
  PENDING: "Wird geprüft", APPROVED: "Bezahlt", REJECTED: "Abgelehnt", CANCELLED: "Storniert", FAILED: "Fehlgeschlagen",
  REFUNDED: "Erstattet", FREE: "Kostenlos", ADMIN: "Manuell (ohne Zahlung)", UNKNOWN: "—",
};
