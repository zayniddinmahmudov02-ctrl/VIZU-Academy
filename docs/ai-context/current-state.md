# Current state

Updated 2026-11-30. Only what is true NOW; older overlay rows, verifications and backups are in `deploy-history.md`
(read it only when you need that history). After a deploy: replace the latest-overlay row, move the old one there.

## Revisions

| Where | Revision | Note |
| --- | --- | --- |
| `origin/main` | `df45d7fb` (owner pushes 2026-12-05) | The owner pushes from GitHub Desktop |
| Server checkout | HEAD `c1140b7d` + LF overlays (Goethe 46–48, audit, 49 "teacher exams / Sprechen / reviews / stats", 62 files, 52 "AI Teacher / Ustozga Savol / Kauf-Center / Goethe A1 product", 71 files, 54 "Xarid qilish removed / Medallar / AI Teacher saves refused questions", 26 files + 1 deletion); behind origin by 5 commits (origin = local tree before the audit fixes of overlay 52) | After the next owner push: `server-deploy.sh --check`; dirty files must equal the pushed blobs → `git checkout` / `rm` → `git merge --ff-only` |
| Pool fix 2026-12-05 | 32 backend files + systemd drop-in `20-stability.conf`, applied to the server directly (not an overlay) and to the local tree, **uncommitted** (server and local files identical) | Backup `/root/audit-backups/20261205-095932`: originals in `vizu-backend/`, unit in `systemd/`; rollback = copy back + delete the drop-in + `daemon-reload` + restart |
| DB (production + local test) | Alembic `c4e8f1a6d2b9`, one head (unchanged by overlay 54) | Migration history with SQL previews: `deploy-history.md` |
| Frontend production slot | `.next-a`, deployment `c1140b7d-20261205204337` | `.next-b` = previous (rollback: `docs/deploy-frontend.md`) |
| Auto-deploy setup 2026-11-28 | Dirty-entry audit (read-only): 525 entries, 522 byte-identical to the local tree, 2 old stray root files (empty `package-lock.json` 2026-10-02, terminal capture `hlarni xavfsiz saqlash` 2026-10-13) left untouched, `current-state.md` newer locally. Installed `/usr/local/bin/vizu-deploy-gate` (root 0755) and one restricted key line in `/root/.ssh/authorized_keys` (5 → 6 lines; copy `pre-deploy-gate-20261128-152156/authorized_keys.before`); verified: arbitrary command / no command / unknown sha / commit without the script → refused. `server-deploy.sh --check` against GitHub `main` `b079aac2`: 501 paths already equal, 50 to update (`mobile/` project etc.), **20 server files newer than GitHub → STOP (exit 3), nothing touched**. Waiting for the owner: push the current tree, add secrets `PROD_SSH_KEY` / `PROD_SSH_HOST` / `PROD_SSH_KNOWN_HOSTS` (`docs/github-auto-deploy.md`). Overlay 31b = docs + deploy scripts, no restart. 2026-11-29: the owner pushed; no gate call was logged, so deploy 38 was run by hand |
| Last backup | `/var/backups/vizu/pre-xarid-ai-saved-20261205-203916` (DB dump + snapshot-aware restore check 189 tables 0 differing, SHA256SUMS, storage tars, overlay originals incl. the deleted page file + overlay tar, frontend deploy log) | Older backups: `deploy-history.md` |
| Overlay 54 | 2026-12-06 (owner: "to'liq deploy qil, hech narsani kutma"): "Xarid qilish / Angebote" removed — `/angebote` + `/vizu-pay` redirect to `/purchases/video-courses` (query kept), the Video-Kurslar tab holds the old page's content (status + promo, price request, request list, order history, `?offer=` checkout), no purchase entry in the sidebar (Xarid markazi = dashboard tile), "Medallar" in the old slot, old page component deleted; AI Teacher saves refused (injection) questions too and keeps them out of the model context (`ai_teacher/service.py`). 25 changed + 1 new files, no migration. Backend restarted 20:42:52 CET at once on the owner's word (0 open exam sections, 0 live rooms at that moment), health 200 after ~16 s, anonymous 401 on the new APIs, 0 errors; frontend slot `.next-a` (page smoke 200 on both hosts). Server tests 29 OK (13 skipped: DB). Real AI answers were verified locally with the owner's key file (not on the server) |
| Overlay 52 | 2026-12-05 (owner: "GO after final audit"): AI Teacher (`/ai-teacher`), Ustozga Savol (`/ustozga-savol`, Teacher Panel `/teacher/fragen`), Kauf-Center (`/purchases/*`), Goethe A1 Modelltest product (29 000 UZS, free with the A1 course), dashboard cards + medals strip; 28 changed + 43 new files (`oc52_overlay.tar` in the backup dir). Migration `c4e8f1a6d2b9` (4 `CREATE TABLE` + indexes, preview 0 destructive) applied; backend restarted 19:18:47 CET at the first quiet moment (waited ~70 min for open exam sections, none interrupted); health 200, anonymous 401 on the 6 new APIs, 0 errors; frontend slot `.next-b` (page smoke 200 on both hosts). Server tests: 43 OK (20 skipped: DB). Audit fixes in this overlay: 100-message cap per question thread (`THREAD_FULL`), student attachments hidden from the media "unreferenced files" report. **Not verified live:** a real AI answer (production uses the Gemini key; no test user was created) |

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
