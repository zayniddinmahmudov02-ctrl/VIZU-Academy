# Current state

Updated 2026-11-30. Only what is true NOW; older overlay rows, verifications and backups are in `deploy-history.md`
(read it only when you need that history). After a deploy: replace the latest-overlay row, move the old one there.

## Revisions

| Where | Revision | Note |
| --- | --- | --- |
| `origin/main` | `afd07fca` (owner push 2026-11-30, overlays 43 + 44) | The owner pushes from GitHub Desktop |
| Server checkout | `afd07fca` + LF overlay 45 "A2 completion + word lists" (4 files). 2 old stray untracked root files | After the next owner push: dirty files identical to `origin/main` → `git checkout` / `rm` → `git merge --ff-only` (`server-deploy.sh --check` first) |
| DB (production + local test) | Alembic `e1a7c4b9f2d6`, one head | Migration history with SQL previews: `deploy-history.md` |
| Frontend production slot | `.next-a`, deployment `7b8f9f97-20261130181627` | `.next-b` = previous (overlay 42; rollback: `docs/deploy-frontend.md`) |
| Auto-deploy setup 2026-11-28 | Dirty-entry audit (read-only): 525 entries, 522 byte-identical to the local tree, 2 old stray root files (empty `package-lock.json` 2026-10-02, terminal capture `hlarni xavfsiz saqlash` 2026-10-13) left untouched, `current-state.md` newer locally. Installed `/usr/local/bin/vizu-deploy-gate` (root 0755) and one restricted key line in `/root/.ssh/authorized_keys` (5 → 6 lines; copy `pre-deploy-gate-20261128-152156/authorized_keys.before`); verified: arbitrary command / no command / unknown sha / commit without the script → refused. `server-deploy.sh --check` against GitHub `main` `b079aac2`: 501 paths already equal, 50 to update (`mobile/` project etc.), **20 server files newer than GitHub → STOP (exit 3), nothing touched**. Waiting for the owner: push the current tree, add secrets `PROD_SSH_KEY` / `PROD_SSH_HOST` / `PROD_SSH_KNOWN_HOSTS` (`docs/github-auto-deploy.md`). Overlay 31b = docs + deploy scripts, no restart. 2026-11-29: the owner pushed; no gate call was logged, so deploy 38 was run by hand |
| Last backup | `/var/backups/vizu/pre-a2-core-20261130-184018` (DB dump + restore check 184 tables 0 differing, SHA256SUMS, storage tars, A2 words + progress rows as JSON, overlay originals, plan / apply reports) | Older backups: `deploy-history.md` |
| Overlay 45 | 2026-11-30 (owner): A2 lesson completion = Lesen, Hören, Sprechen, Schreiben only (no video, Wortschatz / Frage optional); 258 book words added to L5–13 (176 linked to the Wörterbuch), 6 L9 translations bilingual, 56 progress rows recomputed (4 now completed, none taken back). Backend restarted 18:46 CET on the owner's word without waiting for running exams (17 s; 2 requests 502, 1 of them an exam save); health 200, 0 errors |

## Packages (production, 2026-11-14)

Table `course_packages`, edited in Admin → Angebote (no prices in the frontend). A1 49 000 (was the admin override; kept) /
A2 99 000, 30 days; B1 100 000, 60 days; A1–B1 200 000, 180 days; A1–C1 400 000, 365 days (opens B2/C1 when released);
B2, C1, B2–C1 COMING_SOON (not buyable). The old `app_settings.angebote.offers` overrides (incl. B2/C1 149 000 and the
bundle strike-through prices) are no longer read. 33 orders, 2 promo codes, 0 approval requests at deploy.

## Content (production)

- Vorbereitung Multilevel (2026-11-30): Modelltest 1 published (shared audio); 2–10 are new DRAFT versions with all 35 + 35 keys from the
  owner's sheet, **Hören audio + publishing wait for the owner**, old versions archived with their results; every test needs the Multilevel
  Premium (or a linked group); owner's tables, AI grading of Schreiben / Sprechen, AVERAGE rule, B1–C1 certificate; Sprechen rescore waits (#39).

- Battle (2026-11-05): 89 published A1 picture words + 89 published pictures, 6 published themes; all stages playable (A2+ use A1 words).
- A2: lessons 1–13 published (14 "Wiederholung" draft); Hören 22/27 published (L6 + L13 open, see known-issues).
- B1 (2026-11-30): all 20 lessons published from the book; Lesen 88 of 88 published and verified, Hören 0 of 57 (keys wait for the owner; audio for lessons 1–10 only). `docs/b1-course-status.md`.
- A2 written tasks: Schreiben 25 · Grammatik 5 · Wortschatz 9 · Lesen 1 (`writings.competency`).
- A2 Wortschatz: 216 words, 32 published test sets. A2 readiness `NEEDS_CONTENT`; sales enabled.

## Open decisions for the owner

See `known-issues.md` #1–#8, #13, #15–#23.
