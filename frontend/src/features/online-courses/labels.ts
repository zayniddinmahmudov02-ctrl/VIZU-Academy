/** German labels of the admin area (the admin panel is German). */
import type { EnrollmentStatus } from "@/features/teacher-market/types";

import type { SaleStatus } from "./types";
import { tx } from "@/lib/i18n/tx";

export const SALE_LABEL: Record<SaleStatus, string> = {
  get DRAFT() { return tx("Entwurf"); }, get PUBLISHED() { return tx("Im Verkauf"); }, get CLOSED() { return tx("Verkauf geschlossen"); }, get ARCHIVED() { return tx("Archiviert"); },
};

export const ENROLLMENT_LABEL: Record<EnrollmentStatus, string> = {
  get PENDING_PAYMENT() { return tx("Zahlung offen"); }, get ACTIVE() { return tx("Aktiv"); }, get COMPLETED() { return tx("Abgeschlossen"); }, get CANCELLED() { return tx("Beendet"); }, get REJECTED() { return tx("Abgelehnt"); },
  get REFUNDED() { return tx("Erstattet"); },
};

export const PAYMENT_LABEL: Record<string, string> = {
  get PENDING() { return tx("Wird geprüft"); }, get APPROVED() { return tx("Bezahlt"); }, get REJECTED() { return tx("Abgelehnt"); }, get CANCELLED() { return tx("Storniert"); }, get FAILED() { return tx("Fehlgeschlagen"); },
  get REFUNDED() { return tx("Erstattet"); }, get FREE() { return tx("Kostenlos"); }, get ADMIN() { return tx("Manuell (ohne Zahlung)"); }, UNKNOWN: "—",
};
