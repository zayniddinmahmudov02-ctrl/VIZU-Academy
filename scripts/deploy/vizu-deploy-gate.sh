#!/usr/bin/env bash
# SSH forced command for the GitHub Actions deploy key (installed as /usr/local/bin/vizu-deploy-gate, root:root 0755; the key line in
# /root/.ssh/authorized_keys is: command="/usr/local/bin/vizu-deploy-gate",no-port-forwarding,no-X11-forwarding,no-agent-forwarding,no-pty <key>).
# The key can do exactly two things: "check <sha>" and "deploy <sha>" for a commit that is on origin/main. Anything else is refused. The deploy
# script is taken from that commit (scripts/deploy/server-deploy.sh), so the rules travel with the code.
set -euo pipefail
REPO=/opt/vizu/VIZU-Academy
cmd="${SSH_ORIGINAL_COMMAND:-}"
if ! [[ "$cmd" =~ ^(check|deploy)\ ([0-9a-f]{40})$ ]]; then
  echo "refused: only 'check <sha>' or 'deploy <sha>'" >&2
  logger -t vizu-deploy-gate "refused command"
  exit 2
fi
mode="${BASH_REMATCH[1]}"; sha="${BASH_REMATCH[2]}"
logger -t vizu-deploy-gate "$mode ${sha:0:8}"
cd "$REPO"
GIT_TERMINAL_PROMPT=0 git fetch --quiet origin main
git merge-base --is-ancestor "$sha" origin/main 2>/dev/null || { echo "refused: $sha is not on origin/main" >&2; exit 2; }
script="$(mktemp /tmp/vizu-server-deploy.XXXXXX.sh)"
# (CR stripped: the file may be committed from Windows with CRLF)
git show "$sha:scripts/deploy/server-deploy.sh" 2>/dev/null | tr -d '\r' > "$script" && [ -s "$script" ] \
  || { echo "refused: the commit has no scripts/deploy/server-deploy.sh" >&2; rm -f "$script"; exit 2; }
trap 'rm -f "$script"' EXIT
bash "$script" "--$mode" "$sha"
