# Current state

Updated 2026-11-29. Only what is true NOW; older overlay rows, verifications and backups are in `deploy-history.md`
(read it only when you need that history). After a deploy: replace the latest-overlay row, move the old one there.

## Revisions

| Where | Revision | Note |
| --- | --- | --- |
| `origin/main` | GitHub `main` was `b079aac2` at the 2026-11-28 check: 20+ files behind the server, still holding the OLD group video chat code | Never `git pull` / `git merge` on the server until the owner has pushed the current local tree. Full note: `deploy-history.md` |
| Server checkout | `0cb7b165` + LF overlays 5–33 (each overlay's file list, tar and originals are in its backup folder; list in `deploy-history.md`) | Next overlay: drift-check each file against the production copy fetched just before |
| DB (production + local test) | Alembic `c7f4a1e9d3b2`, one head | Migration history with SQL previews: `deploy-history.md` |
| Frontend production slot | `.next-b`, deployment `0cb7b165-20261128203148` (overlay 33) | `.next-a` = previous (overlay 32; rollback: `docs/deploy-frontend.md`) |
| Auto-deploy setup 2026-11-28 | Dirty-entry audit (read-only): 525 entries, 522 byte-identical to the local tree, 2 old stray root files (empty `package-lock.json` 2026-10-02, terminal capture `hlarni xavfsiz saqlash` 2026-10-13) left untouched, `current-state.md` newer locally. Installed `/usr/local/bin/vizu-deploy-gate` (root 0755) and one restricted key line in `/root/.ssh/authorized_keys` (5 → 6 lines; copy `pre-deploy-gate-20261128-152156/authorized_keys.before`); verified: arbitrary command / no command / unknown sha / commit without the script → refused. `server-deploy.sh --check` against GitHub `main` `b079aac2`: 501 paths already equal, 50 to update (`mobile/` project etc.), **20 server files newer than GitHub → STOP (exit 3), nothing touched**. Waiting for the owner: push the current tree, add secrets `PROD_SSH_KEY` / `PROD_SSH_HOST` / `PROD_SSH_KNOWN_HOSTS` (`docs/github-auto-deploy.md`). Overlay 31b = docs + deploy scripts, no restart |
| Last backup | `/var/backups/vizu/pre-ml-final-cert-20261128-202729` (overlay 33: DB dump + restore check 180 tables 0 differing, SHA256SUMS, audio tars, `.env` + nginx copies, overlay originals) | Older backups: `deploy-history.md` |
| Overlay 33 | "Multilevel Modelltest final score + automatic certificate" 2026-11-29 (owner: Final Score = the four / 4, half up; certificate on the result page + "Sertifikatlar" + admin "Zertifikate"): 30 changed + 4 new files (`tm11_overlay.tar`; drift check against the production copies fetched just before, server-only lines = exactly the replaced ones). No migration (Alembic `c7f4a1e9d3b2` before = after), no data written. Server unittest 75 OK (15 DB skips), backend restart, health 200, 0 errors. Read-only check with the new code before the restart: stored rule AVERAGE (the new default changes nothing), 16 GRADED attempts — stored level = level of the final score for all 16 (0 differ); certificates now 7 (B1 5, B2 2), 9 below B1, 20 not finished / not fully graded; registry 27 items in all. Frontend slot `.next-b`. Smoke: 10 pages 200 (local + public), new strings in the build, `/my-certificates`, both certificate PDF routes and results anonymous 401, the 7 certificates render on the server (in memory, nothing saved), all 7 services active, 0 errors. The pending Sprechen rescore (#39) would move some averages a little when applied; the certificates follow the stored result automatically |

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
- A2 written tasks: Schreiben 25 · Grammatik 5 · Wortschatz 9 · Lesen 1 (`writings.competency`).
- A2 Wortschatz: 216 words, 32 published test sets. A2 readiness `NEEDS_CONTENT`; sales enabled.

## Open decisions for the owner

See `known-issues.md` #1–#8, #13, #15–#23.
