# AI work state (2026-12-27, overwrite each session)
## Server now: `f838066f` (2026-12-27), slot `.next-a`, ref `refs/vizu/deploy-20261226s`, next letter -t
## Promo code page + promo requests removed (deployed `486e5a84`)
- `/purchases/promo-code` (4th Kauf-Center tab); slot `.next-a`; backup `pre-deploy-486e5a84-20261227-035315`; ref `refs/vizu/deploy-20261226q`; branch `promo-request-off` (wt2), not pushed.
- Checked: tsc, unit 221, local E2E purchase / promo / multilevel-premium 19 passed, 9 skipped by design; production smoke. Not seen logged in on production.
- Open: active Kauf-Center tab has dark text on blue (older than this change); the `buy.*` texts have no en / ru (German shown).

## Goethe B1 Modelltests (deployed `b553db69`; exam timer bar + MT7 typo fixed in `f838066f`)
- 10 tests published under Vorbereitung -> Goethe B1, price 29 000. Branch `goethe-b1` (worktree `D:\vz_tmp\work\wt6`), tooling `D:\vz_tmp\work\b1g`.
- Checked: backend 2279 passed / 9 known or flaky failures, B1 E2E desktop + phone (local, AI off), production counts / audio / pictures / price.
- Not checked: a real student or phone; AI grading of a real B1 Schreiben / Sprechen answer. Timer bar seen locally only (desktop + Pixel 7).
- Not built: admin B1 overview / audio page. B1 course owners get the tests free (default, to confirm).

## Wortschatz-Test + A1 questions (deployed `4aacf352`)
- `8579cd75` = Wortschatz-Test (684 sets applied) + A1 questions L1/3/4/12/13; `4aacf352` (ref `refs/vizu/deploy-20261226j`, slot `.next-a`, backup `pre-deploy-4aacf352-20261226-112556`) = graded Lesen for L7/8/14 + jump button. Committed on `weg-signs` (wt3), not pushed.
- Without auto-graded items: A1 L8 / L12 Grammatik (AI-checked writing only); A1 L6 Lesen has one graded gap.
- Not checked: real student / phone; word lists and A2 L5-7 translations (written by AI) not proofread.

## C1 book pages (deployed)
- DEPLOYED `54145b40` (ref `refs/vizu/deploy-20261226e`, slot `.next-b`, backup `pre-deploy-54145b40-20261226-022754`); titles + 140 tasks applied; store `c1-book` uploaded.
- Checked: backend 73 tests, tsc / eslint, unit 220, local E2E (C1 flow, weg-slides, dashboard-nav); live: every page / audio ref exists, anonymous 401, 0 log errors.
- Not checked: real student / phone, AI grading of a real C1 answer; Lesen / Hören overlays of lessons 4-20 were count-checked, not viewed one by one.
- C1 deploy tree = ref `refs/vizu/deploy-20261226e` (temp worktree `D:\vz_tmp\work\wtc`, has junctions to `wt3` node_modules). `wt3` copies of files B2 also changed are PRE-merge: do not ship them. Tooling `D:\vz_tmp\work\c1`.

## B2 book pages (deployed `603d5075`, other session)
- 30 lessons + W1-W10, 180 hand-in tasks. Not verified with a real student / phone, nor AI grading of a real B2 answer.
- Lesson 1 cell fix deployed as `6b690fda` (ref `…20261226g`); source file in `wt4`.
- Kalit notes: book page 15 word box does not fit its dialog; page 16 has no gap (5). Contents page 3: "interkulturele".

## Groups: invite link + delete (deployed `bc21bddf`)
- Ref `refs/vizu/deploy-20261226h`, slot `.next-a`, backup `pre-deploy-bc21bddf-20261226-024608`. 3 blocked groups deleted with a JSON copy in the backup dir.
- Local: backend 204, tsc / eslint, unit 220, E2E `group-invites` + `video-rooms`. Not checked with a real teacher / student on production.
- Existing groups have no invite link yet: the teacher creates it in the group settings (old codes are dead).

## Open
- B2 / C1 videos; B2 Musterlösung pages do not exist in the book.
- Owner: commit / push from GitHub Desktop; local `main` and `origin/main` are far behind the server.
- Google Play: waiting on account verification and tester group (`play-store/README.md`).
- C: drive cleanup asked for on 2026-12-15 was never run.
