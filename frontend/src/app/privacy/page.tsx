import type { Metadata } from "next";

import PrivacyView from "@/features/verification/components/privacy-view";

export const metadata: Metadata = {
  title: "VIZU-DEUTSCH – Datenschutz / Maxfiylik siyosati",
  description: "Which data VIZU-DEUTSCH collects, why, who processes it, and how to delete your account and data.",
  alternates: { canonical: "/privacy" },
};

export default function PrivacyPage() {
  return <PrivacyView />;
}
