import type { Metadata } from "next";

import RegisterCard from "@/features/auth/components/register-card";

export const metadata: Metadata = { title: "Ro'yxatdan o'tish" };

export default function RegisterPage() {
  return <RegisterCard />;
}
