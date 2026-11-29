# AI work state (handoff)

Updated 2026-11-29. Overwrite at the end of each substantial task (≤ 40 lines). Details live in the linked docs, not here.

## Current task

None in progress.

## Last completed

- **Premium UI redesign of the student dashboard — local only, NOT deployed** (frontend only, no API / DB change; `module-registry.md` §18).
  Deploy needs the owner's word; it also changes `next.config.ts` (image optimizer for banner uploads).
- **Header search now works — local only, NOT deployed** (`fe/features/search/`, frontend only). tsc, eslint, unit 125, build ok; E2E
  `global-search` 8, with dashboard / logo / Medien / vinyl 57 passed.
- **Overlay 37 on production** (owner; slot `.next-b`, backup `/var/backups/vizu/pre-banner-responsive-20261129-165843`): responsive Werbung banner picture (`advertisement-banner-view.tsx`: whole picture, own proportions, bigger
  on bigger screens; banner without picture unchanged). `dashboard-layout.spec.ts` 11 passed.
- Overlays 34–36 the same day (quick buttons, payment window, Online Kurslar; Alembic `e1a7c4b9f2d6`): backups in `deployment-map.md`.

## Waiting for the owner

1. The A1 course is open until its enrollment deadline 2026-12-05 (extend in Admin → Online Kurslar if wanted).
2. Push the current local tree (GitHub Desktop): the server is ahead of `ace8792e` (overlay 37); the tree also holds the undeployed redesign, so a
   push with auto-deploy enabled would release it. Auto-deploy secrets `PROD_SSH_KEY`, `PROD_SSH_HOST`,
   `PROD_SSH_KNOWN_HOSTS` are still unset (`docs/github-auto-deploy.md`).
3. Sprechen historical rescore: approve `apply --confirm d10d13fd051b` — known-issues #39 (changes student scores; fresh backup first).
4. Payment stays the manual card transfer; an automated provider needs merchant credentials.
5. A1–C1 level courses have no groups: approval opens the lessons only (tell which group per level if wanted).
6. 3 Schreiben sections wait for the Super Admin; the full official Schreiben table if the owner has it.

## Notes

- Local leftovers (gitignored): `frontend/.next-e2e/`, `backend/uploads/`, test files in `backend/app/protected_storage/`.

## Last test results (2026-11-29)

Backend 1397 passed / 18 skipped / 1 known failure (#33, not rerun for the redesign). Redesign: tsc clean, unit 121, production build ok;
E2E dashboard + logo + auth 74, marketplace 6, online-courses 5, panels 42, video + invitations 8, Medien / film, chat 12 + 13 passed
(`medien.spec` Musik player failed once, passed on rerun; `battle-dashboard` profile photo fails on stale local data). Marketplace needs a
fresh `tm_e2e_seed.py` and runs before `online-courses`.
