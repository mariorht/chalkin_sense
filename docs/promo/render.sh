#!/usr/bin/env bash
# Render the Chalkin Sense promo: static server + headless Chrome + frame capture + encode.
#   ./render.sh            -> out/chalkin_sense_promo.mp4
#   FPS=60 ./render.sh     -> smoother / slower
set -euo pipefail
cd "$(dirname "$0")"

PORT=${PORT:-8123}
CDP_PORT=${CDP_PORT:-9222}
FPS=${FPS:-30}
DUR=${DUR:-36}
CHROME=${CHROME:-google-chrome}
PROFILE=${CHROME_PROFILE:-/tmp/opencode/chrome-promo}
OUT=out/chalkin_sense_promo.mp4

[ -d node_modules ] || npm install --silent

cleanup() {
  [ -n "${SRV:-}" ] && kill "$SRV" 2>/dev/null || true
  [ -n "${BROWSER:-}" ] && kill "$BROWSER" 2>/dev/null || true
}
trap cleanup EXIT

if curl -sf -o /dev/null "http://localhost:$PORT/"; then
  echo "usando el servidor ya activo en :$PORT"
else
  node server.js & SRV=$!
  for _ in $(seq 50); do curl -sf -o /dev/null "http://localhost:$PORT/" && break; sleep 0.2; done
fi

rm -rf "$PROFILE"
"$CHROME" --headless=new --no-sandbox --disable-dev-shm-usage --hide-scrollbars \
  --window-size=1920,1080 --remote-debugging-port="$CDP_PORT" \
  --user-data-dir="$PROFILE" --use-angle=gl --ignore-gpu-blocklist about:blank \
  > /tmp/opencode/chrome-promo.log 2>&1 &
BROWSER=$!
for _ in $(seq 100); do curl -sf -o /dev/null "http://127.0.0.1:$CDP_PORT/json/version" && break; sleep 0.2; done

node audio.mjs
rm -rf frames
PAGE_URL="http://localhost:$PORT/?t=0" FPS="$FPS" DUR="$DUR" CDP_PORT="$CDP_PORT" \
  OUT_DIR="$PWD/frames" node capture.mjs

mkdir -p out
node_modules/ffmpeg-static/ffmpeg -y -framerate "$FPS" -i frames/f%04d.png \
  -i out/promo.wav -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p \
  -movflags +faststart -c:a aac -b:a 192k -shortest -t "$DUR" "$OUT"

echo "listo: $OUT"
