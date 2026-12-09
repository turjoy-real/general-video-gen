#!/bin/bash
# browser-take.sh <url> <take.mp4> [seconds] [WxH]
# Records a web page with Playwright's video capture (npx, no project needed). For scripted
# interaction, write a Playwright script instead; this one loads, scrolls slowly, and stops.
set -eu
URL=$1; TAKE=$2; SECS=${3:-10}; SIZE=${4:-1920x1080}; W=${SIZE%x*}; H=${SIZE#*x}
DIR=$(mktemp -d)
cat > "$DIR/rec.mjs" <<JS
import { chromium } from 'playwright';
const b = await chromium.launch();
const c = await b.newContext({ viewport: { width: $W, height: $H }, recordVideo: { dir: '$DIR', size: { width: $W, height: $H } } });
const p = await c.newPage(); await p.goto('$URL', { waitUntil: 'networkidle' });
const steps = $SECS * 10; for (let i = 0; i < steps; i++) { await p.mouse.wheel(0, 6); await p.waitForTimeout(100); }
await c.close(); await b.close();
JS
(cd "$DIR" && npm init -y >/dev/null && npm i playwright@1.49.1 >/dev/null && npx playwright install chromium >/dev/null && node rec.mjs)
mkdir -p "$(dirname "$TAKE")"
ffmpeg -v error -y -i "$(ls "$DIR"/*.webm | head -1)" -c:v libx264 -crf 14 -pix_fmt yuv420p "$TAKE"
rm -rf "$DIR"; ls -la "$TAKE"
