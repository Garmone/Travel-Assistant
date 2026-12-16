#!/usr/bin/env bash
# Deploys the latest main. Runs on the server as the travel user: the GitHub Actions
# deploy job starts it over SSH, or a team member runs it by hand.
set -euo pipefail

# Everything is inside a function so bash reads the whole script before running it:
# git pull may replace this file while it runs.
main() {
  cd /srv/travel-assistant
  git pull --ff-only
  "$HOME/.local/bin/uv" sync --frozen --no-dev
  # The unit's ExecStartPre runs the migrations.
  sudo systemctl restart travel-assistant

  for _ in $(seq 30); do
    if curl -fsS http://127.0.0.1:8000/api/health > /dev/null 2>&1; then
      echo "Deployed $(git rev-parse --short HEAD)"
      exit 0
    fi
    sleep 1
  done
  echo "The app did not answer /api/health within 30 s. See: journalctl -u travel-assistant" >&2
  exit 1
}

main "$@"
