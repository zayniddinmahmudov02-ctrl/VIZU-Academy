import type { Metadata } from "next";

import DeleteAccountView from "@/features/account-deletion/components/delete-account-view";

export const metadata: Metadata = {
  title: "VIZU-DEUTSCH – Konto und Daten löschen / Akkauntni o‘chirish",
  description: "How to ask for the deletion of your VIZU-DEUTSCH account and data, what is deleted and what is kept.",
  alternates: { canonical: "/delete-account" },
};

export default function DeleteAccountPage() {
  return <DeleteAccountView />;
}
