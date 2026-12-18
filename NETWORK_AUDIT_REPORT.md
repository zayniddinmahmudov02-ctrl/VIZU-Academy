# Network Compatibility Audit

**Date:** 2026-12-18  
**Scope:** Public site/API, DNS and address families, TLS and HTTP versions, Cloudflare-visible behavior, Nginx/systemd, CORS, authentication refresh, service worker, and static assets. Production was inspected read-only; no production configuration was changed.

## Executive summary

The strongest evidence points to an intermittent IPv6 route from the tested workstation to Cloudflare, not a VIZU application, TLS, or HTTP/2/3 defect. Pinned IPv4 checks succeeded 12/12 times. Pinned IPv6 checks failed 9/12 times before TCP connected (`HTTP 000`, `time_connect=0`, `time_appconnect=0`); the failures affected both the login page and API health endpoint. This does not prove that the user's home ISP has the same fault; repeat the test on the affected Ethernet connection as described below.

Cloudflare served the public site over HTTP/2 and HTTP/3 in the integrated browser test. The browser navigation negotiated `h2`, and multiple JavaScript chunks negotiated `h3`. Cloudflare also advertises HTTP/3 via `Alt-Svc`. The origin Nginx listens on TLS without an `http2` directive and proxies upstream with HTTP/1.1; this is compatible with Cloudflare terminating browser HTTP/2/3 at its edge.

One application defect was verified: both frontend refresh-token implementations turn every failure—including network errors and server errors—into “invalid refresh token.” When an API request receives 401, this can clear a still-valid local session after a transient refresh outage. The backend uses 401 specifically for invalid/expired refresh tokens, so the clients can distinguish this case safely.

## Findings

### NET-01 — Intermittent IPv6 TCP connection to Cloudflare

- **Severity:** Medium; likely source of intermittent delays/failures on the tested network path.
- **Evidence:** DNS for apex and `www` returns Cloudflare A records `104.21.16.1`, `104.21.32.1` and AAAA records `2606:4700:3030::6815:1001`, `2606:4700:3030::6815:2001`. Pinned IPv4 requests returned 200 in 12/12 trials (TCP connect approximately 0.08–0.13 s). Pinned IPv6 requests returned 200 in 3/12 trials; the other 9 timed out during TCP connection establishment, before TLS or HTTP. Failures occurred on both `/login` and `/api/v1/health`.
- **Root cause assessment:** A route, router, ISP, or other client-network issue affecting IPv6 connectivity to the Cloudflare edge is the best-supported explanation. The endpoint and API fail at the same pre-TLS stage, while the same hosts work over IPv4. No application or service-worker code can repair a TCP route that does not establish.
- **Impact:** A browser can experience connection delays or failed requests on this path. Whether the reported browser error is caused by the same route must be confirmed on the affected device/network.
- **Action:** No DNS, Cloudflare, or server change is recommended. Removing AAAA records or disabling IPv6 globally would harm working IPv6 users and is not justified by a single network path. Use the external verification steps below and escalate the evidence to the router/ISP if it reproduces only on the affected connection.

### AUTH-01 — Transient refresh failures can discard a valid session

- **Severity:** Medium.
- **Evidence:** [`frontend/src/services/api.ts`](frontend/src/services/api.ts) catches every refresh error and returns `null`; [`frontend/src/lib/api.ts`](frontend/src/lib/api.ts) does the same for fetch failures and all non-2xx responses. The callers interpret `null` as an invalid session and clear tokens or redirect. The backend refresh route returns 401 when a refresh token is invalid or expired (`backend/app/api/auth/router.py`, refresh route).
- **Root cause:** Transport errors and server errors are collapsed into the same result as a rejected refresh credential.
- **Impact:** A temporary network outage or backend 5xx during refresh can sign a user out even though the refresh token has not been rejected.
- **Action:** Implemented locally: only HTTP 401 yields the invalid-session result; transport errors and other HTTP failures now propagate without erasing tokens. The focused network policy test, changed-file ESLint, and frontend type-check passed. Not deployed.

### CLIENT-01 — The legacy fetch API wrapper has no request timeout or network retry

- **Severity:** Low; reliability gap, not established as the cause of the reported browser error.
- **Evidence:** [`frontend/src/lib/api.ts`](frontend/src/lib/api.ts) issues API requests with `fetch` and no timeout or retry policy. The Axios client in [`frontend/src/services/api.ts`](frontend/src/services/api.ts) applies a 30-second timeout and one retry for failed GET requests via [`frontend/src/lib/network.ts`](frontend/src/lib/network.ts).
- **Impact:** Calls using the fetch wrapper can remain pending longer than calls using the Axios client. This wrapper also owns auth refresh, so its transient-refresh behavior is addressed by AUTH-01.
- **Action:** Do not merge the two API clients as part of this audit. Consider a separate, tested change to add bounded GET behavior if affected routes are confirmed to use this wrapper and a concrete hang is reproduced. POST requests must not be blindly retried.

## Verified behavior / non-findings

