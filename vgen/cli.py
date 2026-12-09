"""vgen: make narrated videos from a YAML spec.

  vgen build  <spec.yaml>     narration, footage and the HyperFrames project, then render and master
  vgen script <spec.yaml>     narration only: prints the timing table (fast; use it to tune lines)
  vgen project <spec.yaml>    build the project but do not render (open it with `npx hyperframes preview`)
  vgen sheet  <video> [every] a contact sheet, one frame every N seconds (default 2)
"""
import argparse
import os
import sys

from . import build as b
from . import media, spec as sp


def main(argv=None):
    ap = argparse.ArgumentParser(prog="vgen", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["build", "script", "project", "sheet"])
    ap.add_argument("target")
    ap.add_argument("every", nargs="?", type=float, default=2.0)
    ap.add_argument("--no-check", action="store_true", help="skip `hyperframes check` before rendering")
    a = ap.parse_args(argv)

    if a.cmd == "sheet":
        out = os.path.splitext(a.target)[0] + "-sheet.jpg"
        media.sheet(a.target, a.every, out)
        print(out)
        return

    s = sp.load(a.target)
    if a.cmd == "script":
        b.build(s, audio_only=True)
        print(open(os.path.join(s["_dir"], "build", s["_slug"], "script.md")).read())
        return
    pd = b.build(s)
    if a.cmd == "project":
        print(f"  project: {os.path.relpath(pd)}  (preview: cd there && npx --yes {b.HYPERFRAMES} preview)")
        return
    b.render(s, pd, check=not a.no_check)


if __name__ == "__main__":
    sys.exit(main())
