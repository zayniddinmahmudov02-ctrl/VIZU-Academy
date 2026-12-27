/** Pure decisions of the study reminders (no DOM here, so node --test can run them; callers pass what the browser says). */

/** app = the Android app schedules them · app-outdated = an older APK without the plugin · web = Web Push ·
 * ios-install = iPhone / iPad that has to add the site to the Home Screen first · unsupported = no way here. */
export type ReminderMode = "app" | "app-outdated" | "web" | "ios-install" | "unsupported";

export interface Environment {
  nativeAndroid: boolean;
  nativePlugin: boolean;
  os: "android" | "ios" | "desktop";
  standalone: boolean;
  /** serviceWorker + PushManager + Notification */
  webPush: boolean;
}

export function reminderMode(env: Environment): ReminderMode {
  if (env.nativeAndroid) return env.nativePlugin ? "app" : "app-outdated";
  // iOS gives Web Push only to a site opened from the Home Screen (16.4+)
  if (env.os === "ios" && !env.standalone) return "ios-install";
  return env.webPush ? "web" : "unsupported";
}

/** "Keyinroq": the offer comes back after three days. */
export const LATER_MS = 3 * 24 * 60 * 60 * 1000;

export function snoozed(storedAt: string | null, now: number): boolean {
  const at = Number(storedAt);
  return Number.isFinite(at) && at > 0 && now - at >= 0 && now - at < LATER_MS;
}

export interface OfferState {
  mode: ReminderMode;
  /** "default" | "prompt" = not asked yet */
  permission: "default" | "prompt" | "granted" | "denied";
  /** this device already receives them */
  deviceOn: boolean;
  /** the student switched reminders off on purpose on this device */
  turnedOff: boolean;
  laterAt: string | null;
  /** the server can send Web Push */
  serverReady: boolean;
  now: number;
}

/** Whether the dashboard offers reminders. A refused permission is not asked again (the settings explain how to allow it). */
export function shouldOffer(s: OfferState): boolean {
  if (s.mode === "app-outdated" || s.mode === "unsupported") return false;
  if (s.turnedOff || snoozed(s.laterAt, s.now)) return false;
  if (s.mode === "ios-install") return s.serverReady;
  if (s.permission === "denied" || s.deviceOn) return false;
  return s.mode === "app" || s.serverReady;
}

/** VAPID public key (base64url) → the bytes pushManager.subscribe wants. */
export function keyBytes(base64Url: string): Uint8Array<ArrayBuffer> {
  const padded = base64Url.replace(/-/g, "+").replace(/_/g, "/") + "=".repeat((4 - (base64Url.length % 4)) % 4);
  const raw = atob(padded);
  const bytes = new Uint8Array(new ArrayBuffer(raw.length));
  for (let i = 0; i < raw.length; i++) bytes[i] = raw.charCodeAt(i);
  return bytes;
}

export function sameKey(subscriptionKey: ArrayBuffer | null | undefined, base64Url: string): boolean {
  if (!subscriptionKey) return true; // the browser does not tell: keep the subscription
  const a = new Uint8Array(subscriptionKey);
  const b = keyBytes(base64Url);
  return a.length === b.length && a.every((value, i) => value === b[i]);
}
