#!/bin/bash
# sim-gps.sh <speed m/s> <lat,lng> <lat,lng> ...
# Moves the iOS simulator's own location along a route while you record (Xcode 14+).
#   SIM=booted recorders/sim-gps.sh 12 27.0410,88.2663 27.0450,88.2700 27.0520,88.2650
# Stop with: xcrun simctl location booted clear
set -eu
SPEED=$1; shift
xcrun simctl location "${SIM:-booted}" start --speed="$SPEED" --interval=1 "$@"
