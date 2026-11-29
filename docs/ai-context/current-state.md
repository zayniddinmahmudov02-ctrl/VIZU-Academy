# Current state

Updated 2026-11-30. Only what is true NOW; older overlay rows, verifications and backups are in `deploy-history.md`
(read it only when you need that history). After a deploy: replace the latest-overlay row, move the old one there.

## Revisions

| Where | Revision | Note |
| --- | --- | --- |
| `origin/main` | `b6c13aab` (owner push 2026-11-30 00:05 +05:00, deploy documentation only) | The B1 course (overlay 40) is NOT in it: the owner pushes from GitHub Desktop |
| Server checkout | `b6c13aab` + LF overlay 40 "B1 course" (58 files in `backend/`, `frontend/`, `e2e/`; `oc40_overlay.tar` + originals in the backup dir). 2 old stray untracked root files | After the next owner push: dirty files identical to `origin/main` → `git checkout` / `rm` → `git merge --ff-only` (`server-deploy.sh --check` first) |
| DB (production + local test) | Alembic `e1a7c4b9f2d6`, one head | Migration history with SQL previews: `deploy-history.md` |
| Frontend production slot | `.next-a`, deployment `b6c13aab-20261129222556` | `.next-b` = previous (deploy 39; rollback: `docs/deploy-frontend.md`) |
| Auto-deploy setup 2026-11-28 | Dirty-entry audit (read-only): 525 entries, 522 byte-identical to the local tree, 2 old stray root files (empty `package-lock.json` 2026-10-02, terminal capture `hlarni xavfsiz saqlash` 2026-10-13) left untouched, `current-state.md` newer locally. Installed `/usr/local/bin/vizu-deploy-gate` (root 0755) and one restricted key line in `/root/.ssh/authorized_keys` (5 → 6 lines; copy `pre-deploy-gate-20261128-152156/authorized_keys.before`); verified: arbitrary command / no command / unknown sha / commit without the script → refused. `server-deploy.sh --check` against GitHub `main` `b079aac2`: 501 paths already equal, 50 to update (`mobile/` project etc.), **20 server files newer than GitHub → STOP (exit 3), nothing touched**. Waiting for the owner: push the current tree, add secrets `PROD_SSH_KEY` / `PROD_SSH_HOST` / `PROD_SSH_KNOWN_HOSTS` (`docs/github-auto-deploy.md`). Overlay 31b = docs + deploy scripts, no restart. 2026-11-29: the owner pushed; no gate call was logged, so deploy 38 was run by hand |
| Last backup | `/var/backups/vizu/pre-b1-course-20261129-222052` (overlay 40: DB dump + restore check 184 tables 0 differing, SHA256SUMS, lesson-listening / mock-exam / certificate / payment-proof tars, B1 lesson + competency rows before, overlay originals, import plan + apply logs `b1-*.txt`, frontend deploy log) | Older backups: `deploy-history.md` |
| Overlay 40 | 2026-11-30 (owner: "to`liq 20-darsgacha yukla tayyorla"): B1 course — question types Mehrfachauswahl / Satzbildung, B1 Schreiben rubric, importer `--publish-lessons` / `--skip-kompetenz`, paywall sheet above the header; no migration. Ff to `b6c13aab` (docs) first. Server unittest 41 OK, health 200. Import: lessons 1–16 published, 17–20 drafts, 17 audio files uploaded, 0 errors. Smoke: 8 pages 200, 5 B1 APIs anonymous 401, no key in any student view, nothing created / updated outside B1, 7 services active. Not checked on production: anything behind a login |

## Packages (production, 2026-11-14)

Table `course_packages`, edited in Admin → Angebote (no prices in the frontend). A1 49 000 (was the admin override; kept) /
A2 99 000, 30 days; B1 100 000, 60 days; A1–B1 200 000, 180 days; A1–C1 400 000, 365 days (opens B2/C1 when released);
B2, C1, B2–C1 COMING_SOON (not buyable). The old `app_settings.angebote.offers` overrides (incl. B2/C1 149 000 and the
bundle strike-through prices) are no longer read. 33 orders, 2 promo codes, 0 approval requests at deploy.

## Content (production)

- Vorbereitung Multilevel (2026-11-29): level "Multilevel B1–C1" with Modelltest 1–10; every test needs the Multilevel Premium (or a linked
  Multilevel group); Lesen + Hören keys for 1–6; scoring = owner's tables, Schreiben / Sprechen by the AI (official scales), overall rule AVERAGE,
  final score = the four / 4, B1–C1 certificate (`module-registry.md`). 36 attempts at the 2026-11-28 backup; Sprechen rescore waits (#39).

- Battle (2026-11-05): 89 published A1 picture words + 89 published pictures, 6 published themes; all stages playable (A2+ use A1 words).
- A2: lessons 1–13 published (14 "Wiederholung" draft); Hören 22/27 published (L6 + L13 open, see known-issues).
- B1 (2026-11-30): lessons 1–16 published with the book titles; Lesen 1 of 65 and Hören 0 of 41 published (keys wait for the owner); 17–20 imported as drafts (VIZU-written). `docs/b1-course-status.md`.
- A2 written tasks: Schreiben 25 · Grammatik 5 · Wortschatz 9 · Lesen 1 (`writings.competency`).
- A2 Wortschatz: 216 words, 32 published test sets. A2 readiness `NEEDS_CONTENT`; sales enabled.

## Open decisions for the owner

See `known-issues.md` #1–#8, #13, #15–#23.
