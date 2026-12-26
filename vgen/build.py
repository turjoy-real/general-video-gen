"""Spec -> narration -> cut footage -> HyperFrames project -> render -> master -> captions."""
import json
import os
import shutil
import subprocess

from . import audio, media, scenes, voice
from .spec import path

HYPERFRAMES = os.environ.get("VGEN_HYPERFRAMES", "hyperframes@0.9.70")
END_MIN = 4.0


def build(spec, audio_only=False):
    W, H, fps, th = spec["width"], spec["height"], spec["fps"], spec["theme"]
    work = os.path.join(spec["_dir"], "build", spec["_slug"])
    pd = os.path.join(work, "project")
    for d in ("compositions", "assets/audio", "assets/video", "assets/img", "renders"):
        os.makedirs(os.path.join(pd, d), exist_ok=True)
    _project_files(pd, spec["_slug"])

    logo = _copy_asset(spec, spec["brand"].get("logo"), pd)
    cta = spec["brand"].get("cta", "")

    # 1. Narration
    lines = {sc["id"]: sc["say"] for sc in spec["scenes"]}
    files = {sc["id"]: path(spec, sc["audio"]) for sc in spec["scenes"] if sc.get("audio")}
    wavs = voice.speak(lines, os.path.join(work, "voice"), spec["voice"], files)

    # 2. Timing: each scene lasts lead-in + its line + a pause, unless `dur` says otherwise
    t, placed, vo, srt, rows, step = 0.0, [], [], [], [], 0
    for i, sc in enumerate(spec["scenes"]):
        kind = sc["type"]
        lead = 0.6 if kind in ("card", "endcard") else 0.35
        d_vo = media.dur_of(wavs[sc["id"]]) if sc["id"] in wavs else 0.0
        dur = float(sc.get("dur") or round(lead + d_vo + sc["pad"], 2))
        if kind == "endcard":
            dur = max(dur, END_MIN)
        if not d_vo and not sc.get("dur"):
            raise SystemExit(f"scene {sc['id']}: no narration, so give it a dur")
        if d_vo > dur - lead:
            print(f"  warning: scene {sc['id']} is {dur:.1f} s but its line needs {lead + d_vo:.1f} s")

        if not audio_only:
            if kind == "device":
                step += 1
                rec = media.size_of(path(spec, sc["clips"][0]["take"]))
                box = scenes.device_box(W, H, *rec, spec["device"])
                media.cut(sc["clips"], dur, box["SW"], box["SH"], fps, f"{pd}/assets/video/{sc['id']}.mp4",
                          lambda p: path(spec, p), os.path.join(work, "cfr"))
                prev = spec["scenes"][i - 1]["type"] if i else None
                comp = scenes.device(sc, dur, W, H, th, step, box, enter=prev != "device")
            elif kind == "video":
                media.cut(sc["clips"], dur, W, H, fps, f"{pd}/assets/video/{sc['id']}.mp4",
                          lambda p: path(spec, p), os.path.join(work, "cfr"), fit=sc.get("fit", "cover"))
                comp = scenes.video(sc, dur, W, H, th)
            elif kind == "image":
                comp = scenes.image(sc, dur, W, H, th, _copy_asset(spec, sc["image"], pd))
            elif kind == "endcard":
                comp = scenes.endcard(sc, dur, W, H, th, logo, sc.get("cta", cta))
            else:
                comp = scenes.card(sc, dur, W, H, th, sc.get("kicker", spec["kicker"]), logo if sc.get("logo", i == 0) else None)
            open(f"{pd}/compositions/{sc['id']}.html", "w").write(comp)

        placed.append((sc["id"], t, dur))
        if sc["id"] in wavs:
            vo.append((wavs[sc["id"]], t + lead))
            if sc["caption"] or sc["say"]:
                srt.append((t + lead, t + lead + d_vo, sc["caption"] or sc["say"]))
        rows.append(f"| {i + 1} | {sc['id']} | {kind} | {sc['title']} | {sc['say']} | {dur:.1f} s |")
        t += dur

    total = round(t, 3)
    _script_md(spec, rows, total, os.path.join(work, "script.md"))
    _srt(srt, os.path.join(work, "captions.srt"))
    if audio_only:
        print(f"{spec['_slug']}: {total:.1f} s (narration only; see {os.path.relpath(work)}/script.md)")
        return None

    # 3. Soundtrack and the project's entry page
    music = path(spec, spec["music"]["file"]) if spec.get("music") else None
    has_audio = bool(vo or music)
    if has_audio:
        audio.mix(total, vo, f"{pd}/assets/audio/mix.wav", music, (spec.get("music") or {}).get("gain", 0.16),
                  loop_cache=os.path.join(work, "music-loop.wav"))
    open(f"{pd}/index.html", "w").write(scenes.index(placed, total, W, H, th["card_bg"], spec["title"], has_audio))
    print(f"{spec['_slug']}: {len(placed)} scenes, {total:.1f} s")
    return pd


