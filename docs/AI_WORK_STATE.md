# AI work state (2026-12-29, overwrite each session)
## Server now: `32e926cf` (2026-12-29), slot `.next-a`, ref `refs/vizu/deploy-20261229a`, Alembic `c9a5e2d7f4b8` (check the server HEAD: another session deploys too)
## Sprechen limit fix (2026-12-29): DEPLOYED, data applied
- Cause and change: module-registry §9. All 306 book-page Sprechen rows now 300 s; no unfinished answers after the deploy. Code uncommitted in wt2 (owner commits / pushes).
- Not checked: a real student or phone on production. Owner informed: book pages offer no re-send (one student sent a 10 s answer after 9 refusals; a teacher's NEEDS_REVISION cannot be answered there either).

## Study reminders (deployed, this session; branch `push-reminders` in wt2, pushed by the owner, not in `main`)
- Module-registry §34. Web Push live (VAPID keys on the server; 1 real subscription seen right after deploy).
- Checked: backend 24 new tests, unit 229, tsc / eslint, E2E `reminders` 12/12, real push in desktop Chrome and Android Chrome (emulator, browser closed), app on emulator (permission, test, closed app, Doze, restart, tap targets).
- App 1.1.0 (code 5) signed by the owner and **published on the site** 2026-12-27 (release script, plan `d9e0819d4f88`). Open (owner): upload `D:\vz_tmp\work\push-release\VIZU-DEUTSCH-1.1.0-play-SIGNED.aab` to Google Play.
- `mobile/sign-release.ps1` (pause, log, signer check; tested with a throwaway key) is in `de390054`.
- Not checked: a real phone, iPhone. Scheduled pushes on production OK: all 5 slots of 2026-12-28 went out (20 sends, 24 devices). Privacy page does not mention push subscriptions.
- App server push (announcements etc.) still needs a Firebase project.

## Goethe B1 Modelltests (deployed `b553db69`; exam timer bar + MT7 typo fixed in `f838066f`)
- Not checked: a real student or phone; AI grading of a real B1 Schreiben / Sprechen answer. Not built: admin B1 overview / audio page. B1 course owners get the tests free (default, to confirm).

## Earlier deploys, still unverified with a real student / phone
- Promo code page (`486e5a84`); `buy.*` texts have no en / ru. Wortschatz-Test (`4aacf352`): word lists / A2 L5-7 translations not proofread.
- C1 (`54145b40`), B2 (`603d5075`) book pages; B2 / C1 videos missing; B2 Musterlösung pages do not exist in the book. Do not ship `wt3` copies of files B2 changed.
- Groups invite link (`bc21bddf`): existing groups have no link until the teacher creates one.

## Open
- AI-check timeout **fixed, deployed** (`5b4d80e6`) and checked 2026-12-29: 0 errors and 13 AI evaluations done since the deploy, nothing stuck; the one answer lost on 2026-12-27 was re-graded (owner asked). 1 old FAILED exam section remains (Super Admin can re-run it).
- Backend workers die and are respawned 1-5 times a day since at least 2026-12-09 (`Child process [..] died`, no kernel OOM / segfault): cause unknown, not investigated. A background AI check in that worker stays in `EVALUATING`.
- Owner: commit / push from GitHub Desktop; local `main` and `origin/main` are far behind the server.
- Google Play: waiting on account verification and tester group (`play-store/README.md`).
- C: drive cleanup asked for on 2026-12-15 was never run.
