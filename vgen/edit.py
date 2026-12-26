"""Beat-cut edits with fast transitions, ffmpeg only: Reels, Shorts, teasers, hype cuts.

  vgen edit my-edit.yaml            full render
  vgen edit my-edit.yaml --preview  half width and height, quick

An edit lists clips and the transition INTO each clip. Cuts sit on frame numbers, so they can land on
the music's beats: at 100 BPM and 30 fps one beat is 18 frames (`beat: 18` lets you write `at: 4b`).
A transition of n frames is centred on its cut, so the beat lands on its midpoint.

Transitions (ffmpeg xfade custom expressions: any two clips, frame-exact):
  cut        hard cut
  mosaic     tiles of the next clip pop in, two tile sizes, with a glitch copy on tiles about to flip
  chrome     a centre band melts into silver streaks with RGB split, then resolves
  slats      horizontal bars slide in from alternating sides with white edges
  starburst  light wedges spin out from the centre
  fade, wipeleft, slideup, circleopen, ...  any built-in xfade transition by name
"""
import os
import subprocess

import yaml

BUILTIN = {"fade", "wipeleft", "wiperight", "wipeup", "wipedown", "slideleft", "slideright", "slideup", "slidedown",
           "circleopen", "circleclose", "dissolve", "pixelize", "radial", "smoothleft", "smoothright", "zoomin",
           "hblur", "fadeblack", "fadewhite", "squeezev", "squeezeh"}


def hsh(i, j, reg):
    """Pseudo-random 0..1 from two numbers, kept in register reg."""
    return f"st({reg},sin(({i})*12.9898+({j})*78.233)*43758.5453);st({reg},ld({reg})-floor(ld({reg})))"


def samp(src, x, y):
    return f"if(eq(PLANE,0),{src}0({x},{y}),if(eq(PLANE,1),{src}1({x},{y}),{src}2({x},{y})))"


P = "st(9,1-P);"  # ld(9) = progress 0 -> 1 (xfade's P runs 1 -> 0)

EXPR = {
    "mosaic": P + "st(0,floor(X*4/W));st(1,floor(Y*7/H));" + hsh("ld(0)", "ld(1)", 2) + ";"
    + "if(gt(ld(2),0.45),st(0,floor(X*8/W)+100)+st(1,floor(Y*14/H)+100),0);"
    + hsh("ld(0)+7", "ld(1)*3", 3) + ";st(4,ld(9)*1.3-0.15);"
    + "if(lt(ld(3),ld(4)),B,if(lt(ld(3),ld(4)+0.18)*gt(ld(2),0.7)," + samp("b", "clip(X+W/4,0,W-1)", "Y") + ",A))",

    "chrome": P + "st(0,sin(PI*ld(9)));"
    + "st(3,ld(0)*H*0.2*(0.5+0.5*sin(X/41+ld(9)*4)*sin(X/13+1.7)));"
    + "st(6,clip(X+(PLANE-1)*14*ld(0),0,W-1));st(7,clip(Y-ld(3),0,H-1));"
    + "st(5,if(lt(ld(9),0.5)," + samp("a", "ld(6)", "ld(7)") + "," + samp("b", "ld(6)", "ld(7)") + "));"
    + "st(4,if(lt(ld(9),0.5),0.6*a0(ld(6),ld(7))+0.1*a1(ld(6),ld(7))+0.3*a2(ld(6),ld(7)),"
    + "0.6*b0(ld(6),ld(7))+0.1*b1(ld(6),ld(7))+0.3*b2(ld(6),ld(7))));"
    + "st(4,127.5+127.5*cos(ld(4)*PI*1.7/255+ld(9)*4)+eq(PLANE,1)*24-eq(PLANE,2)*10);"
    + "st(8,min(1,ld(0)*1.5));" + hsh("floor(Y/160)", "5.1", 2) + ";"
    + "if(lt(abs(X-W/2),W*0.85*ld(0)*(0.7+0.3*ld(2))),clip(ld(5)*(1-ld(8))+ld(4)*ld(8),0,255),if(lt(ld(9),0.5),A,B))",

    "slats": P + "st(0,floor(Y*9/H));" + hsh("ld(0)", "3.7", 1) + ";"
    + "st(2,clip((ld(9)-ld(1)*0.3)/0.7,0,1));st(3,ld(2)*(W+40));st(4,if(mod(ld(0),2),W-X,X));"
    + "if(lt(ld(4),ld(3)-26),B,if(lt(ld(4),ld(3))*gt(ld(2),0)*lt(ld(2),1),255,"
    + "if(lt(Y-ld(0)*H/9,4)*gt(ld(9),0.05)*lt(ld(9),0.95),255,A)))",

    "starburst": P + "st(0,X-W/2);st(1,Y-H/2);st(2,atan2(ld(1),ld(0))+ld(9)*0.6);"
    + "st(3,ld(2)*8/(2*PI));st(3,abs(ld(3)-floor(ld(3))-0.5)*2);"
    + "st(4,hypot(ld(0),ld(1))/hypot(W/2,H/2));st(5,pow(ld(9),1.6)*1.05);st(6,lt(ld(4),ld(9)*3+0.05));"
    + "if(lt(ld(3),ld(5))*ld(6),B,if(lt(ld(3),ld(5)+0.06)*ld(6)*lt(ld(9),0.97),255,A*(1-0.5*ld(9))))",
}


def _frame(v, beat):
    """`at` as a frame number; '4b' = 4 beats, '2.5b' = two and a half."""
    if isinstance(v, str) and v.endswith("b"):
        return round(float(v[:-1]) * beat)
    return int(v)


