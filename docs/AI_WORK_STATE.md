# AI work state (2027-01-02, overwrite each session)
## Server now: `9fa6bb9d`, slot `.next-a`, ref `refs/vizu/deploy-20270102a`, next free ref 20270102b, Alembic `f3a9c1d7e2b4`
## A1-C1 action until 10 January 23:59 Tashkent (DEPLOYED 2027-01-02)
- 200 000, no VC / promo code / medal, course codes cannot be redeemed, countdown in the purchase center only. Package rows restored, so normal prices return on 11 January.
- Checked: sale tests 12, unit 237, tsc / eslint, build, browser desktop + Pixel 7, live `/action` + `/offers`. Not checked: a real purchase. Bot not changed.
- Until 11 January the E2E "promo code page" test (`learning-assist.spec`) needs `SALE_ACTION_ENDS_AT=` on the test backend. `test_route_protection` misses `/medien/track/{track_id}` (signed token) in its allowlist (old).
## Five languages + Uzbek notifications (`ui-5-lang`, worktree `D:\vz_tmp\work\wt-lang`; NOT deployed)
- Includes `hoerbuch` up to `9fa6bb9d` docs. The owner's combined-deploy session deploys it. Needs migration `a7c3e9d2b5f8`; no new packages / `.env` / data script.
- Admin / teacher texts: `tx()` + `lib/i18n/panel/` (registry §1 / §12). Server-sent messages and labels are not translated.
- Not checked: a real AI translation, a real phone, ru / tr wording by a native speaker.
## Book payments moved to Admin -> Payments (DEPLOYED 2027-01-01, `d3a672a1`)
- Checked: tsc / eslint, build, E2E book payments (desktop) + approval via `?tab=book-payments`, live build. Not checked: signed-in on production, admin tab on a phone.
- Old test `medien.spec` "paid book locked" fails (expects no read button; free preview pages exist).
## Push to admin for a new payment + Bücher page removed (DEPLOYED 2027-01-01, `ddf320d9`)
- Registry §34. Checked: 273 payment / reminder / admin tests (19 fail the same way on the previous live code), unit 237, tsc / eslint, build, live 401 / 404 / sw.js, push configured.
- Not checked: a real payment push or a real phone on production, signed-in admin pages. Backup `pre-deploy-ddf320d9-20270101-043304`.
## New payment card (DEPLOYED 2027-01-01; branch `hoerbuch` in wt2, not pushed)
- `plans.PAYMENT_CARDS` changed; checked: 66 product / payment tests, public `payment-cards`. E2E specs updated, not run.
- **Owner:** the Telegram bot keeps its own card text (not changed). Check the card holder name in Admin -> Payments -> Book Payments.
## Promo codes (DEPLOYED 2026-12-31; branch `hoerbuch` in wt2, not pushed)
- Admin deletes any code, also a used one; all 8 codes removed from production (backup `pre-deploy-feacbb41-20261231-112834`, `promo-codes-removed.json`). The promo code entry page and checkout field stay.
- Checked: promo / payment tests 388 passed, rehearsal on a DB copy, tsc / eslint, live health / 401 / counts. Not checked: the signed-in admin page in a browser.
- 17 older tests in `test_promo_code_rules` / `test_promo_free_access` fail: their fake promo has no `requires_approval` (since 2026-12-27).
## Shashka (DEPLOYED 2026-12-31; branch `hoerbuch` in wt2, not pushed)
- No move list on the match screen (replay and admin keep it), bot pause 5-10 s by level, word card after every 3rd ply.
- Checked: backend checkers tests, unit, tsc / eslint, build, E2E `checkers` desktop + Pixel 7, live health / 401 / page. Not checked: a signed-in game on production, a real phone.
## Read-along audio books (DEPLOYED 2026-12-31; branch `hoerbuch` in wt2, not pushed)
- Module-registry §22. "Kaltes Blut" is on production as **DRAFT** (id `ec5e435e-39eb-44c3-8002-f9a284172a82`), 34:35 audio, 3994 timed words.
- Sync tooling and the import package (outside git): `D:\vz_tmp\work\hoerbuch` (`tools/`, `plan.json`, `package/`).
- **Owner:** (c) Cornelsen, network use needs permission: publish in Admin -> Medien -> Bibliothek only with the rights. No audio for Kapitel 9.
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
- Server: an old `while pgrep` wait loop from an earlier deploy session still sleeps; harmless.
