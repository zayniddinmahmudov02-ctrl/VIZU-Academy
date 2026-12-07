# AI work state (2026-12-07, overwrite each session)

## DEPLOYED (overlay 81, 2026-12-07, owner: "deploy qil full"): VIZU Wallet & VC economy extension

Backup `pre-wallet-20261207-112119`, migration `d4b7f1a9c6e2` 11:31, backend restart 11:46 (health 200, 0 tracebacks), frontend slot `.next-a` (`c1140b7d-20261207114759`), pages 200 on both hosts, bots active. Not pushed to GitHub. Details `docs/VIZU_COIN.md`, module-registry 29, `current-state.md`.

- Production state: 18 reward rules, **0 active**; 15 cosmetic products active; 0 ledger transactions (no VC issued); cash-out closed (locks False, 0 withdrawals). Wallet rows are created lazily when a student opens `/wallet` (7 so far, empty).
- Lesson: the offline `alembic upgrade --sql` preview cannot render JSONB literals / `bind.execute` params; seed inserts use `op.execute(sa.text(...).bindparams(...))` + `CAST(:x AS jsonb)`.
- Not covered by a full run: lesson-video / Modelltest / Shashka / Battle rewards beyond hook level; music heartbeat and film / book client flows in a browser; no real payment provider.

## Open (needs the owner / staff)

1. Staff: switch the official reward rules on (Admin → VIZU Economy → Belohnungen → "Alle offiziellen Regeln einschalten") and enable VC courses (Shop tab) when ready; until then nobody earns VC.
2. Push the local tree from GitHub Desktop (production is ahead of `origin/main`; overlays 79, 80, 81).
3. Cash-out: the eight readiness questions are unanswered; keep it closed.
4. Kreuzworträtsel: background music upload, real-device check of sounds.

## Older open items

- Mistral key on the server answers 402; owner should revoke the pasted GitHub token.
- 12 NEEDS_ADMIN Modelltest sections and 7 teacher-only Sprechen tasks wait for staff.
- `battle-dashboard.spec.ts` "profile photo" fails locally (Battle code untouched); `medien-vinyl-player` needs ffmpeg.

## Local stack

Local test PG :54329 (`D:\vz_tmp\pgtest2`) may be stopped; no `.next-e2e` kept. Deploy tooling for this overlay: `D:\vz_tmp\work\ww_*` (earlier today: overlay 79 `vc_*`, overlay 80 `os_*`).
