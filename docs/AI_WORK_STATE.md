# AI work state (2026-12-25, overwrite each session)
## Book pages A1 / A2 / B1 (worktree `D:\vz_tmp\work\wt3`, branch `a12-pages`)
- 2026-12-25 (owner: "A1 va A2 ni ham b1 kabi yangila, eski nashrni olib tashla, deploy qil"): DEPLOYED (`14a15a32`), tasks created (84 A1, 82 A2), old editions removed (backup `pre-cleanup-a12-20261225-170237`). Production not checked with a real student login.
- Not graded on purpose: whole-sentence answers (grammar ones go to AI). Lesen of A1 L7 / L8 and Hören of A2 L6 have only open questions, so they are not counted in completion.
- Students' old A1 / A2 Lesen / Hören results are kept in the DB but do not show in the new book lessons.
- B1 (all 20 lessons) deployed earlier (`606777a6`, `7a6158cc`, `0e4cb89b`). Open for all levels: no real student / real phone check.

## One click map -> lesson (DEPLOYED 2026-12-25 as `c39d2994`, slot .next-b; first frontend build failed on a Google Fonts fetch, `deploy-frontend.sh` rerun fixed it)
## Mein Weg sheets as book slides (DEPLOYED as `52ba24b9`, overlay f, backup `pre-deploy-52ba24b9-20261224-133910`; worktree branch `weg-slides` = D:\vz_tmp\work\wt, based on play-store-release 5e404a39; NOT committed)

- Owner: Wortschatz / Grammatik / Natijalar without pictures, the rest as in the design, bigger text, book-slide look. Done: `.weg-slide` (globals.css), `WegLayout.slide`, `weg-illustration.tsx`, status chip in the level panel. Checked: desktop + phone screenshots, tsc, eslint, unit 219/219, E2E (23 tests) pass. Owner's checkout is on `main` (no Mein Weg files): the work lives only in the worktree until committed.

## Google Play preparation (`517bcc68` deployed 2026-12-24)
- Waiting on the owner: Play account verification, tester group, console steps in `play-store/README.md`.

## Mein Weg (`74777aa7`, slides `52ba24b9` + `c39d2994` deployed)
- Not verified with real students / phones.

## B1 book edition (PAUSED by the owner, branch `b1-buch-edition`, commit `03f8f8e5`, not pushed)

- Lessons 1-3 + Wiederholung 1 built locally only; B1 videos 9-16 deployed (B1 has videos for lessons 1-16; 6-dars and 7-dars files are identical, owner must supply the right one); ZIP audio staged in `/var/tmp/b1_audio` on the server, not attached. Details: memory `b1-book-edition-partial-2026-12-24`.

## Earlier work (all deployed, see `recent-changes.md` and `current-state.md`)

- A1 book edition `0af85dfd` (2026-12-24), E-books `ff6b3b09`, dashboard cards, VIZU Dialog removed `d48e041c`, VIZU-Teacher voice chat `95464158` + DE/UZ switch `09d044fc`. SSH: `C:\Windows\System32\OpenSSH\ssh.exe` with the agent (passphrase key).
