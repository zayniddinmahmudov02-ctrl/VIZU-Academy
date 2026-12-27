# AI work state (2026-12-27, overwrite each session)
## Server now: `5b4d80e6` (2026-12-27), slot `.next-b` (frontend = `9c569d48`), ref `refs/vizu/deploy-20261227u`, next letter -v, Alembic `c9a5e2d7f4b8`
## Study reminders (deployed, this session; branch `push-reminders` in wt2, pushed by the owner, not in `main`)
- Module-registry §34. Web Push live (VAPID keys on the server; 1 real subscription seen right after deploy).
- Checked: backend 24 new tests, unit 229, tsc / eslint, E2E `reminders` 12/12, real push in desktop Chrome and Android Chrome (emulator, browser closed), app on emulator (permission, test, closed app, Doze, restart, tap targets).
- App 1.1.0 (code 5) signed by the owner and **published on the site** 2026-12-27 (release script, plan `d9e0819d4f88`). Open (owner): upload `D:\vz_tmp\work\push-release\VIZU-DEUTSCH-1.1.0-play-SIGNED.aab` to Google Play.
- `mobile/sign-release.ps1` (pause, log, signer check; tested with a throwaway key) is in `de390054`; the docs of the app release are uncommitted in wt2.
- Not checked: a real phone, iPhone. First scheduled push on production OK (2026-12-27 21:00 Tashkent: 3 students, 3 devices). Privacy page does not mention push subscriptions.
- App server push (announcements etc.) still needs a Firebase project.

## Goethe B1 Modelltests (deployed `b553db69`; exam timer bar + MT7 typo fixed in `f838066f`)
- Not checked: a real student or phone; AI grading of a real B1 Schreiben / Sprechen answer. Not built: admin B1 overview / audio page. B1 course owners get the tests free (default, to confirm).

## Earlier deploys, still unverified with a real student / phone
- Promo code page (`486e5a84`); `buy.*` texts have no en / ru. Wortschatz-Test (`4aacf352`): word lists / A2 L5-7 translations not proofread.
- C1 (`54145b40`), B2 (`603d5075`) book pages; B2 / C1 videos missing; B2 Musterlösung pages do not exist in the book. Do not ship `wt3` copies of files B2 changed.
- Groups invite link (`bc21bddf`): existing groups have no link until the teacher creates one.

## Open
- AI-check timeout **fixed and deployed** (`5b4d80e6`): no DB transaction is open while STT / the model answer (multilevel worker 7 of 8 cases, lesson Sprechen 1). One lesson Sprechen answer of 2026-12-27 is still stuck in `EVALUATING` (no retry in the UI); owner asked whether to re-run it (`ai_evaluation.run_speaking_evaluation(id)`). Also 1 old FAILED exam section (3 runs).
- Owner: commit / push from GitHub Desktop; local `main` and `origin/main` are far behind the server.
- Google Play: waiting on account verification and tester group (`play-store/README.md`).
- C: drive cleanup asked for on 2026-12-15 was never run.
