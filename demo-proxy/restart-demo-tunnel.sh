#!/bin/bash
# Restarts the local Caddy reverse proxy + Cloudflare Quick Tunnel that expose
# all 8 LifeNet AI agents + the landing page over the internet for a demo.
#
# Run this whenever:
#   - the demo link has gone dead (host/Docker restarted, tunnel dropped)
#   - you just want a fresh tunnel hostname
#
# Usage:
#   bash restart-demo-tunnel.sh
set -euo pipefail

CADDYFILE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/Caddyfile"

echo "==> Removing old proxy/tunnel containers (if any)"
docker rm -f demo-caddy demo-tunnel > /dev/null 2>&1 || true

echo "==> Starting Caddy reverse proxy on :9100"
MSYS_NO_PATHCONV=1 docker run -d --name demo-caddy \
  -p 9100:9100 \
  -v "$CADDYFILE:/etc/caddy/Caddyfile" \
  --add-host=host.docker.internal:host-gateway \
  caddy:2 caddy run --config /etc/caddy/Caddyfile --adapter caddyfile > /dev/null

echo "==> Starting Cloudflare Quick Tunnel"
MSYS_NO_PATHCONV=1 docker run -d --name demo-tunnel \
  --add-host=host.docker.internal:host-gateway \
  cloudflare/cloudflared:latest tunnel --url http://host.docker.internal:9100 > /dev/null

echo "==> Waiting for tunnel URL..."
URL=""
for i in $(seq 1 15); do
  sleep 2
  URL=$(docker logs demo-tunnel 2>&1 | grep -o 'https://[a-zA-Z0-9-]*\.trycloudflare\.com' | tail -1 || true)
  if [ -n "$URL" ]; then
    break
  fi
done

echo ""
if [ -n "$URL" ]; then
  echo "Demo is live at: $URL"
else
  echo "Could not detect the tunnel URL yet — check manually with:"
  echo "  docker logs demo-tunnel | grep trycloudflare.com"
fi
