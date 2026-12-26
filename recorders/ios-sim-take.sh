#!/bin/bash
# ios-sim-take.sh <flow.yaml> [take.mp4]
# Runs a Maestro flow on an iOS simulator and, when a take is named, records the screen while it runs.
#
#   SIM       simulator name or UDID (default: the booted one)
#   APP_ID    bundle id, passed to the flow as ${APP_ID}
#   CLOCK     status-bar time, e.g. 9:41 (default). CLOCK=real keeps the live clock, which reads
#             better when the footage shows message times or "x minutes ago".
#   Any other -e KEY=VALUE for the flow goes in MAESTRO_ENV, e.g. MAESTRO_ENV="-e USER=demo -e CODE=1234"
set -u
FLOW=$1; TAKE=${2:-}; SIM=${SIM:-booted}; CLOCK=${CLOCK:-9:41}
if [ -n "$TAKE" ]; then
  mkdir -p "$(dirname "$TAKE")"
  if [ "$CLOCK" = real ]; then xcrun simctl status_bar "$SIM" clear
  else xcrun simctl status_bar "$SIM" override --time "$CLOCK" --batteryState charged --batteryLevel 100 --cellularBars 4 --wifiBars 3; fi
  rm -f "$TAKE"
  xcrun simctl io "$SIM" recordVideo --codec h264 --force "$TAKE" >/dev/null 2>&1 &
  REC=$!; trap 'kill -INT $REC 2>/dev/null' EXIT; trap 'exit 130' INT TERM  # never leave it recording
  sleep 1.5   # the recorder needs a moment before the first frame
fi
DEV=()
[ "$SIM" != booted ] && DEV=(--device "$SIM")
# ${DEV[@]+...}: macOS's bash 3.2 calls an empty array unbound
# shellcheck disable=SC2086
maestro ${DEV[@]+"${DEV[@]}"} test -e APP_ID="${APP_ID:-}" ${MAESTRO_ENV:-} "$FLOW"
RC=$?
if [ -n "$TAKE" ]; then sleep 1; kill -INT $REC; wait $REC 2>/dev/null; trap - EXIT; ls -la "$TAKE"; fi
exit $RC
