export type ReminderKind = "kurs" | "wortschatz" | "media";

export interface ReminderState {
  available: boolean;
  public_key: string | null;
  devices: number;
  settings: {
    enabled: boolean;
    timezone: string;
    kinds: Record<ReminderKind, boolean>;
    slots: { key: string; kind: ReminderKind; time: string; default: string }[];
  };
}

export interface ReminderChange {
  enabled?: boolean;
  timezone?: string;
  kinds?: Partial<Record<ReminderKind, boolean>>;
  times?: Record<string, string>;
}

/** What the Android app schedules on the phone (POST /reminders/app-sync). */
export interface ReminderPlan {
  enabled: boolean;
  timezone: string;
  slots: { key: string; kind: ReminderKind; time: string; url: string }[];
  texts: Record<ReminderKind, { title: string; bodies: string[] }>;
  test: { title: string; body: string };
}
