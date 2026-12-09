#!/bin/bash
# Makes stand-in media so the example renders with nothing recorded: a phone-shaped "screen recording",
# a landscape clip and a still. Replace them with your own.
set -e
cd "$(dirname "$0")"; mkdir -p raw img
ffmpeg -v error -y -f lavfi -i "testsrc2=size=1170x2532:rate=30:duration=12" -vf "hue=s=0.6" -c:v libx264 -pix_fmt yuv420p raw/phone.mp4
ffmpeg -v error -y -f lavfi -i "mandelbrot=size=1920x1080:rate=30" -t 10 -c:v libx264 -pix_fmt yuv420p raw/wide.mp4
ffmpeg -v error -y -f lavfi -i "gradients=size=1920x1080:c0=0x1d3557:c1=0xe76f51:c2=0x2a9d8f:speed=0.02" -frames:v 1 img/still.png
ffmpeg -v error -y -f lavfi -i "color=c=0xFF8540:size=256x256" -frames:v 1 img/logo.png
echo "sample media ready"
