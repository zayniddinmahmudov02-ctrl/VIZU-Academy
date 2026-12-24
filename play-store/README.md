# Google Play: what is ready and what only the owner can do (2026-12-24)

Folder contents: `icon-512.png`, `feature-graphic.png` (1024x500), `screenshots/` (8 phone screenshots, 1071x2080, Uzbek UI, demo data, no personal data),
`listing.md`, `data-safety.md`, `app-access.md`, `content-rating.md`. The release file is NOT in git:
`D:\vz_tmp\work\play-release\VIZU-DEUTSCH-1.0.3-play-release-UNSIGNED.aab` (package `com.vizuacademy.vizudeutsch`, versionCode 4, versionName 1.0.3,
targetSdk 36, minSdk 24, built with `-PvizuStore=play`). It is **unsigned** on purpose: the release key password is protected on the owner's PC.

## 1. Sign the AAB (you type the password, nobody else sees it)

```powershell
$env:JAVA_HOME = 'D:\Android\jdk-21'; $env:ANDROID_HOME = 'D:\Android\Sdk'; $env:GRADLE_USER_HOME = 'D:\Android\.gradle'
$env:VIZU_KEYSTORE_PATH = 'D:\Projects\VIZU-Academy\mobile\keys\vizu-deutsch-release.jks'
$env:VIZU_KEY_ALIAS = 'vizu-deutsch'
$pw = Read-Host 'Keystore password' -AsSecureString
$env:VIZU_KEYSTORE_PASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($pw))
$env:VIZU_KEY_PASSWORD = $env:VIZU_KEYSTORE_PASSWORD   # same password for the key (change if yours differs)
cd D:\Projects\VIZU-Academy\mobile\android
.\gradlew.bat bundleRelease "-PvizuVersionCode=4" "-PvizuVersionName=1.0.3" "-PvizuStore=play"
# result: app\build\outputs\bundle\release\app-release.aab (signed with the SAME key as the website APK)
```

Check the signature: `D:\Android\jdk-21\bin\keytool.exe -printcert -jarfile app-release.aab` must show SHA-256
`EF:1E:4A:05:...:E5:4E:00:0C` (the value in `frontend/public/.well-known/assetlinks.json`). Never commit the keystore or the password.

## 2. Play Console steps (cannot be done from code)

1. Create the developer account (personal) and finish the identity verification.
2. Create the app: name "VIZU-DEUTSCH: Nemis tili", default language Uzbek, app (not game), free.
3. **Play App Signing**: before the first upload choose "use an existing key from a Java keystore" (export it with Google's PEPK tool and upload the
   encrypted file). Then Play and the website APK share one signature and APK users can update from Play. If you let Google generate the key instead:
   copy its SHA-256 from Play Console → Setup → App signing and ADD it as a second value to `sha256_cert_fingerprints` in `assetlinks.json` (never remove
   the first one), then deploy the site.
4. Store listing: texts from `listing.md`, graphics from this folder; privacy policy https://vizu-deutsch.com/privacy.
5. App content: Data safety (`data-safety.md`, deletion URL https://vizu-deutsch.com/delete-account), content rating and target audience
   (`content-rating.md`), app access (`app-access.md`), ads = none, **foreground service declaration**: type "mediaPlayback" — plays the music / audio lessons
   while the screen is off (say exactly that, optionally record a short video of the music player with the notification).
6. Payments: the Play build is consumption only (no purchase UI), so no Play Billing is needed. Do not add card-payment links or "buy on the website" texts
   to the Play build. Students who bought on the website log in and use what they bought.
7. Closed test (personal accounts created after Nov 2023): at least 12 testers opted in for 14 continuous days before you can apply for production access.
   Check the current numbers in Play Console (Google changes them). Upload the signed AAB to a Closed testing track, add testers by e-mail list or Google Group.
8. After the closed test: "Apply for production", answer the questions, release.

## 3. Message for testers (Uzbek, send in Telegram)

> Assalomu alaykum! VIZU-DEUTSCH ilovasining Google Play'dagi sinov (closed test) bosqichiga yordam bering. 1) Quyidagi havola orqali sinovchi bo'ling: [havola].
> 2) Ilovani Google Play'dan o'rnating va kamida 14 kun o'chirmang. 3) Ilovani vaqti-vaqti bilan oching: bir-ikki dars ko'ring, mashq bajaring.
> Muammo bo'lsa menga yozing. Gmail manzilingizni yuboring — sizni ro'yxatga qo'shaman. Rahmat!

(Collect the testers' Gmail addresses; Google needs ≥ 12 who stay opted in for 14 days.)

## 4. Known limits

- Not tested on a real phone with the Play build (the web UI was verified in a phone-size browser with the Play marker; the AAB was built, not installed).
- Google may reject a thin WebView wrapper ("minimum functionality"): the app has native audio service, file download, microphone / camera bridges, but the
  content is the website. Keep the store description factual.
- The 30-day deletion period and the 13+ audience are owner decisions (see `data-safety.md`, `content-rating.md`).
