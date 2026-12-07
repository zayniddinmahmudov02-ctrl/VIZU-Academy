# AI work state (2026-12-07, overwrite each session)

## DEPLOYED (overlay 81, 2026-12-07, owner: "deploy qil full"): VIZU Wallet & VC economy extension

Backup `pre-wallet-20261207-112119`, migration `d4b7f1a9c6e2` 11:31, backend restart 11:46 (health 200, 0 tracebacks), frontend slot `.next-a` (`c1140b7d-20261207114759`), pages 200 on both hosts, bots active. Not pushed to GitHub. Details `docs/VIZU_COIN.md`, module-registry 29, `current-state.md`.

- **VC earning ON since 2026-12-07 12:08 (owner: "vc ishlash faol bo'lsin ... to'liq tizim"):** the 14 official rules were switched on through `set_official_rules` (script `D:\vz_tmp\work\ww_50_activate.py`, plan id `d355bf5b0cd4`, 1 audit entry, old rows in `pre-wallet-20261207-112119/reward-rules-before-activation.json`). The 4 older example rules (`battle_victory`, `course_completed`, `medal_earned`, `test_score_90`) stay off (no double pay). First real reward seen: `daily_login` +2 VC, ledger balanced, 0 errors. Switch off again in one click: Admin -> VIZU Economy -> Belohnungen.
- Still closed on purpose: cash-out (locks False, 0 withdrawals), VC course purchase (no course enabled in `coin_vc_offers`; staff enable per course in the Shop tab), VC packages (0). 15 cosmetic products active.
- Lesson: the offline `alembic upgrade --sql` preview cannot render JSONB literals / `bind.execute` params; seed inserts use `op.execute(sa.text(...).bindparams(...))` + `CAST(:x AS jsonb)`.
- Not covered by a full run: lesson-video / Modelltest / Shashka / Battle rewards beyond hook level; music heartbeat and film / book client flows in a browser; no real payment provider.

## Open (needs the owner / staff)

1. Staff: enable VC courses per course (Admin -> VIZU Economy -> Shop -> VC-Kurse) when ready; watch the first days of rewards (Belohnungen -> history) and the reconciliation tab.
2. Push the local tree from GitHub Desktop (production is ahead of `origin/main`; overlays 79, 80, 81).
3. Cash-out: the eight readiness questions are unanswered; keep it closed.
4. Kreuzworträtsel: background music upload, real-device check of sounds.

## Older open items

- Mistral key on the server answers 402; owner should revoke the pasted GitHub token.
- 12 NEEDS_ADMIN Modelltest sections and 7 teacher-only Sprechen tasks wait for staff.
- `battle-dashboard.spec.ts` "profile photo" fails locally (Battle code untouched); `medien-vinyl-player` needs ffmpeg.

## Local stack

Local test PG :54329 (`D:\vz_tmp\pgtest2`) may be stopped; no `.next-e2e` kept. Deploy tooling for this overlay: `D:\vz_tmp\work\ww_*` (earlier today: overlay 79 `vc_*`, overlay 80 `os_*`).
