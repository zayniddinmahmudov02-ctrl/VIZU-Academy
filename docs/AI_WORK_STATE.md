# AI work state (2026-12-26, overwrite each session)
## Sales card after the courses (deployed `f5e13b62`, current server HEAD; next ref letter -p)
- Dashboard: Kauf-Center is the 2nd card. Same release: back button in the Spiele / Battle headers (`f543613f`). Slot `.next-a`.
- Checked: tsc / eslint, E2E dashboard-layout + dashboard-nav 31 passed (17 skipped), live dashboard loads the new chunk. Not seen logged in on production.

## Wortschatz-Test + A1 questions (deployed `4aacf352`)
- `8579cd75` = Wortschatz-Test (684 sets applied) + A1 questions L1/3/4/12/13; `4aacf352` (ref `refs/vizu/deploy-20261226j`, slot `.next-a`, backup `pre-deploy-4aacf352-20261226-112556`) = graded Lesen for L7/8/14 + jump button. Committed on `weg-signs` (wt3), not pushed.
- Without auto-graded items: A1 L8 / L12 Grammatik (AI-checked writing only); A1 L6 Lesen has one graded gap.
- Not checked: real student / phone; word lists and A2 L5-7 translations (written by AI) not proofread.
- 6 backend tests fail on the server code already (`test_a2_core_completion` 4, `test_teacher_exams` 2).

## C1 book pages (deployed)
- DEPLOYED `54145b40` (ref `refs/vizu/deploy-20261226e`, slot `.next-b`, backup `pre-deploy-54145b40-20261226-022754`); titles + 140 tasks applied; store `c1-book` uploaded.
- Checked: backend 73 tests, tsc / eslint, unit 220, local E2E (C1 flow, weg-slides, dashboard-nav); live: every page / audio ref exists, anonymous 401, 0 log errors.
- Not checked: real student / phone, AI grading of a real C1 answer; Lesen / Hören overlays of lessons 4-20 were count-checked, not viewed one by one.
- C1 deploy tree = ref `refs/vizu/deploy-20261226e` (temp worktree `D:\vz_tmp\work\wtc`, has junctions to `wt3` node_modules). `wt3` copies of files B2 also changed are PRE-merge: do not ship them. Tooling `D:\vz_tmp\work\c1`.

## B2 book pages (deployed `603d5075`, other session)
- 30 lessons + W1-W10, 180 hand-in tasks. Not verified with a real student / phone, nor AI grading of a real B2 answer.
- Lesson 1 cell fix deployed as `6b690fda` (ref `…20261226g`); source file in `wt4`.
- Kalit notes: book page 15 word box does not fit its dialog; page 16 has no gap (5). Contents page 3: "interkulturele".

## Mein Weg map signs (deployed `86669569`)
- Start, A1-C1 circles after their lessons, "Uzbekistan" / "Usbekistan", "Deutschland". Not checked with a logged-in browser on production.

## Groups: invite link + delete (deployed `bc21bddf`)
- Ref `refs/vizu/deploy-20261226h`, slot `.next-a`, backup `pre-deploy-bc21bddf-20261226-024608`. 3 blocked groups deleted with a JSON copy in the backup dir.
- Local: backend 204, tsc / eslint, unit 220, E2E `group-invites` + `video-rooms`. Not checked with a real teacher / student on production.
- Existing groups have no invite link yet: the teacher creates it in the group settings (old codes are dead).
- Inventory 2026-12-26: no committed or uncommitted work on any worktree / GitHub branch is missing from the server except the superseded `b1-buch-edition` text edition, `design/` and `play-store/`.

## Open
- B2 / C1 videos; B2 Musterlösung pages do not exist in the book.
- Owner: commit / push from GitHub Desktop; local `main` and `origin/main` are far behind the server.
- Google Play: waiting on account verification and tester group (`play-store/README.md`).
- C: drive cleanup asked for on 2026-12-15 was never run.
