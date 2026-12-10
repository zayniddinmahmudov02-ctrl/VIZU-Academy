# VIZU – Google Play release checklist

Status 2026-12-10. Decision (owner, 2026-12-10): **the existing Capacitor app `com.vizuacademy.vizudeutsch` is the Play
candidate** (no TWA, no new package; reasons in `VIZU_ANDROID_AUDIT.md`). Nothing was deployed, pushed, uploaded or published.
Legend: ✅ done and verified · 🟡 prepared / partly · ⛔ blocker · ❔ owner decision.

## Status table

| # | Item | Status | Detail |
|---|---|---|---|
| 1 | Android project | ✅ | `mobile/` (Capacitor 8.5.3). 2026-12-10: Play channel flag `-PvizuStore=play` (`app/build.gradle` resValue `vizu_store`), `MainActivity.markPlayBuild()` adds `VIZU-Play` to the WebView user agent. Default build (no flag) = unchanged APK channel. |
| 2 | PWA readiness | ✅ | Manifest (200, `application/manifest+json`), SW `sw.js` (never caches auth / admin / pay / battle), `/offline`, icons from the official logo, standalone, scope `/`, theme `#0e1834`. Verified on the live site (read-only GET) and in source. Optional: name still "VIZU DEUTSCH" (brief said "VIZU App"), no manifest screenshots. |
| 3 | TWA verification | n/a | Not applicable: the Capacitor route was chosen. The brief's TWA / Bubblewrap project was **not** built. |
| 4 | Digital Asset Links | 🟡 | Live file lists `com.vizuacademy.vizudeutsch` + local release cert `EF:1E:4A:05:…:4E:00:0C`. After Play App Signing, add the Play fingerprint (section "Asset links"). Not done: needs the Play Console. |
| 5 | Target SDK | ✅ | `targetSdk 36 / compileSdk 36 / minSdk 24` in the built APK (`aapt2 dump badging`). Play requires API 36 for new apps and updates from 2026-08-31 (extension to 2026-11-01); **verify** the current rule on submission day (a later API may be required by then). |
| 6 | App signing | 🟡 ⛔ | Artifacts built **unsigned on purpose**: the release key's password is DPAPI-protected in `mobile/keys` (not readable by this session). Owner signs (section "Signing"). Debug key never used for release. |
| 7 | AAB build | 🟡 | `VIZU-DEUTSCH-1.0.2-play-release-UNSIGNED.aab` (versionCode 3, versionName 1.0.2) built; needs signing before upload. `minifyEnabled false` kept (Capacitor reflection; R8 not tested). |
| 8 | APK test | 🟡 | `VIZU-DEUTSCH-1.0.2-play-debug.apk` and unsigned release APK built. **Emulator only** (Android 15, WebView 124): clean install, app loads the live site, user agent ends `VIZU-DEUTSCH-Android VIZU-Play` (checked via DevTools on a throwaway debuggable build). Not re-run: the full 28-check emulator suite for this build. |
| 9 | Real-device testing | ⛔ | **Not done.** No real phone in this session. Open from `mobile-known-issues.md` #4: Sprechen microphone, camera picker, App Links from Telegram. |
| 10 | Microphone / audio | 🟡 | Permissions declared, runtime prompt, emulator-verified in earlier work; real-device recording and Bluetooth not tested. |
| 11 | Payment policy | ⛔ ❔ | `VIZU_GOOGLE_PLAY_PAYMENT_COMPLIANCE.md`: digital products + VC are in scope of Play Billing; manual-receipt flow cannot be shown in the Play build. Owner must choose P1 (consumption-only first release, recommended) / P2 (Play Billing). |
| 12 | Privacy policy | ⛔ | **No privacy page, no terms page exist on the site.** `VIZU_PLAY_PRIVACY_AND_DATA_SAFETY.md` has the structure; legal data and wording are the owner's. |
| 13 | Account deletion | ⛔ | **Not built** (no endpoint, no UI, no public URL). Design in the privacy document, section 4. Mandatory for Play. |
| 14 | Data safety declaration | 🟡 | Draft table ready; final answers depend on 12, 13 and the AI-provider list. |
| 15 | Store listing assets | 🟡 | Texts uz / de / en short descriptions ready (`VIZU_PLAY_STORE_LISTING.md`); icon 512 ✅; feature graphic ✅ (owner to approve); screenshots: 1 real phone screenshot, need ≥ 2 (logged-in screens from a local stack). |
| 16 | Play Console requirements | ⛔ | No developer account yet (see below). |
| 17 | Web changes the Play build depends on | ⛔ | (a) the `isPlayStoreApp()` gate in `native-app-update.tsx` (**done locally, not deployed**): without it the live site shows the "download APK update" prompt inside the Play app (policy: no self-update outside Play); (b) hide purchase UI for P1; (c) privacy / terms / deletion pages. Deploy them **before** submitting the build. |

## Remaining blockers (in order)

