#!/usr/bin/env bash
# One-time server setup. Run as root, with the public half of the GitHub Actions deploy key:
#   sudo bash setup-server.sh "ssh-ed25519 AAAA... github-actions-deploy"
# Safe to run again: each step skips what is already done.
set -euo pipefail

REPO=https://github.com/Garmone/Travel-Assistant.git
APP=/srv/travel-assistant
ENV_FILE=/etc/travel-assistant.env
DEPLOY_PUBKEY=${1:?Pass the deploy public key as the first argument}

# The model and the engine that runs it (ADR-0010). Changing either means new sums here.
LLAMA_RELEASE=b13378
LLAMA_ARCHIVE=llama-$LLAMA_RELEASE-bin-ubuntu-x64.tar.gz
LLAMA_URL=https://github.com/ggml-org/llama.cpp/releases/download/$LLAMA_RELEASE/$LLAMA_ARCHIVE
LLAMA_SHA256=aac979ac7f84804fefd2805c084f773b9fe8835d5030200d0570b020ffd1ea5e
MODEL_FILE=gemma-4-E4B_q4_0-it.gguf
MODEL_URL=https://huggingface.co/google/gemma-4-E4B-it-qat-q4_0-gguf/resolve/main/$MODEL_FILE
MODEL_SHA256=676c35070db6dbe52f93e9c864ee0fba4eddea94b9c875d9cb10daff453fbaee

# Downloads url to dest unless dest is already there with the right sum. A wrong sum stops
# the script before the file is used.
download_checked() {
  local url=$1 sum=$2 dest=$3
  if [ -f "$dest" ] && echo "$sum  $dest" | sha256sum --check --quiet - 2> /dev/null; then
    echo "$dest is already there."
    return
  fi
  curl -fL --retry 3 -o "$dest.part" "$url"
  echo "$sum  $dest.part" | sha256sum --check -
  mv "$dest.part" "$dest"
}

# The repo is writable by travel, so root never loads config from it directly: files are
# copied to root-owned places, and only after you've seen the diff (the whole file, if new).
install_reviewed() {
  local src dest=$2 old=$2
  # Work on a private copy, so the file installed is the one that was shown.
  src=$(mktemp)
  cp "$1" "$src"
  [ -f "$dest" ] || old=/dev/null
  if cmp -s "$src" "$old"; then
    echo "$dest is up to date."
  else
    diff -u "$old" "$src" || true
    read -rp "Install this to $dest? [y/N] " answer
    if [ "$answer" = y ]; then
      install -m 644 -o root -g root "$src" "$dest"
    elif [ "$old" = /dev/null ]; then
      rm "$src"
      echo "Stopped: the next steps need $dest." >&2
      exit 1
    else
      echo "Left $dest as it is."
    fi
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
  install -m 640 -o root -g travel /dev/null "$ENV_FILE"
  cat > "$ENV_FILE" << EOF
DATABASE_URL=$database_url
JWT_SECRET=$(openssl rand -hex 32)
JWT_EXPIRE_MINUTES=10080
COOKIE_SECURE=true
LLM_PROVIDER=llama
LLM_URL=http://127.0.0.1:8081
EOF
elif grep -q '^LLM_PROVIDER=groq$' "$ENV_FILE"; then
  # Files written before ADR-0010 name Groq, which the app no longer accepts.
  sed -i -e 's/^LLM_PROVIDER=groq$/LLM_PROVIDER=llama/' -e '/^GROQ_/d' "$ENV_FILE"
  grep -q '^LLM_URL=' "$ENV_FILE" || echo "LLM_URL=http://127.0.0.1:8081" >> "$ENV_FILE"
  echo "Switched LLM_PROVIDER from groq to llama and removed the GROQ_ settings."
else
  echo "Already there, left as it is."
fi

echo "== Swap file (2 GB): the model takes most of the RAM"
if [ ! -f /swapfile ]; then
  fallocate -l 2G /swapfile
  chmod 600 /swapfile
  mkswap /swapfile
fi
swapon --show=NAME --noheadings | grep -qx /swapfile || swapon /swapfile
grep -q '^/swapfile ' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab

echo "== llama.cpp $LLAMA_RELEASE and Gemma 4 E4B, checked against pinned sha256 sums"
install -d -m 755 /opt/llama.cpp /opt/models
download_checked "$LLAMA_URL" "$LLAMA_SHA256" "/opt/llama.cpp/$LLAMA_ARCHIVE"
[ -x "/opt/llama.cpp/llama-$LLAMA_RELEASE/llama-server" ] ||
  tar --no-same-owner -xzf "/opt/llama.cpp/$LLAMA_ARCHIVE" -C /opt/llama.cpp
download_checked "$MODEL_URL" "$MODEL_SHA256" "/opt/models/$MODEL_FILE"
chmod 644 "/opt/models/$MODEL_FILE"

echo "== llama-server unit"
install_reviewed "$APP/deploy/llama-server.service" /etc/systemd/system/llama-server.service
systemctl daemon-reload
systemctl enable llama-server
systemctl restart llama-server
echo -n "Waiting for the model to load"
for _ in $(seq 120); do
  curl -fsS http://127.0.0.1:8081/health > /dev/null 2>&1 && break
  echo -n .
  sleep 1
done
echo
if curl -fsS http://127.0.0.1:8081/health > /dev/null 2>&1; then
  echo "llama-server is up. Its memory, and what is left for the app:"
  systemctl status llama-server --no-pager | grep -i 'memory:' || true
  free -h
else
  echo "llama-server did not load the model. See: journalctl -u llama-server -n 50" >&2
  exit 1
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
