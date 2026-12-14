"""Hear many Kokoro voices say the same line, to pick one by ear.

  vgen voices "Tap Plan, give it a name, and add your first stop."
writes voices/<voice>.wav and voices/all.wav (every voice in turn, with its name in voices/order.txt).
"""
import json
import os
import subprocess
import sys

VOICES = {
    "a": ["af_heart", "af_bella", "af_nicole", "af_sarah", "af_sky", "am_michael", "am_fenrir", "am_puck", "am_adam", "am_echo"],
    "b": ["bf_emma", "bf_isabella", "bm_george", "bm_fable", "bm_lewis"],
}

CODE = '''import json, sys, numpy as np, soundfile as sf
from kokoro import KPipeline
job = json.load(open(sys.argv[1])); gap = np.zeros(int(24000 * 0.8)); allv, names = [], []
for lang, vs in job["voices"].items():
    p = KPipeline(lang_code=lang, repo_id="hexgrad/Kokoro-82M")
    for v in vs:
        try:
            a = np.concatenate([np.asarray(r.audio) for r in p(job["text"], voice=v, speed=job["speed"])])
        except Exception as e:
            print("  skip", v, e); continue
        sf.write(f"{job['out']}/{v}.wav", a, 24000); allv += [a, gap]; names.append(v); print("  ", v)
sf.write(f"{job['out']}/all.wav", np.concatenate(allv), 24000)
open(f"{job['out']}/order.txt", "w").write("\\n".join(names) + "\\n")
'''


def sample(text, out="voices", speed=1.0, voices=None, python=None):
    os.makedirs(out, exist_ok=True)
    job = os.path.join(out, "_job.json")
    json.dump({"text": text, "out": out, "speed": speed, "voices": voices or VOICES}, open(job, "w"))
    py = python or os.environ.get("VGEN_KOKORO_PYTHON") or sys.executable
    try:
        subprocess.run([py, "-c", CODE, job], check=True)
    finally:
        os.remove(job)
    print(f"{out}/all.wav  (order in {out}/order.txt)")
