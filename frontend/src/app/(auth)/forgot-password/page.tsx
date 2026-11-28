import type { Metadata } from "next";

import ForgotPasswordCard from "@/features/auth/components/forgot-password-card";

export const metadata: Metadata = { title: "Parolni unutdingizmi?" };

export default function ForgotPasswordPage() {
  return <ForgotPasswordCard />;
}
