# Current state

Updated 2026-12-07 (overlay 79, VIZU Coin). Only what is true NOW; older overlay rows, verifications and backups are in `deploy-history.md`
(read it only when you need that history). After a deploy: replace the latest-overlay row, move the old one there.

## Revisions

| Where | Revision | Note |
| --- | --- | --- |
| `origin/main` | `7754f12c` (owner push 2026-12-06: the local tree up to the reward feature; the dashboard tile change is not in it) | The owner pushes from GitHub Desktop |
| Server checkout | HEAD `c1140b7d` + LF overlays (Goethe 46–48, audit, 49 "teacher exams / Sprechen / reviews / stats", 62 files, 52 "AI Teacher / Ustozga Savol / Kauf-Center / Goethe A1 product", 71 files, 54 "Xarid qilish removed / Medallar / AI Teacher saves refused questions", 26 files + 1 deletion, 55 "Hilfsfragen removed / Modelltest sanitizer / refresh-token digest", 19 files + 11 deletions, 56 "help card removed / Medallar card", 5 files, 57 "Spiele hub / VIZU Dame / Battle levels", 65 files, 58 "medal rewards / dashboard O'yinlar tile", 23 files, 78 "Kreuzworträtsel", 59 files, 79 "VIZU Coin", 63 files, 80 "Online Kurslar free places", 5 files); behind origin (origin = the owner's push of the local tree) | After the next owner push: `server-deploy.sh --check`; dirty files must equal the pushed blobs → `git checkout` / `rm` → `git merge --ff-only` |
| Pool fix 2026-12-05 | 32 backend files + systemd drop-in `20-stability.conf`, applied to the server directly (not an overlay) and to the local tree, **uncommitted** (server and local files identical) | Backup `/root/audit-backups/20261205-095932`: originals in `vizu-backend/`, unit in `systemd/`; rollback = copy back + delete the drop-in + `daemon-reload` + restart |
| DB (production + local test) | Alembic `b5e1c8a2d7f3`, one head (overlay 79: 22 `coin_*` tables + 7 inactive rules, applied 2026-12-07 04:28; before: `a9d4e7c1b3f6` Kreuzworträtsel 02:53, `f2a8c4d6e1b9` Shashka columns 2026-12-06 03:21) | Migration history with SQL previews: `deploy-history.md`; preview of this one in the backup dir |
| Frontend production slot | `.next-b`, deployment `c1140b7d-20261207085329` (2026-12-07 09:01, Online Kurslar free places) | `.next-a` = previous (VIZU Coin) (rollback: `docs/deploy-frontend.md`) |
| Auto-deploy setup 2026-11-28 | Dirty-entry audit (read-only): 525 entries, 522 byte-identical to the local tree, 2 old stray root files (empty `package-lock.json` 2026-10-02, terminal capture `hlarni xavfsiz saqlash` 2026-10-13) left untouched, `current-state.md` newer locally. Installed `/usr/local/bin/vizu-deploy-gate` (root 0755) and one restricted key line in `/root/.ssh/authorized_keys` (5 → 6 lines; copy `pre-deploy-gate-20261128-152156/authorized_keys.before`); verified: arbitrary command / no command / unknown sha / commit without the script → refused. `server-deploy.sh --check` against GitHub `main` `b079aac2`: 501 paths already equal, 50 to update (`mobile/` project etc.), **20 server files newer than GitHub → STOP (exit 3), nothing touched**. Waiting for the owner: push the current tree, add secrets `PROD_SSH_KEY` / `PROD_SSH_HOST` / `PROD_SSH_KNOWN_HOSTS` (`docs/github-auto-deploy.md`). Overlay 31b = docs + deploy scripts, no restart. 2026-11-29: the owner pushed; no gate call was logged, so deploy 38 was run by hand |
| Last backup | `/var/backups/vizu/pre-onlineseats-20261207-084547` (DB dump 7.9 MB + restore check 228 tables, 0 differing, storage tars, overlay originals + overlay tar); before it `pre-vizucoin-20261207-042210` (DB dump 7.8 MB + restore check 206 tables, storage tars, overlay originals + overlay tar, migration preview); before it `pre-crossword-20261207-024826`; before it `pre-lb-menu-20261206-174009` (overlay originals; before it `pre-ai-store-20261206-155940`; also today: `pre-online-base-20261206-150408` + `.env` backups of the day: `pre-ai-failover-20261206-113845`, `pre-groq-key-20261206-141651`; before it `pre-shashka-20261206-031732` (DB dump 7.6 MB + restore check 200 tables, 0 differing, SHA256SUMS, storage tars, overlay originals + overlay tar, migration preview, deploy logs); overlay 58: `pre-medal-rewards-20261206-013556` | Older backups: `deploy-history.md`
| Overlay 80 | 2026-12-07 (owner: "deploy qil to'liq"): **Online Kurslar free places** — `courses.seats_taken` counts the classroom group's active students + payments waiting for approval; red free-places banner (`seats-banner.tsx`) on the catalog card and course page. 5 files (4 changed + 1 new), no migration (alembic stays `b5e1c8a2d7f3`). Backup `pre-onlineseats-20261207-084547` (restore check 228 tables, 0 differing, overlay originals + overlay tar). Drift check 4 server files unchanged; server unittest 25 OK (8 skipped). Backend restarted 08:52 in a quiet window (health 200, 0 tracebacks; `/online-courses` anonymous 401). Frontend slot `.next-b`, deployment `c1140b7d-20261207085329` (`.next-a` kept for rollback; first deploy try, no build retry); 7 pages 200 on both hosts, new test id in the build (2 files), `nano_bot` / `telegram-cours2026` active. Not pushed (owner). Rollback: frontend `active.env.prev` (back to `.next-a`); code from `overlay-originals.tar` (+ delete `seats-banner.tsx`) + restart |
| Overlay 79 | 2026-12-07: VIZU Coin (63 files, migration `b5e1c8a2d7f3`) — moved to `deploy-history.md` (backup `pre-vizucoin-20261207-042210`; cash-out closed) |

## Packages (production, 2026-11-14)

Table `course_packages`, edited in Admin → Angebote (no prices in the frontend). A1 49 000 (was the admin override; kept) /
A2 99 000, 30 days; B1 100 000, 60 days; A1–B1 200 000, 180 days; A1–C1 400 000, 365 days (opens B2/C1 when released);
B2, C1, B2–C1 COMING_SOON (not buyable). The old `app_settings.angebote.offers` overrides (incl. B2/C1 149 000 and the
bundle strike-through prices) are no longer read. 33 orders, 2 promo codes, 0 approval requests at deploy.

## Content (production)

- Vorbereitung Multilevel (2026-11-30): Modelltest 1–10 **all published**, audio 6 / 6 (MT1 shared) and keys 70 / 70 each (checked after the
  owner's uploads); old versions archived with their results; every test needs the Multilevel Premium (or a linked group); owner's tables, AI
  grading of Schreiben / Sprechen, AVERAGE rule, B1–C1 certificate; Sprechen rescore waits (#39).
- Vorbereitung Goethe A1 (2026-11-30): Modelltest 1–10 published (keys from the publisher's Lösungsschlüssel, book audio). Modelltest 1's
  first attempt is free; 2–10 require the purchased A1 course (49 000 UZS).

- Battle (2026-11-05): 89 published A1 picture words + 89 published pictures, 6 published themes; all stages playable (A2+ use A1 words).
- A2: lessons 1–13 published (14 "Wiederholung" draft); Hören 22/27 published (L6 + L13 open, see known-issues).
- B1 (2026-11-30): all 20 lessons published from the book; Lesen 88 of 88 published and verified, Hören 0 of 57 (keys wait for the owner; audio for lessons 1–10 only). `docs/b1-course-status.md`.
- A2 written tasks: Schreiben 25 · Grammatik 5 · Wortschatz 9 · Lesen 1 (`writings.competency`).
- A2 Wortschatz: 216 words, 32 published test sets. A2 readiness `NEEDS_CONTENT`; sales enabled.

## Open decisions for the owner

See `known-issues.md` #1–#8, #13, #15–#23.
