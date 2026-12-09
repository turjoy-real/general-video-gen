"""The soundtrack: narration placed in time, over an optional music bed that loops and ducks under the voice.
Then the finished render is mastered to a loudness target (-14 LUFS suits YouTube and most socials)."""
import json
import subprocess


def mix(total, vo, out, music=None, gain=0.16, loop_cache=None):
    """vo: [(wav, start_s)]. music: a file, looped with 4 s crossfades to cover `total`."""
    ff = ["ffmpeg", "-v", "error", "-y"]
    fc = []
    if music:
        loop = loop_cache or out.replace(".wav", "-music.wav")
        n = int(total // 20) + 2
        ins = sum([["-i", music] for _ in range(n)], [])
        lf, chain = [], "[0:a]"
        for i in range(1, n):
            lf.append(f"{chain}[{i}:a]acrossfade=d=4:c1=tri:c2=tri[x{i}]")
            chain = f"[x{i}]"
        lf.append(f"{chain}atrim=0:{total},asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo[o]")
        subprocess.run(ff + ins + ["-filter_complex", ";".join(lf), "-map", "[o]", loop], check=True)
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
