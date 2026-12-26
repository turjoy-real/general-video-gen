"""Narration: one WAV per scene, cached. A line is remade only when something that changes its sound did:
the text, the voice settings, a pronunciation in it, or the recording it comes from.

Engines:
  kokoro  Kokoro-82M, local and free (pip install kokoro soundfile). Best quality here.
  say     macOS `say`. No install; fine for drafts.
  file    Your own recording: the scene's `audio:` key points at it.
  none    Silent; the scene needs `dur:`.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

KOKORO = '''import json, sys, numpy as np, soundfile as sf
from kokoro import KPipeline
job = json.load(open(sys.argv[1]))
p = KPipeline(lang_code=job["lang"], repo_id="hexgrad/Kokoro-82M")
for name, text in job["lines"].items():
    a = np.concatenate([np.asarray(r.audio) for r in p(text, voice=job["voice"], speed=job["speed"])])
    ix = np.where(np.abs(a) > 0.01)[0]
    a = a[max(ix[0] - 480, 0):ix[-1] + 1200]   # trim silence, keep a breath at each end
    sf.write(f"{job['out']}/{name}.wav", a, 24000)
    print(f"  voice {name}: {len(a) / 24000:.2f} s")
'''


def speak(lines, out_dir, cfg, files=None):
    """lines: {name: text}. files: {name: path} for the `file` engine. Returns {name: wav path}."""
    os.makedirs(out_dir, exist_ok=True)
    meta_f = os.path.join(out_dir, "lines.json")
    old = {}
    if os.path.exists(meta_f):
        with open(meta_f) as f:
            old = json.load(f)
    eng = cfg["engine"]
    if eng not in ("kokoro", "say", "file", "none"):
        raise SystemExit(f"unknown voice engine {eng}")
    if eng == "none":
        return {}
    if eng == "file":  # a recording counts even when the scene has no text
        lines = {n: t for n, t in lines.items() if t or n in (files or {})}
        for n in lines:
            if n not in (files or {}):
                raise SystemExit(f"scene {n}: voice engine 'file' needs an audio: path")
            if not os.path.exists(files[n]):
                raise SystemExit(f"scene {n}: missing audio {files[n]}")
    want = {n: _key(n, t, cfg, files) for n, t in lines.items() if t or eng == "file"}
    todo = {n: lines[n] for n in want if old.get(n) != want[n] or not os.path.exists(f"{out_dir}/{n}.wav")}

    if todo:
        for n in todo:  # if this run fails half way, no line may pass for an older one
            if os.path.exists(f"{out_dir}/{n}.wav"):
                os.remove(f"{out_dir}/{n}.wav")
        if eng == "kokoro":
            _kokoro(todo, out_dir, cfg)
        elif eng == "say":
            for n, t in todo.items():
                aiff = f"{out_dir}/{n}.aiff"
                subprocess.run(["say", "-o", aiff, *(["-v", cfg["voice"]] if cfg["voice"] and cfg["voice"] != "af_heart" else []), _plain(t, cfg)], check=True)
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", aiff, "-ar", "24000", "-ac", "1", f"{out_dir}/{n}.wav"], check=True)
                os.remove(aiff)
        elif eng == "file":
            for n in todo:
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", files[n], "-ar", "24000", "-ac", "1", f"{out_dir}/{n}.wav"], check=True)
    with open(meta_f, "w") as f:
        json.dump(want, f, indent=1)
    return {n: f"{out_dir}/{n}.wav" for n in want if os.path.exists(f"{out_dir}/{n}.wav")}


def _key(name, text, cfg, files):
    """Everything that decides how a line sounds, as one string."""
    eng = cfg["engine"]
    if eng == "file":
        with open(files[name], "rb") as f:
            return f"file|{hashlib.sha256(f.read()).hexdigest()}"
    if eng == "say":
        return f"say:{cfg['voice']}|{_plain(text, cfg)}"
    return f"kokoro:{cfg['lang']}:{cfg['voice']}:{cfg['speed']}|{_phonemes(text, cfg)}"


def _swap(text, words, new):
    """Replace whole words only, so a hint for "app" leaves "apple" alone. One pass, longest first, so
    one replacement is never changed by the next. Chinese and Japanese have no spaces: match anywhere."""
    if not words:
        return text
    def pattern(w):
        w = str(w)
        return re.escape(w) if any(ord(c) >= 0x2E80 for c in w) else rf"(?<!\w){re.escape(w)}(?!\w)"
    by_word = {str(w): v for w, v in words.items()}
    rx = "|".join(pattern(w) for w in sorted(by_word, key=len, reverse=True))
    return re.sub(rx, lambda m: new(m[0], by_word[m[0]]), text)


def _plain(text, cfg):
    """`say` has no phoneme markup: use the plain spelling hints instead."""
    return _swap(text, cfg.get("say_as"), lambda word, hint: str(hint))


def _phonemes(text, cfg):
    return _swap(text, cfg.get("pronounce"), lambda word, ipa: f"[{word}](/{ipa}/)")  # Kokoro/misaki inline phonemes


def _kokoro(todo, out_dir, cfg):
    py = cfg.get("python") or os.environ.get("VGEN_KOKORO_PYTHON") or sys.executable
    lines = {n: _phonemes(t, cfg) for n, t in todo.items()}
    job = os.path.join(out_dir, "_job.json")
    json.dump({"lang": cfg["lang"], "voice": cfg["voice"], "speed": cfg["speed"], "out": out_dir, "lines": lines}, open(job, "w"))
    try:
        subprocess.run([py, "-c", KOKORO, job], check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        raise SystemExit("Kokoro failed. Install it (pip install kokoro soundfile, plus espeak-ng) "
                         "or set voice.python to a Python that has it, or use voice.engine: say")
    finally:
        os.remove(job)


def have(engine):
    return {"say": shutil.which("say") is not None}.get(engine, True)
