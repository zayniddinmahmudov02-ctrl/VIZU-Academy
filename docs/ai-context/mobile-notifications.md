# Mobile notifications

Status 2026-12-27: **study reminders** reach closed sites and the closed app (details: module-registry §34). Web = Web Push with VAPID
(`sw.js`); Android app = alarms scheduled on the phone from the server's plan (the WebView has no Web Push); iPhone = Home-Screen app only.

In-app notifications (bell, `/notifications`, backend `notifications` + admin `/admin/notifications`) are unchanged and are **not** pushed.
Server push into the Android app (announcements, new lesson, Battle, certificate) would still need: a Firebase project from the owner →
`google-services.json`, `@capacitor/push-notifications`, a FCM service-account key on the server, a device-token table.
