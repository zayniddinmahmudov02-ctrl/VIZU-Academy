# AI work state (2026-12-09, overwrite each session)

## DEPLOYED 2026-12-09, overlay 87 (owner: level bands, Goethe A1 100-point scale, lenient Multilevel AI; not pushed)

- VIZU-Multilevel level = Gesamtergebnis 1-20 A1 / 21-40 A2 / 41-60 B1 / 61-80 B2 / 81-100 C1 (`vizu_multilevel/service.py:LEVEL_BANDS`). Goethe A1: 4 x 25 points, part passed from 15, certificate for >= 1 passed part listing only passed parts (`goethe_a1.py`, `goethe_a1_certificate.py`). Multilevel Schreiben / Sprechen AI: `task_score` - 0.25 x `grammar_errors`, no spelling deduction (`multilevel_ai.py`).
- Server: backup `/var/backups/vizu/pre-levelbands-20261208-212638`, server tests green, backend restart 21:33 (health 200, 0 errors), frontend slot `.next-b` 21:38, 16 pages 200, bots active.
- **OPEN: data scripts not applied** (the auto-mode classifier blocked rewriting stored student results; waiting for the owner): `app/scripts/goethe_a1_scale_100.py` (plan `53a082491f45`, 8 old Goethe attempts still show a 0-60 total against max 100) and `app/scripts/vizu_multilevel_level_bands.py` (33 attempts, all upward; re-run `plan` for the id). Result / certificate pages already compute the new rule live. Apply = `apply --confirm <id> --backup-dir <dir>`.
- Tests: level / Goethe / AI unit + integration green locally; E2E `goethe-a1.spec.ts` updated but local exam image missing; known stale: `multilevel-premium` (#42), 2 x `test_teacher_exams` (#33).

## LOCAL ONLY, NOT deployed (owner spec: VC part payment max 50 %, educational Shop catalog, My Products)

- Built and tested locally, spec §19 = no deploy / push: `checkout.py` (VC part payment <= 50 % of the amount due, server-enforced, atomic with the order, given back on reject / fail / cancel / expire / refund), migration `a3d8f5b2c7e1` (`subscription_orders.vc_amount` / `vc_discount_amount`), `/coin-shop/catalog`, `/coin-shop/my/products`, UI `VcPartPay` in 3 checkout modals, `/my-products`, cosmetics hidden, full-VC course purchase closed. Details: module-registry §29, `VIZU_COIN.md`.
- Tests: `test_checkout_vc` 16 + migration, coin / wallet / route 99, 58 payment files 287, unit 172, tsc clean, E2E wallet-economy + vizu-coin 38/38 (desktop + Pixel 7). Not tested: real phone, real payment provider (manual gateway only). Stale local E2E: `multilevel-premium` (known-issues #42), `goethe-a1` (local exam image missing).
- To release: owner says "deploy qil" -> backup, offline SQL review of `a3d8f5b2c7e1`, restart, frontend slot. Owner decisions open: PROMO discount-code products (VC-only) vs "no full VC"; 50 % is taken from the amount still due after promo / medal; books / online / teacher courses not in the catalog; the 20 VC purchase reward still pays on part-paid orders; last sentence of the spec was cut off ("Do not enable full VC purchases in ...").

## DEPLOYED 2026-12-08 (owner asked each; none pushed to GitHub)

- **Server upgrade work + overlay 86** (owner: "Server darajasini oshirdim endi optimallashtir ... xafsizlikni kuchaytir ... hisobot ber"): server is now 3 vCPU / 7.9 GB. Backend `--workers 3` on 127.0.0.1 with uvloop + httptools, `/api/v1` routers mounted before the bare ones (`main.py`), PostgreSQL tuning + slow-query / lock-wait log, nginx (TLS 1.2+, `rt=` log, keepalive only for Next.js), sysctl / BBR, journald cap, ufw + fail2ban, SSH MaxAuthTries 3, ports 8000 / 3000 loopback only, systemd sandbox + memory limits. Details and rollback: `deployment-map.md` "Server configuration", backup `/var/backups/vizu/pre-serverupg-20261208-183234`.
- Measured on the server (ab): health 57 -> 250-294 req/s, releases/latest 32 -> 96-105 req/s, 0 failed, sequential health 17 ms direct / 28 ms via nginx + TLS. Final state: all services active, 0 backend errors since the 19:17:41 restart, 0 slow queries, fail2ban 1 IP banned so far, load ~1.1 on 3 cores, 5.7 GB RAM free.
- Honest side effects: PostgreSQL package restart ~17 s (1 exam-section save + 1 heartbeat failed), backend / frontend restarts gave brief 502s (nginx 502 today 29, 500 x 2, all at restart moments). Not verified on real phones / external UDP / LiveKit media.
- **Overlays 82 / 83 / 84 / 85** (earlier today): Kreuzworträtsel part 2, Coin Shop promo codes, New Year penguin (desktop, then phones). Details: `current-state.md`, `deploy-history.md`.

## Open (needs the owner / staff)

1. Push the local tree from GitHub Desktop (production is ahead of `origin/main`; overlays 78-86).
2. Server decisions: SSH keys only + no root password login (8 owner password logins in 7 days, so not forced), restrict 443 to Cloudflare, non-root service user, reboot for the new kernel (restarts all services + bots), CSP / X-Frame-Options.
3. Packages (A1->B1, A1->C1) do not accept the shop promo codes yet (needs a "VIDEO" promo category + admin UI check).
4. Staff: enable VC courses per course when ready; watch rewards and the reconciliation tab. Cash-out stays closed. Kreuzworträtsel: upload M4A music, check on a real phone.
5. Penguin: promo end date? keep or drop the 64-68 px headroom?

## Older open items

- Mistral key on the server answers 402; owner should revoke the pasted GitHub token.
- 7 lesson Sprechen answers whose tasks have AI evaluation OFF (teacher grades them or the owner switches AI on). The Schreiben table gaps were filled with the table's own pattern (not official rows): replace in Admin -> Multilevel settings when the official numbers are known.
- Known failing local tests (unchanged): `test_a2_audio_manager` readiness, 2x `test_teacher_exams`; `battle-dashboard.spec.ts` "profile photo"; `medien-vinyl-player` needs ffmpeg.

## Local stack

Local test PG :54329 (`D:\vz_tmp\pgtest2`) stopped; no `.next-e2e`; `backend/uploads` removed; `frontend/tsconfig.json` restored. Deploy tooling of today: `D:\vz_tmp\work\fr_*` / `pr_*` / `pg_*` / `pg2_*` / `up_*` (server upgrade).