- **HTTP/2 and HTTP/3:** The integrated browser negotiated HTTP/2 for the login navigation and HTTP/3 for multiple JavaScript chunks. Public responses advertise `Alt-Svc: h3=":443"`. The Windows `curl` build used for the IPv4/IPv6 matrix does not provide an HTTP/2 test, so its HTTP/1.1 results were used only for address-family isolation.
- **TLS and HTTPS:** Public login requests returned 200 over HTTPS, with HSTS present. HTTP requests redirect to HTTPS while preserving the apex or `www` host. No TLS handshake error was observed on successful connections.
- **Cloudflare and origin:** Public DNS and responses identify Cloudflare. The active Nginx site serves both hostnames. Nginx uses HTTP/1.1 to its local upstreams and has no `http2`/`http3` listener directive; Cloudflare provides the tested browser-facing protocols. Cloudflare dashboard settings (SSL mode, origin protocol, WAF/cache rules, IPv6 controls) were not accessible and therefore were not verified.
- **Apex/www and CORS:** Both HTTPS hostnames serve `/login` without redirecting between them. Public CORS preflights for `https://vizu-deutsch.com` and `https://www.vizu-deutsch.com` returned 200 with the matching `Access-Control-Allow-Origin`, credentials enabled, and `authorization` allowed. `REQUEST_URL` selects the page's own origin on `www`; direct media/book URLs use configured `API_URL`. The tested CORS configuration supports both, so no change is indicated.
- **API health/auth:** Public `/api/v1/health` returned 200. Unauthenticated `/api/v1/users/me` returned the expected 401 in the earlier read-only check. No authenticated account was used, so protected media, uploads, and account flows were not exercised.
- **Service worker/static assets:** Public `/sw.js` returned 200 with `Cache-Control: no-cache, no-store, must-revalidate` and Cloudflare `BYPASS`. The deployed login chunk returned 200 with Cloudflare `HIT` and `public, max-age=31536000, immutable`. The current deployment ID/chunk had matched between origin and edge in the prior production check; no missing production chunk was reproduced. API paths bypass the deployed service-worker cache.
- **Origin health/resources/logs:** Nginx syntax validation passed in the prior production check. Frontend, backend, and Nginx were active. The 24-hour sanitized journal check found no backend or Nginx warnings and one frontend warning; none matched upstream timeout, connection failure, TLS, or HTTP/2 error patterns. The Nginx error log had zero lines. Systemd memory limits were 3 GiB for frontend and 6 GiB for backend; current usage was well below those limits.
- **External scripts:** Telegram's SDK is loaded `afterInteractive` and is documented in the frontend as optional outside a Telegram Mini App; accessors tolerate it being unavailable. It is not a blocker for ordinary login.
- **Canonical host:** No apex-to-`www` redirect is configured or observed. Keep both origins working: changing this could invalidate origin-scoped browser sessions. `metadataBase` is metadata generation, not a runtime redirect.

## Local changes already present

The earlier PWA reliability work remains local and must be preserved: service-worker cache-read/offline handling, immutable static-asset retention in the frontend deployment script, verification updates, and focused unit tests. The auth refresh correction is also local. None of these local changes was deployed as part of this audit. Production currently serves the deployed service worker and asset behavior described above.

## Verification on the affected home network

Run these from PowerShell on the same laptop connected to the affected Ethernet network. Repeat with the phone hotspot as a comparison. These commands do not change device or router settings:

```powershell
Resolve-DnsName vizu-deutsch.com -Type A
Resolve-DnsName vizu-deutsch.com -Type AAAA
1..20 | ForEach-Object { curl.exe -4 --connect-timeout 5 --max-time 15 -sS -o NUL -w "IPv4 HTTP=%{http_code} IP=%{remote_ip} TCP=%{time_connect}s TLS=%{time_appconnect}s TTFB=%{time_starttransfer}s`n" https://vizu-deutsch.com/login }
1..20 | ForEach-Object { curl.exe -6 --connect-timeout 5 --max-time 15 -sS -o NUL -w "IPv6 HTTP=%{http_code} IP=%{remote_ip} TCP=%{time_connect}s TLS=%{time_appconnect}s TTFB=%{time_starttransfer}s`n" https://vizu-deutsch.com/login }
```

Repeat the two loops for `https://vizu-deutsch.com/api/v1/health`. A failure with curl error 28, HTTP `000`, and `TCP=0` indicates no TCP connection was established; it is not an HTTP/2 response from the application. In Chrome/Edge DevTools → Network, enable the **Protocol** and **Remote address** columns and compare whether affected requests use `h2`/`h3` and IPv4/IPv6. If failures occur only on home Ethernet and IPv6, provide the counts and timestamps to the ISP. A temporary, reversible IPv6-off test on the router/NIC may be used as an A/B diagnostic after capturing the baseline; do not leave it disabled without the ISP's guidance.

## Limitations

The tested workstation's route cannot be assumed to be identical to the user's home ISP. No Cloudflare dashboard configuration was available, no authenticated account was used, and no production changes were made. Browser HTTP/3 support was verified in the integrated browser, not on the user's device.
