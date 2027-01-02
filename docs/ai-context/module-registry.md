# Module registry

Updated 2026-11-24 (§ 13c My Teacher) · checked against the repo (Wortschatz / Lesen / Schreiben: A2 module separation; see `current-state.md`).
Sources: directory listings of `backend/app/{api,services,models}`, `frontend/src/{app,features,components}`,
`backend/tests`, `app/main.py`, `core/security/roles.py`, and the files named below.
`(?)` = not checked in code yet — verify before relying on it. Paths: `be/` = `backend/app/`, `fe/` = `frontend/src/`.
API prefixes are listed without `/api/v1` (every router is mounted bare and under `/api/v1`).

## 1. Authentication & Users

- **Purpose:** register/login by email or phone, JWT access + refresh tokens, "remember me", session
  revocation, Telegram login, login history, rate limiting, profile/settings.
- **Backend:** `be/api/auth/router.py` (`/auth`), `be/api/users/router.py` (`/users`),
  `be/api/admin/users_router.py` (`/admin/users`); services `be/services/auth/{service,identifier,rate_limit}.py`;
  deps `be/api/dependencies/auth.py`; roles `be/core/security/roles.py`.
- **Tables:** `users`, `refresh_tokens`, `login_history`, `auth_rate_limit_events`, `user_languages`, `user_tags`.
- **Frontend:** `fe/app/(auth)/{login,register,forgot-password,reset-password}`, `fe/features/auth/`,
  `fe/features/profile/`, settings `fe/app/(dashboard)/settings`. Profile photo: `POST /users/me/photo` (+ optional square crop `crop_x/y/size`)
  → `be/services/profile_photo.py` (Pillow decode, type = declared MIME, ≥96 px, EXIF orientation, 512×512 WebP, random name in
  `uploads/avatars/`); browser cropper `fe/features/profile/{components/photo-cropper.tsx,utils/photo-crop.ts}`; `DELETE /users/me/photo`.
  The same photo is the Battle player picture.
- **Tests:** `test_auth*`, `test_remember_me`, `test_session_revocation`, `test_login_email_case_insensitive`,
  `test_telegram_login`, `test_telegram_init_data_validation`, `test_route_protection`, `test_security_hardening`, `test_profile_photo`.
- **Rules:** admin panel login needs the second factor `SUPER_ADMIN_VERIFICATION_PASSWORD`
  (`docs/super-admin-verification-secret.md`); token storage plan `docs/auth-token-storage-plan.md`.
- **Sign-in pages are Uzbek only (2026-11-29, owner):** `use-translation.ts` forces `uz` on `isAuthPage` paths (`lib/auth-redirect.ts`), no language
  switcher there, stored choice untouched; register form has Ism + Familiya (sent as `full_name`, API unchanged); login / register keep `?next=`
  (`auth-links.tsx`); server errors always map to a translation key (no "user not found" vs "wrong password" split: one safe message). E2E login
  helper uses the Uzbek labels (also the admin step "Admin paroli" / "Tasdiqlash").
- **Telegram bot sign-in; phone verification left the site (2026-12-30, DEPLOYED `19c5796c` incl. the course bot; bot changes not committed in its repo):** Android app: `fe/components/pwa/native-deep-link.tsx` + `features/mobile-app/utils/app-link.ts` open a tapped `/login/telegram#<code>` link. button on `/login` + `/register` → `t.me/vizu_academy_bot?start=login` → the course bot (`telegram-cours2026`: `handlers/site_login.py`, `services/site_login.py`, `states/site_login.py`) asks for a name, calls `POST /auth/telegram-bot/link` (header `X-Vizu-Bot-Secret`; site `TELEGRAM_LOGIN_SECRET`, bot `SITE_LOGIN_SECRET`) and sends a one-time link `/login/telegram#<code>` (10 min, once, only the hash stored) → name shown, button → tokens. Service `be/services/auth/telegram_bot_login.py`, table `telegram_logins` (own identity, NOT `users.telegram_id`, so a leaked bot token cannot open these accounts; Mini App answers 401 `USE_BOT_LOGIN` for them), accounts `tg_<id>@telegram.local`, staff keep password sign-in. UI: `fe/features/auth/components/{auth-shell,auth-tabs,vizu-penguin,telegram-login-button,telegram-link-card}.tsx`, `.auth-theme` (white / orange) in `globals.css`. Removed: register phone field, dashboard banner, Settings card; `/verify-phone` forwards while the switch is off (backend + admin page kept, dormant). Tests `test_telegram_bot_login`, `test_telegram_login_migration`, E2E `telegram-login`. **Turning `PHONE_VERIFICATION_REQUIRED` on again needs the register phone field back.**
- **Phone verification (2026-12-10, overlay 99 DEPLOYED, dormant until provider settings exist):** Telegram contact share + SMS OTP, migration `c4e8b2a7d915`. Backend `be/services/verification/` (`service`, `otp`, `rate_limiter`, `telegram_bot`, `settings`, `admin`, `providers/{mock,eskiz}`), routers `api/auth/phone_verification.py` (`/auth/phone-verification`), `api/auth/telegram_webhook.py` (`/telegram/verification-webhook`, secret header), `api/admin/phone_verification_router.py`; table `phone_verification_challenges` + `users.phone_verified_*`. Frontend `fe/features/verification/`, `/verify-phone`, dashboard banner, admin `/admin/authentication/verification`. Tests `test_phone_verification_*`. Docs `docs/VIZU_PHONE_VERIFICATION.md`. `ensure_verified_for` is not wired into any flow yet; Eskiz adapter not live-tested. **Mandatory for ALL users (2026-12-10, overlay 100 DEPLOYED with the switch OFF in the server `.env`, migration `d5a1f7c3e9b2`):** `services/verification/enforcement.py` + `get_current_user` gate (403 `PHONE_VERIFICATION_REQUIRED`, exempt: `get_current_user_unverified_ok`), switch `PHONE_VERIFICATION_REQUIRED` (env, default true), registration needs a phone, `/verify-phone` moved to the `(verify)` route group (`VerifyShell`), guards + axios 403 handler redirect there, full admin page (users, health, overrides, limits), E2E `e2e/tests/phone-verification-mandatory.spec.ts`, read-only audit `app.scripts.phone_verification_audit plan`, activation checklist in `docs/VIZU_PHONE_VERIFICATION.md`. **2026-12-11 (local, not deployed):** hourly retention job services/verification/retention.py (hashes of dead challenges cleared after 24 h, rows deleted after PHONE_VERIFICATION_RETENTION_DAYS=365), public page /privacy (eatures/verification/components/privacy-view.tsx, keys erify.privacy*), phone_verification_audit duplicates (masked), Eskiz status mapping checked against the official collection. **2026-12-11 Play Mobile (local, not deployed, no credentials):** primary SMS provider `SMS_PROVIDER=playmobile` (`providers/playmobile.py`, official `send.smsxabar.uz/broker-api/send`, Basic auth; ambiguous outcomes keep the challenge pending, never auto-retried; delivery reports via `api/auth/sms_callback.py` + `services/verification/delivery.py`; admin readiness without any request; tests `test_playmobile_{provider,flow,callback}.py`, E2E `playmobile-verification-admin.spec.ts`). **2026-12-12 OPTIONAL (owner request):** `PHONE_VERIFICATION_REQUIRED` default false (+ server `.env` false), `/verify-phone` skip button (`verify-skip`, only while the switch is off), new registrations land there once, register phone field optional, Settings card `phone-verification-settings-card.tsx` (`settings-phone-verification`); E2E `phone-verification-optional.spec.ts`; the enforced mode above is unchanged when the switch is true.
- **Issues:** `SUPER_ADMIN_VERIFICATION_PASSWORD` not set on production (see known-issues).
- **Refresh transport handling (2026-12-18, local, not deployed):** the two frontend API clients now treat only refresh HTTP 401 as an invalid token; network and other HTTP failures propagate without clearing stored tokens. See `NETWORK_AUDIT_REPORT.md` and `NETWORK_FIX_REPORT.md`.

## 2. LMS & Digital Courses

- **Purpose:** the A1–C1 course system: levels, lessons, 10 competencies per lesson, resources, lock/unlock,
  purchase gate. Architecture doc: `docs/lms-architecture.md`.
- **Backend:** `be/api/lms/router.py` (`/lms`), `be/api/lms/admin_router.py` (`/admin/lms`); services
  `be/services/lms/{structure,access,progress,resources,grammar_text_only}.py`; content import
  `be/api/content_import/router.py` (`/admin/content-import`) + `be/services/content_import/`.
  Legacy CRUD still mounted: `/courses`, `/modules`, `/lessons`, `/languages`.
- **Tables:** `courses`, `modules`, `lessons`, `lesson_competencies`, `learning_resources`,
  `student_competency_progress`, `content_imports`, `kompetenzen`.
- **Frontend:** student `fe/app/(dashboard)/kurse/[level]`, `fe/app/(dashboard)/lektion/[lessonId]/[kompetenz]`,
  `fe/components/lms/*`, `fe/features/lms/services/lms-service.ts`; admin `fe/app/admin/{lms,kurse,levels,lessons,modules}`,
  `fe/features/admin/components/{lms,lms-course}/`.
- **Tests:** `test_lms_unit`, `test_lms_multilevel`, `test_lms_visit_race`, `test_lesson*` (incl.
  `test_lesson_purchase_gating`), `test_section_*`; E2E `lesson-gating.spec.ts`.
- **Rules:** `LEVEL_LESSON_COUNTS` A1 14 · A2 14 · B1 20 · B2 30 · C1 22; `COMPETENCY_ORDER` EINFUEHRUNG,
  WORTSCHATZ, GRAMMATIK, LESEN, HOEREN, SPRECHEN, SCHREIBEN, UEBUNGEN, ABSCHLUSSTEST, ZUSAMMENFASSUNG.
  Draft lesson → 404, locked → 403 `LESSON_LOCKED`. A competency with no published content does not count.
- **Purchase gate (one place):** `lms/access.lesson_access` → `vizu_pay/access.can_access_lesson`; every lesson-content
  endpoint (`require_lesson_access` / `ensure_lesson_open`), video + resource stream tokens and the legacy
  `/quiz-questions` `/quiz-options` lists (`services/quiz/student_view.py`) use it. First lesson of a released level free
  (`free_lessons`, card `free` → "Bepul"); lesson 2+ → 403 `PREMIUM_REQUIRED` unless an APPROVED, unexpired order covers
  the level (A1–C1 snapshot opens B2/C1 when released); `LEVEL_SALES_CLOSED` only when no ACTIVE package opens the level
  (`offers.level_purchasable`). `is_preview` opens only videos without a lesson. UI: closed card / direct URL opens
  `lms-purchase-modal` ("Kursni davom ettirish uchun xarid qiling!", Xarid qilish → `/purchases/video-courses` (was `/angebote`), Ortga qaytish).
- **Google Play preparation (2026-12-24, branch `play-store-release`):** (1) *Play build = consumption only* (P1 of `VIZU_GOOGLE_PLAY_PAYMENT_COMPLIANCE.md`): `fe/features/mobile-app/utils/play-build.ts` (`isPlayHiddenPath`: purchases, vizu-pay, angebote, coin-shop, wallet, my-products; `PLAY_TEXT_REPLACEMENTS` swapped by `useTranslation` when the UA has `VIZU-Play`) + `hooks/use-play-build.ts`; the dashboard layout redirects hidden pages to `/dashboard`, sidebar / mobile nav / hub card / global search drop them; prices, buy buttons, renew / enrol, payment status, checkout and VC-shop entries are hidden for EVERY user of the Play build (no reviewer cloaking); website and APK unchanged, backend unchanged; neutral text `weg.playLocked`. (2) *Account deletion:* table `account_deletion_requests` (migration `b4d8f2a6c1e9`), `be/api/account/router.py` (`POST /account/deletion-request` public + rate limited, `GET /account/deletion-status`, `POST /account/deletion-request/me` password re-entered), `be/services/account/{deletion,anonymize}.py`, script `app/scripts/account_deletion.py plan | apply --backup-dir --confirm` (anonymises STUDENT accounts, never staff; recordings / receipt files are NOT removed by the tool), `fe/features/account-deletion/`, public page `/delete-account`, Settings card, `/privacy` rewritten from the real data collection (keys `account.priv*`). Tests `test_account_deletion.py`, `tests/unit/play-build.test.mjs`. (3) *Android:* 1.0.3 / code 4 unsigned Play AAB, folder `play-store/` (listing, data safety, app access, content rating, graphics, screenshots, README with the owner's manual steps). The Gradle wrapper must stay 8.14.3 (9.x breaks AGP 8).
- **A1 / A2 book pages (2026-12-25):** same mechanism for A1 and A2 (`b1_book.LEVELS`; data `app/data/{a1,a2}_pages`, storage `app/protected_storage/{a1,a2}-book/{pages,audio}`, task ids `a1b-…` / `a2b-…`, `b1_book_tasks --level`, `b1_old_edition_cleanup --level`). Lesen / Hören / gap Grammatik are graded; answers that are whole sentences are free `text` cells (grammar ones go to the AI-checked `gram` task). Layouts are generated outside git (`D:\vz_tmp\work\a12\gen.py` + per-page overrides).
- **B1 book pages (2026-12-25, branch `b1-pages`, local only):** B1 lessons with `app/data/b1_pages/lektionNN.layout.json` show the owner's book PDF pages (rendered to private storage `app/protected_storage/b1-book/{pages,audio}`) with cells on top (`components/b1-book/*`, shown by `weg-lesson-client.tsx` via `useB1Layout`, 404 -> old view). Keys (`lektionNN.keys.json`) never leave the server; Lesen keys are unconfirmed (source: owner's kalit PDF + sample). Stage 2 (done locally): cells autosave to `b1_book_answers`, Lesen / Hören graded on the server (`services/b1_book/answers.py`, hidden until keys are `confirmed`), hand-ins of the other sections through Writing / Speaking rows `b1b-LNN-<task>` (`scripts/b1_book_tasks.py`), `weg.py` `_book_*` helpers. Endpoints `api/b1_book/router.py`. Stage 3 (local): lessons 2-3 + Wiederholung 1 (`wiederholung` section of lesson 3, cells `w1*`, tasks `b1b-W01-*` so they never count in the lesson's 100 points); cell types `tf` / `gap` / `choice` (a/b/c) are graded, `text` is free; a Grammatik with graded cells is closed (L3), with only `text` cells it is a teacher hand-in (L1, L2). Stage 4: lessons 4-20 + W2-W6 (`w{k}_*` tasks, `b1b-W0k-*`) + Yakuniy (`w7_*`, pp. 546-559, tab Wiederholung of lesson 20); block `notes` = free answer box for pages whose cells could not be placed (`cells_of` counts it as a note).
- **B2 book pages (2026-12-26, deployed `603d5075`):** same mechanism as A1-B1 (`b1_book.LEVELS`; data `app/data/b2_pages`, storage `app/protected_storage/b2-book/{pages,audio}`, task ids `b2b-…`, titles in `scripts/book_lesson_titles.py`). Book page = printed page + 10. Lessons 21-30 have a Modelltest as Lesen / Hören; Unterricht 0 (pages 4-10) is not part of the course; no videos and no Musterlösung pages yet. Gap cells may carry `hint` (the printed "(n)"). B2 closing test opens lesson 30 `?sheet=lesen`. `SubmitBar` awaits `saveNow()` before a closed hand-in (all levels).
- **C1 book pages (2026-12-26, deployed `54145b40`):** same mechanism (`b1_book.LEVELS`; data `app/data/c1_pages`, storage `app/protected_storage/c1-book/{pages,audio}`, task ids `c1b-…`, titles `C1_BOOK` in `scripts/book_lesson_titles.py`). 22 lessons, 7 Wiederholung + closing test. A C1 Wiederholung has graded cells plus a written "Umformen" hand-in (`c1b-W0k-s`), so `b1-answers.tsx` keeps the `text` cells of a closed sheet editable until handed in. No C1 videos yet. Layout generator outside git: `D:\vz_tmp\work\c1\gen_c1.py`.
- **Mein Weg tests (2026-12-26):** `wegUnits(level)` (`fe/features/lms/weg.ts`) is the one list of Wiederholung / closing-test units, as in the books' contents (a Wiederholung after every third lesson, `Y` after the last; A1 / A2 4 + 1, B1 6 + 1, B2 10 + 1, C1 7 + 1). The level panel lists them (four per row), the map stars show them for `WEG_BOOK_LEVELS` (A1-C1), they open lesson `after` with `?sheet=wiederholung`. Scripts: `book_lesson_titles plan | apply` (titles per the new books), `lesson_video_replace plan | apply` (swap one lesson video's file, old file moved to a backup dir). Tests `test_book_course_scripts`, unit `weg.test.mjs`, E2E `weg-slides.spec.ts`.
- **Mein Weg (2026-12-24, owner's design `design/mein-weg.html`):** `/kurse` starts with the map `fe/components/weg/weg-map.tsx` (road Uzbekistan → Deutschland,
  a "Start" circle (opens A1), then per level one numbered dot per lesson followed by that level's circle (reached after them) A1 blue · A2 green · B1 fire · B2 burgundy · C1 violet with progress rings, panel `weg-level-panel.tsx`; counts from
  `GET /lms/levels`, lesson cards `GET /lms/levels/{level}` only for levels with progress + the open one); the old card grid / "Mening kurslarim" tabs were REMOVED 2026-12-24 (lessons open only through the map, ONE click on a numbered dot opens `/weg/[lessonId]` — closed lessons with their purchase sheet; the level circle opens the panel; `/kurse/[level]` now redirects to `/kurse`, `lms-level-client.tsx` / `LmsLevelCard` are unused; "my online courses" list stays under the map; access / price / payment status / enrol + renew moved into the level panel as `SaleStrip` in `weg-level-panel.tsx`, hidden in the Play build). Sheets of `/weg/[lessonId]` read like book slides (2026-12-24): `.weg-slide` (`globals.css`, `zoom` 1.12 / 1.25 ≥ 1024 px, frames in the level colour), `WegLayout.slide` makes `LessonHeader` render nothing and `LessonSection` card-less, pictures only on Frage / Lesen / Hören / Schreiben / Sprechen through `components/weg/weg-illustration.tsx` (big framed), none on Wortschatz / Grammatik / Natijalar (also CSS-hidden). On a phone (<768 px, `matchMedia` via `useSyncExternalStore`) the map is VERTICAL (`verticalRoad()`, viewBox `-30 70 480 1730`, bigger dots, no sideways scroll); ≥768 px keeps the landscape 1200x850 road. Lesson view
  `fe/app/(dashboard)/weg/[lessonId]` = A4-landscape sheets (Video, Wortschatz, [Frage des Themas A2–C1], Grammatik, Lesen, Hören, Schreiben, Sprechen,
  Natijalar) that reuse `LmsCompetencyContent` (same APIs, server grading); `WegLayoutProvider` (`lesson-player/common/weg-context.tsx`) switches
  SkillTest / WritingSection / SpeakingSection to two columns and reports "Yuborish" → `POST /lms/lessons/{id}/weg/notify`. `/lektion/...` stays for B2 / C1 only (Übungen,
  Wiederholung, Abschlusstest via "Alle Aufgaben"); A1 / A2 / B1 (`isClassicOff`) have no button and `/lektion/...` redirects to `/weg/...?sheet=…`. Helpers `fe/features/lms/weg.ts` (colours, sheet order, road layout; unit test `weg.test.mjs`).
  Points (`be/services/lms/weg.py`, `GET /lms/lessons/{id}/weg/result`): Video 5, Wortschatz 10, Grammatik 15, Lesen 15, Hören 15, Schreiben 20, Sprechen 20;
  Video = finished videos, Wortschatz = "learned" share, G/L/H = existing server-graded skills, Schreiben / Sprechen ONLY teacher grades (`reviewed_by_id`),
  pending = `pending_teacher`; sections without content are left out and the total is rescaled to 100 (`interim` until all are final). Natijalar note
  `lesson_feedback` (stars + text, `PUT …/weg/feedback`, `send` tells the teachers). Teacher notification `be/services/lms/weg_notify.py`: in-app notification to the
  teachers of the student's active groups (else SUPER_ADMINs) + Telegram when `TEACHER_NOTIFY_BOT_TOKEN` (+ `TEACHER_NOTIFY_CHAT_IDS`) are set in `.env`
  (empty = off; teachers with `users.telegram_id` get it too); same message not repeated within 5 minutes. Test `test_lms_weg`.
- **Depends on:** Payments (access), Progress, every skill module.

## 3. A1–C1 courses (content)

- **Purpose:** the book content per level, generated from Python sources and imported idempotently.
- **Sources:** `be/scripts/vizu_deutsch_a1/` (A1, "modul_NN"), `be/scripts/vizu_deutsch_a2/` (A2 first edition,
  now `[Archiv]` on production), `be/scripts/vizu_deutsch_a2_buch/` (A2 book edition: `DROP`, `FIXES`),
  `be/scripts/vizu_deutsch_b1/`; built JSON in `be/data/vizu_deutsch_*`; importers
  `be/scripts/import_vizu_deutsch_a1.py` (`--level A1|A2|B1`), `import_vizu_deutsch_a2_buch.py`.
