/** This browser / phone: switching reminders on and off. Web = Web Push subscription; Android app = the VizuReminders
 * plugin (mobile/android RemindersPlugin.java), which schedules the notifications on the phone itself. */

import { isNativeAndroidApp, isStandalonePwa } from "@/features/mobile-app/utils/native";
import { detectPlatform } from "@/features/mobile-app/utils/platform";

import { deleteSubscription, saveReminderSettings, saveSubscription, sendTestReminder, syncAppPlan } from "../services/reminder-service";
import type { ReminderPlan, ReminderState } from "../types";
import { keyBytes, reminderMode, sameKey, type ReminderMode } from "./support";

export type Permission = "default" | "prompt" | "granted" | "denied";

interface RemindersPlugin {
  status: () => Promise<{ permission: Permission }>;
  requestAccess: () => Promise<{ permission: Permission }>;
  configure: (plan: ReminderPlan | { enabled: false }) => Promise<unknown>;
  test: (message: { title: string; body: string }) => Promise<unknown>;
  openSettings: () => Promise<unknown>;
}

function plugin(): RemindersPlugin | null {
  if (typeof window === "undefined") return null;
  const cap = (window as unknown as { Capacitor?: { Plugins?: { VizuReminders?: RemindersPlugin } } }).Capacitor;
  return isNativeAndroidApp() ? cap?.Plugins?.VizuReminders ?? null : null;
}

function webPushSupported(): boolean {
  return typeof window !== "undefined" && "serviceWorker" in navigator && "PushManager" in window && "Notification" in window;
}

export function currentMode(): ReminderMode {
  return reminderMode({
    nativeAndroid: isNativeAndroidApp(),
    nativePlugin: Boolean(plugin()),
    os: detectPlatform(navigator.userAgent, navigator.maxTouchPoints).os,
    standalone: isStandalonePwa(),
    webPush: webPushSupported(),
  });
}

export const deviceTimezone = (): string => Intl.DateTimeFormat().resolvedOptions().timeZone || "Asia/Tashkent";

// per account on this device (a shared phone keeps them apart)
type Flag = "device" | "later" | "off" | "alerts";
const storageKey = (name: Flag, userId: string) => `vizu.reminders.${name}.${userId}`;

export function readFlag(name: Flag, userId: string): string | null {
  try {
    return window.localStorage.getItem(storageKey(name, userId));
  } catch {
    return null;
  }
}

export function writeFlag(name: Flag, userId: string, value: string | null): void {
  try {
    if (value === null) window.localStorage.removeItem(storageKey(name, userId));
    else window.localStorage.setItem(storageKey(name, userId), value);
  } catch {
    // private mode: the offer simply comes back
  }
}

async function registration(): Promise<ServiceWorkerRegistration> {
  await navigator.serviceWorker.register("/sw.js");
  return navigator.serviceWorker.ready;
}

export async function currentSubscription(): Promise<PushSubscription | null> {
  if (!webPushSupported()) return null;
  const found = await navigator.serviceWorker.getRegistration("/");
  return (await found?.pushManager.getSubscription()) ?? null;
}

async function subscribe(publicKey: string): Promise<PushSubscription> {
  const manager = (await registration()).pushManager;
  let found = await manager.getSubscription();
  if (found && !sameKey(found.options.applicationServerKey, publicKey)) {
    await found.unsubscribe();
    found = null;
  }
  return found ?? manager.subscribe({ userVisibleOnly: true, applicationServerKey: keyBytes(publicKey) });
}

export async function permissionState(): Promise<Permission> {
  const app = plugin();
  if (app) return (await app.status()).permission;
  return "Notification" in window ? Notification.permission : "denied";
}

/** True when this device receives reminders for this account. */
export async function deviceReady(userId: string): Promise<boolean> {
  if (readFlag("device", userId) !== "on" || (await permissionState()) !== "granted") return false;
  return plugin() ? true : Boolean(await currentSubscription());
}

/** Android app: hand the server's plan to the phone (also when switched off: that cancels its alarms). */
export async function syncApp(): Promise<ReminderPlan | null> {
  const app = plugin();
  if (!app) return null;
  const { permission } = await app.status();
  const plan = await syncAppPlan(permission === "granted");
  await app.configure(plan);
  return plan;
}

export type EnableResult = "on" | "denied" | "failed";

/** Must be called from a click: the browser's permission question is the first thing it does. */
export async function enableOnDevice(userId: string, state: ReminderState): Promise<EnableResult> {
  const app = plugin();
  const asked = app ? app.requestAccess().then((r) => r.permission) : Notification.requestPermission();
  const permission = await asked;
  if (permission !== "granted") return permission === "denied" ? "denied" : "failed";
  try {
    if (app) {
      await saveReminderSettings({ enabled: true, timezone: deviceTimezone() });
      await syncApp();
    } else {
      if (!state.public_key) return "failed";
      const subscription = await subscribe(state.public_key);
      await saveSubscription(subscription.toJSON(), true, deviceTimezone());
    }
  } catch (error) {
    console.warn("[reminders] could not switch on:", error);
    return "failed";
  }
  writeFlag("device", userId, "on");
  writeFlag("off", userId, null);
  writeFlag("later", userId, null);
  return "on";
}

/** Web Push for this browser without switching the study reminders on (the Super Admin's payment messages). When the
 * permission is not decided yet it must be called from a click; later calls re-send the subscription silently. */
export async function subscribeOnly(publicKey: string): Promise<EnableResult> {
  const permission = Notification.permission === "default" ? await Notification.requestPermission() : Notification.permission;
  if (permission !== "granted") return permission === "denied" ? "denied" : "failed";
  try {
    const subscription = await subscribe(publicKey);
    await saveSubscription(subscription.toJSON(), false, deviceTimezone());
    return "on";
  } catch (error) {
    console.warn("[push] could not subscribe:", error);
    return "failed";
  }
}

/** Once per visit: an existing subscription is re-sent (accounts change, push services rotate), the app gets the plan. */
export async function refreshDevice(userId: string, state: ReminderState): Promise<void> {
  if (plugin()) {
    await syncApp();
    return;
  }
  if (!webPushSupported() || !state.public_key || Notification.permission !== "granted" || readFlag("device", userId) !== "on") return;
  const subscription = await subscribe(state.public_key);
  await saveSubscription(subscription.toJSON(), false, deviceTimezone());
}

export async function testOnDevice(plan?: ReminderPlan | null): Promise<boolean> {
  const app = plugin();
  if (app) {
    const current = plan ?? (await syncApp());
    if (!current) return false;
    await app.test(current.test);
    return true;
  }
  const subscription = await currentSubscription();
  if (!subscription) return false;
  return (await sendTestReminder(subscription.endpoint)).sent > 0;
}

export async function openAppSettings(): Promise<void> {
  await plugin()?.openSettings();
}

/** Logout: this browser / phone stops getting the account's reminders. `token` = the session being closed: the server
 * must get these requests before the session is revoked. */
export async function forgetDevice(token: string | null): Promise<void> {
  try {
    const app = plugin();
    if (app) {
      await app.configure({ enabled: false });
      if (token) await syncAppPlan(false, token); // the account's other Android devices get reminders again
      return;
    }
    const subscription = await currentSubscription();
    if (!subscription) return;
    const endpoint = subscription.endpoint;
    // drop it in the browser too: even if the server is not reached, the push service then answers 410 and it is removed
    await Promise.all([deleteSubscription(endpoint, token), subscription.unsubscribe()]);
  } catch (error) {
    console.warn("[reminders] logout cleanup failed:", error);
  }
}
