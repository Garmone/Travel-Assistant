#!/usr/bin/env bash
# One-time server setup. Run as root, with the public half of the GitHub Actions deploy key:
#   sudo bash setup-server.sh "ssh-ed25519 AAAA... github-actions-deploy"
# Safe to run again: each step skips what is already done.
set -euo pipefail

REPO=https://github.com/Garmone/Travel-Assistant.git
APP=/srv/travel-assistant
ENV_FILE=/etc/travel-assistant.env
DEPLOY_PUBKEY=${1:?Pass the deploy public key as the first argument}

# The repo is writable by travel, so root never loads config from it directly: files are
# copied to root-owned places, and a changed file is only copied after you've seen the diff.
install_reviewed() {
  local src dest=$2
  # Work on a private copy, so the file installed is the one that was shown.
  src=$(mktemp)
  cp "$1" "$src"
  if [ -f "$dest" ] && cmp -s "$src" "$dest"; then
    echo "$dest is up to date."
  elif [ -f "$dest" ]; then
    diff -u "$dest" "$src" || true
    read -rp "Install this change to $dest? [y/N] " answer
    if [ "$answer" = y ]; then
      install -m 644 -o root -g root "$src" "$dest"
    else
      echo "Left $dest as it is."
    fi
  else
    install -m 644 -o root -g root "$src" "$dest"
  fi
  rm "$src"
}

echo "== User and code"
id travel > /dev/null 2>&1 || useradd --system --create-home --shell /bin/bash travel
[ -d "$APP/.git" ] || git clone "$REPO" "$APP"
chown -R travel:travel "$APP"

echo "== uv and dependencies (uv downloads Python 3.12)"
sudo -iu travel bash -c '[ -x ~/.local/bin/uv ] || curl -LsSf https://astral.sh/uv/install.sh | sh'
sudo -iu travel bash -c "cd $APP && ~/.local/bin/uv sync --frozen --no-dev"

echo "== Settings in $ENV_FILE"
if [ ! -f "$ENV_FILE" ]; then
  read -rsp "Neon DATABASE_URL (direct, not pooled): " database_url; echo
  read -rsp "GROQ_API_KEY: " groq_api_key; echo
  install -m 640 -o root -g travel /dev/null "$ENV_FILE"
  cat > "$ENV_FILE" << EOF
DATABASE_URL=$database_url
JWT_SECRET=$(openssl rand -hex 32)
JWT_EXPIRE_MINUTES=10080
COOKIE_SECURE=true
LLM_PROVIDER=groq
GROQ_API_KEY=$groq_api_key
GROQ_MODEL=llama-3.3-70b-versatile
EOF
else
  echo "Already there, left as it is."
fi

echo "== systemd unit"
install_reviewed "$APP/deploy/travel-assistant.service" /etc/systemd/system/travel-assistant.service
systemctl daemon-reload
systemctl enable travel-assistant
systemctl restart travel-assistant

echo "== Restart permission for travel"
sudoers=$(mktemp)
echo "travel ALL=(root) NOPASSWD: /usr/bin/systemctl restart travel-assistant" > "$sudoers"
visudo -cf "$sudoers"
install -m 440 "$sudoers" /etc/sudoers.d/travel-assistant
rm "$sudoers"

echo "== Deploy key, allowed to run only deploy.sh"
install -d -m 700 -o travel -g travel /home/travel/.ssh
key_line="command=\"bash $APP/deploy/deploy.sh\",restrict $DEPLOY_PUBKEY"
touch /home/travel/.ssh/authorized_keys
grep -qxF "$key_line" /home/travel/.ssh/authorized_keys || echo "$key_line" >> /home/travel/.ssh/authorized_keys
chown travel:travel /home/travel/.ssh/authorized_keys
chmod 600 /home/travel/.ssh/authorized_keys
# sshd -T prints one "allowusers <name>" line per allowed user, and none when anyone may log in.
if sshd -T | grep -q '^allowusers ' && ! sshd -T | grep -qx 'allowusers travel'; then
  echo "WARNING: AllowUsers in /etc/ssh doesn't list travel, so CI can't deploy. Add travel to it." >&2
fi

echo "== Caddy"
install_reviewed "$APP/deploy/Caddyfile" /etc/caddy/travel-assistant.caddy
import_line="import /etc/caddy/travel-assistant.caddy"
if ! grep -qxF "$import_line" /etc/caddy/Caddyfile; then
  cp /etc/caddy/Caddyfile "/etc/caddy/Caddyfile.bak-$(date +%Y%m%d%H%M%S)"
  printf '\n%s\n' "$import_line" >> /etc/caddy/Caddyfile
fi
caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile
# The global config has "admin off", so "systemctl reload caddy" can't work: restart instead.
systemctl restart caddy

echo "== Firewall"
if command -v ufw > /dev/null && ufw status | grep -q "Status: active"; then
  ufw allow 443/tcp
else
  echo "ufw not active. If 443 is still closed, open it in the OVH network firewall."
fi

echo "== Health check"
for _ in $(seq 30); do
  if curl -fsS http://127.0.0.1:8000/api/health > /dev/null 2>&1; then
    echo "App is up. Now open https://137-74-163-216.sslip.io/api/health"
    exit 0
  fi
  sleep 1
done
echo "The app did not answer. See: journalctl -u travel-assistant -n 50" >&2
exit 1