- **Keys/audit scripts:** `a1_hoeren_keys(_data).py`, `a2_keys(_data).py`, `a2_audio_processing(_data).py`.
- **Tests:** `test_vizu_a1_*`, `test_a2_buch_edition`, `test_a2_keys`, `test_a1_hoeren_keys`.
- **Rules:** content ids `vizu-a1-…`, `vizu-a2-…` (archived), `vizu-a2buch-…`, `vizu-b1-…`; re-import skips
  existing ids. B2/C1: structure only (?). A2 state: `docs/a2-publishing-report.md`; B1 state: `docs/b1-course-status.md`.
- **Question types** (`services/lesson_skills/question_types.py`): option-based MULTIPLE_CHOICE / TRUE_FALSE; config-based MATCHING,
  GAP_FILL, SHORT_ANSWER, MULTI_SELECT, WORD_ORDER (2026-11-30). The importer shows content only with `--publish-lessons`
  (competency rows must be published).
- **B1 documents** (`be/scripts/vizu_deutsch_b1/`, `unterricht_01–20.py` = the book): `build.finish` adds `grammar_extra.py` sets (lessons whose
  book grammar is written only), vocabulary practice (`uz.py`) and mixes the options of VIZU-written choice questions. `--skip-kompetenz` =
  draft import (competency texts have no draft state).

- **A1 book edition (2026-12-24, LOCAL ONLY — lessons 1-14 + Wiederholung 1-4):** `be/scripts/vizu_deutsch_a1_buch/` (`modul_NN.py` = the book page by page, `build.py` -> `be/data/vizu_deutsch_a1_buch/modul_NN.json` + `images/modul_NN/*.webp`), importer `be/scripts/import_vizu_deutsch_a1_buch.py --modules N [--audio-dir DIR] [--publish] [--dry-run]`, ids `vizu-a1buch-lNN-…` (first edition `vizu-a1-…` untouched, treated as archived by the importer). Sources outside the repo: `D:\Nemis Tili Video dars\A1 darslar 1-14 (14)\VIZU-Deutsch_A1_{Lehrbuch,Kalitlar}.pdf` + `_Audio.zip` (book pages = images, no text layer: render with PyMuPDF to JPG 1600 px and read them; key PDF has text). Rules: nothing the book lacks (no Einführung / Übungen / Abschlusstest / Zusammenfassung / VIZU questions); Lesen / Hören without book questions are shown as text / audio only (schema `questions` may be empty; `publish_questionless_hoeren` waives only "keine Fragen"); A1 student order `progress.A1_BOOK_ORDER` = Frage des Themas (EINFUEHRUNG slot), Grammatik, Lesen, Hören, Schreiben, Sprechen, Wortschatz. Audio: A1-<n> = lesson n, `.1/.2` = two tasks, A1-T1..T4 = Wiederholung 1-4, `A1-Abschluss.*` not imported. Wiederholung 1-4 (`wiederholung.py`, hooked into `modul_03/06/09/12.py`): the book's test pages (graded sets in the UEBUNGEN slot "Wiederholung", shown only for lessons 3/6/9/12; audio A1-T<n> = AUDIO resource of that competency; free Schreiben / Sprechen as tasks "Wiederholung n · …"). Lessons with several Hören tasks (10, 12) have one `hoeren-NN` item per audio file; lesson 14 joins A1-14.1 + A1-14.2 (needs ffmpeg). Open: archiving the first edition on production, backup, deploy and push (owner approval).

## 4. Grammatik

- **Backend:** `be/services/lms/grammar_text_only.py` = rule "Grammatik is text only" (student APIs drop
  images of the Grammatik competency, admin refuses new images); exercises = `skill_exercises` with
  skill GRAMMATIK (`be/services/lesson_skills/exercises.py`, `/lesson-skills/{lesson}/…` exercise routes);
  legacy `be/api/grammar/router.py` (`/grammars`, table `grammars`).
- **Frontend:** `fe/components/lesson-player/grammar/`, admin `fe/features/admin/components/lesson-skills/grammar-manager.tsx`,
  `exercise-manager.tsx`.
- **Tests:** `test_lesson_skills`, `test_skill_applicable_duplicate_assessment` (?).

## 5. Wortschatz

- **Wortschatz-Test of the book-page lessons (2026-12-26, all 100 lessons A1–C1):** own sheet `wtest` in the Mein Weg lesson
  (`fe/components/weg/weg-wortschatz-test.tsx`, level-colour background, shown only when the lesson has sets). Word lists per
  level `be/app/data/wortschatz/<level>.txt` (words, `*` gap sentences, `+` build sentences; own words only) →
  `be/services/lesson_skills/book_wortschatz.py` builds WORTSCHATZ `skill_exercises` (content_id `<level>wt-LNN-<set>`,
  server-graded); data step `be/scripts/book_wortschatz_tests.py` (`plan` / `apply --confirm <id>`, only adds, never edits —
  to change a published set, edit it in the admin or archive it first). Wortschatz points: the "learned" tick still gives
  full 10, otherwise best scores of the sets.
- **Added A1 questions:** book sections without a task of their own get a `quiz` block from
  `be/app/data/a1_pages/lektionNN.extra.json` (keys `…extra-keys.json`, server only; L1, 3, 4, 7, 8, 12, 13, 14; the sheet shows a jump button `b1-to-tasks` above the pages), merged by
  `services/b1_book`, drawn by `fe/components/b1-book/book-quiz.tsx`. Tests: `test_book_wortschatz`, E2E `weg-wortschatz-test`.
- **Backend:** content arrives through the import: item `skill: "wortschatz"` (`words`, `exercises`,
  `auto_practice`) in `be/services/content_import/service.py` (preview ~l.508, `practice_sets()` builds the
  automatic sets) → `vocabularies` rows + `skill_exercises` with skill WORTSCHATZ (`models/lesson_skill.py`,
  served generically by `be/services/lesson_skills/exercises.py` via `EXERCISE_SKILLS` →
  `GET /lesson-skills/{lesson}/{skill_slug}`); competency ↔ slug map `be/services/lms/progress.py` (~l.61).
  Book editions: `vizu_deutsch_a2_buch._normalise` sets `auto_practice=False` and `DROP` removes handout lists.
  Lesson words API `be/api/vocabularies/router.py` (`/vocabularies`, `be/services/vocabulary/service.py`); Wörterbuch
  (dictionary) `be/api/dictionary/router.py` (`/dictionary`, tables `dictionary_entries`, `dictionary_user_words`),
  import `be/scripts/import_woerterbuch.py`, CSVs `docs/*-words.csv`, audits `docs/woerterbuch-*.md`.
- **Student dictionary + tests (2026-11-01):** `be/services/lesson_skills/wortschatz.py` (lesson words as dictionary,
  enrichment from VERIFIED Wörterbuch entries with the same article + lemma, `missing_fields`, saved/learned in
  `vocabulary_user_words`), `GET /lesson-skills/{lesson}/wortschatz/words[?scope=level]`, `PUT …/words/{id}/state`;
  tests generator `be/services/lesson_skills/wortschatz_tests.py` (7 types → WORTSCHATZ `skill_exercises`, source `vizu`,
  content_id `vizu-a2buch-lNN-wortschatz-test-<type>`); admin CSV `be/services/lesson_skills/word_csv.py`
  (`GET /admin/lesson-skills/lessons/{id}/words.csv`, `POST …/words/import`). Data step: `be/scripts/a2_module_separation.py`.
- **Frontend:** LMS page `fe/components/lesson-player/vocabulary/wortschatz-section.tsx` — since 2026-11-05 only two tabs,
  Lug'at/Wörterbuch and Testlar/Tests (generated tests + book Wortschatz sets + written Wortschatz tasks); word cards
  ("Bilaman") removed. `word-dictionary.tsx`, filter `fe/features/lessons/utils/wortschatz-filter.ts`, service
  `wortschatz-service.ts`; legacy route still `vocabulary-section.tsx`; `fe/app/(dashboard)/woerterbuch`, `fe/features/woerterbuch/`;
  admin `lesson-skills/word-manager.tsx` (fields, missing, CSV) + Wortschatz-Aufgaben via `WritingManager competency`.
- **Tests:** `test_woerterbuch`, `test_a2_module_separation`; unit `wortschatz-filter.test.mjs`; E2E `a2-module-separation.spec.ts`.
- **Rules:** never overwrite the book's word / article / translation; never use a `needs_review` entry; "die" + plural == word
  = plural form (no Artikel / Plural question). Written Wortschatz worksheets are `writings.competency = WORTSCHATZ`.
- **A2:** words L1 60 · L2 40 · L3 60 · L4 50 (book, translated) and since 2026-11-30 L5–13 from the book's untranslated lists
  (`app/data/a2_wortliste.json`: Uzbek from the Wörterbuch / lesson handout / written by VIZU — source in `data_sources`; script
  `app/scripts/a2_wortschatz_book.py` plan / apply): L5–L10 30, L11 25, L12 30, L13 29; L9's six words keep the German explanation.
- **Completion (A2, 2026-11-30):** `lms/progress.CORE_COMPETENCIES` — only Lesen, Hören, Sprechen, Schreiben decide; videos count nowhere
  on A2; Wortschatz, Frage des Themas and the rest are optional (`test_a2_core_completion`). Other levels unchanged.

## 6. Lesen

- **Backend:** `readings`, `reading_questions`, `reading_options` (legacy CRUD `/readings`, `/reading-questions`,
  `/reading-options`); student test `be/api/lesson_skills/router.py` `GET/POST /lesson-skills/{lesson}/lesen…`,
  grading `be/services/lesson_skills/skill_tests.py`; keys reviewed in Lösung.
- **Frontend:** `fe/components/lesson-player/reading/`, `skill-test/`; admin `lesson-skills/lesen-manager.tsx`.
- **Rules:** one Lesen test per lesson (all published texts); key in `reading_options.is_correct`. Open questions on a text =
  `writings.competency = LESEN` (shown on the Lesen page, counted in `lesen`, AI checks them against the lesson's reading texts,
  `ai_evaluation.lesen_source_text`), never in Schreiben.

## 7. Hören

- **Backend:** `listenings` (+ `listening_questions`, `listening_options`, `listening_audio_tracks`,
  `listening_audio_archives`); student `GET /lesson-skills/{lesson}/hoeren`, `/hoeren/{id}/audio`,
  `/audio-tracks/{track}`, start/submit/review; admin audio/questions `be/api/lesson_skills/admin_router.py`
  (`/admin/lesson-skills`), `be/services/lesson_skills/admin.py`; A1 answer PDF `/admin/hoeren-a1`
  (`be/services/lesson_skills/hoeren_pdf_import.py`); Lösung `/admin/loesung` (`be/services/lesson_skills/loesung.py`).
- **Frontend:** `fe/components/lesson-player/listening/listening-section.tsx`, `listening-player.tsx`;
  admin `lesson-skills/hoeren-manager.tsx`, Media Management (module 10).
- **Rules:** published + audio on disk → visible; transcript shown after the first submitted attempt
  (at once without questions); publish needs every key VERIFIED (`hoeren_pdf_import.readiness`).
  Tasks without questions do not count in results. `task_key` marks managed tasks (A2 L4 Text 1–3).
- **Tests:** `test_lesson_skills`, `test_hoeren_pdf_import`, `test_loesung`, `test_a2_*`.

## 8. Schreiben

- **Backend:** tasks `writings` (`/writings`), submissions `student_writings` (`/student-writings`),
  AI evaluation `be/services/lesson_skills/ai_evaluation.py` (history `ai_evaluations`), auto-graded
  practice = `skill_exercises` skill SCHREIBEN; teacher review via `/teacher`. Exam-style writing tables
  (`writing_tasks`, `writing_submissions`, `writing_evaluations`, `writing_rubric_criteria`) belong to the
  assessment engine (?).
- **Competency of a writing (2026-11-01):** `writings.competency` NULL/SCHREIBEN · GRAMMATIK · WORTSCHATZ · LESEN
  (`models/writing.py:writing_competency_filter`); `GET /writings/lesson/{id}?competency=` defaults to Schreiben;
  `results.py` counts each task in its own competency; legacy `section_gate` / `lesson_scoring` count Schreiben only.
- **Analysis:** A2 rubric = 7 criteria (`levels.py` WRITING_RUBRICS A2: task, grammar, vocabulary, sentence, spelling,
  coherence, structure); other competencies use `levels.COMPETENCY_RUBRICS`; result has per-criterion `tip`, errors with
  `criterion`, `weaknesses`, `improved_text` (AI-written, labelled), `next_practice`. Every final submission's text is kept in
  `student_writing_versions`; every run / teacher decision in `ai_evaluations` (with `attempt_number`); student history
  `GET /writings/{id}/submissions/me/history`; `teacher_reviewed` = AI vs teacher badge. AI failure → EVALUATION_FAILED, no score.
- **Frontend:** `fe/components/lesson-player/writing/` (`writing-section.tsx` `competency` prop, `writing-history.tsx`),
  `common/ai-evaluation-card.tsx`, teacher `fe/app/teacher/schreiben`, admin `fe/app/admin/writing`, `managers/writing-manager.tsx`
  (Kompetenz select / column / `competency` filter in the LMS competency panel).
- **Tests:** `test_writing_speaking_submission_rbac_and_idor`, `test_vizu_mock_schreiben_*`, `test_a2_module_separation`.

## 9. Sprechen

- **Backend:** `speakings` (`/speakings`, `task_kind` SPRECHEN/FRAGE), `student_speakings` (`/student-speakings`),
  AI evaluation as Schreiben; speech-to-text `be/services/speech/speech_to_text_service.py`.
- **Frontend:** `fe/components/lesson-player/speaking/`, teacher `fe/app/teacher/sprechen`, admin `fe/app/admin/speaking`.
- **Rules:** recorder cap 300 s (`vizu_deutsch_a2_buch.RECORDER_CAP_SECONDS`, book pages `b1_book.RECORDING_SECONDS`); recordings are private uploads.
  The server refuses a recording longer than the task's `speaking_time` + 5 s (model default 90): book-page rows carry 300 (`b1_book_tasks`
  plan / apply), the state endpoint sends it as `max_seconds` and the page recorder stops there. A hand-in whose AI evaluation never finished
  (restart) is evaluated again on the student's next `GET …/submissions/me` (`ai_evaluation.is_lost`, Schreiben too).

## 10. Media Management

- **Purpose:** one admin page for videos and Hören audio of all levels; A2 Audio Manager (library, manifest,
  links, readiness); A2 4. Unterricht Text 1–3; A2 audio processing (transcripts, match, keys, publish).
- **Backend:** `be/api/admin/media_management_router.py` (`/admin/media-management`: `/tree`, `/items`,
  `/a2-audio*`, `/a2/lesson-4/hoeren*`, `/a2-readiness*`); services `be/services/a2_audio/{assets,filename,
  lesson4_hoeren,processing,readiness,cleanup}.py`; video `be/api/admin/videos_router.py` (`/admin/videos`),
  `be/services/video/`; legacy `/media-library`, `/upload`.
- **Tables:** `a2_audio_assets`, `a2_audio_transcripts`, `videos`, `video_upload_sessions`, `media_assets`, `listening_*`.
- **Frontend:** `fe/app/admin/media-management/{page,hoeren-a1,a2/lesson-4/hoeren}`,
  `fe/features/admin/components/media-management/` (`media-management-client`, `a2-audio-manager`,
  `a2-audio-processing`, `a2-lesson4-hoeren-client`, `audio-slots-panel`), service `media-management-service.ts` (BOM).
- **Audio upload + trim (central, reused):** `be/services/audio_files/service.py` (store ORIGINAL, ffmpeg trim into a new
  TRIMMED file, original kept; ffmpeg/ffprobe via `FFMPEG_BIN`/`FFPROBE_BIN` or PATH, no new dependency), `/admin/audio-files`
  (`be/api/audio_files/router.py`); UI `fe/features/admin/components/audio/audio-trimmer-dialog.tsx` used by Media
  Management (`mm-audio-trim-btn`, slot scissors button) and Multilevel Audio. The plain upload buttons are unchanged.
- **Scripts:** `a2_audio_processing`, `a2_lesson4_hoeren`, `a2_audio_cleanup`, `a2_audio_manifest`, `a2_audio_inventory`.
- **Tests:** `test_a2_audio_manager`, `test_a2_audio_management`, `test_a2_lesson4_hoeren`, `test_a2_audio_processing`,
  `test_video*`; E2E `a2-*.spec.ts`. Skill: `vizu-media`.

## 11. Payments & Promotions (VIZU Pay)

- **Time-limited A1–C1 action (2026-12-29):** `services/vizu_pay/sale_action.py` overlays the configured offers in `offers.effective()` until `SALE_ACTION_ENDS_AT`
  (server clock; default `2027-01-11T00:00:00+05:00` (second run, owner 2027-01-02) = first moment without it, empty = off): only A1–C1 is sold, 200 000 (struck 1 000 000, -80 %), no promo code /
  medal / VIZU Coin on that price, `POST /orders` takes `expected_price` (409 `PRICE_CHANGED`). Nothing is written to the database, so the old offers return by themselves.
  Public `GET /vizu-pay/action` drives `sale-action-banner.tsx`: purchase center only (course list + one line in the checkout, owner 2027-01-02). While it runs, course
  promo codes cannot be redeemed (`PROMO_NOT_IN_ACTION`, Multilevel codes excluded) and the promo tab is hidden. Site only: the Telegram bot was not changed.
- **Reject an approved payment (2026-12-09, deployed as overlay 91):** `POST /admin/vizu-pay/orders/{id}/reject` (SUPER_ADMIN) takes PENDING (as before) **or APPROVED** orders
  (`admin_service._reject_approved`, `lifecycle.reject_approved`): reason >= 3 characters, manual grants refused (use revoke), row-locked so a repeat is refused,
  only this order's entitlement / access ends (progress stays), promo + medal reservation freed, VIZU Coin paid on it return via the idempotent ledger
  (`checkout.give_back`), student notice `notices.approval_rejected`, audit `order_approval_rejected` (ids, amounts, approver, `review_flags`). It is an internal
  reversal: **no bank / provider refund** is made or implied. Response carries `previous_status` and `review_flags` (signs of use: Multilevel attempts / lesson progress since purchase, VC paid)
  for the admin to check by hand. A REJECTED order with `previous_status = APPROVED` is not counted toward the 3-rejection block. UI: `buyer-card.tsx` "Rad etish", `reject-dialog.tsx`.
- **Backend:** `be/api/vizu_pay/router.py` (`/vizu-pay`), `be/api/admin/vizu_pay_router.py` (`/admin/vizu-pay`);
  services `be/services/vizu_pay/{offers,access,service,admin_service,gateways,plans,purchases}.py`.
  Legacy `/payments` (`be/api/payment`, `be/services/payment/`): no other backend module imports it; the
  admin frontend still lists it in `fe/features/admin/constants/endpoints.ts` — treat as legacy, VIZU Pay is
  the live flow.
- **Tables:** `course_packages` (price, duration_days, status ACTIVE/COMING_SOON/DISABLED, included_levels,
  description per language), `subscription_orders` (+ `included_levels` / `duration_days` snapshot), `promo_codes`
  (+ `requires_approval`), `promo_code_requests`, `promo_code_redemptions`, `app_settings` (key `angebote`: levels,
  lesson-access gate "sales", free lessons).
- **Frontend:** `fe/app/(dashboard)/{vizu-pay,angebote}` (redirects to `/purchases/video-courses` since 2026-12-06; the content lives in `fe/features/purchases/`), `fe/features/vizu-pay/` (offer card,
  A1–C1 warning modal, checkout with promo approval); admin `fe/app/admin/angebote` (packages + levels),
  `fe/app/admin/payments` (management, history, package purchases, promo codes, promo approvals, discount stats — no
  Telegram tab), `premium-users`.
- **Rules:** packages via `offers.py` (reads `course_packages`, code defaults as fallback) + `packages.py` (admin edits,
  audited, never deleted); sold only when ACTIVE + priced + releases something (A1–C1 opens A1–B1 now, B2/C1 for its
  buyers once released, no new payment); order stores amount, days and levels at checkout; access = APPROVED + within
  `access_*_date` (days from approval, server time); manual gateway, SUPER_ADMIN approves (row-locked, idempotent);
  promo codes with `requires_approval` give no discount until an admin approved the student's request; the server
  computes every price. Only lesson 1 of each course is free.
- **Multilevel Modelltest Premium (2026-11-16, migration `a7c4e2f9b1d8`):** `be/services/vizu_pay/multilevel_premium.py` — one
  purchase (`plan = ML_PREMIUM`, default 99 000 = `offers.ML_PREMIUM_PRICE`, admin override `app_settings["multilevel_premium"]`)
  opens **every** Multilevel Modelltest 2–10, unlimited (owner 2026-12-01: Modelltest 1's first attempt is free;
  `OPEN_TEST_NUMBERS` 1–6 is only the lenient publish rule); access = active `user_entitlements` row (PAYMENT on approval, PROMO for a 100 %
  Multilevel code) or staff (`access.can_access_model_test` → `free_test` or `has_multilevel_premium`; legacy Premium does not open it); manual
  card payment with receipt or "Chek mavjud emas" + date/time, no auto-expiry, one open ML order, refund revokes. Student
  `fe/features/vizu-pay/components/multilevel-premium-modal.tsx` on `/vorbereitung/multilevel` (10 cards, LOCKED / OPEN /
  "Tayyorlanmoqda" for DRAFT tests).
