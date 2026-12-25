# AI work state (2026-12-25, overwrite each session)
## B1 book pages (worktree `D:\vz_tmp\work\wt2`, branch `b1-pages`) - ALL 20 LESSONS + W1-W6 + Yakuniy, every closed section confirmed
- 2026-12-25 (owner: "W2-W6 ni qayta qur va B1 ni to`liq yakunla"): W2-W6 rebuilt page by page; then every remaining Lesen / Hören / Grammatik section got its cells: L11-L20 by `D:\vz_tmp\work\b1_goethe.py` (Windows OCR word positions, `b1_ocr\`), L5-L10 by `b1_rest.py` (both outside git; do NOT re-run `b1_gen.py`, it would overwrite these cells).
- All keyed sections are `confirmed` (students see right / wrong). L1 Lesen accepts Deshalb/Deswegen and Da/Weil. Grammatik of L6, L7, L9 is now auto-graded instead of a teacher hand-in.
- Still teacher / free: L16 Grammatik (no blanks in the book), Schreiben, Sprechen, crosswords and "mark the words" (`notes` blocks marked `keyless`), open-sentence Hören gaps of L6 / L8.
- Checks: every placed cell viewed on the page overlays; backend `test_b1_book` + `test_lms_weg` + `test_route_protection` 21 OK; E2E b1-book 14 passed.
- 2026-12-25 later (owner): option boxes redrawn white / blue, umlaut bar, AI check of Schreiben / Sprechen / Frage. DEPLOYED as `7a6158cc` and AI switched on on the server (120 rows). Not yet seen: a real AI result of a student. Grammatik free sentences and Wortschatz lines have no key: still teacher / free.
- 2026-12-25 (owner): free Grammatik sentences are AI-checked too (15 rows). DEPLOYED as `0e4cb89b` and switched on. Open: no real AI result of a student seen yet; phone view of the new boxes / umlaut bar not checked.
- Data only (layout + keys JSON, tests): no migration, no frontend change. Old `b1b-Lxx-gram` task rows of L6 / L7 / L9 stay unused. Not checked: real student / real phone. DEPLOYED 2026-12-25 as `606777a6` (server HEAD, smoke OK). Not pushed (owner commits).

## One click map -> lesson (DEPLOYED 2026-12-25 as `c39d2994`, slot .next-b; first frontend build failed on a Google Fonts fetch, `deploy-frontend.sh` rerun fixed it)
## Mein Weg sheets as book slides (DEPLOYED as `52ba24b9`, overlay f, backup `pre-deploy-52ba24b9-20261224-133910`; worktree branch `weg-slides` = D:\vz_tmp\work\wt, based on play-store-release 5e404a39; NOT committed)

- Owner: Wortschatz / Grammatik / Natijalar without pictures, the rest as in the design, bigger text, book-slide look. Done: `.weg-slide` (globals.css), `WegLayout.slide`, `weg-illustration.tsx`, status chip in the level panel. Checked: desktop + phone screenshots, tsc, eslint, unit 219/219, E2E (23 tests) pass. Owner's checkout is on `main` (no Mein Weg files): the work lives only in the worktree until committed.

## Google Play preparation (branch `play-store-release`; web + backend DEPLOYED 2026-12-24 as `517bcc68`, nothing pushed)

- Owner: "prepare everything on your side, payment is by card, Play Billing not needed". Play Payments policy forbids in-app card payment for digital courses, so the Play build is
  CONSUMPTION ONLY (UA `VIZU-Play`): purchase / VC-shop pages, prices, buy buttons hidden for every user of that build (`fe/features/mobile-app/utils/play-build.ts`); website + APK unchanged. One-flag reversible.
- Account deletion: table `account_deletion_requests` (migration `b4d8f2a6c1e9`), `/account/*` endpoints, public `/delete-account`, Settings card, `app/scripts/account_deletion.py plan | apply --confirm`
  (anonymises students only; recordings / receipt files are removed by hand). `/privacy` rewritten from the real data collection; contact = the existing support Telegram (no e-mail invented).
- Android 1.0.3 / code 4 UNSIGNED AAB `D:\vz_tmp\work\play-release\VIZU-DEUTSCH-1.0.3-play-release-UNSIGNED.aab`; Gradle wrapper restored to 8.14.3 (it had been bumped to 9.7.1, which breaks AGP). `play-store/` folder = listing, data safety, app access, content rating, icon, feature graphic, 8 screenshots, README (signing command + Play Console steps).
- Tests: `test_account_deletion` 7/7, `test_route_protection` (public form allow-listed), related auth / LMS tests OK, frontend tsc + eslint clean, unit 219/219, Playwright (phone size, Play UA vs normal UA): purchase UI gone / present as expected, 0 console errors.
- DEPLOYED: commit `517bcc68` (ref `refs/vizu/deploy-20261224c`, 61 files, migration `a9c4e7d2b6f1` -> `b4d8f2a6c1e9`), backup `/var/backups/vizu/pre-deploy-517bcc68-20261224-075052` (restore check 242 tables, 0 differing), slot `.next-b` (previous `.next-a` = `74777aa7` for rollback), smoke: /delete-account /privacy 200, form validation 422, status + own-request anonymous 401, 0 backend errors, bots active. No real deletion request was created on production.
- Owner TODO: approve the deploy, sign the AAB (password typed by owner), Play Console steps in `play-store/README.md`, reviewer account, decide 30-day deletion period + 13+ audience, public support e-mail for the store page.
- Not verified: Play build on a real phone, real Play review, Play App Signing choice (existing key via PEPK recommended).

## Mein Weg nach Deutschland (DEPLOYED 2026-12-24 as `74777aa7`, branch `mein-weg-design`, not pushed)

- Owner's design `design/mein-weg.html` (sample = look and order only, its texts are placeholders and were not copied). `/kurse`: map (road Namangan -> Berlin, A1 blue 14 / A2 green 14 / B1 fire 20 / B2 burgundy 30 / C1 violet 22, numbered dots, panel with A4 preview) above the old card grid. `/weg/[lessonId]`: A4-landscape sheets (A1: Video, Wortschatz, Grammatik, Lesen, Hören, Schreiben, Sprechen, Natijalar; A2-C1 + Frage des Themas after Wortschatz), reusing the existing server-graded sections, two columns for Lesen / Hören / Schreiben / Sprechen on wide screens. `/lektion/...` unchanged ("Alle Aufgaben" link: Übungen, Wiederholung, Abschlusstest).
- Server: `GET /lms/lessons/{id}/weg/result` (Video 5, Wortschatz 10, Grammatik 15, Lesen 15, Hören 15, Schreiben 20, Sprechen 20; Schreiben / Sprechen only from teacher grades; sections without content left out, total rescaled to 100), `PUT .../weg/feedback`, `POST .../weg/notify`; table `lesson_feedback` (migration `a9c4e7d2b6f1`); `services/lms/weg.py`, `weg_notify.py`.
- Checks: backend `test_lms_weg` 6/6 + related LMS / page-management / RBAC tests 79 passed; frontend tsc, eslint (changed files), unit 217/217; local build (`.next-e2e`) + Playwright screenshots desktop and Pixel 7 (no horizontal scroll, 0 console errors), student flow (map dot -> panel -> lesson -> Natijalar -> stars + text -> send -> saved after reload). Production smoke: pages 200, 3 endpoints anonymous 401, no errors, bots active.
- NOT verified: real students / real phones; Telegram delivery (no token); the Schreiben / Sprechen "Yuborish" notification with a real teacher grade (unit-tested with the service, not clicked end to end); the pre-existing E2E specs were not re-run.
- Owner decision 2026-12-24: Telegram is NOT needed, the teacher panel notification is enough. The Telegram code stays switched off (`TEACHER_NOTIFY_BOT_TOKEN` empty, nothing to configure). Open: push from GitHub Desktop (branch `mein-weg-design`).
- Rollback: frontend `cp frontend/.deploy/active.env.prev frontend/.deploy/active.env && systemctl restart vizu-frontend`; backup `/var/backups/vizu/pre-deploy-74777aa7-20261224-050209`; the migration is additive (the table can stay).

## B1 book edition (PAUSED by the owner, branch `b1-buch-edition`, commit `03f8f8e5`, not pushed)

- Lessons 1-3 + Wiederholung 1 built locally only; B1 videos 9-16 deployed (B1 has videos for lessons 1-16; 6-dars and 7-dars files are identical, owner must supply the right one); ZIP audio staged in `/var/tmp/b1_audio` on the server, not attached. Details: memory `b1-book-edition-partial-2026-12-24`.

## Earlier work (all deployed, see `recent-changes.md` and `current-state.md`)

- A1 book edition `0af85dfd` (2026-12-24), E-books `ff6b3b09`, dashboard cards, VIZU Dialog removed `d48e041c`, VIZU-Teacher voice chat `95464158` + DE/UZ switch `09d044fc`. SSH: `C:\Windows\System32\OpenSSH\ssh.exe` with the agent (passphrase key).
