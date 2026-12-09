# Current state

Updated 2026-12-09 (overlay 90 dashboard tile, after overlay 89 VIZU Dialog). Only what is true NOW; older overlay rows, verifications and backups are in `deploy-history.md`
(read it only when you need that history). After a deploy: replace the latest-overlay row, move the old one there.

## Revisions

| Where | Revision | Note |
| --- | --- | --- |
| `origin/main` | `7754f12c` (owner push 2026-12-06: the local tree up to the reward feature; the dashboard tile change is not in it) | The owner pushes from GitHub Desktop |
| Server checkout | HEAD `c1140b7d` + LF overlays (89 "VIZU Dialog", 58 files, 88 "VC checkout", 35 files, Goethe 46–48, audit, 49 "teacher exams / Sprechen / reviews / stats", 62 files, 52 "AI Teacher / Ustozga Savol / Kauf-Center / Goethe A1 product", 71 files, 54 "Xarid qilish removed / Medallar / AI Teacher saves refused questions", 26 files + 1 deletion, 55 "Hilfsfragen removed / Modelltest sanitizer / refresh-token digest", 19 files + 11 deletions, 56 "help card removed / Medallar card", 5 files, 57 "Spiele hub / VIZU Dame / Battle levels", 65 files, 58 "medal rewards / dashboard O'yinlar tile", 23 files, 78 "Kreuzworträtsel", 59 files, 79 "VIZU Coin", 63 files, 80 "Online Kurslar free places", 5 files, 81 "VIZU Wallet economy", 49 files, 82 "Kreuzworträtsel part 2 + M4A", 34 files, 83 "Coin Shop promo codes", 10 files, 84 "New Year penguin", 7 files, 85 "penguin on phones", 4 files, 86 "/api/v1 routers mounted first + uvloop / httptools pins", 2 files); behind origin (origin = the owner's push of the local tree) | After the next owner push: `server-deploy.sh --check`; dirty files must equal the pushed blobs → `git checkout` / `rm` → `git merge --ff-only` |
| Pool fix 2026-12-05 | 32 backend files + systemd drop-in `20-stability.conf`, applied to the server directly (not an overlay) and to the local tree, **uncommitted** (server and local files identical) | Backup `/root/audit-backups/20261205-095932`: originals in `vizu-backend/`, unit in `systemd/`; rollback = copy back + delete the drop-in + `daemon-reload` + restart |
| DB (production + local test) | Alembic `c4f2a8d6e913` (overlay 89: 7 `dialog_*` tables, applied 2026-12-09 01:3x; before: `a3d8f5b2c7e1` overlay 88: `subscription_orders.vc_amount` / `vc_discount_amount`, applied 2026-12-09; before: `f2c9a4e7d1b6`, one head (overlay 83: 5 PROMO shop products, applied 2026-12-07 15:06; before: `e7c2a5d9b1f4` overlay 82: `crossword_rooms.part` + 10 France rooms, applied 2026-12-07 13:53; before: `d4b7f1a9c6e2` overlay 81: 2 `coin_*` tables, 11 inactive reward rules, 15 cosmetic products, applied 2026-12-07 11:31; before: `b5e1c8a2d7f3` overlay 79: 22 `coin_*` tables + 7 inactive rules, applied 2026-12-07 04:28; before: `a9d4e7c1b3f6` Kreuzworträtsel 02:53, `f2a8c4d6e1b9` Shashka columns 2026-12-06 03:21) | Migration history with SQL previews: `deploy-history.md`; preview of this one in the backup dir |
| Frontend production slot | `.next-a`, deployment `c1140b7d-20261209061845` (2026-12-09 06:2x, overlay 90; previous slot `.next-b` kept for rollback) |
| Auto-deploy setup 2026-11-28 | Dirty-entry audit (read-only): 525 entries, 522 byte-identical to the local tree, 2 old stray root files (empty `package-lock.json` 2026-10-02, terminal capture `hlarni xavfsiz saqlash` 2026-10-13) left untouched, `current-state.md` newer locally. Installed `/usr/local/bin/vizu-deploy-gate` (root 0755) and one restricted key line in `/root/.ssh/authorized_keys` (5 → 6 lines; copy `pre-deploy-gate-20261128-152156/authorized_keys.before`); verified: arbitrary command / no command / unknown sha / commit without the script → refused. `server-deploy.sh --check` against GitHub `main` `b079aac2`: 501 paths already equal, 50 to update (`mobile/` project etc.), **20 server files newer than GitHub → STOP (exit 3), nothing touched**. Waiting for the owner: push the current tree, add secrets `PROD_SSH_KEY` / `PROD_SSH_HOST` / `PROD_SSH_KNOWN_HOSTS` (`docs/github-auto-deploy.md`). Overlay 31b = docs + deploy scripts, no restart. 2026-11-29: the owner pushed; no gate call was logged, so deploy 38 was run by hand |
| Last backup | `/var/backups/vizu/pre-dialogen-tile-20261209-101810` (overlay 90: originals of 2 files only, no DB change); before it `/var/backups/vizu/pre-dialog-20261209-012700` (overlay 89: DB dump + restore check, originals of the 8 changed files, `.env` copy); before it `/var/backups/vizu/pre-checkoutvc-20261208-221815` |
| Overlay 90 (VIZU-Dialogen tile) | 2026-12-09 (owner: "dashboardga kiritilsin VIZU-Dialogen deb"; standing deploy permission): frontend only, 2 files (`learning-tools.tsx`, `dialog-translations.ts`): third tile `dashboard-dialog-tile` -> `/dialog` in the dashboard tools row (3 columns from 900 px of container, 2 below, last tile full width in between). Local E2E `dashboard-layout` + `battle-dashboard`: 21 passed, 2 known stale profile-photo failures. Slot `.next-a`, 14 URLs 200, 0 backend errors, bots active. Not pushed. |
| Overlay 89 (VIZU Dialog) | 2026-12-09 (owner: "kalit kiritib keyin deploy qil"): 58 files (8 changed + 50 new). AI voice conversations with VIZU-Bot: `/dialog`, `/admin/dialog`, `/api/v1/dialog/*`, 5 A1 topics seeded + published (`dialog_seed` plan `d01955cd3641`). Migration `c4f2a8d6e913` applied (7 additive `dialog_*` tables). The owner's new Gemini key replaced `GEMINI_API_KEY` in the server `.env` (old `.env` copy in the backup dir as `env.before-gemini-key`, mode 600; the key is also used by every other site AI job). Backend restart 01:37 (waited ~5 min for a quiet window, health 200, 0 errors), frontend slot `.next-b` (`c1140b7d-20261209013304`), pages 200, anon API 401, bots active. Live check on the server: Gemini TTS -> WAV -> STT round trip OK (no student data, nothing stored). Backup `/var/backups/vizu/pre-dialog-20261209-012700` (restore check 230 tables, 0 differing). Not pushed. Not tested with a real student / phone. |
| Overlay 87 (level bands + Goethe 100 + lenient AI) | 2026-12-09 (owner: "... yangilanishlardan keyin deploy qil"): 24 files, no migration. VIZU-Multilevel level from the Gesamtergebnis (1-20 A1 ... 81-100 C1), Goethe A1 Modelltest 4 x 25 points (part passed from 15, certificate lists passed parts), Multilevel Schreiben/Sprechen AI lenient (-0.25 per grammar error, no spelling deduction). Tests green on server, backend restart 21:33 (health 200, 0 errors), frontend slot `.next-b` (`c1140b7d-20261208213500`) 21:38, smoke 16 pages 200, bots active. Backup `/var/backups/vizu/pre-levelbands-20261208-212638`. **Data scripts NOT applied** (`goethe_a1_scale_100` plan `53a082491f45` = 8 old attempts; `vizu_multilevel_level_bands` = 33 attempts): waiting for the owner's go-ahead. Not pushed. |
| Overlays 79 / 80 / 81 / 82 / 83 | 2026-12-07: VIZU Coin (63 files, migration `b5e1c8a2d7f3`), Online Kurslar free places (5 files) VIZU Wallet economy (49 files, migration `d4b7f1a9c6e2`) and Kreuzworträtsel part 2 (34 files, migration `e7c2a5d9b1f4`) and Coin Shop promo codes (overlay 83, 10 files, migration `f2c9a4e7d1b6`) — moved to `deploy-history.md` |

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
