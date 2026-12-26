"""The soundtrack: narration placed in time, over an optional music bed that loops and ducks under the voice.
Then the finished render is mastered to a loudness target (-14 LUFS suits YouTube and most socials)."""
import json
import os
import subprocess

from .media import dur_of


def mix(total, vo, out, music=None, gain=0.16, loop_cache=None):
    """vo: [(wav, start_s)]. music: a file, looped with crossfades to cover `total`."""
    ff = ["ffmpeg", "-v", "error", "-y"]
    fc = []
    if music:
        loop = loop_cache or out.replace(".wav", "-music.wav")
        _loop(music, total, loop)
        ff += ["-i", loop]
        fc.append(f"[0:a]volume={gain},afade=t=in:d=1.0,afade=t=out:st={max(total - 2.0, 0)}:d=2.0[m]")
    else:
        ff += ["-f", "lavfi", "-t", str(total), "-i", "anullsrc=r=48000:cl=stereo"]
        fc.append("[0:a]anull[m]")

    if not vo:
        fc.append("[m]anull[o]")
    else:
        labs = ""
        for i, (f, t) in enumerate(vo):
            ff += ["-i", f]
            ms = int(t * 1000)
            fc.append(f"[{i + 1}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={ms}|{ms}[v{i}]")
            labs += f"[v{i}]"
        fc.append(f"{labs}amix=inputs={len(vo)}:normalize=0,apad=whole_dur={total}[voice]")
        fc.append("[voice]asplit=2[vk][vm]")
        fc.append("[m][vk]sidechaincompress=threshold=0.015:ratio=5:attack=60:release=600[md]")  # duck the music
        fc.append("[vm][md]amix=inputs=2:normalize=0[o]")
    subprocess.run(ff + ["-filter_complex", ";".join(fc), "-map", "[o]", "-t", str(total), out], check=True)


def _loop(music, total, out):
    """Write `music` to `out`, joined to itself until it lasts `total` seconds. Each pass crossfades the
    result with itself, so even a very short loop needs only a few passes."""
    tmp = out + ".part.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", music, "-vn", "-t", str(total), "-ar", "48000", "-ac", "2", out], check=True)
    length = dur_of(out)
    if length < 0.5:
        raise SystemExit(f"{music}: {length:.2f} s is too short to loop as music")
    fade = min(4.0, length / 4)
    while length < total - 0.001:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out, "-i", out, "-filter_complex",
                        f"[0:a][1:a]acrossfade=d={fade:.4f}:c1=tri:c2=tri,atrim=0:{total}[o]", "-map", "[o]", tmp], check=True)
        os.replace(tmp, out)
        length = min(2 * length - fade, total)


def master(src, out, lufs=-14):
    """Two-pass loudnorm with a slight 2 kHz dip (TTS can be harsh there) and a limiter."""
    ch = f"equalizer=f=2000:t=q:w=1:g=-2,loudnorm=I={lufs}:TP=-2.5:LRA=7"
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", src, "-af", f"{ch}:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    j = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
    af = (f"{ch}:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
          f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,aresample=48000,alimiter=limit=0.75:level=false")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-c:v", "copy", "-af", af, "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", out], check=True)


def loudness(f):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", f, "-af", "ebur128=framelog=quiet", "-f", "null", "-"],
                       capture_output=True, text=True)
    for line in r.stderr.splitlines()[::-1]:
        if line.strip().startswith("I:"):
            return line.split()[1]
    return "?"