- **Promo codes (2026-11-16):** `product_category` COURSES / PACKAGES / MULTILEVEL (never mixed: `VizuPayService.promo_category_fits`);
  every code starts PENDING and works only when a Super Admin approved + activated it (`AdminVizuPayService.review_promo`; a changed
  type / value / category / scope sends it back to PENDING); personal codes (`assigned_user_id`). "Promo so'rovi" and the code
  approval requests were removed 2026-12-27 (no API, no UI); `promo_code_requests` keeps the old rows, and a code that still
  has `requires_approval` counts as not active. Admin `/admin/payments`: Overview, Payment Requests, Course Payments, Multilevel
  Modelltest Payments (+ Premium holders), Promo Codes, Purchase History, Payment Settings
  (`fe/features/admin/components/payments/{payments-sections,payment-tabs,buyer-card}.tsx`).
- **Course access expiry (2026-11-28, owner: "Muddat qoladi + tushuntirish", migration `a4c9e1f7b2d6`):** access stays time-limited and an
  expired order is never reopened. `access.level_access_window` → `lms.progress.level_sale` adds `access_until` (end of the active order) and
  `expired_at` (only when nothing is active: end of the latest expired order) — the course card / level page / buy sheet show "Kirish muddati
  tugadi (date)" + "Uzaytirish" (`fe/features/lms/level-status.ts` status EXPIRED, `renewHref`). `vizu_pay/expiry_reminders.tick` (run by the
  `teacher_market/scheduler.py` round) sends ONE notification per order 3 days before the end (`subscription_orders.expiry_reminder_sent_at`),
  none when a newer approved order continues the levels. Scheduler lock is held on its own connection (fixed 2026-11-28).
- **Enrollment and payment states (2026-11-29, owner; migration `d8f3a2b6c4e1`):** an APPROVED course order IS the enrollment (no second record;
  the legacy `enrollments` table is not written). `lifecycle.py` = the one place an order changes (activate / close / refund, used by admin review,
  student cancel and webhooks) and sends the student a message (`notices.py`). Student states Pending / Paid (APPROVED) / Failed (REJECTED /
  FAILED / EXPIRED) / Cancelled / Refunded; `POST /vizu-pay/orders/{id}/cancel`; level card `sale.payment` + "Kursga yozilish" + `/kurse` tab
  "Mening kurslarim". Super Admin manual grant / revoke (`/admin/vizu-pay/enrollments`, gateway `admin_grant`, 0 UZS, excluded from revenue),
  `/admin/payments` tab "Course Enrollments", order filters `level` / `access`. **Provider architecture only, no provider configured:**
  `gateways.PaymentGateway.parse_webhook` + `webhooks.py` (`POST /vizu-pay/webhooks/{provider}` → 404 until a gateway is registered; signature,
  amount / currency / gateway check, idempotent, history `payment_transactions`). Tests `test_payment_enrollment`, E2E `enrollment-invites.spec.ts`.
- **My Teacher courses (2026-11-24):** plan `TEACHER_COURSE` + `subscription_orders.teacher_course_id`, category `TEACHER_COURSES` (label `My Teacher Kurs: {title}`
  in Payment Requests; no "Zugang verlängern"); approve / reject / refund drive the enrollment (§ 13c). Counted in revenue.
- **Tests:** `test_angebote`, `test_course_packages*`, `test_promo_*`, `test_admin_purchase_analytics`,
  `test_course_access_terms`, `test_course_access_expiry`, `test_order_expiry_reminder_migration`, `test_multilevel_premium*`; unit
  `lms-level-status.test.mjs`; E2E `purchase.spec.ts`, `multilevel-premium.spec.ts` (E2E helper
  `grantMultilevelPremium` in `e2e/tests/helpers.ts`; Modelltest 1–6 no longer need it).

## 12. Admin CMS

- **Backend:** `be/api/admin/router.py` (`/admin`), page registry `be/api/admin/page_management_router.py`
  + `be/services/page_management.py`, notifications `/admin/notifications` (written in Uzbek only; `services/notification/translate.py` makes
  de / ru / en / tr with the AI chain into `broadcast_notifications.translations`, outside any DB transaction; a missing language shows Uzbek
  and is retried on the next save / publish),
  advertisements `/admin/advertisements`, achievements `/admin/achievements`, books `/admin/books` (old level
  PDFs; API only, its admin page "Bücher" was removed 2027-01-01 — books are managed in Medien · Bibliothek),
  certificates `/admin/zertifikate`, dashboard `be/services/admin/enterprise_dashboard_service.py`.
- **Student statistics (2026-11-21):** ONE rule for every student number — `be/services/admin/student_stats.py` (docstring = the business
  rules: student = role STUDENT minus test accounts on reserved domains `example.com|net|org`, `*.test`, `*.invalid`, `*.localhost`, `*.example`;
  registered never drops on logout / ban; active = not blocked + login or lesson progress in 30 days; test-takers / lesson participants /
  students in groups separate; today / month by the Tashkent day). API `be/api/admin/stats_router.py`: `GET /admin/stats/overview`
  (`require_admin_panel_access`, numbers only, no-store) and `GET /admin/stats/students` (`require_super_admin`, paginated list with filters).
  Also used by the Languages pages (learners = students with a user_languages row OR lesson progress in that language — user_languages
  itself is never written). UI: `fe/features/admin/components/dashboard/dashboard-student-stats.tsx` (top of `/admin`, refresh every
  minute + on focus, list for SUPER_ADMIN), `student-stats-format.ts` (`1 250`). Tests `test_student_stats`, unit `student-stats.test.mjs`,
  E2E `student-stats.spec.ts`.
- **Team (2026-11-23, overlay 22):** `/admin/team` = `fe/app/admin/team/page.tsx` + `fe/features/admin/components/team/teacher-dialogs.tsx`,
  `fe/features/admin/services/team-service.ts`; backend `be/api/admin/team_router.py` (`require_super_admin`) + `be/services/teacher/team.py` (docstring =
  rules: username 3–50 a–z 0–9 _ . -, unique; optional e-mail else placeholder on `TEAM_EMAIL_DOMAIN` (reserved); password typed (≥ 10, letters +
  digits) or generated (14, `secrets`), hash only, shown once, must be changed at the first login; Kontroll Ja / Nein default Nein; status /
  reset end the sessions; group "remove" hands it to the acting admin; every change audit `team_*` = the history). Promoting an existing student
  (role change) stays on the page.
- **Frontend:** `fe/app/admin/*` (see frontend-map), `fe/features/admin/{components,services}`, `fe/components/admin/`.
- **Rules/tests:** see skill `vizu-admin`; `test_page_management`, `test_notifications_support`, `test_advertisement`, `test_team_kontroll_activity`.

## 13. Teacher Dashboard

- **Backend:** `be/api/teacher/router.py` (`/teacher`, `require_teacher_panel_access` = TEACHER or SUPER_ADMIN, 403 `PASSWORD_CHANGE_REQUIRED` while
  `users.must_change_password`), `be/services/teacher/{scope,service,vizu_multilevel_*_review_service}.py`; assignments
  `/admin/teacher-assignments` (`teacher_assignments`).
- **Teacher Panel sections (2026-11-23, overlay 22):** `be/api/teacher/panel_router.py` + `be/services/teacher/panel.py` (docstring = the scope rule:
  groups with `study_groups.teacher_id` = the teacher + assigned courses; students = active members of those groups + active enrollments of the
  assigned courses, each once; outside → 404): dashboard (Meine Schüler, Meine Gruppen, Aktive Kurse, Unterrichtsstunden = held video lessons,
  Hausaufgaben = group tasks, Neue Abgaben = new homework of assigned courses; upcoming lessons, group status, recent progress, quick actions),
  roster + learning profile (groups, courses, lesson progress, homework, exams, results; NO usage / media — that is Kontroll), courses, video
  lessons, group tasks, materials, group chats, own username. Frontend: sidebar shell `fe/components/teacher/teacher-shell.tsx` (12 sections,
  phone drawer; Kontroll only with the permission), `teacher-ui.tsx`, pages `fe/app/teacher/{page,students,students/[studentId],kurse,unterricht,aufgaben,
  hausaufgaben,pruefungen,materialien,nachrichten,kontroll,kontroll/[studentId],einstellungen}`, `fe/features/teacher/{panel-types.ts,services/teacher-panel.service.ts,
  hooks/use-teacher-me.ts}`, texts namespace `tpanel` (`fe/lib/i18n/activity-translations.ts`). First login of an admin-made teacher:
  `fe/features/auth/components/password-change-gate.tsx` (in TeacherGuard + AuthGuard); login by username works for TEACHER accounts only
  (`services/auth/service.get_user_by_identifier`); a teacher lands on `/teacher`.
- **Admin who also teaches (2026-11-25, owner):** a SUPER_ADMIN account with `teacher_profiles.teaches` is a Team row ("Admin + Lehrkraft") and a
  My Teacher teacher; its role and rights never change. Team button "Mein Konto als Lehrkraft" / `PUT|DELETE /admin/team/admin-teachers/{id}`
  (`team.set_admin_teaches`, audit `team_staff_teacher_added|removed`); status / password / login / Kontroll of that row → 409 `STAFF_ACCOUNT`.
  Rule in one place: `teacher_market.common.is_teacher` / `teaching_clause`. Production data step: script `team_admin_teaches` (plan / apply).
- **Kontroll (read only):** `/teacher/kontroll/*` (GET only) behind `require_student_control` (SUPER_ADMIN or `teacher_profiles.can_access_student_control`);
  list / detail / timeline from `be/services/activity/stats.py` (§ Activity tracking); every opened detail = audit `kontroll_student_viewed`.
- **Tests:** `test_teacher_panel_rbac`, `test_teacher_scope`, `test_team_kontroll_activity`, E2E `team-kontroll.spec.ts`.

## 13b. Activity tracking (Medien statistics, Kontroll)

- **Rules:** `be/services/activity/tracker.py` docstring — heartbeats every ~30 s only while active (visible + input in the last 2 min) or while a
  song / film plays; the server credits min(time since the previous heartbeat, 45 s) on its own clock, 0 for the first one and after a pause > 150 s;
  one open session per user shared by all tabs (no double count), a session never crosses a Tashkent day; contexts COURSE / WORTSCHATZ / EXAM / BOOK
  (page / reader) and MUSIC / FILM (playing: the reported position must move; item must exist, be published and accessible); only STUDENT accounts;
  advisory lock per user; `final` on pagehide. Tables `student_sessions`, `student_activity_events` (migration `c8d3f5a1e7b2`). Separate from the
  Lernserie (`learning_activity`) and lesson progress.
- **Read side:** `be/services/activity/stats.py` (sources per number in the docstring; plays and opened books also count from before the tracking).
  Kontroll list / detail / timeline. `GET /medien/stats` (own) still exists but the student UI no longer shows it (owner 2026-11-24:
  students do not see their media statistics; only Kontroll does).
- **Frontend:** `fe/features/activity/{lib/activity-context.ts,lib/format.ts,components/activity-tracker.tsx,components/activity-bars.tsx,store/activity-store.ts,
  services/activity-service.ts,types.ts}`; tracker mounted in `components/dashboard/dashboard-layout.tsx`; film player + PDF reader register their item.
  Unit test `tests/unit/activity-tracking.test.mjs`.

## 13c. My Teacher / Teacher Marketplace (2026-11-24)

- **What:** student catalog of teachers (9:16 cards), public teacher profile (experience, real student numbers, verified certificates,
  server-computed rating + reviews), teachers' own courses (PAID / FREE / UPCOMING, Super Admin approval), enrollment (free at once; paid = VIZU Pay
  card transfer approved by the Super Admin), reviews, free special lessons (≤ 90 min) in a VIZU video room announced in the Global Chat.
  Replaces the student menu item "Hilfe Anfragen" (the support feature itself was removed 2026-12-06, `/support` redirects to Ustozga Savol). Runbook + rules: `docs/teacher-marketplace.md`.
  Student numbers on the profile (2026-11-25): "Hozirga qadar jami o'quvchilari" = the teacher's own `students_taught_total` (career, labelled as
  teacher-reported, never below the VIZU total; VIZU total when not entered) + "Loyihadagi (VIZU) o'quvchilari" (computed, with "hozir faol");
  the same panel on the teacher's own Mein Profil page (`StudentStats`).
- **Backend:** `be/api/teacher_market/router.py` (`/my-teacher`, `/special-lessons`, `/teacher/market`, `/admin/teacher-market`),
  `be/services/teacher_market/{common,media,profiles,certificates,courses,enrollments,reviews,special_lessons,scheduler}.py` (each docstring = its
  rules), model `be/models/teacher_market.py` + columns in `teacher_profile.py`, `video_room.py`, `subscription_order.py`; migration `d9e4a1c7b3f5`.
  Settings `SPECIAL_LESSON_MAX_PARTICIPANTS`, `TEACHER_MARKET_SCHEDULER_ENABLED`; admin setting `app_settings["teacher_market"]`.
- **Hooks into other modules:** VIZU Pay plan `TEACHER_COURSE` (`offers.py`, `plans.py`, `purchases.revenue_conditions`, `service.serialize_order`
  category `TEACHER_COURSES`, `admin_service` approve / reject / refund → `enrollments.{activate,release,revoke}_for_order`); approved course →
  study group (classroom = group chat + group video lessons, attendance from `video_room_participants`); special lessons → `video_rooms`
  (`special_lesson_id`, `hard_end_at`, camera permission) + `special_lessons.on_room_finished`; scheduler thread started in `main.py` lifespan.
- **Frontend:** `fe/features/teacher-market/` (`types.ts`, `services/market-service.ts`, components `teacher-catalog`, `teacher-profile-view`,
  `course-dialog`, `student-pages` (+ `LiveLessonsStrip` in the Global Chat panel), `teacher-profile-editor`, `ratio-cropper`, `teacher-manage`,
  `admin-market`, `ui`); pages `fe/app/(dashboard)/my-teacher/{page,[teacherId],meine-kurse,live}`, `fe/app/teacher/{profil,meine-kurse,
  spezialstunden,bewertungen}`, `fe/app/admin/lehrer-marktplatz`; texts namespace `market` (`fe/lib/i18n/market-translations.ts`, uz / de).
- **Tests:** `test_teacher_market`, `test_teacher_market_migration`, unit `teacher-market.test.mjs` (texts, error codes, multipart uploads),
  E2E `teacher-marketplace.spec.ts` (seed `D:\vz_tmp\work\tm_e2e_seed.py`).

## 13d. Online Kurslar (2026-11-29, migration `e1a7c4b9f2d6`)

- **What:** sale catalog + Super Admin management on top of §13c: an online course IS a `teacher_courses` row (same teacher, price, enrollment,
  VIZU Pay `TEACHER_COURSE` payment, classroom group). Sale states (`courses.sale_status`): DRAFT → PUBLISHED → CLOSED → ARCHIVED
  (`sales_closed_at`, `archived_at`; enrolled students keep access; a teacher cannot reopen). Materials (file / link / text) for
  ACTIVE / COMPLETED enrollments, teacher (own course, `teacher_materials_allowed`) and Super Admin. Manual enrollment (source `admin`, 0 UZS,
  no order) / cancel with audit `online_course_*`; PENDING payments only in Admin → Payments; delete only without enrollments and orders.
- **Announcements:** the Werbung-Banner rows; `advertisements.course_id` links one (other fields unchanged); while the course is on sale the
  banner opens `/online-kurse/{id}` (`advertisement_service.course_path`).
- **Backend:** `be/api/online_courses/router.py`, `be/services/teacher_market/{online,materials}.py`; teacher material routes in
  `teacher_market/router.py`. **Frontend:** `fe/features/online-courses/`, pages `(dashboard)/online-kurse{,/[courseId]}`,
  `admin/online-kurse{,/[courseId]}`; dashboard quick button + sidebar; `/kurse` "Mening kurslarim" lists them; teacher `meine-kurse` →
  Materiallar. "Kursga yozilish" sits under every open course card (catalog, course page, My Teacher) and opens `PaymentModal`
  (`course-dialog.tsx`): join note, whole receiving card, receipt upload → Super Admin; approval adds the student to the course group
  (`enrollments._activate` creates a missing group). `enroll_open` = button shown to every account, `can_enroll` = may enroll; staff get the
  window as a preview (`checkout.student_only`). Texts namespace `online` + `market`.
- **Free places (2026-12-07):** `courses.seats_taken` counts the course's classroom group (`course.group_id`: active `student` members, so a student added /
  removed in the Teacher panel changes it) + payments waiting for approval (`PENDING_PAYMENT`, not group members yet); without a group the enrollments count.
  `seats_left = max_students − taken` drives the full state, `COURSE_FULL` and the catalog. Student UI: red banner (`seats-banner.tsx`, only the free
  number, "full" at 0) on the catalog card (`online-card-seats`) and the top of the course page (`online-seats-banner`).
- **Tests:** `test_online_courses` (incl. `test_free_places_come_from_the_classroom_group`), `test_online_courses_migration`, E2E `online-courses.spec.ts` (seed `tm_e2e_seed.py`).

## 14. Groups & Classroom

- **Backend:** `be/api/study_groups/router.py` (`/groups`), `be/services/study_groups/{access,chat,links,groups,notify,progress,scope}.py`.
- **Tables:** `study_groups`, `study_group_courses`, `study_group_members`, `study_group_join_codes`,
  `study_group_messages`, `study_group_announcements`, `study_group_tasks`, `study_group_audit_logs`.
- **Frontend:** `fe/app/(dashboard)/groups`, `fe/app/teacher/groups`, `fe/app/admin/groups`, `fe/features/groups/components/`.
- **Doc/tests:** `docs/groups-classroom.md`; `test_study_groups`, E2E `group-invites.spec.ts`.
- **Invite link + delete (2026-12-26, owner):** the only self-join is `/group-invite/[token]` (signed in; `POST /groups/invite/preview|accept`), the join code is gone (old rows open
  nothing). `links.py` (token = HMAC(`SECRET_KEY`, row id), sha256 stored in `study_group_join_codes`). `DELETE /groups/{id}` (teacher of the group even when blocked, or
  SUPER_ADMIN) removes the group with chat, tasks, level windows and video lessons; LMS progress stays; 409 while its online course has students. Script
  `app/scripts/blocked_groups_delete.py` (`plan` / `apply --confirm <id> --backup-dir <dir>`). Inside a running video lesson the host has `meeting-invite` (video invitation links).
- **Group video-course access (2026-12-09, owner: "guruhlarda belgilangan daraja video kurslari barcha o'quvchilar uchun ochilsin, odatiy muddatga"; migration `a6c3e9f2b8d1`):** the level a group is set to opens its lessons for every ACTIVE student member for the level's usual term (`course_packages.duration_days`: A1 30, A2 45, B1 60 ...), counted from joining (existing members: from the backfill / first save of the group). Table `study_group_level_access` (model `models/group_level_access.py`), rules `services/study_groups/level_access.py` (`grant_member` on `groups.join` and `teacher_market.courses.join_group`, `grant_group` on every `groups.update`; never extended; a level that is not released grants nothing; a Multilevel group (`mock_exam_level_id` set, placeholder level A1) grants nothing, in `grantable` and in `group_level_windows`). Read by `vizu_pay.access.group_level_windows` / `group_levels` in `can_access_lesson`, `level_access_window` (`access_until`) and `lms.progress.level_sale` (`owned`); needs ACTIVE membership + ACTIVE group + the group still on that level (leaving, removal, pause / archive / block, level change close it). NO order is created and `owned_levels` is untouched (checkout, VC discounts, Goethe A1 gate). Data: `app/scripts/group_level_access.py` (`plan` / `apply --confirm <id> --backup-dir <dir>`, members from before the feature). Tests `test_group_level_access`, `test_group_level_access_migration`. Marketplace groups (teacher online courses) are included, because they are study groups too.
- **Multilevel groups (2026-11-28, owner; migration `b6e3d9a2c5f8`):** `study_groups.mock_exam_level_id` links a group to the Vorbereitung level
  "Multilevel B1–C1" (SUPER_ADMIN only — group form select `group-multilevel`, options `multilevel_levels`). Active student members of an ACTIVE linked
  group open every Modelltest of the level without the Premium (`vizu_pay.access.multilevel_group_levels` in `can_access_model_test`; Premium status
  `group_access` / `groups`). Results, read only: `be/services/study_groups/multilevel.py` (overview per student: tests taken, attempts, last attempt,
  latest four section scores + total, best total, estimated level = `multilevel_exam_service.estimated_level`; drill-down per Modelltest; the student's
  own view); frontend `fe/features/groups/components/multilevel-results.tsx`, tab "Multilevel" (default for linked groups) in the teacher + student
  group views. Production data: script `app/scripts/multilevel_groups_link.py` (plan / apply: link "Multilevel …" groups, drop their C1 course link
  with a JSON row copy). Tests `test_multilevel_groups`, `test_group_multilevel_migration`, E2E `multilevel-groups.spec.ts` (seed
  `D:\vz_tmp\work\mlg_e2e_seed.py`).
