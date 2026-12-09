"""Footage: make recordings constant frame rate, then cut a scene's clips to exactly its length."""
import os
import subprocess


def dur_of(f):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], text=True)
    return float(out)


def size_of(f):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                                   "-of", "csv=p=0:s=x", f], text=True).strip()
    w, h = out.split("x")[:2]
    return int(w), int(h)


def cfr(src, cache, fps):
    """Screen recorders (simctl, adb, QuickTime) write variable frame rate. Seeking in VFR drifts, so convert once."""
    out = os.path.join(cache, f"{os.path.splitext(os.path.basename(src))[0]}-{fps}.mp4")
    if not os.path.exists(out) or os.path.getmtime(out) < os.path.getmtime(src):
        os.makedirs(cache, exist_ok=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vf", f"fps={fps}", "-c:v", "libx264", "-crf", "10",
                        "-preset", "fast", "-an", out], check=True)
    return out


def cut(clips, total, w, h, fps, out, resolve, cache, fit="cover"):
    """Join clips into one silent video of exactly `total` seconds at w x h.

    A clip plays `dur` seconds of output starting at `at` in its take, at `speed` (2 = twice as fast;
    0 = freeze the frame at `at`). The last clip stretches to fill the scene, holding its last frame.
    fit: cover (crop to fill) or contain (letterbox)."""
    inp, fc, labs = [], [], ""
    left = total
    for i, c in enumerate(clips):
        dur = max(c["dur"], left) if i == len(clips) - 1 else c["dur"]
        left -= dur
        src = cfr(resolve(c["take"]), cache, fps)
        inp += ["-i", src]
        n = round(dur * fps)
        if c["speed"] == 0:
            f = f"[{i}:v]trim=start={c['at']}:duration={1 / fps:.4f},setpts=PTS-STARTPTS"
        else:
            f = f"[{i}:v]trim=start={c['at']}:duration={dur * c['speed'] + 0.3},setpts=(PTS-STARTPTS)/{c['speed']}"
        f += f",fps={fps},tpad=stop_mode=clone:stop_duration={dur + 1}"
        if fit == "contain":
            f += f",scale={w}:{h}:force_original_aspect_ratio=decrease:flags=lanczos,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2"
        else:
            f += f",scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h}"
        f += f",setsar=1,format=yuv420p,trim=end_frame={n},setpts=PTS-STARTPTS[s{i}]"
        fc.append(f)
        labs += f"[s{i}]"
    fc.append(f"{labs}concat=n={len(clips)}:v=1[o]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inp, "-filter_complex", ";".join(fc), "-map", "[o]", "-r", str(fps),
                    "-c:v", "libx264", "-crf", "14", "-g", str(fps // 2), "-preset", "medium", "-an", out], check=True)


def sheet(video, every, out, across=8):
    """A contact sheet: one frame every `every` seconds, to check a cut at a glance."""
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-vf", f"fps=1/{every},scale=240:-1,tile={across}x6",
                    "-frames:v", "1", out], check=True)
