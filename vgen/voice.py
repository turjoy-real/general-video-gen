"""Narration: one WAV per scene, cached. A line is remade only when its text or the voice changed.

Engines:
  kokoro  Kokoro-82M, local and free (pip install kokoro soundfile). Best quality here.
  say     macOS `say`. No install; fine for drafts.
  file    Your own recording: the scene's `audio:` key points at it.
  none    Silent; the scene needs `dur:`.
"""
import json
import os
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
    old = json.load(open(meta_f)) if os.path.exists(meta_f) else {}
    key = f"{cfg['engine']}:{cfg['voice']}:{cfg['speed']}"
    want = {n: f"{key}|{t}" for n, t in lines.items() if t}
    todo = {n: t for n, t in lines.items() if t and (old.get(n) != want[n] or not os.path.exists(f"{out_dir}/{n}.wav"))}

    if todo:
        eng = cfg["engine"]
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
                if not files or n not in files:
                    raise SystemExit(f"scene {n}: voice engine 'file' needs an audio: path")
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", files[n], "-ar", "24000", "-ac", "1", f"{out_dir}/{n}.wav"], check=True)
        elif eng != "none":
            raise SystemExit(f"unknown voice engine {eng}")
    json.dump(want, open(meta_f, "w"), indent=1)
    return {n: f"{out_dir}/{n}.wav" for n in want if os.path.exists(f"{out_dir}/{n}.wav")}


def _plain(text, cfg):
    """`say` has no phoneme markup: use the plain spelling hints instead."""
    for word, hint in (cfg.get("say_as") or {}).items():
        text = text.replace(word, hint)
    return text


def _kokoro(todo, out_dir, cfg):
    py = cfg.get("python") or os.environ.get("VGEN_KOKORO_PYTHON") or sys.executable
    lines = {}
    for n, t in todo.items():
        for word, ipa in (cfg.get("pronounce") or {}).items():
            t = t.replace(word, f"[{word}](/{ipa}/)")   # Kokoro/misaki inline phonemes
        lines[n] = t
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
