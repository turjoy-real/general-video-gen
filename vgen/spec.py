"""Load a video spec (YAML) and fill in the defaults.

See docs/spec.md for every key.
"""
import os
import re

import yaml

THEME = {
    "bg": "#F3F4F5",        # step scenes
    "fg": "#111417",
    "muted": "#3E454C",
    "accent": "#FF8540",
    "card_bg": "#111417",   # title cards and the end card
    "card_fg": "#FFFFFF",
    "card_muted": "#C9CED3",
    "frame": "#0E1013",     # the device bezel
    "font": "Inter",
}

VOICE = {"engine": "kokoro", "voice": "af_heart", "lang": "a", "speed": 1.0, "python": None, "pronounce": {}}

SIZES = {"16:9": (1920, 1080), "9:16": (1080, 1920), "1:1": (1080, 1080), "4:5": (1080, 1350)}


def load(path):
    path = os.path.abspath(path)
    with open(path) as f:
        s = yaml.safe_load(f) or {}
    s["_dir"] = os.path.dirname(path)
    s["_slug"] = s.get("slug") or os.path.splitext(os.path.basename(path))[0]
    if s["_slug"] in ("video", "spec"):
        s["_slug"] = os.path.basename(s["_dir"])

    size = s.get("size", "16:9")
    s["width"], s["height"] = SIZES[size] if isinstance(size, str) else tuple(size)
    s["fps"] = int(s.get("fps", 30))
    s["theme"] = {**THEME, **(s.get("theme") or {})}
    s["voice"] = {**VOICE, **(s.get("voice") or {})}
    s.setdefault("kicker", "")
    s.setdefault("title", s["_slug"])
    s.setdefault("music", None)
    s.setdefault("brand", {})
    s.setdefault("device", {})
    s["device"].setdefault("height", 0.89)   # share of the frame height (landscape) the device takes
    s["device"].setdefault("radius", 0.072)  # outer corner radius as a share of the device height
    s["device"].setdefault("bezel", 12)
    s.setdefault("loudness", -14)
    s.setdefault("out", "out")

    scenes = s.get("scenes") or []
    if not scenes:
        raise SystemExit(f"{path}: no scenes")
    seen = {}
    for i, sc in enumerate(scenes):
        # ids name files and page elements, so two alike would overwrite each other (also "A" and "a" on a Mac)
        sc["id"] = str(sc.get("id", f"s{i + 1}"))
        if not re.fullmatch(r"[A-Za-z0-9_-]+", sc["id"]):
            raise SystemExit(f"scene {i + 1}: id '{sc['id']}' may only have letters, digits, - and _")
        first = seen.setdefault(sc["id"].lower(), i + 1)
        if first != i + 1:
            raise SystemExit(f"scenes {first} and {i + 1} both have the id '{sc['id']}'; give each its own")
        sc.setdefault("type", "card" if "clips" not in sc and "image" not in sc else "device")
        if sc["type"] not in ("card", "device", "video", "image", "endcard"):
            raise SystemExit(f"scene {sc['id']}: unknown type {sc['type']}")
        if sc["type"] in ("device", "video") and not sc.get("clips"):
            raise SystemExit(f"scene {sc['id']}: a {sc['type']} scene needs clips")
        sc.setdefault("title", "")
        sc.setdefault("say", "")
        sc.setdefault("caption", sc["say"])
        sc.setdefault("pad", 0.9)
        sc["clips"] = [_clip(c) for c in sc.get("clips", [])]
    s["scenes"] = scenes
    return s


def _clip(c):
    """A clip is {take, at, dur, speed} or the short list form [take, at, dur, speed]."""
    if isinstance(c, (list, tuple)):
        c = dict(zip(("take", "at", "dur", "speed"), c))
    return {"take": c["take"], "at": float(c.get("at", 0)), "dur": float(c.get("dur", 3)), "speed": float(c.get("speed", 1))}


def path(spec, p):
    return p if os.path.isabs(p) else os.path.join(spec["_dir"], p)
