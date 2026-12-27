"use client";

import { useEffect } from "react";

import { useCurrentUser } from "@/features/auth/hooks/use-current-user";

import { getReminders } from "../services/reminder-service";
import { currentMode, readFlag, refreshDevice } from "../utils/device";

let syncedFor: string | null = null;

/** Once per visit, silently: a browser that has reminders re-sends its subscription, the Android app refreshes its plan. */
export default function ReminderSync() {
  const { user } = useCurrentUser();
  const userId = user?.id;

  useEffect(() => {
    if (!userId || syncedFor === userId) return;
    const mode = currentMode();
    if (mode !== "app" && !(mode === "web" && readFlag("device", userId) === "on")) return;
    syncedFor = userId;
    getReminders()
      .then((state) => refreshDevice(userId, state))
      .catch(() => { syncedFor = null; });
  }, [userId]);

  return null;
}
