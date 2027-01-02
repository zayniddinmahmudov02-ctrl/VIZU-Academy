# AI work state (2027-01-02, overwrite each session)
## Server now: `006e5282`, slot `.next-b`, ref `refs/vizu/deploy-20270102i`, next free ref 20270102j, Alembic `a7c3e9d2b5f8`
## Karaoke read-along (DEPLOYED 2027-01-02, `006e5282`)
- "Kaltes Blut" Kapitel 9 added 2027-01-02 (offline synthetic voice, 38:12, 4429 words; data only, still DRAFT). Backup `pre-kaltes-k9-20270102-112120`; tooling `D:\vz_tmp\work\hoerbuch\tools` (`tts.py`, `replace_audio.py`). Not checked by ear.
- The spoken letters turn blue. Checked: unit, tsc / eslint, build, E2E read-along (desktop + Pixel 7), screenshots of the real book locally, live smoke. Not checked: signed in on production, real phone.
- `947577d2` (on `dc329b5c`, translation deploy): the bought "Fon" also covers the dashboard. Backup `pre-deploy-947577d2-20270102-103158`; E2E looks test 4/4. Not checked: signed in on production.
## UzCard + Visa cards (DEPLOYED 2027-01-02, `967adc4e`, then `f40be168`)
- `plans.PAYMENT_CARDS`: UzCard (…9145) + Visa (…5445), holder Mahmudov Z. No method choice in the checkout: it sends UZCARD (also when paid to Visa).
- Checked: payment tests, tsc / eslint, unit 239, live values. Not checked: the checkout window in a browser after the selector was removed, a real transfer. Bot not changed.
## VIZU Shop looks + UzCard label (DEPLOYED 2027-01-02, `f40be168` = `bf33fd2f` + the card change)
- 4 frames (10 VC), 4 backgrounds, 4 menu backgrounds (30 VC); 15 older looks off, not deleted. Backup `pre-deploy-f40be168-20270102-095943` (249 tables, 0 differing).
- Checked: coin / wallet / migration tests, E2E wallet + coin 40 passed, live health / 401 / counts / new UI in the build, 0 log errors. Not checked: a signed-in purchase on production, a real phone.
## A1-C1 action until 10 January 23:59 Tashkent (DEPLOYED 2027-01-02)
- 200 000, no VC / promo code / medal, course codes cannot be redeemed, countdown in the purchase center only. Package rows restored, so normal prices return on 11 January.
- Checked: sale tests 12, unit 237, tsc / eslint, build, browser desktop + Pixel 7, live `/action` + `/offers`. Not checked: a real purchase. Bot not changed.
- Until 11 January the E2E "promo code page" test (`learning-assist.spec`) needs `SALE_ACTION_ENDS_AT=` on the test backend. `test_route_protection` misses `/medien/track/{track_id}` (signed token) in its allowlist (old).
## Five languages + Uzbek notifications (`ui-5-lang`, worktree `D:\vz_tmp\work\wt-lang`; NOT deployed)
- Includes `hoerbuch` up to `f40be168`. The owner's combined-deploy session deploys it. Needs migration `a7c3e9d2b5f8` (on top of `c7e1a4b9f2d6`); no new packages / `.env` / data script.
- Admin / teacher texts: `tx()` + `lib/i18n/panel/` (registry §1 / §12). Server-sent messages and labels are not translated.
- Not checked: a real AI translation, a real phone, ru / tr wording by a native speaker.
## Book payments moved to Admin -> Payments (DEPLOYED 2027-01-01, `d3a672a1`)
- Checked: tsc / eslint, build, E2E book payments (desktop) + approval via `?tab=book-payments`, live build. Not checked: signed-in on production, admin tab on a phone.
- Old test `medien.spec` "paid book locked" fails (expects no read button; free preview pages exist).
## Push to admin for a new payment + Bücher page removed (DEPLOYED 2027-01-01, `ddf320d9`)
- Registry §34. Checked: 273 payment / reminder / admin tests (19 fail the same way on the previous live code), unit 237, tsc / eslint, build, live 401 / 404 / sw.js, push configured.
- Not checked: a real payment push or a real phone on production, signed-in admin pages. Backup `pre-deploy-ddf320d9-20270101-043304`.
## Promo codes (DEPLOYED 2026-12-31; branch `hoerbuch` in wt2, not pushed)
- Admin deletes any code, also a used one; all 8 codes removed from production (backup `pre-deploy-feacbb41-20261231-112834`, `promo-codes-removed.json`). The promo code entry page and checkout field stay.
- Checked: promo / payment tests 388 passed, rehearsal on a DB copy, tsc / eslint, live health / 401 / counts. Not checked: the signed-in admin page in a browser.
- 17 older tests in `test_promo_code_rules` / `test_promo_free_access` fail: their fake promo has no `requires_approval` (since 2026-12-27).
## Read-along audio books (DEPLOYED 2026-12-31; branch `hoerbuch` in wt2, not pushed)
- Module-registry §22. "Kaltes Blut" is on production as **DRAFT** (id `ec5e435e-39eb-44c3-8002-f9a284172a82`), 34:35 audio, 3994 timed words.
- Sync tooling and the import package (outside git): `D:\vz_tmp\work\hoerbuch` (`tools/`, `plan.json`, `package/`).
- **Owner:** (c) Cornelsen, network use needs permission: publish in Admin -> Medien -> Bibliothek only with the rights.
- Checked: medien / books tests 172 passed, unit 237, tsc / eslint, build, E2E read-along + library + e-books 20 passed (desktop + Pixel 7); server row and file checksums.
- Not checked: the signed-in reader on production, a real phone / iPhone. Timing comes from speech recognition, not checked by ear.
## German books in the Bibliothek (`989b7215`)
- Later the same day (owner: an audio book without a text does not open) the Grimm audio book got a 42-page PDF and the textless draft `Haifische` was removed: 72 new books (29 published, 43 DRAFT); backup `pre-grimm-pdf-20261230-193758`.
- **Owner:** 43 drafts are in copyright or the translator is unknown; publish only with the rights. Not checked: signed-in Bibliothek on production, real iPhone.
## Intro screen / Telegram bot sign-in (deployed 2026-12-30)
- Not checked: the voice by ear, a real sign-in in Telegram, the installed Android app. wt7: do not deploy from it.
- **Owner:** bot token is public on GitHub (bot repo `.env`): revoke in BotFather, update bot + site `TELEGRAM_BOT_TOKEN`.
## Earlier, still unverified with a real student / phone
- Study reminders (app 1.1.0 to sign + publish by the owner), Goethe B1 Modelltests, promo code page, Wortschatz-Test, B2 / C1 book pages.
- Groups invite link: existing groups have no link until the teacher creates one.
## Open
- Local `main` and `origin/main` are far behind the server (newest code: branch `hoerbuch` in wt2).
- Google Play: waiting on account verification and tester group (`play-store/README.md`).