1. Privacy policy page, terms page, account deletion (in-app entry + public URL) — build + deploy (owner approval).
2. Payment path decision (P1 / P2) and, for P1, the UI gate for the Play build.
3. Web deploy of the `VIZU-Play` update-prompt gate (already written, local).
4. Sign the AAB with the upload key; enrol in Play App Signing; add the Play certificate to `assetlinks.json`; deploy that file.
5. Play developer account + 12-tester closed test (personal account) / organisation verification.
6. Real-device tests; ≥ 2 more real screenshots; reviewer access (test account decision).
7. Back up the release key offline (`mobile-known-issues.md` #1).

## Signing (owner runs this; the passwords are never printed or stored by Claude)

1. Upload key = the existing release key (`mobile/keys/vizu-deutsch-release.jks`, alias `vizu-deutsch`, copy in `D:\vz_keys`).
2. In a PowerShell session set the four variables from the DPAPI file in `mobile/keys` (see its `README.txt`):
   `VIZU_KEYSTORE_PATH`, `VIZU_KEYSTORE_PASSWORD`, `VIZU_KEY_ALIAS`, `VIZU_KEY_PASSWORD` — session env only.
3. `cd mobile\android; .\gradlew.bat bundleRelease assembleRelease "-PvizuVersionCode=3" "-PvizuVersionName=1.0.2" "-PvizuStore=play"`
   (quote the `-P` values). Check: `apksigner verify --print-certs <apk>` must show `EF:1E:4A:05:…`.
4. **Upload key vs app signing key (important):**
   - *Upload key*: signs what you upload to Play. Can be reset by Google support if lost.
   - *App signing key*: the key Google uses to sign what users receive. With Play App Signing it is held by Google.
   - Users already running the website APK (signed with `EF:1E…`) can only be updated by a Play build signed with the **same
     app signing key**. When creating the app in Play Console choose "use an existing key from a Java keystore" in Play App
     Signing and upload the existing key (Google's PEPK tool exports it encrypted). Then Play installs and APK installs share one
     signature and update each other. If you let Google generate a new app signing key instead, Play users and APK users become
     two separate installs that cannot update each other (and the two fingerprints must both be in `assetlinks.json`).
     **Decide this before the first upload; it cannot be changed later.** Verify the exact option names in the Console.
   - Never commit keystores; they are already ignored (`mobile/keys/`, `*.jks`, `*.dpapi`). Back up the .jks + password offline
     (two copies, different places). Losing it = no more updates for APK installs.

## Asset links (what to upload to the site after signing is final)

`frontend/public/.well-known/assetlinks.json` → served at `https://vizu-deutsch.com/.well-known/assetlinks.json`
(`application/json`, no redirect). Final structure (fingerprints from the Console → App integrity → App signing; **never invent
one, never use the debug fingerprint**):

```json
[{
  "relation": ["delegate_permission/common.handle_all_urls"],
  "target": {
    "namespace": "android_app",
    "package_name": "com.vizuacademy.vizudeutsch",
    "sha256_cert_fingerprints": [
      "EF:1E:4A:05:0C:50:1C:BC:E2:F4:DF:6F:24:48:D9:F3:44:64:FF:36:8B:52:FF:96:68:CE:DC:0B:E5:4E:00:0C",
      "<Play app signing certificate SHA-256 — only if Google generated the key>"
    ]
  }
}]
```
Effect of failure: this app is a Capacitor WebView, so a failed verification only means `https://vizu-deutsch.com` links open in
the browser chooser instead of the app (no URL bar problem as with a TWA). Verify with
`adb shell pm get-app-links com.vizuacademy.vizudeutsch` on a device with a Play install. The file change is a production deploy.

## Install instructions (testing)

- Emulator / device with USB debugging: `adb install -r VIZU-DEUTSCH-1.0.2-play-debug.apk` (debug-signed: uninstall any
  production-signed copy first, signatures differ). Files: `D:\vz_tmp\work\play-release\` (+ `SHA256SUMS.txt`).
- Signed release APK: after signing, `adb install -r`; the Play build never shows the APK update prompt (once the web gate is deployed).

## Google Play Developer account (not created, nothing paid or accepted)

Verify each point at play.google.com/console/about and Play Help before acting:
1. Register with a Google account → choose **personal** or **organisation**. One-time registration fee (US$25, **verify**).
2. Identity verification (government ID, address, phone / e-mail verification; organisations also a D-U-N-S number). Uzbekistan is
   listed as a supported developer location (**verify**).
3. Personal accounts created after 2023-11-13: run a **closed test with ≥ 12 opted-in testers for 14 continuous days** before
   applying for production (confirmed on Play Help 14151465 in this review). Organisation accounts are described as exempt (**verify**).
4. Create the app ("VIZU-DEUTSCH", free), declare free / paid (cannot change free → paid later), complete App content
   (privacy policy, ads, app access, content rating, target audience, data safety, account deletion).
5. Create a testing release (internal / closed), upload the **signed AAB**, enrol Play App Signing as decided above.
6. Store listing (texts, graphics, screenshots), then promote to production and submit for review. Review typically takes
   days; approval cannot be assumed.

## Docs map

`VIZU_ANDROID_AUDIT.md` · `VIZU_GOOGLE_PLAY_PAYMENT_COMPLIANCE.md` · `VIZU_PLAY_PRIVACY_AND_DATA_SAFETY.md` ·
`VIZU_PLAY_STORE_LISTING.md` · this file · existing: `ai-context/android-capacitor.md`, `mobile-*.md`.
