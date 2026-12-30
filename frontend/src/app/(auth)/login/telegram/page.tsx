import type { Metadata } from "next";

import TelegramLinkCard from "@/features/auth/components/telegram-link-card";

export const metadata: Metadata = { title: "Telegram orqali kirish", robots: { index: false } };

export default function TelegramLoginPage() {
  return <TelegramLinkCard />;
}
