# AI work state (handoff)

Updated 2026-11-29. Overwrite at the end of each substantial task (≤ 40 lines). Details live in the linked docs, not here.

## Current task

None in progress.

## Last completed

- Claude Code token setup: short `CLAUDE.md`, `.claude/settings.json` (Read deny rules, shell output 15 000 chars),
  `.claude/settings.local.json` (Sonnet, effort high), `current-state.md` split (history → `docs/ai-context/deploy-history.md`),
  `recent-changes.md` trimmed to 10 rows. No application code changed.
- Overlay 33 on production: Multilevel Modelltest final score (average of the four, half up) + automatic B1–C1 certificate.

## Waiting for the owner

1. Sprechen historical rescore: approve `apply --confirm d10d13fd051b` (report `speaking-rescore-plan-2.json` in
   `/var/backups/vizu/pre-ml-official-scale-20261128-162341`) — known-issues #39. Fresh backup before apply.
2. Push the current local tree to GitHub `main` + add secrets `PROD_SSH_KEY`, `PROD_SSH_HOST`, `PROD_SSH_KNOWN_HOSTS`
   (`docs/github-auto-deploy.md`). Never `git pull` on the server before that.
3. 3 Schreiben sections wait for the Super Admin (2 raw scores in the unreadable 0–5.5 range, 1 old teacher score);
   the full official Schreiben table (16.6–22.0, 0–5.5) if the owner has it.

## Local only (not on the server yet)

Docs and Claude config changed after overlay 33: `CLAUDE.md`, `.claude/settings.json`, `.claude/skills/vizu-deploy/SKILL.md`,
`docs/AI_WORK_STATE.md`, `docs/ai-context/{current-state,deploy-history,recent-changes,recent-changes-archive,deployment-map}.md`,
`.gitignore`. They reach the server with the owner's push (or the next overlay).

## Last test results

Backend full 1372 passed / 18 skipped / 1 known failure (#33, local test DB state); frontend unit 113 passed;
E2E Multilevel + certificates 36 passed (2026-11-29).
