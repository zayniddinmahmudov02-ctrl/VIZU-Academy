import type { Metadata } from "next";

import PrivacyView from "@/features/verification/components/privacy-view";

export const metadata: Metadata = {
  title: "VIZU Academy – Datenschutz / Maxfiylik: Telefonnummer",
  description: "How VIZU Academy collects, verifies, stores and protects your phone number.",
  alternates: { canonical: "/privacy" },
};

export default function PrivacyPage() {
  return <PrivacyView />;
}
