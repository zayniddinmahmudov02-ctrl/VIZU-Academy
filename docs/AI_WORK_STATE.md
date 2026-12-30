# AI work state (2026-12-30, overwrite each session)
## Server now: `989b7215` (2026-12-30), slot `.next-a`, ref `refs/vizu/deploy-20261230g`, next ref 20261230h, Alembic `f3a9c1d7e2b4`
## German books in the Bibliothek (DEPLOYED 2026-12-30, owner: publish everything in `D:\German-books`)
- Module-registry §22. Branch `german-books` (on `origin/intro-screen`), pushed; `main` untouched. Worktree `D:\vz_tmp\work\wt11`.
- Data applied: 73 books, then (owner: an audio book without a text does not open) the Grimm audio book got a 42-page PDF of the public-domain texts and the textless draft `Haifische` was removed: now 72 new books (29 published, 43 DRAFT). Backups `/var/backups/vizu/pre-books-import-20261230-190308`, `pre-grimm-pdf-20261230-193758`.
- **Owner:** the 43 drafts are in copyright or the translator is unknown: publish in Admin -> Medien -> Bibliothek only with the rights. Some older free books are in copyright too.
- Checked: 7 new backend tests, medien / payments / player set 52 passed, unit 234, tsc / eslint, build, E2E `books-epub-audio` 4/4; server files / covers / EPUB chapters / tracks (read-only), covers 200.
- Not checked: the signed-in Bibliothek on production (tested locally), a real phone / iPhone (EPUB reader, FLAC). Full backend suite not run; `test_ebooks_migration` fails (known stale).
## Intro: voice, hop sounds, photo, snow (DEPLOYED 2026-12-30 `6357cf77`; cartoon voice `4720bbb0`, owner's choice)
- Committed + pushed (`origin/intro-screen`). Checked before the voice change: unit 234, E2E intro + auth + mobile-app 66; after it tsc / eslint + live guest. Not checked: the voice by ear, a real phone / iPhone.
- wt7 holds the level-page speed-up uncommitted (already deployed in `b8fef0b6`): do not deploy from wt7.
- Server: an old `while pgrep` wait loop from an earlier deploy session still sleeps (matches itself); harmless, not killed.
## Telegram bot sign-in + new sign-in pages (DEPLOYED 2026-12-30, owner approved incl. the course bot; token unchanged)
- Not checked: a real sign-in by a person in Telegram, a real phone / the installed Android app.
- **Owner:** bot token is public on GitHub (`.env` in the bot repo). The Mini App login trusts it: revoke in BotFather, update bot + site `TELEGRAM_BOT_TOKEN`.
- An existing e-mail / phone account that signs in through the bot gets a second, separate account.
## Werbung banner only with an active ad (deploy ref `20261229e`, owner approved 2026-12-29)
- wt8, uncommitted on top of `929a12ee`. Production had 0 active advertisements (2026-12-29).
## 4-day A1-C1 action (live on the site since 2026-12-29, ends 2027-01-01 23:59:59 Tashkent)
- Module-registry §11; worktree `D:\vz_tmp\work\wt8` (branch `aksiya-a1c1`), nothing pushed; these doc updates are not on the server yet.
- Bot: not changed (owner: site only). The unused local bot changes were removed (copy: `D:\vz_tmp\work\aksiya\bot.diff`).
- Not checked: a real purchase / receipt review, a real phone inside Telegram. After the deadline: check the old prices are back.
## Study reminders (deployed, this session; branch `push-reminders` in wt2, not pushed)
- Open (owner): sign + publish app 1.1.0 (`D:\vz_tmp\work\push-release\sign-release.ps1`; APK → Admin → App Management, AAB → Play). Until then app users get no reminders.
- Not checked: a real phone, iPhone, a scheduled push on production (first slot after deploy 21:00 Tashkent). Privacy page does not mention push subscriptions.
## Goethe B1 Modelltests (deployed `b553db69`; exam timer bar + MT7 typo fixed in `f838066f`)
- Not checked: a real student or phone; AI grading of a real B1 Schreiben / Sprechen answer. Not built: admin B1 overview / audio page. B1 course owners get the tests free (default, to confirm).
## Earlier deploys, still unverified with a real student / phone
- Promo code page (`486e5a84`); `buy.*` texts have no en / ru. Wortschatz-Test (`4aacf352`): word lists / A2 L5-7 translations not proofread.
- C1 (`54145b40`), B2 (`603d5075`) book pages; B2 / C1 videos missing; B2 Musterlösung pages do not exist in the book. Do not ship `wt3` copies of files B2 changed.
- Groups invite link (`bc21bddf`): existing groups have no link until the teacher creates one.
## Open
- Local `main` and `origin/main` are far behind the server (current code is on `origin/intro-screen`).
- Google Play: waiting on account verification and tester group (`play-store/README.md`).
- C: drive cleanup asked for on 2026-12-15 was never run.
