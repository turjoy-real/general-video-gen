#!/bin/bash
# One-line install, no git needed:
#   curl -fsSL https://raw.githubusercontent.com/turjoy-real/general-video-gen/main/install.sh | bash
# Puts the tool in ~/.local/share/general-video-gen, `vgen` in ~/.local/bin, and the agent skill
# in ~/.agents/skills, ~/.claude/skills and each other agent found (Codex, Gemini, Cursor, ...). Run it again to update.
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
# The skill is in the open Agent Skills format (SKILL.md). Install it for the shared ~/.agents
# folder, Claude Code, and every other agent whose home folder exists.
# VGEN_SKILL_DIRS overrides the list (space separated).
SKILL_DIRS="${VGEN_SKILL_DIRS:-}"
if [ -z "$SKILL_DIRS" ]; then
  SKILL_DIRS="$HOME/.agents/skills $HOME/.claude/skills"
  for a in .codex .gemini .cursor .copilot .opencode .windsurf .config/opencode; do
    [ -d "$HOME/$a" ] && SKILL_DIRS="$SKILL_DIRS $HOME/$a/skills"
  done
fi
for d in $SKILL_DIRS; do
  mkdir -p "$d" && rm -rf "$d/video-gen" && cp -r "$DIR/src/skills/video-gen" "$d/video-gen"
  # tell the agent where this copy's docs and scripts really are
  SRC="$DIR/src" "$PY" - "$d/video-gen/SKILL.md" <<'EOF'
import os, sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
open(p, "w", encoding="utf-8").write(s.replace("~/.local/share/general-video-gen/src", os.environ["SRC"]))
EOF
done

echo
echo "Installed."
echo "  vgen            $BIN/vgen"
echo "  examples, docs  $DIR/src"
echo "  recorders       $DIR/src/recorders   actors: $DIR/src/actors   blender: $DIR/src/blender"
for d in $SKILL_DIRS; do echo "  skill           $d/video-gen"; done
case ":$PATH:" in *":$BIN:"*) ;; *) echo; echo "Add $BIN to your PATH:  echo 'export PATH=\"\$HOME/.local/bin:\$PATH\"' >> ~/.zshrc" ;; esac
echo
echo "Try it:  cp -r $DIR/src/examples/hello ~/vgen-hello && ~/vgen-hello/make-sample-media.sh && vgen build ~/vgen-hello/hello.yaml"
