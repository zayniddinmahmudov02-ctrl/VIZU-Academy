# VIZU Android audit (Phase 1 / 2)

Status 2026-12-10. Read-only audit of the repository plus three read-only `GET` requests against the live site
(`/.well-known/assetlinks.json`, `/manifest.webmanifest`, `/sw.js`). Nothing was changed on production, nothing was deployed.
Statements about Google Play rules are from memory of the official documentation and are marked **verify**; they must be
re-checked in the Play Console / Play Help Center before submission.

## 1. The most important finding: an Android app already exists

| | Existing | Requested in the brief |
|---|---|---|
| Technology | **Capacitor 8** shell, WebView loads `https://vizu-deutsch.com` (`mobile/`) | Trusted Web Activity (Bubblewrap) |
| Package ID | `com.vizuacademy.vizudeutsch` (fixed 2026-11-23, rule: "never change it again") | `com.vizuacademy.app` |
| Name | VIZU-DEUTSCH | VIZU App |
| Signing | release key `mobile/keys/` (+ copy `D:\vz_keys`), SHA-256 `EF:1E:4A:05:…:4E:00:0C` | to be created |
| Built | 1.0.0 and 1.0.1, signed APK + AAB, **already published as an APK download on production** (`/download/android`) | nothing |
| Digital Asset Links | live, lists the existing package + release certificate | not present |
| targetSdk / compileSdk | 36, minSdk 24 | 36 or higher |

Consequences: (a) the brief's rule "do not silently change an existing application identity" applies; (b) a second package
means a second app with its own users, no update path from the APK that is already installed, and a second set of
Digital Asset Links entries; (c) the existing app has native features a TWA cannot reproduce (section 4).
**An owner decision is needed before building** (see the end of this document).

## 2. Existing capabilities (verified in source / live)

