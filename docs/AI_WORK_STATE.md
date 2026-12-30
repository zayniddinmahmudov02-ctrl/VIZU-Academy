# AI work state (2026-12-30, overwrite each session)
## Server now: `6357cf77` (2026-12-30), slot `.next-a`, ref `refs/vizu/deploy-20261230e`, next ref 20261230f, Alembic `e4b7a1c9d3f5`
## Intro: voice, hop sounds, photo, snow (DEPLOYED 2026-12-30 `6357cf77`, owner: "ha deploy qil")
- Server now `6357cf77`, slot `.next-a`, next ref `20261230f`. wt2 branch `intro-screen`: uncommitted / half pushed (`8380b680` lacks `public/intro/castle-*.webp`): owner commits the rest.
- Checked: tsc / eslint, unit 234, E2E intro + auth + mobile-app 66, live guest (phone + desktop). Not checked: the voice by ear (assistant), a real phone / iPhone / the app.
## No welcome page + intro on every entry + level page speed-up (DEPLOYED 2026-12-30, owner: "deploy it all")
- Checked: full backend 2274 passed / 25 failed (24 also in the earlier run; `test_coin_rewards` seeded-rule test fails on the previous code too), unit 234, tsc / eslint, E2E 91 + 15 passed (`lesson-gating` only with `SALE_ACTION_ENDS_AT` empty: the action hides the single-level price).
- Checked live as a guest (phone + desktop): intro on each entry -> `/login`, 0 console errors. Not checked: signed-in path on production (tested locally), a real phone / the app.
- Uncommitted in wt2 (all on the server, in no branch): commit from here. wt7 holds the same speed-up uncommitted; do not deploy from wt7.
## Telegram bot sign-in + new sign-in pages (DEPLOYED 2026-12-30, owner approved incl. the course bot; token unchanged)
- Checked live: `/login`, `/register`, `/login/telegram` as a guest (phone + desktop, 0 console errors), bot -> site call, 403 / 400 refusals, bot active.
- Checked before: backend targeted 162, unit 234, tsc / eslint, E2E telegram-login + auth + mobile-app 60 passed, bot routing on the server's aiogram 3.30.
- Not checked: a real sign-in by a person in Telegram, a real phone / the installed Android app.
- **Owner:** bot token is public on GitHub (`.env` in the bot repo). The Mini App login trusts it: revoke in BotFather, update bot + site `TELEGRAM_BOT_TOKEN`.
- An existing e-mail / phone account that signs in through the bot gets a second, separate account.
- `test_ebooks_migration` fails since later migrations exist (stale assumption, also on `c119f367`).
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