def render(spec, pd, check=True):
    """Render with the HyperFrames CLI, master the loudness, and copy the video and captions to `out`."""
    work = os.path.dirname(pd)
    if check:
        subprocess.run(["npx", "--yes", HYPERFRAMES, "check"], cwd=pd, stdin=subprocess.DEVNULL)
    raw = os.path.join(pd, "renders", "raw.mp4")
    subprocess.run(["npx", "--yes", HYPERFRAMES, "render", "-q", "delivery", "-o", "renders/raw.mp4"], cwd=pd,
                   stdin=subprocess.DEVNULL, check=True)
    out_dir = path(spec, spec["out"])
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, f"{spec['_slug']}.mp4")
    if _has_audio(raw):
        audio.master(raw, out, spec["loudness"])
        print(f"  loudness {audio.loudness(out)} LUFS")
    else:
        shutil.copy(raw, out)
    shutil.copy(os.path.join(work, "captions.srt"), out[:-4] + ".srt")
    print(f"  -> {os.path.relpath(out)}")
    return out


def _has_audio(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", f],
                       capture_output=True, text=True)
    return bool(r.stdout.strip())


def _project_files(pd, slug):
    json.dump({"$schema": "https://hyperframes.heygen.com/schema/hyperframes.json",
               "registry": "https://raw.githubusercontent.com/heygen-com/hyperframes/main/registry",
               "paths": {"blocks": "compositions", "components": "compositions/components", "assets": "assets"},
               "media": {"autoProxy": True}}, open(f"{pd}/hyperframes.json", "w"), indent=2)
    json.dump({"name": f"vgen-{slug}", "private": True, "type": "module",
               "scripts": {"dev": f"npx --yes {HYPERFRAMES} preview", "check": f"npx --yes {HYPERFRAMES} check",
                           "render": f"npx --yes {HYPERFRAMES} render"}}, open(f"{pd}/package.json", "w"), indent=2)
    json.dump({"id": f"vgen-{slug}", "name": f"vgen-{slug}"}, open(f"{pd}/meta.json", "w"), indent=2)


def _copy_asset(spec, p, pd):
    if not p:
        return None
    src = path(spec, p)
    if not os.path.exists(src):
        raise SystemExit(f"missing asset {src}")
    name = "".join(media.keyed(src))
    shutil.copy(src, f"{pd}/assets/img/{name}")
    return f"assets/img/{name}"


def _script_md(spec, rows, total, out):
    v = spec["voice"]
    md = [f"# {spec['title']}\n", f"Narration: {v['engine']} {v['voice'] if v['engine'] == 'kokoro' else ''}\n",
          "| # | Scene | Type | On screen | Narration | Length |", "|---|---|---|---|---|---|", *rows, f"\nTotal: {total:.1f} s.\n"]
    open(out, "w").write("\n".join(md))


def _srt(items, out):
    def ts(t):
        ms = int(round(t * 1000))
        h, ms = divmod(ms, 3600000)
        m, ms = divmod(ms, 60000)
        s, ms = divmod(ms, 1000)
        return f"{h:02}:{m:02}:{s:02},{ms:03}"
    open(out, "w").write("\n".join(f"{i + 1}\n{ts(a)} --> {ts(b)}\n{x}\n" for i, (a, b, x) in enumerate(items)))
