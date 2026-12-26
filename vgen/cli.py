"""vgen: make narrated videos from a YAML spec.

  vgen build  <spec.yaml>     narration, footage and the HyperFrames project, then render and master
  vgen script <spec.yaml>     narration only: prints the timing table (fast; use it to tune lines)
  vgen project <spec.yaml>    build the project but do not render (open it with `npx hyperframes preview`)
  vgen sheet  <video> [every] a contact sheet, one frame every N seconds (default 2), 48 to a sheet
  vgen edit   <edit.yaml>     a beat-cut edit with fast transitions (Reels, teasers); --preview for a quick look
  vgen voices "<line>"        the line in many Kokoro voices, to choose one by ear
  vgen stock  audio|image "<query>"  openly licensed music, sounds or photos from Openverse, with credits
"""
import argparse
import os
import sys

from . import build as b
from . import media, spec as sp


def main(argv=None):
    ap = argparse.ArgumentParser(prog="vgen", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["build", "script", "project", "sheet", "edit", "voices", "stock"])
    ap.add_argument("target")
    ap.add_argument("extra", nargs="?")
    ap.add_argument("--preview", action="store_true", help="edit: half-width, half-height quick render")
    ap.add_argument("--license", default="cc0,by", help="stock: Openverse licenses, e.g. cc0 or cc0,by")
    ap.add_argument("-n", type=int, default=5, help="stock: how many results")
    ap.add_argument("--out", help="voices/stock: output folder")
    ap.add_argument("--no-check", action="store_true", help="skip `hyperframes check` before rendering")
    a = ap.parse_args(argv)

    if a.cmd == "sheet":
        out = os.path.splitext(a.target)[0] + "-sheet.jpg"
        print("\n".join(media.sheet(a.target, float(a.extra or 2), out)))
        return
    if a.cmd == "edit":
        from . import edit
        edit.build(a.target, a.preview)
        return
    if a.cmd == "voices":
        from . import voices
        voices.sample(a.target, a.out or "voices")
        return
    if a.cmd == "stock":
        from . import stock
        if a.target not in ("audio", "image") or not a.extra:
            raise SystemExit('usage: vgen stock audio|image "<query>"')
        stock.fetch(a.target, a.extra, a.license, a.n, a.out or "stock")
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
