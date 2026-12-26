#!/bin/bash
# android-take.sh <flow.yaml> [take.mp4]
# Runs a Maestro flow on an Android emulator or phone and records the screen with screenrecord
# (180 s limit per take). Clean status bar via demo mode.
#   SERIAL   adb serial (default: the only device)   APP_ID, MAESTRO_ENV as in ios-sim-take.sh
set -u
FLOW=$1; TAKE=${2:-}; A=(adb); [ -n "${SERIAL:-}" ] && A=(adb -s "$SERIAL")
if [ -n "$TAKE" ]; then
  "${A[@]}" shell settings put global sysui_demo_allowed 1
  "${A[@]}" shell am broadcast -a com.android.systemui.demo -e command enter >/dev/null
  "${A[@]}" shell am broadcast -a com.android.systemui.demo -e command clock -e hhmm 0941 >/dev/null
  "${A[@]}" shell am broadcast -a com.android.systemui.demo -e command battery -e level 100 -e plugged false >/dev/null
  "${A[@]}" shell am broadcast -a com.android.systemui.demo -e command notifications -e visible false >/dev/null
  "${A[@]}" shell screenrecord --bit-rate 12000000 /sdcard/vgen-take.mp4 &
  REC=$!; trap 'kill -0 $REC 2>/dev/null && "${A[@]}" shell pkill -INT screenrecord' EXIT; trap 'exit 130' INT TERM
  sleep 1.5
fi
# shellcheck disable=SC2086
maestro ${SERIAL:+--device "$SERIAL"} test -e APP_ID="${APP_ID:-}" ${MAESTRO_ENV:-} "$FLOW"
RC=$?
if [ -n "$TAKE" ]; then
  sleep 1; "${A[@]}" shell pkill -INT screenrecord; wait $REC 2>/dev/null; trap - EXIT; sleep 1
  mkdir -p "$(dirname "$TAKE")"; "${A[@]}" pull /sdcard/vgen-take.mp4 "$TAKE" >/dev/null && "${A[@]}" shell rm /sdcard/vgen-take.mp4
  "${A[@]}" shell am broadcast -a com.android.systemui.demo -e command exit >/dev/null
  ls -la "$TAKE"
fi
exit $RC
