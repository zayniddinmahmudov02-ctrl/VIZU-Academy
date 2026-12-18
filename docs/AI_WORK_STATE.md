# AI work state (2026-12-18, overwrite each session)

## Network compatibility audit (LOCAL ONLY; not deployed)

- Read-only production checks found the active frontend/backend/Nginx healthy; no production changes were made.
- On the tested workstation, pinned IPv4 Cloudflare requests passed 12/12; pinned IPv6 requests failed before TCP/TLS in 9/12. The user's home ISP must be tested separately.
- Integrated-browser timing showed `h2` on navigation and `h3` on multiple chunks. Cloudflare advertises HTTP/3; Nginx proxies to local services using HTTP/1.1.
- Apex and `www` both serve HTTPS; their CORS preflights pass. `/sw.js` is no-store; the current login chunk is an immutable CDN hit.
- Fixed both frontend refresh clients: only HTTP 401 now means invalid refresh credentials; transport and other HTTP errors propagate without clearing stored tokens.
- Reports: `NETWORK_AUDIT_REPORT.md`, `NETWORK_FIX_REPORT.md`, `DEPLOYMENT_CHECKLIST.md`, `ROLLBACK_GUIDE.md`.
- Validation: full frontend unit suite (203 passed), changed-file ESLint, and `npx tsc --noEmit -p tsconfig.json` passed.
- The legacy fetch API wrapper still lacks bounded GET timeout/retry; documented as a follow-up. No authenticated production account was used.
- Earlier local PWA reliability changes remain in the worktree and are also not deployed; preserve them.
- Owner authorization is required before push or deployment. See `DEPLOYMENT_CHECKLIST.md`.