| Area | State |
|---|---|
| HTTPS | Live, valid (all requests above succeeded over TLS). |
| Manifest | `frontend/src/app/manifest.ts` → `/manifest.webmanifest` (`application/manifest+json`, 200). `id "/"`, `start_url "/"`, `scope "/"`, `display standalone`, `orientation any`, theme + background `#0e1834` (navy), icons 192 / 512 `any` + `maskable`, name **"VIZU DEUTSCH"**, short name "VIZU", category education. Icons come from the owner's logo through `frontend/scripts/generate-brand-assets.py`. |
| Service worker | `frontend/public/sw.js` (200, `Cache-Control: public, max-age=14400`). Network-only for `/api/v1/auth`, `/admin`, `/vizu-pay`, `/payments`, `/battle`, `/app/`; other `/api/v1` GET network-first with cached fallback; `_next/static` cache-first; navigations fall back to cached `/offline`. Tokens never touch the SW. Cache names versioned (`v4`), old caches dropped on activate; `skipWaiting` + `clients.claim` do not touch storage, so an update does not log anyone out. |
| Offline page | `frontend/src/app/offline` and `mobile/www/offline.html` (native shell). |
| Install | Chrome install criteria met (manifest + SW + icons + HTTPS). iOS: Apple meta tags in `layout.tsx` (`ios-pwa.md`). |
| Auth | JWT, roles `UserRole`, all enforced in the backend (`app/api/dependencies/auth.py`). The app only loads the website, so teacher / admin pages stay behind the same server checks. No frontend-only protection is added or removed by an Android shell. |
| Session in the app | Capacitor: AES-256-GCM + Android Keystore (`SecureSessionPlugin`), tokens not in WebView storage (`mobile-authentication.md`). |
| Microphone / camera / files | Declared permissions `RECORD_AUDIO`, `MODIFY_AUDIO_SETTINGS`, `CAMERA` (file picker photo); https downloads → Android DownloadManager. Emulator tested (28 / 28 checks, `mobile-testing.md`); **real-phone mic, camera picker and Telegram App Links still unchecked** (`mobile-known-issues.md` #4). |
| Audio in background | Native `MediaSessionPlugin` + foreground service (lock-screen controls, headset). |
| Back button | `native-back-button.tsx` (dialog first, history, double-press to exit on panel roots). |
| Offline / network | Native offline screen + `network-status.tsx` banner. |
| App Links | intent filter `autoVerify` + live `assetlinks.json` (200, `application/json`). |
| Payments | VIZU Pay, **manual gateway** (student pays outside the app, uploads a receipt / reference, staff approve). VIZU Coin packages are bought the same way; cash-out is closed (`VIZU_COIN_COMPLIANCE_READINESS.md`). Prices come only from `services/vizu_pay/offers.py`. |

## 3. Gaps (apply to **any** Android route, TWA or Capacitor)

| # | Gap | Evidence | Severity for Google Play |
|---|---|---|---|
| G1 | **No privacy policy page and no terms page** in the frontend (no route, no text match for Privacy / Maxfiylik / Datenschutz / Nutzungsbedingungen). | `frontend/src/app` route list | **Blocker**: Play requires a public privacy-policy URL and the in-app link. |
| G2 | **No account deletion**: no student-facing endpoint or UI (only `DELETE /users/me/photo`, chat message delete). Accounts can be created. | `backend/app/api/users/router.py`, `(dashboard)/settings` | **Blocker**: Play requires in-app deletion plus a web URL for apps with account creation (**verify**). Design must respect the immutable VC ledger and payment records (see section 6). |
| G3 | **Payment policy not reviewed for Play** (digital courses, VC, mock tests paid outside Play Billing). | `VIZU_GOOGLE_PLAY_PAYMENT_COMPLIANCE.md` (to be written) | **Potential blocker**: could force removal of checkout in the Play build or a Billing integration. Decision for the owner. |
| G4 | **Push notifications not built** (no Firebase, no device-token table). In-app bell works. | `mobile-notifications.md` | Not a blocker. Needs Firebase project + FCM service account + backend work (a production change). |
| G5 | Blob downloads (PDF generated in the page) ignored by the native download listener. | `mobile-known-issues.md` #5 | Quality. |
| G6 | Manifest `name` is "VIZU DEUTSCH", the brief asks for "VIZU App". Changing it renames the installed iOS PWA too and the SW cache version must be bumped. | `manifest.ts`, `sw.js` | Cosmetic; owner choice. |
| G7 | Manifest has no `screenshots`, `shortcuts`, `prefer_related_applications`. | `manifest.ts` | Optional (richer install UI). |
| G8 | `assetlinks.json` lists only `com.vizuacademy.vizudeutsch` + the **local** release certificate. Play App Signing re-signs with a Google-held key: its fingerprint must be added after the first upload. | live file | Needed for verified App Links / TWA. Production file change = deploy (owner approval). |
| G9 | Release key backup exists only on two folders of the same disk (owner task, `mobile-known-issues.md` #1). | docs | Risk, not a Play requirement (Play App Signing can hold the app key). |

## 4. TWA compatibility (what a Bubblewrap app would and would not do)

| Need | TWA | Existing Capacitor shell |
|---|---|---|
| Loads the live site, no second backend | yes | yes |
| Requires Chrome (or another TWA browser) on the phone | **yes**; otherwise falls back to a Custom Tab | no (own WebView) |
| Microphone (Dialog, Sprechen) | Chrome permission prompt per site; no `RECORD_AUDIO` in the APK needed | `RECORD_AUDIO` + WebView delegation (works, emulator-verified) |
| File upload / camera picker | Chrome | WebView chooser (works) |
| Downloads (certificates) | Chrome download manager | DownloadManager |
| Session storage | Chrome cookies / localStorage (token in `localStorage`; **no Keystore encryption**) | Keystore-encrypted |
| Lock-screen media controls | Chrome Media Session (needs the page to use the Media Session API; the page currently uses the native plugin) | native plugin |
| Back button | browser history; leaves at the history root; **no** "press twice" handling | custom |
| Offline screen | SW `/offline` only after one online visit | native `offline.html` |
| Push | Web Push via Chrome notification delegation (needs web-push server code) or FCM | FCM plugin (nothing built) |
| Verification | needs Digital Asset Links for the final package + Play App Signing fingerprint; on failure Chrome shows a **URL bar** (Custom Tab) — an unverified TWA must never be released | App Links only change link handling |
| `targetSdk` 36 | supported by current Bubblewrap / `androidbrowserhelper` (**verify versions**) | already 36 |

A TWA is lighter and gives Chrome's engine (always current WebView), but it **drops** Keystore session storage, the lock-screen
player and custom back handling that the website already adapts to (`use-native-media.ts`, `token.ts`, `native-back-button.tsx`
detect the Capacitor shell by user agent `VIZU-DEUTSCH-Android`; in a TWA they would run their browser path).

## 5. Known limitations of the environment

- A real device is not available to this session; only the Android 15 emulator (`vizu35`, WebView 124). Real-device claims will not be made.
- No Google Play Console access is assumed. No payments, accounts, uploads or agreements will be made.
- The sandbox can read the production site over HTTPS only for public GETs; nothing was posted.

## 6. Recommended implementation

1. **Keep one Android identity.** Prepare the existing `com.vizuacademy.vizudeutsch` shell for Play: bump version, confirm target
   API 36 against the current Play requirement, produce a signed AAB, decide App Signing (upload the existing key as upload key,
   let Play hold the app-signing key) and add the Play App Signing SHA-256 to `assetlinks.json` next to the current fingerprint.
   Reasons: keeps installed APK users on an update path, keeps the native features, no second app to maintain.
2. Build the TWA only if the owner wants it **in addition** (new package `com.vizuacademy.app`, new key, new asset-link entry),
   accepting the loss of native features in section 4.
3. Independent of 1 / 2, build before any Play submission (website changes, additive, need owner approval to deploy):
   privacy-policy and terms pages (text supplied or approved by the owner, no invented legal data), student account deletion
   (request flow + web URL; see below), Play-specific handling of checkout after the payment review.
4. Account deletion design constraints: VC ledger is immutable and uses plain user ids, payment orders are accounting records,
   audit rows reference users. Deletion must therefore be "delete / anonymise personal data (name, phone, e-mail, photo, chat,
   recordings, AI conversations) and disable login, keep minimal non-personal financial records", with the retention rule stated in
   the privacy policy. No production account may be deleted while testing.
5. Payment: write `VIZU_GOOGLE_PLAY_PAYMENT_COMPLIANCE.md` (Phase 8); no change to the production payment system without approval.

## 7. Decision needed from the owner

The brief and the repository disagree on the app identity (section 1). Options: **A** (recommended) prepare the existing
Capacitor app for Play; **B** build the requested TWA as a second app `com.vizuacademy.app`; **C** both (TWA in `android/` as
an experiment, Capacitor stays the production line). Until this is decided only documents that apply to both are written.
