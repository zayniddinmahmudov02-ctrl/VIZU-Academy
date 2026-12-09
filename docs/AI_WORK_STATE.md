# AI work state (2026-12-09, overwrite each session)

## DEPLOYED 2026-12-09 (not pushed to GitHub): overlays 95 + 96, group video-course access + "VIZU Academy natijalari"

- 95: table `study_group_level_access` (migration `a6c3e9f2b8d1`), `services/study_groups/level_access.py`, `access.group_level_windows` in `can_access_lesson` / `level_access_window` / `lms.progress.level_sale`; public results section on Ma'lumot + Admin Public Statistics. Backup `pre-groupres-20261209-175845`, frontend slot `.next-a`.
- 96: groups with `mock_exam_level_id` (Multilevel, placeholder level A1) grant nothing; backfill `group_level_access apply --confirm 77446c527da1`: 16 student windows (11 x A1 until 2027-01-08, 5 x A2 until 2027-01-23). Backup `pre-groupfix-20261209-193642` (also holds `group-level-access-added-77446c527da1.json`). Backend restarted 19:39, health 200, 0 errors, bots active.
- "Usual period" = the level's package term (A1 30, A2 45, B1 60 days) from joining / first save; C1 is not released, so C1 groups grant nothing; marketplace (teacher online course) groups are included; a group titled "B1 Online-Deutschkurs" is set to level A1 in the data (0 students) - owner should check its level.
- NOT verified: a real student opening a lesson through a group window (covered by 13 integration tests, production only checked read-only: windows count, 0 on Multilevel groups).
- Production numbers of the results statistics: not reviewed by the owner yet (`/admin/analytics/public-statistics`).

- Overlay 97 (frontend only): Ma'lumot author photo 240 KB -> 8 KB (uthor-240.jpg), slot .next-b, backup pre-infoopt-20261209-194630.

- Overlay 98: results / admin statistics 404 on the live site fixed (missing `/api/v1` in 2 frontend services), slot `.next-a`, backup `pre-infofix-20261209-195244`. LESSON: new frontend services must use `/api/v1/...`; an E2E against the backend host cannot catch it, check one call through the www origin after deploy.

## Earlier today (all deployed, not pushed): overlays 92-94, Dialog

- 94: Dialog small flaws + 10 VC per finished topic (`d9a3f6b1c8e2`). 93: Piper bot voice. 92: offline Vosk STT. Details: `current-state.md`, `deploy-history.md`, `docs/VIZU_DIALOG.md`. NOT verified: a real student finishing a dialog / phones.

## OPEN: overlay 87 data scripts NOT applied on production (owner must allow)

- `goethe_a1_scale_100` (plan `53a082491f45`, 8 attempts) and `vizu_multilevel_level_bands` (plan `491410438abe`, 33 attempts): re-plan first, `apply --confirm <id> --backup-dir <dir>`, off-peak. Order in `docs/VIZU_DIALOG.md`.

## Open (needs the owner / staff)

1. Push the local tree from GitHub Desktop (production is ahead of `origin/main`; overlays 78-98).
2. Dialog: phone check, first students in `/admin/dialog`; Claude Haiku tutor judge key via a secure prompt.
3. Server decisions: SSH keys only, restrict 443 to Cloudflare, non-root service user, reboot. Rotate the Gemini key pasted in chat; revoke the pasted GitHub token.
4. Packages (A1->B1, A1->C1) do not accept shop promo codes; Checkout VC open decisions.
- Known failing local tests (unchanged): `test_a2_audio_manager` readiness, 2x `test_teacher_exams`; `battle-dashboard.spec.ts` "profile photo"; `medien-vinyl-player` needs ffmpeg.