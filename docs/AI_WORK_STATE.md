# AI work state (2026-12-30, overwrite each session)
## Server now: `c119f367` (2026-12-30), slot `.next-b`, ref `refs/vizu/deploy-20261230b`, next ref 20261230c, Alembic `c9a5e2d7f4b8`
## Telegram bot sign-in + new sign-in pages (built 2026-12-30, NOT deployed, waits for the owner)
- Uncommitted in wt2 on `c119f367`; course bot changes uncommitted in `D:\Projects\telegram-cours2026` (server bot untouched). Module-registry §1.
- Deploy needs: owner's yes incl. editing + restarting the course bot; `TELEGRAM_LOGIN_SECRET` (site) = `SITE_LOGIN_SECRET` (bot, outside git); migration `e4b7a1c9d3f5`; delete the 2 removed components on the server.
- **Owner:** bot repo on GitHub is public and its tracked `.env` holds the live bot token → revoke it in BotFather, then update bot + site `TELEGRAM_BOT_TOKEN`.

## Intro screen on `/`, second version (deployed 2026-12-30, owner: "ha, deploy qil"; `c119f367`, branch `intro-screen`, pushed to GitHub as a branch; `main` untouched: diverged 12 / 68, a push there deploys)
- Penguin, new line, one button "Saytni ochish"; details module-registry §35. These doc updates are not on the server.
- Checked live as a guest (390x750, 1440x800): one button, welcome page after it, 0 console errors. The signed-in / admin way was tested on the local stack only.
- Checked: tsc, eslint, unit 232, E2E `intro` 22, `auth`, `mobile-app`, `brand-logo` panels, certificates. Not checked: a real phone, the installed Android app, iPhone.

## Werbung banner only with an active ad (deploy ref `20261229e`, owner approved 2026-12-29)
- wt8, uncommitted on top of `929a12ee`. Production has 3 advertisements, 0 active (2026-12-29). Checked: tsc, eslint, unit 232, E2E `dashboard-layout` + `new-year-penguin` 21 passed, screenshots without an ad.

## 4-day A1-C1 action (live on the site since 2026-12-29, ends 2027-01-01 23:59:59 Tashkent)
- Module-registry §11; worktree `D:\vz_tmp\work\wt8` (branch `aksiya-a1c1`), nothing pushed; these doc updates are not on the server yet.
- Bot: not changed (owner: site only). The unused local bot changes were removed (copy: `D:\vz_tmp\work\aksiya\bot.diff`).
- Not checked: a real purchase / receipt review, a real phone inside Telegram. After the deadline: check the old prices are back.

## Study reminders (deployed, this session; branch `push-reminders` in wt2, not pushed)
- Module-registry §34. Web Push live (VAPID keys on the server; 1 real subscription seen right after deploy).
- Checked: backend 24 new tests, unit 229, tsc / eslint, E2E `reminders` 12/12, real push in desktop Chrome and Android Chrome (emulator, browser closed), app on emulator (permission, test, closed app, Doze, restart, tap targets).
- Open (owner): sign + publish app 1.1.0 (`D:\vz_tmp\work\push-release\sign-release.ps1`; APK → Admin → App Management, AAB → Play). Until then app users get no reminders.
- Not checked: a real phone, iPhone, a scheduled push on production (first slot after deploy 21:00 Tashkent). Privacy page does not mention push subscriptions.
- App server push (announcements etc.) still needs a Firebase project.

## Goethe B1 Modelltests (deployed `b553db69`; exam timer bar + MT7 typo fixed in `f838066f`)
- Not checked: a real student or phone; AI grading of a real B1 Schreiben / Sprechen answer. Not built: admin B1 overview / audio page. B1 course owners get the tests free (default, to confirm).

## Earlier deploys, still unverified with a real student / phone
- Promo code page (`486e5a84`); `buy.*` texts have no en / ru. Wortschatz-Test (`4aacf352`): word lists / A2 L5-7 translations not proofread.
- C1 (`54145b40`), B2 (`603d5075`) book pages; B2 / C1 videos missing; B2 Musterlösung pages do not exist in the book. Do not ship `wt3` copies of files B2 changed.
- Groups invite link (`bc21bddf`): existing groups have no link until the teacher creates one.

## Open
- Owner: commit / push from GitHub Desktop; local `main` and `origin/main` are far behind the server.
- Google Play: waiting on account verification and tester group (`play-store/README.md`).
- C: drive cleanup asked for on 2026-12-15 was never run.