def _clip_filter(i, c, n, W, H, fps):
    chain = []
    if c.get("turn"):
        chain.append("transpose=1")  # landscape footage on its side in a tall frame
    chain.append(f"fps={fps}")
    if c.get("fit") == "contain":
        chain.append(f"scale={int(W * 0.84)}:{int(H * 0.84)}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color=black")
    else:
        z = c.get("zoom", 1.12)
        dx, dy = c.get("drift", [1, 0])
        sec = n / fps
        chain.append(f"scale={int(W * z)}:{int(H * z)}:force_original_aspect_ratio=increase")
        chain.append(f"crop={W}:{H}:x='(iw-ow)*(0.5+0.5*{dx}*(2*t/{sec:.4f}-1))':y='(ih-oh)*(0.5+0.5*{dy}*(2*t/{sec:.4f}-1))'")
        chain.append(f"eq=contrast={c.get('contrast', 1.15)}:saturation={c.get('sat', 1.25)}")
    chain += ["setsar=1", "format=gbrp", f"trim=end_frame={n}", "setpts=PTS-STARTPTS"]
    return f"[{i}:v]" + ",".join(chain) + f"[c{i}]"


def build(path, preview=False):
    path = os.path.abspath(path)
    e = yaml.safe_load(open(path))
    base = os.path.dirname(path)
    fps = int(e.get("fps", 30))
    W, H = e.get("size", [1080, 1920])
    beat = e.get("beat") or (fps * 60 / e["bpm"] if e.get("bpm") else 18)
    clips = e["clips"]
    end = _frame(e["end"], beat)
    cuts = [_frame(c["at"], beat) for c in clips[1:]]
    pre, post = [], []
    for c in clips[1:]:
        t = c.get("trans", "cut")
        n = 1 if t == "cut" else c.get("frames", 8)
        pre.append(0 if t == "cut" else n // 2)
        post.append(n - pre[-1])
    lens = []
    for k in range(len(clips)):
        start = 0 if k == 0 else cuts[k - 1] - pre[k - 1]
        stop = end if k == len(clips) - 1 else cuts[k] + post[k]
        if stop <= start:
            raise SystemExit(f"clip {k} has no frames: check the `at` of clips {k} and {k + 1}")
        lens.append(stop - start)

    args, graph = ["ffmpeg", "-v", "error", "-y"], []
    for i, (c, n) in enumerate(zip(clips, lens)):
        src = os.path.join(base, c["src"])
        sec = f"{n / fps + 0.2:.3f}"
        if src.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
            args += ["-loop", "1", "-framerate", str(fps), "-t", sec, "-i", src]
        else:
            args += ["-stream_loop", "-1", "-ss", str(c.get("in", 0)), "-t", sec, "-i", src]
        graph.append(_clip_filter(i, c, n, W, H, fps))

    last = "c0"
    for k in range(1, len(clips)):
        t = clips[k].get("trans", "cut")
        off = (cuts[k - 1] - pre[k - 1]) / fps
        dur = (pre[k - 1] + post[k - 1]) / fps
        if t == "cut":  # a one-frame xfade that shows B: keeps the frame count exact
            tr = "transition=custom:expr='B'"
        elif t in EXPR:  # expressions use st()/ld() registers, which slice threads would share
            tr = f"transition=custom:expr='{EXPR[t]}':threads=1"
        elif t in BUILTIN:
            tr = f"transition={t}"
        else:
            raise SystemExit(f"unknown transition {t}")
        graph.append(f"[{last}][c{k}]xfade={tr}:duration={dur:.5f}:offset={off:.5f}[x{k}]")
        last = f"x{k}"
    graph.append(f"[{last}]format=yuv420p{',scale=' + str(W // 4 * 2) + ':' + str(H // 4 * 2) if preview else ''}[v]")

    ai, labels, mix = len(clips), [], []
    m = e.get("music")
    if m:
        args += ["-ss", str(m.get("from", 0)), "-t", f"{end / fps:.3f}", "-i", os.path.join(base, m["src"])]
        mix.append(f"[{ai}:a]volume={m.get('gain', 1.0)},afade=t=out:st={end / fps - 0.5:.3f}:d=0.5[m]")
        labels.append("[m]")
        ai += 1
    for j, s in enumerate(e.get("sfx", [])):
        args += ["-i", os.path.join(base, s["src"])]
        ms = int(round(_frame(s["at"], beat) / fps * 1000))
        mix.append(f"[{ai + j}:a]volume={s.get('gain', 0.5)},adelay={ms}|{ms}[s{j}]")
        labels.append(f"[s{j}]")
    if labels:
        mix.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0,apad,atrim=0:{end / fps:.3f},alimiter=limit=0.95[a]")
        graph += mix

    work = os.path.join(base, "build")
    os.makedirs(work, exist_ok=True)
    gfile = os.path.join(work, os.path.basename(path) + ".graph.txt")
    open(gfile, "w").write(";\n".join(graph))
    out = os.path.join(base, e.get("out", os.path.splitext(os.path.basename(path))[0] + ".mp4"))
    if preview:
        out = "-preview".join(os.path.splitext(out))  # never the full render's name
    args += ["-/filter_complex", gfile, "-map", "[v]"] + (["-map", "[a]", "-c:a", "aac", "-b:a", "192k"] if labels else [])
    args += ["-r", str(fps), "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-movflags", "+faststart", out]
    print(f"{len(clips)} clips, cuts at frames {cuts}, {end / fps:.1f} s")
    subprocess.run(args, check=True)
    print("  ->", os.path.relpath(out))
    return out
