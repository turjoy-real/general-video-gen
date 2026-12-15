#!/bin/bash
# One-line install, no git needed:
#   curl -fsSL https://raw.githubusercontent.com/turjoy-real/general-video-gen/main/install.sh | bash
# Puts the tool in ~/.local/share/general-video-gen, `vgen` in ~/.local/bin, and the Claude Code skill
# in ~/.claude/skills/video-gen. Run it again to update.
#   VGEN_KOKORO=0  skip the Kokoro voice (about 1 GB with PyTorch); use `say` or your own audio instead
#   VGEN_REF=v0.2  install a tag or branch instead of main
set -euo pipefail
REPO=turjoy-real/general-video-gen
REF=${VGEN_REF:-main}
DIR=${VGEN_HOME:-$HOME/.local/share/general-video-gen}
BIN=$HOME/.local/bin

need() { command -v "$1" >/dev/null 2>&1 || { echo "vgen needs $1: $2"; MISSING=1; }; }
MISSING=0
need curl "install curl"
need tar "install tar"
need ffmpeg "brew install ffmpeg  (or apt install ffmpeg)"
need node "Node 18+ from https://nodejs.org (HyperFrames renders through npx)"
PY=""
for p in python3.13 python3.12 python3.11 python3.10 python3; do
  if command -v "$p" >/dev/null 2>&1 && "$p" -c 'import sys; sys.exit(0 if (3,10) <= sys.version_info[:2] < (3,14) else 1)'; then PY=$p; break; fi
done
[ -z "$PY" ] && { echo "vgen needs Python 3.10 to 3.13 (Kokoro has no wheels for newer yet)"; MISSING=1; }
[ "$MISSING" = 1 ] && exit 1

echo "Downloading $REPO@$REF ..."
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
curl -fsSL "https://codeload.github.com/$REPO/tar.gz/$REF" | tar -xz -C "$TMP"
mkdir -p "$DIR"
rm -rf "$DIR/src"
mv "$TMP"/general-video-gen-* "$DIR/src"

echo "Setting up Python ($PY) ..."
[ -x "$DIR/venv/bin/python" ] || "$PY" -m venv "$DIR/venv"
"$DIR/venv/bin/pip" install -q --upgrade pip
if [ "${VGEN_KOKORO:-1}" = 0 ]; then
  "$DIR/venv/bin/pip" install -q "$DIR/src"
else
  echo "Installing Kokoro (a few minutes the first time) ..."
  "$DIR/venv/bin/pip" install -q "$DIR/src[kokoro]"
  command -v espeak-ng >/dev/null 2>&1 || echo "  tip: install espeak-ng too (brew install espeak-ng) so Kokoro can say unusual words"
fi

mkdir -p "$BIN"
ln -sf "$DIR/venv/bin/vgen" "$BIN/vgen"
mkdir -p "$HOME/.claude/skills"
rm -rf "$HOME/.claude/skills/video-gen"
cp -r "$DIR/src/skills/video-gen" "$HOME/.claude/skills/video-gen"

echo
echo "Installed."
echo "  vgen            $BIN/vgen"
echo "  examples, docs  $DIR/src"
echo "  recorders       $DIR/src/recorders   actors: $DIR/src/actors   blender: $DIR/src/blender"
echo "  Claude skill    ~/.claude/skills/video-gen"
case ":$PATH:" in *":$BIN:"*) ;; *) echo; echo "Add $BIN to your PATH:  echo 'export PATH=\"\$HOME/.local/bin:\$PATH\"' >> ~/.zshrc" ;; esac
echo
echo "Try it:  cp -r $DIR/src/examples/hello ~/vgen-hello && ~/vgen-hello/make-sample-media.sh && vgen build ~/vgen-hello/hello.yaml"
