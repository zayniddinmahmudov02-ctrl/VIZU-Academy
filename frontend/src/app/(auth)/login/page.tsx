import type { Metadata } from "next";

import LoginCard from "@/features/auth/components/login-card";

export const metadata: Metadata = { title: "Tizimga kirish" };

export default function LoginPage() {
  return <LoginCard />;
}
