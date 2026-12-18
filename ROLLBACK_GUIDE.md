# Rollback Guide — Network Compatibility Fix

**Current state:** No production deployment has occurred, so there is nothing to roll back now.

## Frontend deployment rollback

For an approved future frontend release, use the previous A/B slot recorded by the deployment script:

```bash
cd /opt/vizu/VIZU-Academy/frontend
cp .deploy/active.env.prev .deploy/active.env
sudo systemctl restart vizu-frontend
```

Then verify the frontend service is active, `/login` returns 200, the page reports the previous deployment ID, and the previous slot serves its assets. If the restart or health check fails, stop and inspect logs rather than repeatedly switching slots.

## Code rollback

- Prefer the deploy script's automatic rollback if its health check fails.
- For a later approved release that passed deployment but must be reverted, use a reviewed revert of only the deployed changes through the normal owner-controlled GitHub Desktop/push workflow. Do not reset history or overwrite unrelated local work.
- If the previous A/B slot is no longer available, deploy a reviewed corrective frontend commit through the normal release path.

## Data and infrastructure

- This change has no database migration or data writes; no database rollback is applicable.
- No backend, Nginx, DNS, Cloudflare, TLS, or systemd configuration was changed. Do not alter those systems during rollback.
- Never restore the production database or protected media for this frontend-only change.
