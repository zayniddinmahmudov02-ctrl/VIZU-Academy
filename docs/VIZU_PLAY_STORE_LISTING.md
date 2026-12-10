# VIZU – Google Play store listing (draft)

Status 2026-12-10. Text drafts for the owner to approve. They deliberately **do not mention prices, buying or payment**
(see `VIZU_GOOGLE_PLAY_PAYMENT_COMPLIANCE.md`, option P1). Limits checked: title ≤ 30, short description ≤ 80, full ≤ 4000.

## App name

The installed app is called **VIZU-DEUTSCH** (launcher label, brand, package `com.vizuacademy.vizudeutsch`). Your brief
asks for "VIZU App". Recommended Play title: **VIZU-DEUTSCH** (matches the icon label; Play dislikes titles that differ from
what the user installs). To use "VIZU App", change `app_name` in `mobile/android/app/src/main/res/values/strings.xml` and
rebuild; the package id never changes.

## Short descriptions (≤ 80 characters)

Your sentence is 85 characters, 5 over the limit, so it was shortened:

| Lang | Text | Chars |
|---|---|---|
| en | Learn German with courses, AI tools, speaking practice and digital exams. | 73 |
| de | Deutsch lernen mit Kursen, KI-Tools, Sprechtraining und digitalen Prüfungen. | 76 |
| uz | Nemis tili: kurslar, AI vositalar, gapirish mashqlari va raqamli imtihonlar. | 76 |

## Full description – Uzbek (uz-UZ)

VIZU-DEUTSCH — nemis tilini A1 dan C1 gacha o'rganish uchun yagona ilova.

• Kurslar: A1, A2, B1, B2 va C1 darajalari, video darslar va tartibli o'quv yo'li.
• Imtihonga tayyorgarlik: VIZU-Multilevel darajani aniqlash testi, Goethe va boshqa model testlar, Lesen, Hören, Schreiben va Sprechen mashqlari.
• VIZU Dialog: ovozli suhbat mashqlari — talaffuzingiz tekshiriladi.
• AI ustoz va "Ustozga savol": savollaringizga tushunarli javoblar.
• O'yinlar: VIZU Battle, Dame (shashka), krossvord va so'z o'yinlari bilan lug'atni mustahkamlang.
• Wörterbuch (lug'at), kitoblar, musiqa va filmlar bo'limi.
• Guruhlar va sinf xonasi: o'qituvchi bilan birga o'qing, topshiriqlarni bajaring.
• Yutuqlar, medallar va sertifikatlar: o'sishingizni kuzating.
• Telefon va planshetda qulay, o'zbek, nemis, ingliz va rus tillarida interfeys.

Ilova mikrofondan faqat siz yozishni boshlaganingizda foydalanadi. Hisobingiz va o'quv natijalaringiz saytdagi bilan bir xil.

## Full description – German (de-DE)

VIZU-DEUTSCH — deine Lernplattform für Deutsch von A1 bis C1.

• Kurse: Niveaus A1, A2, B1, B2 und C1 mit Videolektionen und klarem Lernpfad.
• Prüfungsvorbereitung: VIZU-Multilevel-Einstufungstest, Goethe- und weitere Modelltests, Übungen zu Lesen, Hören, Schreiben und Sprechen.
• VIZU Dialog: Sprechübungen im Gespräch — deine Aussprache wird geprüft.
• KI-Lehrer und „Frage an die Lehrkraft“: verständliche Antworten auf deine Fragen.
• Spiele: VIZU Battle, Dame, Kreuzworträtsel und Wortspiele festigen den Wortschatz.
• Wörterbuch, Bücher, Musik und Filme.
• Gruppen und Klassenraum: gemeinsam mit der Lehrkraft lernen und Aufgaben abgeben.
• Erfolge, Medaillen und Zertifikate zeigen deinen Fortschritt.
• Für Smartphone und Tablet, Oberfläche auf Usbekisch, Deutsch, Englisch und Russisch.

Die App nutzt das Mikrofon nur, wenn du eine Aufnahme startest. Dein Konto und dein Lernstand sind identisch mit der Website.

(The Russian / English interface claim must match the site languages UZ / DE / EN / RU, which the welcome screen shows.
Remove any line whose feature the owner does not want promoted. "Zertifikate" = platform certificates, not an official Goethe
certificate — say so if the owner wants the wording explicit.)

## Promotional text / what's new (en, ≤ 500)

"Version 1.0.2: Google Play edition of VIZU-DEUTSCH. Courses A1–C1, exam practice, VIZU Dialog speaking practice and AI tools
in one app."

## Category and tags

Category recommendation: **Education**. Tags: Language learning, Education. Content rating: complete the IARC questionnaire
truthfully (user-to-user communication: Global Chat and groups; user-generated content: chat messages; no gambling).
Target audience: owner decision (Families policy if under 13).

## Graphics (generated from the owner's official logo; the logo itself is never redrawn)

| Asset | File | Status |
|---|---|---|
| App icon 512×512 | `D:\vz_tmp\work\play-release\store-assets\app-icon-512.png` (copy of `frontend/public/branding/icon-512.png`) | ready |
| Feature graphic 1024×500 | `…\store-assets\feature-graphic-1024x500.png` (official tile on brand navy `#0e1834`, text) | ready, owner to approve the tagline |
| Phone screenshots (min 2, 16:9–9:16, 1080×2400 emulator) | `…\screenshots\emulator-phone-01-start.png` = **real capture** of the app start screen, Android 15 emulator | **1 of ≥ 2**. The rest needs a logged-in student on a **local** stack (never production accounts): dashboard, course, Dialog, exam. Not fabricated. |
| 7" / 10" tablet screenshots | — | not taken (no tablet AVD); optional unless the app is offered as tablet-optimised |

## Console fields checklist

Privacy policy URL, account-deletion URL, support e-mail (visible), website, app access (login required: provide Play reviewers a
**test account on production** → owner decision; the project forbids test users on production, so this needs an explicit owner-created
reviewer account or a reviewer-only demo), ads declaration (no ads), data safety (`VIZU_PLAY_PRIVACY_AND_DATA_SAFETY.md`),
content rating, target audience, news / health / financial declarations (none; VC cash-out is closed), government-app: no.