- **Group video lessons (LiveKit SFU, 2026-11-21, production):** own module on top of the groups (permissions reuse `study_groups.access`).
  - *Backend:* `be/api/video_rooms/router.py` (no prefix: `/groups/{gid}/video-rooms*`, `/video-rooms/*`, `/admin/video-rooms*`, signed webhook
    `/video-rooms/webhooks/livekit`), `be/services/video_rooms/{permissions,service,moderation,livekit_service}.py`, model `be/models/video_room.py`.
  - *Rules:* view / join = group managers + active members (else 404); moderate = this group's teacher / SUPER_ADMIN (member 403); one live room per
    group; tokens room-bound, identity = user id, 300 s, no self-metadata; moderation = stored state → LiveKit permissions + next token; webhook throws
    out anyone who may not stay; rate limits per user / IP; room ends by host, admin, LiveKit `room_finished` (empty 5 min) or after 6 h.
    Special-lesson rooms (My Teacher, § 13c): no group, opened by `teacher_market.special_lessons.open_room`, closed at `hard_end_at` by the
    scheduler / `expire()`; camera is a separate permission (`can_video`, `POST /video-rooms/{id}/camera-permission`); UI shows a server-clock
    countdown with a 5-minute warning.
  - *Tables:* `video_rooms`, `video_room_participants`, `video_room_events` (migration `b7e4c2a9d6f1`).
  - *Invitation links (2026-11-29, migration `d8f3a2b6c4e1`):* `services/video_rooms/invitations.py` (tables `video_room_invitations` /
    `video_room_invitees`; token = HMAC(`SECRET_KEY`, nonce), only its hash stored); host (room's teacher / SUPER_ADMIN) creates / lists / revokes
    (`/video-invitations*`, `/video-rooms/{id}/invitations`, `require_teacher_panel_access` + `moderate_room`); guest `preview` / `accept` with the
    token in the body; an accepted valid invitation opens that room only (`permissions.invited_to_room`), revoke / expiry ends it (live guest
    removed). Pages `/video-invite/[token]` (meeting group, login with `?next=`), `/teacher/video-invites`, dialog in the group video tab, admin
    `/admin/video-rooms`. Tests `test_video_invitations`, `test_payment_invitations_migration`, unit `enrollment-invites.test.mjs`.
  - *Frontend:* `fe/features/video-rooms/` (service, `video-room-utils.ts`, components VideoRoomPage, MeetingView, VideoGrid, VideoTile, MeetingControls,
    ParticipantList, MeetingChat, RaiseHandPanel, TeacherControls, DeviceSettings, ConnectionStatus, MeetingGuard, VideoLessonsTab + LiveBanner),
    route `fe/app/(meeting)/video-room/[roomId]` (client only, own login guard), group tabs "Video dars" / "Video darsni boshqarish", admin `/admin/video-rooms`.
    Packages pinned: `livekit-client` 2.25.0, `@livekit/components-react` 2.9.25. i18n namespace `videoRoom` (`video-room-translations.ts`, `extra/part12.ts`).
  - *Tests:* `test_video_rooms`, `test_video_rooms_migration`, `tests/unit/video-rooms.test.mjs`, E2E `video-rooms.spec.ts` (real local LiveKit).
  - *Doc:* `docs/group-video-lessons.md` (server, ports, nginx, env names, rollback, BLOCKED TURN/TLS).

## 15. Global Chat

- **Backend:** `be/api/global_chat/router.py` (`/global-chat`, `/admin/global-chat`), `be/services/global_chat/
  {messages,access,restrictions,word_filter}.py`. Tables: `global_chat_messages` (+`reply_to_id`),
  `global_chat_message_edits`, `global_chat_restrictions`, `global_chat_moderation_actions`, `global_chat_reads`.
- **Frontend:** `fe/features/global-chat/`, admin `fe/app/admin/global-chat`. The floating button (`global-chat-widget.tsx`, mounted in the
  student / teacher / admin shells) shows ONLY on `/dashboard`, `/teacher`, `/admin` (`chat-visibility.ts`, owner 2026-11-19); a page change closes it.
  The panel shows approved free special lessons (live / next, Join) above the messages (`LiveLessonsStrip`, § 13c); an approval also posts the
  announcement as a message of the teacher (pinned while fewer than 5 pins).
- **Docs/tests:** `docs/global-chat.md`, `docs/audit/global-chat-reply.md`; `test_global_chat*`, unit `chat-visibility.test.mjs`, E2E `global-chat*.spec.ts`.
  Skill: `vizu-chat`.

## 16. Progress & Scoring

- **Backend:** lesson completion `be/services/learning/{lesson_progress,unlock}.py`
  (`refresh_lesson_completion`), LMS competency progress `be/services/lms/progress.py`, skill results
  `be/services/lesson_skills/results.py`, lesson score `be/services/lesson_scoring/service.py`, section gate
  `be/services/lesson_progress/section_gate.py`, video progress `/videos/...` (`video_progress`), legacy
  `/student-progress`; achievements `be/services/achievements.py` + `be/services/learning/achievement/` + `/achievements`.
- **Tables:** `lesson_skill_attempts`, `student_competency_progress`, `student_progress`, `video_progress`,
  `learning_activity`, `user_achievements`.
- **Tests:** `test_refresh_lesson_completion`, `test_lesson_scoring_new_flow`, `test_section_gate_dynamic`,
  `test_video_progress_threshold`, `test_learning_activity_achievements`, `test_dashboard_current_lesson`.
- **Rules:** Lesen/Hören graded on the server; best score counts; attempts never touched by scripts.

## 17. Database & Alembic

See `database-map.md` and `.claude/rules/database.md`.

## 18. Frontend & UI

See `frontend-map.md` and `.claude/rules/frontend.md`. PWA: `fe/features/pwa`, `fe/components/pwa`,
`frontend/scripts/verify-pwa.mjs`; i18n `fe/lib/i18n/translations.ts`.
**PWA connectivity fix (2026-12-16, deployed):** `public/sw.js` is static-assets-only: API requests bypass Cache Storage,
`cacheFirst` catches network failures, activation deletes obsolete caches, and `/sw.js` uses `no-cache, no-store, must-revalidate`.
**Static asset skew hardening (2026-12-18, local):** `deploy-frontend.sh` carries immutable `static/` assets from the
two retained slots into each new build, so older open tabs can still fetch lazy chunks; `NEXT_DEPLOYMENT_ID` enables
Next.js version-skew reloads. No production missing chunk was reproduced on 2026-12-18.
**Network compatibility audit (2026-12-18, local):** the tested workstation had intermittent IPv6 TCP timeouts to Cloudflare before TLS; IPv4 was stable and the integrated browser negotiated both h2 and h3. No Cloudflare, DNS, TLS, Nginx, or canonical-host changes were made. See `NETWORK_AUDIT_REPORT.md`, `NETWORK_FIX_REPORT.md`, `DEPLOYMENT_CHECKLIST.md`, and `ROLLBACK_GUIDE.md`.

**Design system (2026-11-29, frontend only):** tokens in `app/globals.css` (`@theme` + light / dark variables), one button
`components/ui/button.tsx` (primary / secondary / outline / ghost / destructive, sm / md / lg / icon, `loading`; `buttonVariants` for links),
header icon buttons `ui/icon-chip.ts`, dashboard cards `dashboard/home/tile.ts`. The global unlayered `a { color: inherit }` beats colour
classes on a link: put text colour on a child element. `--spacing` is 0.22rem: use `h-[44px]` / `size-[44px]` for 44 px targets. Header:
real user name, Ctrl / ⌘ + K search, below 400 px the search is an icon that opens over the header. Dialog / press animations respect
`prefers-reduced-motion`.

**Dashboard layout (2026-11-29, 100 % and 50 % zoom):** `/dashboard` uses the full width (other pages keep the 1440 px column); sidebar
252 px, header 62 px, banner 150–190 px from 640 px on (`BANNER_HEIGHT`), every button 44 px (`buttonVariants`: also `navy` / `purple` /
`success` / `gold`; a link styled as a button puts `buttonInk` on a child span). Columns follow container queries; custom variants in
`globals.css`: `desk-short` (low desktop), `3xl` (≥ 2400 px), `wide-tall`. Welcome → learning tools fit 1366 × 768 and up (E2E
`dashboard-layout.spec.ts` "one screen"). No CSS `zoom` / `scale()`.

**Header search (2026-11-29, frontend only):** `fe/features/search/` (`global-search.tsx`, `use-global-search.ts`, pure
`search-index.ts` = pages with uz / de / en / ru keywords; a new student page is added there). No search backend: it reuses the student
endpoints (dictionary search, medien books / films / songs `q`, teacher catalog `q`; online courses and the five LMS level lists are
filtered in the browser), so access rules stay server-side. Server results show only for the exact text in the field. Deep links:
`/woerterbuch?q=&word=`, `/medien/musik?q=` (cleared by typing on the page; both pages need `Suspense`). Unit `global-search`, E2E
`global-search.spec.ts` (needs a published song and book in the E2E database).

**Dashboard cards (2026-12-23, owner):** `dashboard-hub.tsx` is the only block of entries: 12 cards of the same size (`data-testid="hub-card"`, `data-card` = courses, online-courses, my-teacher, dictionary, media, prep, ai-teacher, ask-teacher, games, multilevel, medals, purchase), each with an animated illustration (`hub-art.tsx`, reduced-motion safe) and texts in uz / de / en / ru (`hub.*` keys incl. `aiTitle`, `gamesTitle`, `levelTitle`, `left`). `dashboard-quick-links.tsx`, `learning-tools.tsx` and `wallet-widget.tsx` (Mein Wallet card; the header VC chip opens the wallet) are deleted; the notes below about them are historical.

**Student navigation (since 2026-11-15, frontend only):** the dashboard `fe/components/dashboard/home/dashboard-hub.tsx` has five cards
(`data-card` courses → `/kurse`, media → `/medien`, prep → `/vorbereitung`, medals → `/achievements` (since 2026-12-06, replaced certificates; certificates stay a sidebar entry), purchase → `/purchases` since 2026-12-06 (was `/angebote`)); quick buttons
directly under the Werbung banner (`dashboard-quick-links.tsx`, since 2026-11-29, `data-testid="quick-link"`): my-teacher → `/my-teacher`
"Mein Lehrer/in", online-courses → `/online-kurse`, dictionary → `/woerterbuch` "Lug'at / Wörterbuch"; the level
buttons A1–C1 live only on `/kurse` (`components/lms/lms-level-card.tsx`, `data-status` from `features/lms/level-status.ts`: ACTIVE if owned
/ staff, COMING_SOON, LOCKED if no ACTIVE package sells it, else PURCHASE_REQUIRED — presentation only, access stays server-side).
**Interface languages (2027-01-02, owner):** uz (default) · ru · de · en · tr, `store/language-store.ts`; every sidebar (student, admin,
teacher) has the "change language" button `components/dashboard/languages/language-menu.tsx`; persisted in `localStorage` key `vizu-language`.
Student texts `t("ns.key")`: uz/de in `lib/i18n/translations.ts`, en/ru in `extra/part*.ts` (never split a namespace), tr in `tr/part*.ts`.
**Admin / teacher texts:** `tx("German source", ...values)` (`lib/i18n/tx.ts`), dictionary `lib/i18n/panel/part*.ts` = source → `[uz, ru, en, tr, de?]`
(a new text needs its entry: `tests/unit/panel-i18n.test.mjs`); the shells remount on a language change. Never wrap stored values / ids in `tx()`.
Backend error messages and server-built labels in the panels stay as the server sends them. Hub texts: namespace `hub`.
Certificates page `app/(dashboard)/certificates/page.tsx`: only non-revoked rows of `GET /my-certificates`, view / download / print
(`lib/save-blob.ts:printBlob`). E2E `dashboard-nav.spec.ts` (needs `psql` for one seeded certificate + `serviceWorkers: "block"` for stubs).

## 19. Production Deployment

See `deployment-map.md`, skill `vizu-deploy`, `docs/deploy-frontend.md`, `docs/lms-deploy-runbook.md`.

## 20. VIZU DEUTSCH BATTLE

- **Backend:** `be/api/battle/router.py` (`/battle`, `/admin/battle`), `be/services/battle/*` (engine, questions, media,
  themes, admin, commons, seed, question_bank, question_seed). Tables `battle_profiles`, `battle_words`, `battle_images`, `battle_matches`,
  `battle_answers`, `battle_points_ledger`, `battle_themes`, `battle_questions` (2026-11-19: ≥ 500 vocabulary + grammar text questions per
  level A1–C1, seed `be/scripts/battle_questions_seed.py` + `be/data/battle/questions/`; details `docs/battle-questions.md`).
  Seed `be/scripts/battle_seed.py` + `be/data/battle/`.
- **Frontend:** `fe/app/(battle)/battle/*`, `fe/features/battle/*`, admin `fe/app/admin/battle` (Übersicht, Wörter & Bilder,
  Design & Themes); entry points: dashboard tile `fe/components/dashboard/home/battle-banner.tsx` (`GET /battle/summary`), first card of
  "Lernwerkzeuge" (`learning-tools.tsx`, with Stufe Bestimmung; the Wörterbuch became a quick button 2026-11-25; dashboard order:
  welcome → compact Werbung banner (only while an advertisement is active; without one just the New Year penguin, since 2026-12-29) + quick buttons → hub of five cards (`dashboard-hub.tsx`) → Lernwerkzeuge → compact Lernserie →
  collapsible "Top 15" learning-time panel (`learning-leaderboard.tsx`, `GET /dashboard/learning-leaderboard?period=week|all`,
  `activity.stats.usage_leaderboard` = the Kontroll usage numbers (`student_sessions.active_seconds`, week = Tashkent Monday on): students only, no blocked / test accounts, name + photo + seconds, own card always; 2026-12-06);
  uz names since 2026-12-06: Vorbereitung = "Tayyorlov", Kauf-Center = "Sotuv bo'limi"; phone header button shows "Menyu" beside the bars;
  Erfolge/Zertifikate cards not on the dashboard; E2E `dashboard-layout.spec.ts`, `dashboard-nav.spec.ts`),
  sidebar + mobile nav with the custom icon `fe/components/icons/battle-icon.tsx` (favicon `fe/public/battle/battle-icon.svg`).
- **Tests:** `test_battle`, `test_battle_migration`, `test_battle_questions` (data files, validator, choice, round view, seed, admin),
  `test_battle_questions_migration`, unit `battle-utils.test.mjs`, E2E `battle.spec.ts`, `battle-dashboard.spec.ts`, `battle-questions.spec.ts`.
- **Details / decisions:** `docs/ai-context/battle-overview.md`, `docs/battle-questions.md`.
- **2026-12-06 (deployed, overlay 57):** 500-point levels (`config.LEVEL_STEP`, A1 Anfänger … C1 Fortgeschritten, 2500+ = `C1+`; stored points unchanged),
  server bonuses (streak / perfect / daily win) as unique ledger rows, daily anti-farming caps, weekly / monthly / Top-100 boards (`period_points`),
  `features/battle/components/level-panel.tsx`. The sidebar entry is now the Spiele hub (§26); `/battle` URL unchanged.

## 21. Mobile App (Android APK + iOS PWA)

- **Overview / decisions:** `docs/ai-context/mobile-app-overview.md` (start here; links the other `mobile-*`, `android-capacitor`,
  `ios-pwa`, `apk-release-management` docs).
- **Android shell:** `mobile/` (Capacitor 8, `com.vizuacademy.vizudeutsch` "VIZU-DEUTSCH" since 2026-11-23, loads <https://vizu-deutsch.com>;
  `MainActivity.java` download listener + plugins `SecureSessionPlugin` (Keystore-encrypted session, `window.__VIZU_SESSION__`) and
  `MediaSessionPlugin` / `MediaPlaybackService` (lock-screen music controls); icons / splash = the official logo, written by
  `frontend/scripts/generate-brand-assets.py`). Details `android-capacitor.md`; release key `mobile/keys/` (gitignored, local only; copy `D:\vz_keys`).
- **Brand / logo (2026-11-24):** the owner's file `fe/public/branding/vizu-logo-original.jpg` → `frontend/scripts/generate-brand-assets.py`
  (Pillow; only the canvas around the tile becomes transparent, sizes scaled, never redrawn) → `fe/public/branding/*` (logo 64/128/256/master,
  favicon-32, apple-touch, PWA any + maskable), `fe/app/favicon.ico`, `fe/public/favicon.png`, `be/app/data/branding/vizu-logo.png`
  (Multilevel certificate PDF), Android res. Paths in `fe/constants/brand.ts`; UI component `LogoMark` / `Logo` (`fe/components/common/logo.tsx`)
  in student sidebar + header (< 1024 px) + drawer, teacher sidebar / header / drawer, admin sidebar / header (< 1024 px) / drawer, auth cards,
  welcome, offline, download pages. E2E `brand-logo.spec.ts` (5 screen sizes + Pixel 7, not stretched / cut / blurry, no old files).
- **Backend:** `be/api/app_releases/router.py` (`/app`, `/admin/app-releases`), `be/services/app_releases/{apk,service}.py` (`check_apk`,
  `register`), release script `app/scripts/app_release_publish.py` (plan / apply --confirm), table `app_releases`.
- **Frontend:** `/download` + `/download/android` (`fe/app/download`, `fe/features/mobile-app/*`), `/downloads/vizu-deutsch.apk` redirect,
  admin `fe/app/admin/app-management`, update prompt `fe/components/pwa/native-app-update.tsx`, back button
  `fe/components/pwa/native-back-button.tsx`, network banner `network-status.tsx`, session `fe/lib/token.ts`, music bridge
  `fe/features/medien/hooks/use-native-media.ts`, App Links `fe/public/.well-known/assetlinks.json`, manifest `fe/app/manifest.ts`, SW `fe/public/sw.js`.
- **Tests:** `test_app_releases`, `test_app_releases_migration`, unit `mobile-platform.test.mjs`, `native-back-button.test.mjs`,
  E2E `mobile-app.spec.ts`, emulator run `D:\vz_tmp\work\device\device_test.cjs` (`mobile-testing.md`).

## Other mounted modules (not in the list above)

VIZU-Multilevel level test (student UI name "Stufe Bestimmung" since 2026-11-05; code, routes, APIs and admin keep
"VIZU-Multilevel"; `/vizu-multilevel`, legacy alias `/vizu-mock`, `be/services/vizu_multilevel/`,
`fe/app/(dashboard)/vizu-multilevel`), Vorbereitung mock exams (`/mock-exam*`, `be/services/mock_exam/`,
`fe/app/(dashboard)/vorbereitung`; **every Multilevel Modelltest 1–10 needs the Multilevel Premium** (2026-11-19, see §11; 1–6 keep the lenient publish rule) — the student list shows every
test, DRAFT ones as "Tayyorlanmoqda"; **new versions (2026-11-30, owner; production):** Modelltest 2–10 from the owner's 2026 PDF, Hören 35
questions in every test, script `app/scripts/multilevel_new_version.py` (plan / apply --confirm --report: new DRAFT test, old one renamed
`… (alte Version)` + ARCHIVED with all its attempts, running attempts → `CANCELLED` = no result, hidden from history / statistics / groups /
teacher review, never rescored; scripts that map tests by number skip ARCHIVED), test `test_multilevel_new_version`;
Multilevel Modelltest 1–10 import, keys, source PDF, publish guard:
`be/services/mock_exam/multilevel_service.py`, `scripts/multilevel_import.py`, `docs/multilevel-modelltests.md`; **open tests 1–6** (2026-11-19, no migration):
`readiness()` gives `warn_only` / `publishable` / `warnings` — missing keys and audio are warnings, only a missing section blocks; 7–10 keep the full rule
(`MODEL_TEST_NOT_READY`); a question without a key is not scored (`multilevel_exam_service._has_key`, not in `raw_max`), a closed Lesen / Hören without any key
is "not scored" (`no_key`) and leaves the total (max 225 instead of 300, `attempt.max_score`); a Hören Teil without audio shows "Audio noch nicht verfügbar";
detaching audio keeps 1–6 published; script `app/scripts/multilevel_open_tests.py` plan / apply --confirm (links the unused "Variant 1 Hören" original as the
shared audio of Modelltest 1, publishes 1–6, audit `multilevel_open_publish`); tests `test_multilevel_open_tests`, E2E `multilevel-open-tests.spec.ts`; timed
exam mode + 0–75 scoring + B1/B2/C1 result: `be/services/mock_exam/multilevel_exam_service.py`, student
`fe/app/(dashboard)/vorbereitung/multilevel/{pruefung,ergebnis}`, admin `fe/app/admin/mock-exams/multilevel`, tests
`test_multilevel_exam*`, E2E `multilevel-exam.spec.ts`; the student result page reads the result and history APIs, displays per-Teil AI
explanations / criteria / feedback (shared component `fe/features/vorbereitung/components/multilevel/ai-evaluation-details.tsx`) and links finished
attempts, polling while AI grading is pending; **Multilevel scoring (2026-11-28, owner; migration `c7f4a1e9d3b2`)**: tables in
`be/services/mock_exam/multilevel_scoring.py` (Lesen / Hören band table 0–35 → 0–75, Hören 30 → × 35 / 30; official Schreiben 36 → 75 rows with the
unreadable 0–5.5 and 16.6–22.0 left open → NEEDS_ADMIN; **Sprechen official scale since 2026-11-28 #2: three tasks (Teil 1 = 1.1 + 1.2, Teil 2, Teil 3)
× 0–7 in 0.5 steps = raw 0–21 → official Speaking table (43 values)**; central `validate_raw_score` / `speaking_raw_to_rating` / `writing_raw_to_rating` /
`get_scoring_scale_version` (`UZ-MULTILEVEL-2026-11-28`, `+custom-<hash>` once a table is edited), conversion only in
`multilevel_exam_service.convert_raw`; bands B1 38 / B2 51 / C1 65 — all admin-configurable in app_settings["multilevel_scoring"], saving recomputes stored
results; the Super Admin can enter a RAW score (converted by the server) or a final score); **final result + certificate (2026-11-28 #3, owner)**:
Final Score = (Listening + Reading + Writing + Speaking) / 4, half up (owner: 50.5 → 51; `multilevel_scoring.final_score` / `final_level`, AVERAGE = the default
overall rule now), only when all four skills have a score (never 0 for a missing one), `multilevel_exam_service.final_result` adds `final_score` / `final_max` /
`cefr_level` / `certificate` to every result summary (student result + history, admin, group view `final_score`); B1 / B2 / C1 → automatic certificate
derived from the attempt (`be/services/mock_exam/multilevel_certificate.py`: no table / column, number `VIZU-MT-<year>-<10 hex of the attempt id>`, reasons
NOT_GRADED / INCOMPLETE / OTHER_RULE / BELOW_B1; PDF `multilevel_certificate_pdf.py` reuses the VIZU-Multilevel B1–C1 themes, that module unchanged), listed by
`services/certificate/registry.py` as `mt:<attempt id>` (source VORBEREITUNG, score = final / 75) → student "Sertifikatlar" + admin "Zertifikate"; below B1 =
"B1 dan quyi", no certificate; result page `ml-certificate` block; tests `TestFinalScore` (all 76 final values), `test_multilevel_exam` flow, unit
`multilevel-final.test.mjs`; AI grading `be/services/mock_exam/multilevel_ai.py` (Gemini JSON via
`lesson_skills.ai_evaluation.call_gemini_json`, recordings transcribed by `speech.speech_to_text_service`, Aussprache / Flüssigkeit only when the model heard
the audio; worker thread with its own advisory-lock connection, setting `MULTILEVEL_AI_ENABLED`, off in tests); section trail columns `auto_score`,
`override_score`, `score_source`, `ai_status`, `ai_raw(_max)`, `ai_runs`; every AI run and every Super Admin override (old / new / reason / admin / time) is a row in
`ai_evaluations` kind `ML_SECTION`; override of any section + clear + AI re-run = `require_super_admin`, staff result reads = `require_content_editor`
(teachers see only their groups); admin UI `fe/features/admin/components/mock-exam/multilevel-scoring-admin.tsx`; old rows → script
`app/scripts/multilevel_rescore.py` (plan / apply; a section a teacher scored per task waits for the Super Admin, never the AI); old Sprechen results of the
former 6-criteria scheme → `app/scripts/multilevel_speaking_rescore.py` (plan = AI dry run into a report file, nothing written; apply only the approved report; Gemini
429 → waits 60 / 120 / 240 s, `--pause` between sections, `--reuse <earlier report>` keeps results of unchanged sections);
tests
`test_multilevel_scoring`, `test_multilevel_ai_scoring`, `test_multilevel_scoring_migration`, unit `multilevel-scoring.test.mjs`, E2E
`multilevel-ai-results.spec.ts` (seeds `mlg_e2e_seed.py` + `mla_e2e_seed.py`); **Multilevel Audio** (admin `/admin/mock-exams/multilevel-audio`,
one slot per Hören Teil of every Multilevel Modelltest; upload / trim / replace / delete play in that exam task at once;
exam paper gets a signed `/multilevel-exam/audio/{id}?token=` URL; **Modelltest 1 plays ONE shared audio** for its whole Hören section — 2026-11-16, migration
`e6d2b9a4c8f3` `kompetenzen.audio_file_id`, `multilevel_service.SHARED_AUDIO_NUMBERS = {1}`, admin `…/multilevel-audio/shared/{model_test_id}`, per-Teil slots of that test → 409
`SHARED_AUDIO_TEST`, readiness asks for one audio, paper `shared_audio` = one signed `/multilevel-exam/audio-shared/{kompetenz_id}?token=` URL, the Teile keep their own questions;
student `fe/features/vorbereitung/components/multilevel/shared-audio-player.tsx` docked at the bottom (the dashboard `<main>` scrolls, so `sticky` does not hold), position kept in
sessionStorage; audio length and exam time independent; tests `test_multilevel_shared_audio*`, E2E `multilevel-shared-audio.spec.ts`): `be/services/mock_exam/multilevel_audio.py`,
`be/api/audio_files/router.py`, `fe/features/admin/components/mock-exam/multilevel-audio-client.tsx`, tests
`test_multilevel_audio*`, E2E `multilevel-audio.spec.ts`; **Answer Key tool + exam times** (2026-11-16, migration `d4b9e2a7c3f1`: owner's Hören keys of Modelltest 1–6
(`app/data/multilevel/hoeren-keys.json`: all ten, 2–10 from the owner's sheet of 2026-11-30), `be/services/mock_exam/multilevel_keys.py` = numbered table / text import ("1-b, 2-R …") /
single edits, letters per question type (a–c, a–h, r / f / a / b for true-false), count checked against the test, token kept as typed in `mock_questions.answer_key`, scoring
still reads `options.is_correct`; endpoints `/admin/multilevel-exam/model-tests/{id}/answer-keys` (GET, PUT, POST `/import`); script `app/scripts/multilevel_hoeren_keys.py`
plan / apply --confirm (also sets the exam times Lesen 60, Hören 60, Schreiben 60, Sprechen 15 = 195 min on every Modelltest; `DEFAULT_MINUTES` / `TOTAL_MINUTES`);
`mock_attempt_sections.duration_seconds` = what the server granted; student list cards show the four sections, 195 min and the state; admin
`fe/features/admin/components/mock-exam/multilevel-answer-keys.tsx`; tests `test_multilevel_keys`, `test_multilevel_keys_migration`, E2E `multilevel-keys.spec.ts`);
**Lesen keys of Modelltest 1–6** (2026-11-23, production): from the owner's `Antworten.pdf` (pages 1–5 tables, page 6 infographic = Variant 6;
Variant N = Modelltest N) in `app/data/multilevel/lesen-keys.json` (6 × 35; the PDF wins where the owner's typed list differed: V1 Nr. 28–33,
V6 Nr. 16–17 and Teil 4–5; since 2026-11-30 all ten from the owner's answer sheet), script `app/scripts/multilevel_lesen_keys.py` (plan / apply --confirm; Teil 1 a permutation of a–e, Teil 3 seven
different letters, conflicts refused). The key tool now also takes ORDERING (Teil 1, A1–A5 → a–e) and a third true / false option
(Lesen Teil 4: a Richtig, b Falsch, c Der Text sagt nichts dazu; Hören true / false has two options and stays a / b / r / f). Scoring unchanged
(`options.is_correct`). Lesen sections closed before the keys: `app/scripts/multilevel_lesen_regrade.py` (plan runs the real `_grade_auto` +
`_recompute` and rolls back; apply --confirm --backup-dir writes a JSON row copy first; open sections untouched; idempotent) — run on production
2026-11-23 for 13 sections of Modelltest 1. Tests `test_multilevel_lesen_keys`, E2E `multilevel-lesen-keys.spec.ts`), assessment engine (`be/api/assessment_engine`), certificates
(`/certificates`, `/my-certificates`), books (`/books`), homework (`/homeworks`), quizzes, exams, calendar,
notifications, support, advertisements ("Werbung-Banner"), achievements.

## 23. Vorbereitung Goethe A1 Modelltests (2026-11-30)

- **What:** Modelltest 1–10 of provider `GOETHE`, level `A1` = the youth exam "Goethe-Zertifikat A1: Fit in Deutsch 1" (owner's book "Arena
  A1"). Runs on the Multilevel exam engine (`multilevel_exam_service` dispatches by level): same attempts, timers (Hören / Lesen / Schreiben
  20, Sprechen 15 min), saving, AI worker, override, untimed endpoints blocked. No migration.
- **Scoring** (`services/mock_exam/goethe_a1.py`; **100-point scale since 2026-12-09, overlay 87, owner**): section score = raw 0–12 → every part 25 points
  (raw × 25 / 12, one decimal) → total 0–100 (half up); a part is passed from 15 points (raw 8+), the exam is passed (`passed`) when ALL four parts are taken and passed
  (84+ sehr gut, 67+ gut, 60+ befriedigend, else nicht bestanden); the certificate (`goethe_a1_certificate`) is issued for at least ONE passed part and lists only the passed
  parts (all four = "Modelltest bestanden" + total + Prädikat); sections carry `passed`; script `app/scripts/goethe_a1_scale_100.py` plan / apply --confirm
  recomputes stored totals (raw scores untouched). Before: Hören / Sprechen × 1.5 → 0–60, passed ≥ 30. `result_rule` `FIT1`.
  AI: Schreiben Inhalt + Form (0–3 each, word caps, a 0 zeroes the part, ×2), Sprechen 2 + 4 + 4 + Aussprache 2 (unheard → Super Admin).
- **Certificate** (`goethe_a1_certificate.py`): passed attempts only, "VIZU-Academy Vorbereitung zum Goethe" with a "no official Goethe
  certificate" line, number `VIZU-GA1-…`, registry id `ga1:<attempt>`.
- **Content:** `app/data/goethe_a1/mt01–10.json` + `images/` (Hören Teil 1 and Sprechen Teil 3 are pictures); scripts, each plan / apply
  --confirm: `goethe_a1_import` (fills only empty DRAFT tests), `goethe_a1_keys` (publisher's Lösungsschlüssel `loesungen.json`, Hören + Lesen),
  `goethe_a1_audio --dir <folder> [--publish]` (files "…Test<n>, Teil<1|2>.mp3", fills only empty Teile). All 10 published 2026-11-30.
  Access: Modelltest 1's first attempt is free, 2–10 require the purchased A1 course (49 000 UZS) (`vizu_pay/access.py`; owner 2026-12-01).
- **VIZU-Multilevel level test score bands + lenient Multilevel AI (2026-12-09, overlay 87, owner):** the level (certificate, `overall_level`) follows the Gesamtergebnis:
  1–20 A1, 21–40 A2, 41–60 B1, 61–80 B2, 81–100 C1, 0 = unter A1 (`vizu_multilevel/service.py:LEVEL_BANDS` / `level_for_total`, also each competency's own level; it used to be
  the weakest competency + A1 from 20); script `app/scripts/vizu_multilevel_level_bands.py` plan / apply --confirm rewrites stored `overall_level` / `discarded_reason`. Multilevel
  Modelltest Schreiben / Sprechen AI (`mock_exam/multilevel_ai.py`): the AI gives `task_score` (Aufgabenerfüllung + topic, no grammar deduction) and `grammar_errors`, the server
  deducts 0.25 per error (never below 0, capped 40), spelling never costs a point, totals round to 0.5 steps half up; old `score` answers still valid. Tests
  `test_multilevel_ai_lenient`, `test_vizu_multilevel_level_bands_script`, `test_goethe_a1`.
- **UI:** student `fe/app/(dashboard)/vorbereitung/goethe-a1/` (the exam overview is the shared `exam-overview.tsx`), admin
  `/admin/mock-exams/goethe-a1` (publish, answer keys, audio `?exam=goethe-a1`, attempts + override 0–12).
- **Tests:** `tests/test_goethe_a1.py`; E2E `goethe-a1.spec.ts` (local seed `D:\vz_tmp\work\ga_e2e_seed.py`).
- **New illustrations, Modelltests 1-10 (2026-12-11, DEPLOYED as overlays 102 + 103, not pushed):** the 20 pictures are scanned book pages (10 Hören Teil 1 = 6 questions x 3 option pictures, 10 Sprechen Teil 3 = 6 cards with a `?` / `!` mark that must be kept) = 240 pictures. New assets live apart in `app/data/goethe_a1/images_v2/` (`mapping.json` v3: 240 items + 20 composites with old -> new, exact question / task ids and page sha256; `inventory.json`, `svg/`, `png/`, `pages/`); `images/` is never touched. Modelltests 1-10 are done as 240 hand-built flat-vector SVG pictures (no AI: the Gemini key has no image quota; 81 carry text, flagged `contains_text`) = 20 replacement pages `pages/mtNN-h1-page.png` (replaces `gaNN-h1.jpg`) and `pages/mtNN-s3-sheet.png` (replaces `gaNN-s3.jpg`). MT1 approved by the owner in chat, MT2-10 approved with the publish orders (`approval` in mapping; a DB decision wins). Staff review: `/admin/mock-exams/goethe-a1/illustrations` (`services/mock_exam/goethe_a1_illustrations.py`, app_settings key `goethe_a1_illustrations`, audit `goethe_a1_illustration_decision`). Publish step `services/mock_exam/goethe_a1_illustrations_publish.py` + CLI `python -m app.scripts.goethe_a1_illustrations plan | apply --confirm <id> | rollback-plan | rollback --confirm <id>` (run with cwd = backend; a page is published only if all its pictures are approved, ids + sha256 + the original current URL match; only `listening_contents.image_url` / `speaking_tasks.image_url` change; audit `goethe_a1_illustrations_publish` / `_rollback`). Production 2026-12-11: 20 URLs switched (MT1-5, then MT6-10), fingerprints identical, originals kept. The Sprechen image also reaches the AI evaluation. Tests `test_goethe_a1_illustrations`, `test_goethe_a1_illustrations_publish`, E2E `goethe-a1-illustrations.spec.ts` (`E2E_GOETHE_PUBLISHED=1` after `gi_localpub.py apply`; `goethe-a1.spec.ts` takes `E2E_HOEREN_IMAGE` / `E2E_SPRECHEN_IMAGE`).

## 24. Teacher exams, Sprechen Teil scoring, teacher review sources, site statistics (2026-12-05)

- **Teacher panel → Prüfungen** (`/teacher/pruefungen`, `/teacher/pruefungen/[attemptId]`; `api/teacher/exams_router.py`, `services/teacher/exams.py`, `fe/features/teacher/exams/`):
  every exam type that exists (Multilevel, Goethe A1, the VIZU level check) with students / attempts / awaiting / evaluated / average, filtered + paginated attempt
  lists, one profile per attempt with the four sections, answers, points, status (not started / in progress / submitted / awaiting evaluation / evaluated) and evaluator.
  A teacher sees only their students (outside the scope = 404), the Super Admin everything; recordings through an access-checked stream.
- **Sprechen Teil scheme** (`multilevel_scoring.SPRECHEN_TEILE`): Teil 1.1 / 1.2 / 2 / 3 = 5 / 5 / 5 / 6 = raw 21; a teacher / Super Admin scores each Teil
  (`multilevel_speaking_eval.evaluate`, table `mock_speaking_teil_scores`), the server validates and sums; 0–75 = the ONE official Speaking table
  (`convert_raw`, no proportional formula). Historical results: `scripts/multilevel_speaking_teile plan | apply` (read-only classification: 22 nothing recorded,
  23 already on the 21 scale, 8 old six-criteria results + 1 waiting → manual review, 0 recalculated; nothing was invented or changed).
- **Teacher reviews** (`teacher_market/reviews.py`, one table + API): sources COURSE (enrolled student, per course), GROUP (student in an active group of the
  teacher), PEER (colleague teacher); one GROUP / PEER review per reviewer and teacher, edit own, no self-rating (403 + CHECK), administrators moderate
  but do not rate, 8 writes per hour (429). Profile shows average, 5…1 distribution, list; the group page shows the teacher's rating with a link to the form
  (`fe/features/teacher-market/components/group-teacher-rating.tsx`).
- **Site statistics** (`services/site_stats.py`, `GET /site-stats`, `fe/features/site-stats/`): "Abonnenten" = registered learner accounts in good standing
  (role STUDENT, active, not banned / suspended); "online" = distinct students with a heartbeat in the last 2 minutes (reads `student_sessions`, no new write), shown as that real count + `SITE_STATS_ONLINE_BASE` (50, owner 2026-12-06, motivation: the panel always shows 50+; `site_stats.online()` stays the real count, 0 = real number only);
  10 s process cache, refetch every 30 s; panel in the student header (desktop) / slim line (phones).
- **Tests:** `test_teacher_exams`, `test_multilevel_speaking_eval`, `test_multilevel_speaking_teile_script`, `test_speaking_teil_scores_migration`,
  `test_teacher_market` (sources), `test_teacher_review_sources_migration`, `test_site_stats`, unit `teacher-exams.test.mjs`, E2E `site-stats.spec.ts`.

## 25. AI Teacher, Ustozga Savol, Xarid qilish, Goethe A1 product, dashboard medals (2026-12-05, migration `c4e8f1a6d2b9`) — deployed (overlays 52 + 54)

- **AI Teacher** (`/ai-teacher`; `api/ai_teacher/router.py` → `services/ai_teacher/service.py`, `models/ai_teacher.py`, `fe/features/ai-teacher/`): general AI chat with a German-teacher specialty (since 2026-12-06 no scope limit; before: German-only).
  `chat()` order: validate (≤ 1000 chars) → per-minute limit (429 `AI_TEACHER_RATE`) → (the prompt-injection regex was removed 2026-12-06) →
  atomic daily reservation (`ai_teacher_usage`, `INSERT … ON CONFLICT … WHERE used < 50`, Asia/Tashkent day, 429 `AI_TEACHER_LIMIT`) → model → on any failure the
  reservation is released (503 `AI_TEACHER_UNAVAILABLE`). The model answers JSON `{in_scope, answer}`; `in_scope=false` only for harmful / illegal requests → the fixed bilingual (uz/de) refusal. Provider chain (`call_model`, 2026-12-06): gateway (`AI_TEACHER_BASE_URL` / `AI_TEACHER_API_KEY` / `AI_TEACHER_MODEL`, when set) -> Gemini (`GEMINI_API_KEY`) -> free
  OpenAI-compatible providers whose key is set: `GROQ_API_KEY`, `CEREBRAS_API_KEY`, `OPENROUTER_API_KEY`, `MISTRAL_API_KEY`, `GITHUB_MODELS_TOKEN`, `NVIDIA_API_KEY` (+ `<NAME>_MODEL`); first answer wins, all failing = 503. Production: Gemini + Groq (GROQ_MODEL default openai/gpt-oss-120b, set 2026-12-06) are set so far.
  Since 2026-12-07 `chat()` builds the system prompt in `_system_prompt`: `SYSTEM_PROMPT` + `ai_teacher/context.py:PROJECT_INFO` (platform facts, keep in step with the site; no prices) + `student_profile` (the asker's first name, active courses, completed lessons per level, streak / time, AI usage today; no contact / payment data) + an output reminder. A failing profile is skipped.
  Since 2026-12-07 the same free providers (`FREE_PROVIDERS` in `services/ai_failover.py`: `configured()`, `chat_text`, `chat_json`, `fallback_json`) also back up every other Gemini-only job:
  `lesson_skills/ai_evaluation.call_gemini_json` (model name then `label:model`), `mock_exam/ai_service._call_gemini` (text-only parts; audio / image parts keep the Gemini error),
  `vizu_multilevel/schreiben_evaluation_service._call_json`; speech-to-text (`speech_to_text_service._GroqProvider`, `GROQ_STT_MODEL` default `whisper-large-v3-turbo`) takes over when the
  main provider fails or has no key and `GROQ_API_KEY` is set (no pronunciation `observations`). No free key configured = the original Gemini error. GitHub Models was retired by GitHub on 2026-07-30 (its endpoint only answers "OK"): leave `GITHUB_MODELS_TOKEN` empty. Out of scope: `medien/subtitle_ai.py`.
- **Ustozga Savol** (student `/ustozga-savol`, `/ustozga-savol/[id]`; teacher panel `/teacher/fragen`, `/teacher/fragen/[id]`; `api/teacher_questions/router.py` →
  `services/teacher_questions/service.py`, `models/teacher_question.py`, `fe/features/teacher-questions/`): 5 questions per student and Tashkent day (advisory lock + count,
  429 `TEACHER_QUESTION_LIMIT`), duplicate guard 24 h (409), statuses PENDING / IN_REVIEW / ANSWERED / CLOSED, follow-ups (reopen ANSWERED → IN_REVIEW; max 100 messages per question, 409 `THREAD_FULL`), attachment
  PNG / JPEG / PDF ≤ 5 MB (extension + MIME + magic bytes, random name under `protected_storage/…/teacher-questions`, served only through the two attachment endpoints).
  Visibility: a teacher sees unassigned + own questions (others = 404), the Super Admin all + `assign` + `statistics`. Notifications: answer → student, assignment / follow-up → teacher.
- **Goethe A1 Modelltest product** (`services/vizu_pay/goethe_a1_product.py`, plan `GA1_MODELLTEST`, `user_entitlements.product = GOETHE_A1_MODELLTEST`, 29 000 UZS default,
  price / sale status in `app_settings` key `goethe_a1_modelltest`, Admin → Payments → Zahlungs-Einstellungen): same manual flow as Multilevel Premium (card, receipt or
  date + time, PENDING → Super Admin approve / reject / refund, `lifecycle` grants / revokes the entitlement). `access.can_access_model_test` Goethe branch = first attempt free
  OR `owns_level(user, "A1")` (A1 course ⇒ free, 409 `INCLUDED_WITH_A1` on an order) OR active entitlement. Admin order filter `kind=goethe`, category `GOETHE_A1`.
- **Xarid qilish** (`/purchases` → `/purchases/video-courses` | `/mock-tests` | `/online-courses` | `/promo-code`; `fe/features/purchases/`): Video-Kurslar = `/vizu-pay/offers` + `/status` + LMS levels
  (existing `CheckoutModal`); Mock-Testlar = `/vizu-pay/multilevel` (existing modal) + `/vizu-pay/goethe-a1` (`goethe-a1-modal.tsx`); Online-Kurslar = `/online-courses`
  (existing `PaymentModal`). **2026-12-06 (owner): the old "Angebote / Xarid qilish" section is gone** — `/angebote` + `/vizu-pay` redirect to `/purchases/video-courses` (query kept), the
  Video-Kurslar tab holds what the old page held (status, order history, `?offer=` checkout; since 2026-12-27 the promo code field is the own tab `/purchases/promo-code` = `promo-code-redeem.tsx` → `POST /vizu-pay/promo/redeem`), `vizu-pay-page.tsx` deleted, in-app links point to
  `/purchases/video-courses`; admin `/admin/angebote` (prices) stays. No sidebar entry: Xarid markazi = the dashboard hub tile (`/purchases`); sidebar "Medallar" (`/achievements`) took the old slot.
  AI Teacher history (2026-12-06): EVERY question is saved - answered, refused and unanswered (AI down: stored without an answer, a retry of the same text reuses the row); refused / unanswered rows are not sent to the model (`_recent_turns`). `GET /history?before=&limit=` returns `{items, has_more}` (100 per page, "Eski xabarlarni ko'rsatish" button); the screen used to show nothing after a reload because the frontend expected a bare array (fixed). Storage budget `MAX_STORED` = 3000 messages per student (oldest pruned). Resource budget (`_gate`): 1 question per student at a time (429 `AI_TEACHER_BUSY`), 8 model calls at once + 8 queued for 12 s, else 503 `AI_TEACHER_BUSY` (nothing counted), 75 s total per question; no DB connection is held during the AI call.
  - **VIZU-Teacher voice chat (2026-12-23, migration `d1f6a3c9e8b2`):** `/ai-teacher` now has two panels with a switch on top (`ai-tab-text` typed chat 50 / day, `ai-tab-voice`). The voice panel replaces the old offline-knowledge voice panel (`ai-teacher-voice.tsx` deleted; its backend routes, the worker and the admin CMS stay). `services/ai_teacher/voice_chat.py`: one turn = learner WAV -> Groq Whisper for German (0.3 s) and Gemini flash-lite audio for everything else = Uzbek (FLEURS check on production: Groq WER ~100 % on Uzbek, Gemini 5-29 %, 1-3 s; `GEMINI_MODEL` flash-latest often answers 503, so voice chat uses `GEMINI_FAST_MODEL`); local Vosk worker last -> LLM JSON `{german, uzbek, correction, emotion}` (Groq first, other free providers, Gemini last) -> Piper German TTS -> audio inline (base64). The learner may speak Uzbek or German, the teacher always answers in German (the Uzbek line is a subtitle). Modes talk / exam / coach / role (8 scenarios), levels A1-C1. Limit 20 minutes per Tashkent day per student (`ai_teacher_voice_usage`). Nothing is stored; the client sends the last <= 8 turns as `history`. Frontend: `fe/features/ai-teacher/` (`components/ai-teacher-voice-chat.tsx` controller + `vizu-teacher-robot.tsx` SVG face with 8 emotions, `voice-chat.css` blue stage 16:9 on computers / 9:16 on phones with the laptop and the robot, `lib/voice-chat-model.ts` pure + unit-tested, `services/voice-chat-service.ts`). Tests: `test_ai_teacher_voice_chat` (+ migration), unit `voice-chat-model`, E2E `ai-teacher-voice-chat.spec.ts` (API stubbed, fake microphone, 10 passed). **DE / UZ switch (2026-12-23):** small panel next to the microphone (`voice-lang`, remembered in localStorage `vizu-teacher-reply-lang`): DE = German voice + Uzbek subtitle; UZ = the teacher explains in Uzbek (Gapiring voice) and then speaks the German phrase to repeat (`vt-phrase`); two clips per answer (`clips`), browser voice only if the worker has none. Not verified with a real student / phone microphone.
  - **Offline voice remediation (LOCAL ONLY, 2026-12-20):** German Vosk STT/Piper TTS, Uzbek Navai Whisper Small STT/Gapiring Edge v2 TTS and SpeechBrain VoxLingua107 language ID are integrated in a separate loopback-authenticated worker. FLEURS n=6: German WER/CER 20.80/8.89%; Uzbek 18.69/7.92%; LID 5/6 per language, with low-confidence clips rejected. Ten concurrent requests succeeded (49.83 s wall); process-tree peak 1,875.7 MiB, not a cgroup cap. Useful Uzbek knowledge round-trip, accurate stress P95, offline network test and Linux `memory.max` remain unproven. CMS retains 61 entries; no migration. Typed chat and VIZU Dialog unchanged. Not production-ready; evidence: `VIZU_AI_USTOZ_VOICE_READINESS.md`; setup: `docs/VIZU_AI_USTOZ_VOICE.md`; focused voice + page tests: 37 passed.
  - **Dashboard** (`components/dashboard/home/`): `dashboard-quick-links.tsx` now has 5 buttons (AI Ustoz, Ustozga savol with the server's used/limit + remaining as a second line inside
  the same 44 px button); `medals-strip.tsx` inside `learning-streak-card.tsx` (earned first, newest first, locked greyed, count = progress) links to `/achievements`
  (existing `AchievementsCard`, was unused since 2026-11-15). No card was resized or removed.
- **Tests:** `test_ai_teacher`, `test_teacher_questions`, `test_goethe_a1_product`, `test_ai_teacher_questions_migration`; E2E `learning-assist.spec.ts`
  (local seed `D:\vz_tmp\work\tm_e2e_seed.py`).

## 26. Spiele hub + Shashka (online Russian draughts 8x8, first edition "VIZU Dame" 10x10; 2026-12-06, migrations `d7a3c5e9b1f2`, `f2a8c4d6e1b9`) — deployed (overlays 57 + 59; overlay 59 = Shashka: 8x8 / 3 rows, 3 / 5 / 7 min, 30 min daily limit, bot with 3 levels, Uzbek student names, `/spiele/dame` -> `/spiele/shashka` redirect; details `docs/GAMES_CHECKERS.md` section 0)

- **Backend:** `be/api/games/router.py` (`/games/checkers`, `/admin/games/checkers`, in `_ALL_ROUTERS`), `be/services/games/checkers/` (`rules` pure engine,
  `matches` server-authoritative moves / queue / rooms / bot / clock / daily limit / settle, `bot` (alpha-beta, levels 1-3), `stats` Elo + boards + replay, `vocab`, `admin`, `config`, `settings_store`),
  models `be/models/checkers.py` (8 tables), seed words `be/data/checkers/motivation_words.json`. Polling (no WebSocket), one row lock per match,
  unique `(match_id, ply)`, Elo exactly once (`rating_applied` + unique history).
- **Frontend:** route group `fe/app/(games)/` (`/spiele`, `/spiele/shashka`, `…/match/[id]`, `…/rangliste`, `…/verlauf/[id]`), `fe/features/games/` (hub, checkers
  board / lobby / match / leaderboard / replay / profile card, admin), `lib/i18n/games-translations.ts`, `app/admin/games/checkers`; sidebar "Spiele".
- **Match screen (2026-12-31, owner):** no move list; a word card after every 3rd ply; the bot pauses 5–10 s by level before its move appears (played by the
  student's poll, `matches._bot_move`; no request sleeps).
- **Look (2026-12-26):** `/spiele*` and `/battle*` carry `.bt-plain` (`fe/features/battle/battle.css`): plain page that follows the light / dark theme; inside it `white`
  utilities mean theme ink, so anything on a colour or picture needs `.bt-on-color`. No dashboard / learning buttons in either navigation (a back button and the logo in the top-left lead to `/dashboard`); Battle has no full-screen
  city background (photo credits sit under the city cards on `/battle`). Dashboard Battle tile and admin theme preview stay navy.
- **Tests:** `test_checkers_rules`, `test_checkers`, `test_checkers_migration`; unit `checkers-board.test.mjs`; E2E `checkers.spec.ts` (two contexts, desktop + Pixel 7).
- **Details / decisions / limitations:** `docs/GAMES_CHECKERS.md`.

## 28. Kreuzworträtsel – Deutschland Reise (A1) + Frankreich Reise (A2) (2026-12-07, migrations `a9d4e7c1b3f6`, `e7c2a5d9b1f4`) — **part 1 deployed (overlay 78), part 2 + M4A deployed 2026-12-07 (overlay 82); not pushed**

- **Backend:** `be/api/games/crossword.py` (`router` `/games/crossword`, `admin_router` `/admin/games/crossword`, both in `_ALL_ROUTERS`), `be/services/games/crossword/` (`layout` pure generator / validator,
  `play` student logic + scoring + unlock, `admin`, `puzzle` publish checks, `assets` image / audio storage + magic-byte checks, `settings_store`, `config`), models `be/models/crossword.py` (6 tables),
  seed `be/data/crossword/rooms.json` (10 rooms × 6 words) and part 2 `rooms_fr.json` + `rooms_fr_layouts.json` (10 rooms × 7 A2 words, pre-computed grids; `be/scripts/crossword_fr_layouts.py`),
  `config.PARTS` (part → country / level / words / map), `crossword_rooms.part`, page-management entry `/admin/games/crossword`. Audio checks accept MP3 / M4A / OGG / WAV (`assets.detect_audio`, `has_video_track`).
- **Frontend:** `fe/app/(games)/spiele/kreuzwortraetsel/` (map, `[number]` room), `fe/features/games/crossword/` (`lib/grid.ts` pure helpers, `lib/sound.ts` Web Audio effects + saved switches,
  `lib/music.ts` shared player, `map-cities.json` + `map-cities-fr.json` pin positions, `components/` map (part tabs) / room / play / grid / completion / sound controls, `admin/` tabs overview / cities / audio / settings),
  `features/admin/services/crossword-admin-service.ts`, hub card in `games-hub.tsx`, nav item in `games-shell.tsx`, i18n keys `games.cw*`; scenes `public/crossword/scenes/*.svg`
  from `frontend/scripts/generate-crossword-scenes.py` (Germany) and `generate-crossword-france.py` (France scenes + `map-frankreich.svg`).
- **Rules:** server-authoritative answers, best score per room only, hint −2, exactly 6 words per room in part 1 / 7 in part 2, publish blockers, sequential unlock per part (`/home` has `parts[]`, each room card `part`, `index`, `part_total`, `level`);
  answers never in a student response except hint / after completion.
- **Tests:** `test_crossword`, `test_crossword_migration`, `test_route_protection` (asset allow-list); unit `crossword-grid.test.mjs`, `crossword-sound.test.mjs`; E2E `crossword.spec.ts` (desktop + Pixel 7).
- **Details / decisions / limitations:** `docs/GAMES_CROSSWORD.md`.

## 29. VIZU Coin (VC) – wallet, ledger, rewards, packages, Coin Shop, closed cash-out (2026-12-07, migration `b5e1c8a2d7f3`) — **deployed 2026-12-07 (overlay 79), not pushed; cash-out CLOSED, no VC issued**

- **Backend:** `be/models/coin.py` (22 `coin_*` tables), `be/services/coin/` (`ledger` double entry, `wallet`, `rewards` + `hooks`, `purchases`, `shop`, `settings` cash-out gate + readiness, `redemption`, `payout` provider interface,
  `fraud`, `reconcile`, `reports`, `audit`, `notify`, `admin`), `be/api/coin/student.py` (`/wallet`, `/coin`, `/coin-shop`), `be/api/coin/admin.py` (`/admin/economy`), CLI `be/scripts/coin_permissions.py`;
  reward hooks in `services/lms/progress.py`, `achievements.py`, `lesson_skills/skill_tests.py`, `vizu_multilevel/service.py`, `battle/scoring.py`, `games/crossword/play.py` (savepoint, errors swallowed).
- **Frontend:** `fe/features/coin/` (`components/` wallet / shop / withdraw views, `admin/` economy-admin + tabs-money + tabs-ops + ui), `features/admin/services/economy-admin-service.ts`, `services/coin-service.ts`,
  routes `(dashboard)/wallet`, `wallet/withdraw`, `coin-shop`, `app/admin/economy`, i18n `lib/i18n/coin-translations.ts`, sidebar + search entries, admin nav "VIZU Economy".
- **Rules:** nobody receives VC automatically (no backfill); no user-to-user transfers; cash-out CLOSED (server locks `COIN_CASHOUT_ALLOWED` / `COIN_LIVE_PAYOUT_ALLOWED` + DB flags + readiness + high-risk permission);
  prices and amounts only from the server; ledger immutable, corrections by counter-booking; existing paid products cannot be bought with VC.
- **Tests:** `test_coin_{ledger,rewards,purchases,shop,cashout,security,migration,integration}`, `test_route_protection`, `test_page_management`; E2E `e2e/tests/vizu-coin.spec.ts`.
- **Wallet economy extension (2026-12-07, deployed as overlay 81, not pushed, migration `d4b7f1a9c6e2`):** 1 VC = 100 UZS display rate, official reward table (11 rules seeded INACTIVE, switched on by staff in one click), server-side trackers `be/services/coin/activity.py` (daily login / 7-day streak on the Tashkent day, music, film, video, book, dictionary), VC course purchase `course_vc.py` (admin-enabled Angebote only, order gateway `vizu_coin`), cosmetics shop (7 backgrounds 30 VC, 8 frames 10 VC, validated style tokens, WebP product images), header chip + dashboard widget + 3-tab `/wallet` (Balans / Qanday ishlaydi? / Shop); tests `test_wallet_economy`, `test_wallet_economy_migration`, E2E `wallet-economy.spec.ts`.
- **Shop promo codes (2026-12-07, deployed as overlay 83, migration `f2c9a4e7d1b6`, not pushed):** category `PROMO` products 10/20/30/40/50 % = 250/500/650/800/1000 VC; the purchase issues a personal single-use COURSES `PromoCode` (`shop._issue_promo_codes`), stacked on the reduced offer price by the existing checkout; `GET /coin-shop/my/promo-codes`; refund disables an unused code; tests `test_coin_shop_promo*`; packages not covered.
- **Shop looks (owner 2027-01-02, migration `c7e1a4b9f2d6`, deployed `f40be168`):** `PROFILE_COSMETICS_IN_SHOP = True`; 4 avatar frames (10 VC), 4 profile background effects and 4 menu backgrounds (new category `MENU_BACKGROUND`, 30 VC) in burgundy / green / grau / diamond; the 15 older looks are switched off (owned ones keep working). White cards `cosmetic-shop.tsx`; menu look drawn in `sidebar.tsx` / `mobile-nav.tsx`; `effect` token shine / diamond (CSS `.cosmetic-fx`); tests `test_coin_shop_cosmetics_migration`, `wallet-economy.spec`.
- **Checkout VC part-payment + educational Shop catalog + My Products (2026-12-09, LOCAL ONLY, not deployed / pushed, migration `a3d8f5b2c7e1`):** owner spec "universal VC discount, max 50 %". `services/coin/checkout.py` (`policy` / `max_vc` / `preview` / `settle` / `give_back`): a paid checkout (course offers `/vizu-pay/orders`, Multilevel Premium, Goethe A1) takes `vc_amount`; the server caps it at floor(due x 50 %) // 100 VC of the amount still due after promo / medal (422 `VC_LIMIT_EXCEEDED`, `VC_AMOUNT_INVALID`, 409 `INSUFFICIENT_BALANCE`, 403 `CHECKOUT_VC_DISABLED`), debits in the order's transaction (key `order-vc:<order id>`, ledger type SPEND), stores `subscription_orders.vc_amount` / `vc_discount_amount` and gives the VC back (REFUND reversal, idempotent) on reject / fail / cancel / expire / refund (`lifecycle` + `_sweep_expired`). Full VC payment is closed: constants `CHECKOUT_VC_MAX_PERCENT = 50`, `FULL_VC_PAYMENT_ALLOWED = False` (`course_vc.purchase` answers `FULL_VC_PAYMENT_NOT_ALLOWED`, `list_offers` empty), `PROFILE_COSMETICS_IN_SHOP = False` (frames / backgrounds hidden from `/coin-shop` and its tabs, rows kept). Admin settings `checkout_vc_enabled` / `checkout_vc_max_percent` (0..50). `GET /coin-shop/catalog` (`coin/catalog.py`: course offers, `product:multilevel`, `product:goethe_a1` with UZS price, VC price, 50 % limit, status) and `GET /coin-shop/my/products` (`owned` / `active`); UI `VcPartPay` in the three checkout modals, `catalog-view`, `my-products-view`, route `/my-products`. Tests `test_checkout_vc` (+ migration), unit `checkout-vc.test.mjs`, E2E `wallet-economy.spec.ts`. Not in the catalog / VC checkout: books (Medien), online / teacher courses, Wortschatz; PROMO discount-code products stay (owner decision open).
- **Details / gaps:** `docs/VIZU_COIN.md`; legal / operational prerequisites for cash-out: `docs/VIZU_COIN_COMPLIANCE_READINESS.md`.

## 30. VIZU Dialog — REMOVED 2026-12-23 (owner request)

- The student pages `/dialog`, `/dialog/[slug]`, the admin page `/admin/dialog`, the sidebar / admin-nav / search / home-tile entries, the routers `/dialog` + `/admin/dialog`, `services/dialog/*` (engine, content, providers, admin ...), `scripts/dialog_seed.py`, `dialog_stt_eval.py`, the coin hook `hooks.dialog_completed`, the `DIALOG_*` provider settings and the Dialog tests / E2E / `docs/VIZU_DIALOG.md` are gone.
- **Kept on purpose:** the 7 `dialog_*` tables + `models/dialog.py` + migrations `c4f2a8d6e913` / `d9a3f6b1c8e2` (student data, no drop without a verified backup and the owner's decision), the coin rule `dialog_completed` (inactive code path), the settings `DIALOG_VOSK_MODEL_PATH` / `DIALOG_PIPER_MODEL_DIR` (production `.env` names).
- **Moved (used by the AI-teacher voice worker):** `services/dialog/{audio,local_tts,vosk_stt}.py` -> `services/voice_local/`; frontend `features/dialog/{hooks/use-recorder,lib/vad,lib/wav}` -> `features/voice-recorder/` (`lib/mic.ts` = `MicState`). Tests: `test_voice_local_{audio,tts,vosk}.py`, unit `voice-recorder.test.mjs`.

## 31. Public results "VIZU Academy natijalari" on the Ma'lumot page (2026-12-09, no migration) — **LOCAL ONLY: not deployed, not pushed**
- **Backend:** `services/about_statistics.py` (one service, rules in its docstring), public `api/public_statistics/router.py` (`GET /public/statistics/about`, no login, aggregates + definitions, `Cache-Control: public, max-age=60`), admin `api/admin/public_statistics_router.py` (`/admin/public-statistics`: GET staff, `PUT /settings` + `POST /refresh` SUPER_ADMIN, audited). Reuses `services/admin/student_stats` (`is_student`, `is_blocked`, `is_active(now, days)` - the one student definition), `services/certificate/registry`, `services/lms/structure`, `achievements` completion rule.
- **Numbers:** active_students (student, not blocked, login or lesson progress within `activity_period_days`, default 30, 1-365; same rule as the admin "Aktiv"), certificates_issued (valid `certificates` rows + issued VIZU-Multilevel numbers + derived Modelltest / Goethe A1; student holders; by category COURSE / VORBEREITUNG / VIZU_MULTILEVEL), video_course_completers (distinct students with all published lessons of a level course `lesson_completed`), active_online_students (`teacher_course_enrollments` ACTIVE, activated, not ended, approved running course). Optional (admin switches): total_registered_users, total_video_courses, total_online_courses, completed_model_tests, completed_lessons, total_teachers, learned_words. Disabled = `null`.
- **Cache / settings:** `app_settings["about_statistics"]` (period + switches) and `["about_statistics_snapshot"]` (shared by all workers, `ABOUT_STATISTICS_CACHE_SECONDS` = 300, recomputed automatically, admin refresh). No number can be typed in; every settings change / refresh writes an audit entry (`PUBLIC_STATISTICS_SETTINGS_UPDATED` / `_REFRESHED`).
- **Frontend:** `features/information/components/results-section.tsx` (4 navy / gold cards, count-up `use-count-up.ts` with IntersectionObserver, expandable "Qo'shimcha natijalar"), `services/results-service.ts`, `hooks/use-about-statistics.ts`, `lib/results-format.ts`; inserted in `information-page.tsx`. Admin page `app/admin/analytics/public-statistics/page.tsx` (German; link from Analytics; registered in `page_management.py`). Texts: namespace `informationen` (uz / de `translations.ts`, en / ru `extra/part2.ts`).
- **Tests:** `tests/test_about_statistics.py` (counting, exclusions, duplicates, cache, settings audit, HTTP 401 / 403), `test_route_protection` allowlist, unit `tests/unit/results-format.test.mjs`, E2E `e2e/tests/about-results.spec.ts` (desktop + Pixel 7).

## 32. Vorbereitung Goethe A2 Modelltests (2026-12-11, certificate / Coin Shop / medal reward added the same day, migration `e8c4a1f7b3d6`) — **DEPLOYED 2026-12-11: core = overlay 105 (owner: "to'liq deploy qil A1 kabi tizimda"), certificate + Coin Shop + medal reward = overlay 106 (owner: "A2 sertifikat, Coin Shop va medal mukofotlarini ham qo'sh"); not pushed**
- **Content:** owner material `D:\VIZU-A2 Goethe\` (JSON `vizu_a2_tests.json` = the only source; PDF only compared: 400 answers / transcripts identical, only the "20-30" dash differs). Private copy `backend/app/data/goethe_a2/` (JSON + 169 emoji PNG; never served), pictures copied to `uploads/images/mock-exams/goethe-a2/`. 10 Modelltests x (Lesen 20 + Hören 20 single-choice `MockQuestion`s, answer token in `answer_key`, Hören Teil 4 = TRUE_FALSE Ja / Nein, Teil 2 / 3 options `img:<path>`), Schreiben (SMS 20-30 / e-mail 30-40 words) + Sprechen (3 cards + "Einzelübung" hint) as tasks; transcripts in `MockQuestion.explanation` / `ListeningContent.transcript` (results of a finished attempt only).
- **Engine = Goethe A1 engine:** provider GOETHE, level A2, `multilevel_exam_service.goethe_module(db, test_id)` -> `goethe` / `goethe_a2`. `services/mock_exam/goethe_a2.py`: raw 0-20 per part, points = raw x 1.25 (25 per part, total = floor(sum x 5 / 4)), pass = total >= 60 AND Lesen+Hören+Schreiben >= 45/75 AND Sprechen >= 15/25; grades 90 SEHR_GUT / 80 GUT / 70 BEFRIEDIGEND / 60 BESTANDEN; certificate of a passed exam (below); AI rubrics + validators for Schreiben / Sprechen (AI off -> Super Admin override raw 0-20); result summary `exam: "GOETHE_A2"` + `a2{rule, total_points, written_points, speaking_points, *_ok}`. Times Lesen 30, Hören = audio length + 5, Schreiben 30, Sprechen 15.
- **Import:** `app/scripts/goethe_a2_import.py plan / apply --confirm <id>` (`services/mock_exam/goethe_a2_import.py`: validates the JSON, creates GOETHE/A2 + 10 DRAFT tests, fills only empty DRAFT tests without attempts, audit `mock_exam_goethe_a2_import`). Audio: `goethe_a2_audio.py plan / apply --dir <folder> --confirm <id> [--publish]` (10 MP3 keep their file names, `attach_shared`, audit `mock_exam_goethe_a2_audio`).
- **Hören audio "once":** shared audio per test, signed token bound to the student's own IN_PROGRESS attempt (`multilevel_audio._require_open_hoeren`: section OPEN, within deadline + 30 s, else 403 `AUDIO_SECTION_CLOSED`), Range supported, `no-store`; player `shared-audio-player.tsx` (`once`): no controls, starts at the server clock offset, seeks snap back. Limit: a determined user can still save the stream during the exam.
- **Access / payment:** Modelltest 1 = first attempt free, 2-10 = A2 course owner (`owns_level(user,"A2")`, owner default, to confirm) or product `GA2_MODELLTEST` / entitlement `GOETHE_A2_MODELLTEST` 29 000 UZS (`services/vizu_pay/goethe_a2_product.py`, settings key `goethe_a2_modelltest`, audit `ga2_settings_updated`; manual gateway, 50 % VC part payment like A1). `access.py` A2 branch, `lifecycle.py`, `offers.py`, `plans.py`, `purchases.py`, `admin_service.py` (kind filter `goethe` = A1 + A2), `coin/hooks.py`.
- **Routes:** `api/mock_exam/goethe_a2_router.py` (`/goethe-a2/exams|history|info`, `/admin/goethe-a2/tests|attempts`), `api/vizu_pay/router.py` (`/vizu-pay/goethe-a2`, `/quote`, `/orders`), payment settings PUT `goethe_a2_price / goethe_a2_status`.
- **Frontend:** hub `vorbereitung-view.tsx` (A2 -> GOETHE -> `/vorbereitung/goethe-a2`), pages `(dashboard)/vorbereitung/goethe-a2/{page, pruefung/[attemptId], ergebnis/[attemptId]}`, `features/vorbereitung/{lib/goethe-a2.ts, services/goethe-a2-service.ts, components/goethe-a2-footer.tsx}`, shared exam components extended by `format: "GOETHE_A2"` (`paper-teil.tsx` picture grid / chips, `shared-audio-player.tsx`, `exam-section.tsx` word counter, `answer-review.tsx` transcripts), purchase list row + `goethe-a1-modal.tsx` (`level="A2"`), admin payment settings / filters / labels, teacher exams kind `GOETHE_A2`, i18n namespace `goetheA2` (uz / de / en / ru) + `buy.g2*`.
- **Certificate (owner 2026-12-11, migration-free):** `services/mock_exam/goethe_a2_certificate.py` (derived from the attempt, nothing stored): only a PASSED exam (`result_level` in SEHR_GUT / GUT / BEFRIEDIGEND / BESTANDEN — A2 has no pass mark per part, unlike A1) gets one, listing all four parts + total + Prädikat; number `VIZU-GA2-<year>-<10 hex>`, registry item `ga2:<attempt id>` (student `/my-certificates/{id}/pdf`, admin Zertifikate, Ma'lumot statistics, KPI count), result summary `certificate{available, reason NOT_GRADED | NOT_PASSED, number, item_id}`; practice certificate of VIZU Academy, never Goethe-Institut. Wired in `multilevel_exam_service._goethe_summary`, `certificate/registry.py`, `certificate/pdf_access.py`, `about_statistics.py`; card on `goethe-a2/ergebnis/[attemptId]` (`goetheA2.certificate*`).
- **Coin Shop (owner 2026-12-11):** `coin/catalog.py` lists `product:goethe_a2` (category GOETHE, level A2, server price, VC part payment like A1; OWNED = entitlement or A2 course, PENDING = order waiting) and the "Aktiv" entry `/vorbereitung/goethe-a2`; order plan `GA2_MODELLTEST` shows in "Olingan" (`_plan_info`, `_entitled`). The frontend catalogue is generic (no change).
- **Medal reward (owner 2026-12-11, migration `e8c4a1f7b3d6`):** product `GOETHE_A2` (`models/mock_reward.py`, both CHECK constraints widened; the A2 rule now points at it, still DISABLED, medal `level-a2` still INACTIVE: a Super Admin enables both in Admin -> Achievements). `mock_rewards.py` (labels / link / `product_tests`), `vizu_pay/access.py` (`has_mock_reward_access` A2 branch + the A2 branch of `can_access_model_test`), `reward_unlocked` on the A2 list + badge `exam-reward-badge`. A reward opens only its own product (A2 never opens A1 / B1-C1 and vice versa).
- **Not built:** admin A2 overview page (publish via `--publish` or the generic mock-exam admin), admin audio page for `exam=goethe-a2`, A2 cards in Ma'lumot statistics.
- **Tests:** `tests/test_goethe_a2.py` (13: scoring, validators, certificate rules + PDF, data + not public, 401 / 403, import, audio token binding, all-correct 100 / all-wrong 0 / override boundaries 58-62-77, certificate + Coin Shop checks in the flow), `tests/test_goethe_a2_product.py` (7), `tests/test_mock_rewards.py` (A2 case), `tests/test_mock_reward_a2_migration.py`, `e2e/tests/goethe-a2.spec.ts` (free all-correct run + certificate download + Coin Shop + purchase + all-wrong run, audio plays / seek snaps back, 24 pictures load, no key / transcript in any API answer during the exam with a positive control, no horizontal scroll; desktop + Pixel 7).

## 33. Vorbereitung Goethe B1 Modelltests (2026-12-26, migration `b1f7c3a9d2e5`) — **DEPLOYED 2026-12-27 `b553db69`, not pushed**
- **Content:** owner's book "VIZU-Academy Vorbereitung zum Goethe B1" (PDF, keys inside) + 10 MP3, parsed once into `backend/app/data/goethe_b1/` (JSON = the only source, 600 keys; 20 pictures; never served). Audio stays outside git.
- **Engine = Goethe A1 / A2 engine:** provider GOETHE, level B1, `multilevel_exam_service.goethe_module` -> `services/mock_exam/goethe_b1.py`. Four modules of 0-100, pass from 60: Lesen / Hören 30 items (right / 30 x 100), Schreiben 40 + 40 + 20, Sprechen 28 + 40 + 16 + 16 Aussprache (no audio observations -> Super Admin decides). Total = average rounded down; grades 90 / 80 / 70 / 60; passed = all four taken and >= 60; certificate `VIZU-GB1-…` (`gb1:<attempt id>`) lists the passed modules. Times Lesen 65, Hören = audio + 5, Schreiben 60, Sprechen 30.
- **Database:** section score CHECKs widened to 0-100 (the constraint names still say `0_75`); downgrade restores 75 and fails while a B1 score above 75 exists.
- **Import:** `app/scripts/goethe_b1_import.py plan / apply --confirm <id>`, then `goethe_b1_audio.py plan / apply --dir <folder> --confirm <id> [--publish]`.
- **Access / payment:** Modelltest 1 first attempt free; 2-10 = B1 course owner or product `GB1_MODELLTEST` / entitlement `GOETHE_B1_MODELLTEST` 29 000 UZS (`services/vizu_pay/goethe_b1_product.py`, settings key `goethe_b1_modelltest`). No medal reward opens it.
- **Routes / frontend:** `api/mock_exam/goethe_b1_router.py`, `/vizu-pay/goethe-b1[/quote|/orders]`; pages `(dashboard)/vorbereitung/goethe-b1/…`, `features/vorbereitung/lib/goethe-b1.ts`, Coin Shop `product:goethe_b1`, purchase list, admin payment settings, teacher exam kind `GOETHE_B1`.
- **Not built:** admin B1 overview / audio page, medal reward, B1 cards in Ma'lumot statistics beyond certificates.
- **Tests:** `tests/test_goethe_b1.py`, `tests/test_goethe_b1_product.py`, `e2e/tests/goethe-b1.spec.ts`.
- **Exam bar (2026-12-27, `f838066f`):** shared by all pruefung pages; `dashboard-layout.tsx` gives their `<main>` `overflow-x-clip` (no scroll container), so `sticky top-[82px]` in `multilevel/exam-section.tsx` holds. Do not put `overflow-y-auto` back on those routes.

## 34. Study reminders (web push + Android app; 2026-12-27, migration `c9a5e2d7f4b8`)
- **What:** 5 reminders a day in the student's zone (default Asia/Tashkent): 08:00 Kurs, 12:00 Wortschatz, 16:00 Kurs, 19:00 Wortschatz, 21:00 Music & films. Each kind and time changeable, master switch, test message. Texts: `backend/app/data/reminder_texts.json` (8 per kind, never the same twice in a row).
- **Backend:** `services/reminders/` (`slots`, `texts`, `webpush` = VAPID + aes128gcm with `cryptography` + urllib, push hosts allow-listed; `service`, `scheduler`), `api/reminders/router.py` (all `get_current_user`): `GET /reminders`, `PUT /settings`, `POST|DELETE /subscriptions`, `POST /test`, `POST /app-sync`, `GET /resume`. The round runs in the existing 30 s loop (`services/teacher_market/scheduler.py`, off when `APP_ENV=test`), catch-up 30 min, once per (user, day, slot); 404 / 410 delete the subscription.
- **Settings:** `VAPID_PUBLIC_KEY` / `VAPID_PRIVATE_KEY` (create once: `python -m app.scripts.reminders_vapid --env-file .env --apply`; a new key cuts off every browser), `VAPID_SUBJECT`, `REMINDERS_ENABLED`. Without keys nothing is offered or sent.
- **Frontend:** `features/reminders/` (offer on the dashboard: "Keyinroq" = 3 days; `ReminderSettingsCard` = Settings `#eslatmalar`), `(dashboard)/erinnerung/[kind]` (Kurs -> last lesson, Wortschatz -> `/woerterbuch?tab=random`, media -> `/medien`), `public/sw.js` `push` / `notificationclick`, pictures `public/reminders/` (`scripts/generate-reminder-art.mjs`).
- **Android app:** no Web Push in a WebView: `VizuReminders` plugin, `ReminderScheduler` / `ReminderReceiver` schedule the server's plan on the phone (two inexact alarms per time: 10 min window + allow-while-idle backup; no exact-alarm permission; no Firebase). While the app reports it can notify (`app_synced_at`, 30 days), Android browsers get no push (no doubles). iPhone: Home-Screen site only.
- **Tests:** `tests/test_reminders.py`, `test_reminders_migration.py`, `frontend/tests/unit/reminders.test.mjs`, `e2e/tests/reminders.spec.ts` (push service stubbed; needs VAPID keys on the local backend).
- **New payment -> Super Admin (2027-01-01, no migration):** `services/vizu_pay/admin_alerts.py` `new_payment(buyer, product, amount, link)` is called by every checkout after its commit (a new checkout must call it too); own thread and session (no-op when `APP_ENV=test`), bell row + Web Push (urgency high, 24 h) to every `push_subscriptions` row of active Super Admins. Switch per device: `features/admin/components/payments/payment-push-card.tsx` on `/admin/payments` (subscribes without switching study reminders on); test `POST /admin/vizu-pay/push-test`. A new link must pass `public/sw.js` `REMINDER_PAGES`. The Android app gets none (no Web Push in a WebView). Tests: `test_admin_alerts.py`.

## 27. Medal -> free Mock Modelltest rewards (2026-12-06, migration `e1f6b3a9c8d4`) — deployed (overlay 58, 2026-12-06; production: all medals inactive, all rules disabled, 0 entitlements)

- **Backend:** models `be/models/mock_reward.py` (`mock_reward_rules` / `_entitlements` / `_events`), service `be/services/mock_rewards.py` (grant / reconcile / revoke / backfill / admin),
  new medal condition `LEVEL_COURSE_COMPLETED` in `be/services/achievements.py` (`level_course_completed`; `evaluate_user` ends with `reconcile_user`), access in
  `vizu_pay/access.py` (`has_mock_reward_access` = one extra `or` in the Goethe A1 and Multilevel branch of `can_access_model_test`), `reward_unlocked` on both exam lists,
  endpoints in `be/api/achievements/router.py` (student `GET /achievements/mock-rewards`; admin `/admin/achievements/mock-rewards/*`, Super Admin), CLI `be/scripts/mock_rewards_backfill.py` (`plan` / `apply --confirm`).
- **Mapping (owner decision):** A1 -> Goethe A1 tests, B1 / B2 / C1 -> the Multilevel B1-C1 tests, A2 stored but opens nothing until a product is mapped. Rules seeded **disabled**, medals seeded **inactive**.
- **Frontend:** `fe/components/dashboard/home/mock-rewards-card.tsx` on `/achievements`, badge `exam-reward-badge` on the Multilevel / Goethe A1 cards, admin panel `fe/components/admin/mock-rewards-panel.tsx` on
  `/admin/achievements`, i18n `lib/i18n/mock-rewards-translations.ts` (`mockRewards`), medal form supports the new condition.
- **Tests:** `test_mock_rewards` (23), `test_mock_rewards_migration`; E2E `mock-rewards.spec.ts` (desktop + Pixel 7).
- **Details / rules / backfill / limits:** `docs/MEDAL_MOCK_REWARDS.md`.
- **Dashboard (overlay 58, owner):** the Battle banner and the "O'quv vositalari" heading are gone from `/dashboard`; `learning-tools.tsx` now shows an O'yinlar tile (`dashboard-games-tile`, `/spiele`, Battle lives inside the hub) next to Stufe Bestimmung. `battle-banner.tsx` is unused.

## 22. VIZU Medienwelt (Bibliothek · Musik · Filme)

- **E-books (2026-12-23):** student page `/e-books` (sidebar "E-books") holds the Bibliothek card (moved out of `/medien`, which now has Musik + Filme) and the shelf
  "VIZU-BOOKS JAVONI": one level book per A1–C1 = `media_books.access_type = 'COURSE'` (level required, unique per level, no price / preview / purchase). `GET /medien/ebooks/shelf`
  → per level `SOON` ("Tayyorlovda": no published book with a file) / `LOCKED` / `OPEN`. Access = `vizu_pay.access.can_access_level_content` (the level's course; staff / legacy Premium too),
  wired into `common.can_access` / `owned_ids`; COURSE books are hidden from `/medien/books` lists and offers. Admin: Bibliothek dialog access "Mit Kurs (VIZU-Books Regal)"; PDF up to 1 GB
  via chunked upload `POST/PUT/POST/DELETE /admin/medien/books/{id}/file/init|{upload_id}/{i}|complete` (files > 50 MB go chunked in the UI). Migration `e5b7c9d1f3a2`.
  Tests: `test_ebooks.py`, `test_ebooks_migration.py`, `e2e/tests/ebooks.spec.ts`.
- **EPUB books + book audio (2026-12-30, migration `f3a9c1d7e2b4`, table `media_book_tracks`):** a book file is a PDF or an EPUB (`services/medien/epub.py`, stdlib only; EPUBs have no preview,
  `page_count` = chapters). Reader `features/medien/components/epub-reader.tsx`: `POST /medien/books/{id}/epub` (chapter list + progress), `GET …/epub/{index}` = one chapter as
  **server-sanitised** HTML (tag allowlist, no attributes / links / scripts, own pictures inlined). Audio of a book (listening CD / audio book, a book may have audio only):
  `services/medien/tracks.py`, `book_detail.tracks`, `POST …/tracks/{id}/play` (book access rule) → signed `GET /medien/track/{id}?token=`; admin `GET|POST|DELETE
  /admin/medien/books/{id}/tracks`; player `book-audio.tsx`. Bulk import: `app/scripts/medien_books_import.py` (manifest folder; `plan` / `apply --confirm <plan id>`,
  skips same file or title, no deletes). Tests: `test_medien_epub_tracks.py`, `test_book_tracks_migration.py`, `test_medien_books_import.py`.
- **Read-along audio books (2026-12-30, no migration):** a PDF book with one audio track and a sync file in private storage `readalong/<book id>.json`
  (word boxes on the PDF pages with their times + chapters, no text; `services/medien/readalong.py` checks it; ignored when its track is gone, removed
  with the book or a replaced PDF). `book_detail.readalong` → button "Tinglab o'qish" → `components/readalong-reader.tsx` (pdf.js page, karaoke: the spoken
  letters turn blue by `mix-blend-lighten` over the page, boxes from `lib/readalong.ts`, pages turn with the voice, tap a word to play from there). Import: manifest entry `"readalong": "sync/x.json"`
  (`medien_books_import.py`). Making a sync file is local tooling outside git (`D:\vz_tmp\work\hoerbuch`: Windows German OCR for the word boxes,
  faster-whisper for the times, `tools/align.py`). Tests: `test_medien_readalong.py`, `tests/unit/medien-readalong.test.mjs`.
- **Purpose:** student media centre (`/medien`) + admin management (`/admin/medien`). Content: books (PDF / EPUB), songs, films
  with categories, FREE / PAID (+ old price, special offer, featured), Published / Draft / Hidden. Separate from the course
  `books` and lesson `videos` (those are level-gated course material).
- **Backend:** `be/api/medien/{router,admin_router}.py` (`/medien`, `/admin/medien`), services `be/services/medien/{common,catalog,admin,subtitles,player,lookup}.py`,
  models `be/models/medien.py`, storage `ProtectedMedienStorage` (`app/protected_storage/medien`: books, songs, films, covers,
  subtitles, chunks). Duration of songs / videos via ffprobe/ffmpeg (`services/audio_files`).
- **Security:** a student gets a file only through `POST …/open|play|watch` (access check → short-lived signed URL) and
  `GET /medien/stream/{kind}/{id}?token=` (checks access again, HTTP Range via FileResponse). PAID = a GRANTED `media_purchases`
  row (student request → Super Admin grants/rejects/revokes, or direct grant by e-mail; no money is handled here). Covers are the
  only public files (`/medien/cover/…`). Uploads checked by content, size, random names; delete = row first, then files.
- **Film player + subtitles (2026-11-15, migration `b6e2d9f4a1c8`):**
  - *Subtitle files* (`services/medien/subtitles.py`, pure + unit-tested): `.srt` / `.vtt`, UTF-8 / UTF-16 / Windows-1252, ≤ 2 MB, ≤ 20 000 cues.
    Tolerant parser (broken blocks skipped + warned), tags / HTML / control characters removed (plain text only), stored as normalised WebVTT with
    escaped `& < >`; refused: wrong extension, binary, empty, no valid cue. Check report (`film_subtitles.cue_count / last_ms / source_format /
    warnings`): overlap, very short / long cues, long lines, `BEYOND_VIDEO` / `ENDS_EARLY` against `films.video_duration_ms` (else the rounded minutes).
    Languages de / uz / en (ru accepted by the API); one track per film + language.
  - *Student API:* `POST /medien/films/{id}/watch` also returns `sources` (Original + extra qualities), subtitle tracks with signed `cues_url`, `prefs`,
    `progress.state`, `neighbors` (previous / next film of the category), `duration_ms`. `GET /medien/subtitles/{id}/cues?token=` = plain cue list
    `[[start_ms, end_ms, text]]` (same token + access check as the WebVTT file; a damaged file gives an empty list). `GET /medien/rendition/{id}?token=`
    streams an extra quality (Range). `GET|PUT /medien/player-prefs` (size, colour from a palette, background 0–100, position, font, on/off, dual,
    second language — validated against fixed lists), progress `state` (subtitle, dual, secondary, speed from the menu values, quality / audio label;
    merged per key). `GET /medien/lookup?word=` answers a clicked word from `dictionary_entries` (`exact` headword / inflected `form` / `similar`
    suggestions only / `none`) — nothing is translated or invented; saving = the Wörterbuch's own `PUT /dictionary/entries/{id}/saved`.
  - *Admin API:* `POST …/subtitles` (check + normalise + store, replaces the language), `POST …/subtitles/check` (dry run), `GET …/subtitles/{id}` (preview
    cues + fresh report), `POST …/subtitles/{id}/check` (re-check, stored), `PUT …/subtitles/{id}` (language / label), `DELETE …`; extra qualities through
    the chunked upload (`video/init` with `quality` "720p" …, needs the film's own video first; the film keeps playing meanwhile),
    `DELETE …/renditions/{id}`.
  - *Tables:* `film_renditions`, `media_player_prefs`, columns `films.video_duration_ms`, `film_subtitles.*`, `media_progress.player_state`.
- **Bibliothek rework + book payments + Musik metadata (2026-11-15, migration `c2f7a9d1e4b6`):**
  - *Musik / FFmpeg:* root cause of "Die Audioverarbeitung ist auf dem Server nicht verfügbar" = the systemd unit's `PATH` has no `/usr/bin`, so `shutil.which("ffmpeg")`
    failed although FFmpeg is installed. `services/audio_files/service.py:find_tool` = env override (`FFMPEG_BIN` / `FFPROBE_BIN`) → `PATH` → system folders; the unit also
    gets a PATH drop-in. `services/medien/audio_meta.py` reads format, duration, bitrate, title / artist / album / genre (ffprobe JSON, else the `ffmpeg -i` report; tags on the
    container or the stream) and **never blocks an upload**: tool missing / crashing → song stored, `songs.metadata_status = FAILED` (+ note, logged), a file that is not audio →
    400 `UNSUPPORTED_FILE`. Formats MP3, WAV, M4A, AAC, OGG, FLAC (sniffed by content), stored byte-identical (no transcoding). Tags fill only what the admin left empty.
  - *PDF reader / preview:* `POST /medien/books/{id}/open` returns `mode` full | preview. A PAID book that is not owned gets a **separate preview PDF** with only the first
    `media_books.preview_pages_count` pages (default 10, admin 0–500, `catalog.preview_limit` never lets it cover the whole book: a short book keeps its last page closed), built
    with pypdf (`services/medien/pdf_tools.py`, annotations dropped, cached as `previews/<book>-<stem>-<n>.pdf`, removed on file / count change and delete); the original is never
    streamed to a non-owner, a `preview` token only reaches the preview, `download` tokens need full access. `POST …/download-link` + `GET /medien/download/book/{id}?token=`
    = original, file name from the title, only free / owned / staff. Reading position: `media_progress.position` (page) + `scroll_position` (0..1) + `last_opened_at`;
    a preview reader's position is clamped to the free pages and never "completed".
  - *Payments (manual card):* `book_payment_requests` (status PENDING / APPROVED / REJECTED / CANCELLED, one PENDING per student + book by a partial unique index, amount =
    the book's price taken by the server, receipt optional — without one date + time (Uzbekistan time, not in the future, ≤ 30 days) are required),
    `media_purchases.payment_request_id` (an approval creates / upgrades the GRANTED purchase = "BookPurchase"; the old direct grant and revoke keep working).
    `services/medien/book_payments.py`: rate limit (6 / h per student, 20 / h per IP, every attempt counts), receipts re-encoded by Pillow (EXIF / appended data gone) or
    plain PDFs without scripts / actions / attachments, random names in private storage, visible to the owner and the Super Admin only; student: `GET /medien/book-payment-info`,
    `POST /medien/books/{id}/payment-requests` (multipart), `GET /medien/book-payments/mine`, `POST …/{id}/cancel`, `GET …/{id}/receipt`; Super Admin:
    `GET /admin/medien/book-payments[/{id}[/receipt]]`, `POST …/{id}/decision` (row lock: decided once; REJECTED needs a reason the student sees; no self-review),
    `GET|PUT /admin/medien/book-payment-settings` (card number + holder; default = the VIZU Pay card). Everything is in `audit_logs` (card only as `****last4`).
    The legacy generic request is refused for books (`409 BOOK_PAYMENT_REQUIRED`); songs / films keep it.
  - *Frontend:* `pdf-reader.tsx` (pdf.js; since 2026-11-19 **book mode** by default everywhere = `book-view.tsx`, else continuous scroll with lazy pages; zoom, fullscreen with
    phone fallback, progress line, resume page + position, download button, preview badge + "Das vollständige Buch freischalten!" dialog at page 11), `book-payment.tsx`
    (payment window, buy button with pending / rejected states, "Meine Zahlungen"), `download-pdf-button.tsx`; admin `book-payments-admin.tsx` (Admin → Payments → tab
    "Book Payments": list, receipt check, "geprüft" box, approve / reject with reason, card settings), `preview_pages_count` field in the book dialog, song format / bitrate /
    metadata warning in `songs-admin.tsx`. Texts: `medien.pay.*`, `medien.paywall*`, `medien.reader*`, `medien.err.<payment codes>`.
- **Vinyl music player (2026-11-18, frontend only):** around the one `<audio>` of `GlobalAudioPlayer` (dashboard layout, never remounted):
  `vinyl-player.tsx` = large player (base-ui Dialog: turning record `vinyl-disc.tsx` with the cover as label + tone arm, title, artist, progress, prev /
  play / next, shuffle, repeat, volume, favourite; "Verkleinern" / Escape keeps the music, X = `stop()`); opens when a song is started on Medien → Musik,
  closes on every page change. `floating-vinyl.tsx` = turning disc with progress ring bottom-right on every other page (above the chat button's place — the button itself is on /dashboard only; on the
  Multilevel exam page above the Hören dock on phones), tap → panel (title, artist, progress, prev / play / next, large player, X). The Musik page keeps
  its bar (cover / expand button → large player, X). View rules = `lib/player-view.ts` (unit test `medien-player-view.test.mjs`); store fields
  `isLargePlayerOpen`, `isMusicPageActive`, `isFloatingPanelOpen`, selector `isFloatingPlayerVisible`, `stop()` (pauses, removes the source, clears queue +
  saved copy). One sound at a time: another audio / video that starts pauses the music; the music pauses other playing media. The silent unlock clip of
  the first tap no longer resets / skips a restored song. Media Session: artwork sizes + `stop`. E2E `medien-vinyl-player.spec.ts`.
- **Film AI subtitles (2026-11-19, migration `d5f1b8e3a9c7`):** `be/services/medien/subtitle_ai.py` (pure timing helpers + providers) and `subtitle_jobs.py` (background jobs).
  - *Flow:* admin → film → Untertitel → "KI-Untertitel": audio language auto / de / en / uz / ru + translation languages → TRANSCRIBE job: ffmpeg `silencedetect` once, audio cut
    into pieces of `SUBTITLE_CHUNK_SECONDS` (180) at pauses (16 kHz mono MP3, AAC fallback, `nice`), each piece → speech-to-text with timed segments (new segment per speaker),
    segments shifted onto the film clock, `build_cues` (order, no overlap, ≥ 0.7 s, wrap at 42 chars, piece-border duplicates merged) + `snap_to_speech` (edges onto pauses),
    checked like an upload → **DRAFT** track (`source` AI); then a TRANSLATE job per language (batches of 60 lines, a batch with the wrong count is split) → DRAFT `source`
    TRANSLATION. Students only get **APPROVED** tracks (`catalog.subtitles_of`, also the cue endpoint with an old token); uploads are APPROVED at once. Admin: approve /
    withdraw, edit lines (`edit_cues`: times + text, cleaned like an upload, status kept), translate any track, SRT / VTT download, live job list (Wartet / Läuft x/y /
    Fertig / Fehlgeschlagen + Wiederholen / Abbrechen); a retry continues with the missing pieces (`partial`).
  - *Worker:* a thread in the backend process (`kick()`), jobs claimed with `FOR UPDATE SKIP LOCKED`, heartbeat; `lifespan` in `main.py` puts a job that was running at a
    restart back to PENDING; a job list request also wakes the worker. `SUBTITLE_WORKER_ENABLED` (off in tests).
  - *Providers (settings, names only):* `SUBTITLE_STT_PROVIDER` gemini (`GEMINI_API_KEY`, default) / openai (Whisper, `OPENAI_API_KEY`); `SUBTITLE_TRANSLATE_PROVIDER` gemini /
    google (`GOOGLE_TRANSLATE_API_KEY`); `SUBTITLE_AI_MODEL` (empty = `GEMINI_MODEL` then fallback). Keys only in a request header. No key → `AI_NOT_CONFIGURED` shown
    in the panel, nothing invented. `fake` provider = local test stack only (`APP_ENV=test`).
  - *Player:* `watch` returns `original_language` (the AI transcript's language, else `films.language`); the dual view puts it on top; the subtitle menu has "Original" /
    "Übersetzung" switches (+ translation language) besides the language list (`lib/subtitles.ts` `switchesOf` / `stateFromSwitches`); Russian card in the admin.
  - *Agents (2026-11-19, migration `f3b9d1a6c4e8` `film_subtitle_jobs.auto_approve`, `services/medien/subtitle_agents.py`):* per piece **Hörer** (fast model
    `SUBTITLE_FAST_MODEL` = flash-lite first, JSON `responseSchema`; bare JSON arrays are accepted) → **Prüfer** (`check_segments`: too dense / loop / no timing → retry
    with the strong models (1 try each), then split at a pause (≥ 40 s, depth 2); what still fails becomes a **gap**, the job goes on; an empty answer gets a second
    fast listen, then it is believed = credits / music, never the slow model) → **Korrektor** (`SUBTITLE_PROOFREAD`, German
    spelling / umlauts / punctuation, same line count or the text stays) → **Taktgeber** (`build_cues` / `snap_to_speech`; drops lines without a letter
    such as "..." / "[…]", a line stays ≤ `MAX_CUE_MS` 8 s) → **Übersetzer**. Gaps: job COMPLETED with
    `error_code` GAPS + `stats.agents.gaps`; retry ("Lücken nachholen") only redoes the gap pieces and renews the same track. A 429 with a DAILY quota
    (`quota_kind`: QuotaFailure id / message) = `AI_QUOTA`, not retried; a per-minute limit is an ordinary retried 429. Translation jobs are claimed
    before other transcriptions. Hörer + Korrektor use ONLY the fast model (`fast_only`, 5 / 4 quick tries); a busy service (5xx / 429 / network, `is_transient`) is never sent to
    the slow strong model: the job waits 30 s / 1 / 2 / 4 min with heartbeat (`_patiently`, also per translation batch), then FAILED with that code.
    `auto_approve` (checkbox "Sofort freigeben") stores tracks APPROVED; job cards have a one-click "Freigeben". Default audio language **de**.
  - *Tests:* `test_medien_subtitle_ai` (16 unit), `test_medien_subtitle_agents`, `test_medien_subtitle_jobs` (6 integration, real ffmpeg), `test_medien_subtitle_ai_migration`,
    `test_medien_subtitle_auto_approve_migration`; unit `medien-reader-shelf.test.mjs`; E2E `medien-ai-subtitles-reader.spec.ts`.
- **Musik bulk upload of up to 500 songs (2026-11-19, migration `e8a3c5f1b7d2` `songs.sha256`):** the 10-file limit is gone (it was in the frontend only).
  - *Frontend:* `fe/features/admin/store/song-upload-store.ts` (zustand, lives outside the page: switching admin pages does not stop it) + pure helpers
    `fe/features/admin/lib/song-upload.ts` (unit `song-upload.test.mjs`); `songs-admin.tsx` BulkUpload = drag & drop / multi-select, per file: SHA-256 in the
    browser → duplicate check (same file twice in the list; already on the server via `POST /admin/medien/songs/duplicates`, batches of 25) → upload
    `CONCURRENCY` = 3 at a time, one request per file, progress per file; panel Gesamt / Hochgeladen / Verbleibend / Fehler / Doppelt / Metadaten in
    Arbeit + percent of bytes; filter tabs, 50 rows a page, pause / continue, retry one / all failed, "Trotzdem hochladen" for a duplicate. The list
    (without files) is saved in localStorage at most once a second: after a reload the same files are chosen again (matched by name + size + date) and
    only the missing ones go up; a warning before leaving while uploading.
  - *Backend:* `POST /admin/medien/songs` takes `sha256` (the stored file must match, else 400 `CHECKSUM_MISMATCH` and nothing stays), `check_duplicate`
    (409 `SONG_DUPLICATE: <id> <title>`, under `pg_advisory_xact_lock(hashtext(sha))` so parallel copies cannot both pass; without it the endpoint
    behaves as before), `defer_metadata` (status PENDING → `services/medien/song_processing.py` queue: one ffprobe at a time in a worker thread,
    claim `FOR UPDATE SKIP LOCKED`, OK / FAILED / INVALID = not audio → DRAFT; `main.py` lifespan resumes it; `SONG_PROCESSING_WORKER_ENABLED`).
    `POST /admin/medien/songs/states` (what the queue read), `GET /admin/medien/songs/processing` (queue size). Originals are stored unchanged.
    `LocalStorage` size errors are `UploadTooLarge` now (a path race under parallel uploads was misreported as "too large"; the path check retries).
  - *Script:* `app/scripts/medien_song_hashes.py` plan / apply --confirm (hash of older songs). *Tests:* `test_medien_bulk_upload` (incl. parallel
    copies; `VIZU_STRESS_500=1` = 500 files, 6 parallel), `test_medien_song_hash_migration`; E2E `medien-bulk-500.spec.ts` (500 files, reload + resume,
    duplicates, lost connection + retry, other admin page meanwhile).
- **Medien statistics — removed from the Student Panel (2026-11-24, overlay 24, owner):** the student cards / chart / history of overlay 22
  (`medien-stats.tsx`) are deleted; Medien shows only Musik, Filme, Bibliothek (+ continue / offers) and at the bottom a folded note
  "Was wird gemessen?" (`fe/features/medien/components/tracking-note.tsx`, no numbers: time is measured, Kontroll may see it). Measuring and
  Teacher Kontroll are unchanged (§13b). E2E `team-kontroll.spec.ts` checks both.
- **Six Bibliothek categories (2026-11-23, overlay 22):** Categories (migration `c8d3f5a1e7b2`): Literatur, Historisch, Beruflich, Sonstige, Prüfungsvorbereitung,
  Wortschatz; the books were placed by reading them: `app/scripts/medien_library_categories.py` plan / apply --confirm --backup-dir (ASSIGNMENTS by
  title + reason; unlisted books keep a fitting category, else Sonstige). Admin book list: category filter (`?category=<id>|none`), search title or author.
- **Bibliothek bookshelf + book reader (2026-11-19, frontend only):** `bibliothek-client.tsx` = one shelf per category (admin order; books without one → "Weitere Bücher"),
  boards stacked vertically, books per board from the width (`lib/shelf.ts` `shelfColumns`: ≥ 96 px covers on phones, 2–8), covers 2:3 with title + author below the board,
  free / bought / price + lock sign; page size 60. Reader book mode (`book-view.tsx`, maths in `lib/reader-gestures.ts`): page fitted to the screen, previous / current / next
  drawn, 3D turn over the spine; swipe (right-to-left = next), click on the left / right third, ← → / PageUp / PageDown, buttons (big bar at the bottom on phones); pinch zoom
  around the fingers + one-finger pan when zoomed (never a page turn), double tap = 2× / whole page, ctrl + wheel; quick clicks during a turn are queued. "Kitobdan chiqish"
  button → `/medien/bibliothek` (position saved); the X still closes to the book page. The preview paywall and the server-side page limit are unchanged.
- **Frontend:** student `fe/app/(dashboard)/medien/*` + `fe/features/medien/` (global player store + `GlobalAudioPlayer` in the
  dashboard layout: one `<audio>`, queue/position/volume restored after reload, Media Session; `PdfReader` = pdf.js
  (`pdfjs-dist@5.4.449`, page + zoom + fullscreen, last page saved); `FilmPlayer` = own controls around one `<video>` (play, ±10 s, previous / next film,
  volume, speed 0.5–2×, quality menu when extra qualities exist, audio-track menu when the browser exposes tracks, subtitles, Picture-in-Picture,
  fullscreen with a fixed-position fallback for phones without element fullscreen, keyboard shortcuts + `?` help, saved position + state incl.
  keepalive save). Subtitles are drawn by us from the plain cue list (`lib/subtitles.ts` pure helpers, `hooks/use-film-subtitles.ts` = the video's
  own clock per frame, so seek / pause / every speed stay in sync, `components/subtitle-overlay.tsx`): de / uz / en / off, dual view (German on top),
  look settings (`components/subtitle-menu.tsx`, saved to the profile with a 600 ms debounce). German words / dragged phrases open
  `components/word-popup.tsx` (Wörterbuch card: translation, article, word type, example; save = star, copy, pronounce, search; pauses the film while
  open, switchable); event `medien:subtitle-word` is still fired. Menus are right-aligned panels on desktop and full-player sheets on phones.)
  Admin `fe/app/admin/medien/*` + `fe/features/admin/components/medien/` (bulk song upload ≤ 10 with per-file progress, chunked film video upload;
  film dialog = four sections Video-Informationen / Videodatei (readiness, extra qualities) / Untertitel (`subtitle-manager.tsx`: per language check,
  upload / replace, preview with time scrubber, re-check, re-assign language, delete) / Zugang).
- **Tests:** `test_medien`, `test_medien_migration`, `test_medien_subtitles` (23 unit), `test_medien_player` (integration), `test_medien_player_migration`;
  unit `tests/unit/medien-subtitles.test.mjs`; E2E `medien.spec.ts`, `film-player.spec.ts`, `medien-library-payments.spec.ts`, `medien-music-formats.spec.ts` (need ffmpeg locally); backend `test_medien_audio`, `test_medien_books_reader`, `test_medien_payments`, `test_medien_books_payments_migration`. Texts: namespace `medien`
  (uz/de in `translations.ts`, en/ru in `extra/part9.ts`; keys `fp.*` player, `wp.*` word card).

## 35. Opening screen (intro) on `/` (2026-12-30; current version `4720bbb0`)
- Only the penguin, its line ("Men nemis tilini VIZU bilan oʻrganyapman. Sen ham oʻrgan!"), one button "Saytni ochish" (also Esc / Android back) and a small speaker button. Shown on **every load of `/`** (site, Android app, installed web app), no 24 h mark. Pressed: one hop, fade, then: session on the device -> `/dashboard` (admin too: sets `vizu-active-panel` = student; teacher -> `/teacher`), otherwise `/login`; ended session -> `/login?next=/dashboard`.
- `/` has no page of its own (welcome card removed): under the intro only the logo and a "Kirish" link (stays without scripts); `features/auth/components/home-redirect.tsx` sends a client-side visit to `/` straight on. The app download link is on `/login` (`login-card.tsx`). The sale banner is no longer shown to guests on the entry page.
- `frontend/src/features/intro/`: `intro-screen.tsx` (markup, open, focus / Esc), `intro-motion.ts` (hops, wave, bubble), `intro.css` (every class / id / keyframe `intro-`), `intro-boot.ts` (script in `<head>`: `html.intro-open` before the first paint on `/`; gives the page back after 10 s without scripts), `intro-penguin.ts` (SVG copied from the owner's sample; do not redraw), `intro-sound.ts`, `intro-snow.ts`.
- Sound: `public/intro/penguin-hello-2.mp3`, the cartoon take (owner's choice): project's offline Uzbek voice Gapiring `m1`, pitched up 1.52x; synthesised with a leading "Salom!" that was cut off, else the first words are swallowed; a new take needs a new file name. The first take `penguin-hello-1.mp3` (`f1`, 1.25x) stays for the rollback slot and as a way back. Hop "boing" / snow crunch are generated in WebAudio. Browsers stay silent until a tap (the first tap says the line); speaker off is kept in `localStorage` `vizu-intro-sound`.
- Picture: `public/intro/castle-{wide,tall}-1.webp`, cut from a CC0 photo (Haitao Zeng, Wikimedia Commons "Neuschwansteinstraße, Schwangau, Germany (Unsplash)"; script `D:\vz_tmp\work\intro-bg\src\make_crops.py`). The drift, falling snow and powder at take-off / landing are canvases; the penguin's height above the bottom is `--intro-lift`.
- E2E: `enterSite(page)` = goto `/` + press the button; `intro.spec.ts`, `auth.spec.ts`.
