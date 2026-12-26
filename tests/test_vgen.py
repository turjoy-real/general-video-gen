"""python -m unittest discover tests      needs ffmpeg; about half a minute
VGEN_TEST_BLENDER=1 also renders with Blender. Nothing here uses the network, a phone or Kokoro."""
import contextlib
import io
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from vgen import audio, build, edit, media, spec, stock, voice  # noqa: E402


def ff(*a):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, a)], check=True)


def frames(f):
    return int(subprocess.check_output(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                                        "stream=nb_read_frames", "-of", "csv=p=0", f], text=True).strip().strip(","))


def rgb(f, at=0.0):
    """Average colour of the frame at `at` seconds."""
    return tuple(subprocess.check_output(["ffmpeg", "-v", "error", *(["-ss", str(at)] if at else []), "-i", f, "-frames:v", "1", "-vf", "scale=1:1:flags=area",
                                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]))


def volume(f, start, dur):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-ss", str(start), "-t", str(dur), "-i", f, "-af", "volumedetect", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    return float(r.split("mean_volume:")[1].split()[0])


class Case(unittest.TestCase):
    def setUp(self):
        self.dir = os.path.realpath(tempfile.mkdtemp(prefix="vgen-test-"))
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        out = contextlib.redirect_stdout(io.StringIO())
        self.out = out.__enter__()
        self.addCleanup(out.__exit__, None, None, None)

    def p(self, *a):
        f = os.path.join(self.dir, *a)
        os.makedirs(os.path.dirname(f), exist_ok=True)
        return f

    def write(self, name, text, run=False):
        with open(self.p(name), "w") as f:
            f.write(text)
        if run:
            os.chmod(self.p(name), 0o755)
        return self.p(name)

    def tone(self, name, dur, freq=440):
        ff("-f", "lavfi", "-i", f"sine=f={freq}:d={dur}", self.p(name))
        return self.p(name)

    def color(self, name, color, dur=1, size="64x64"):
        ff("-f", "lavfi", "-i", f"color={color}:s={size}:r=30:d={dur}", "-pix_fmt", "yuv420p", self.p(name))
        return self.p(name)


class Voice(Case):
    def speak(self, text="Hi Nguyen", **cfg):
        """Speak one line with a stand-in Kokoro. Returns whether it was made again."""
        made = []

        def fake(todo, out, _cfg):
            made.extend(todo)
            for n in todo:
                self.tone(f"v/{n}.wav", 0.2)
        with mock.patch.object(voice, "_kokoro", fake):
            voice.speak({"a": text}, self.p("v"), {**spec.VOICE, **cfg})
        return bool(made)

    def test_line_is_remade_only_when_its_sound_changes(self):
        self.assertTrue(self.speak())
        self.assertFalse(self.speak())
        self.assertFalse(self.speak(pronounce={"Kathmandu": "x"}), "a word that isn't in the line")
        self.assertTrue(self.speak(pronounce={"Nguyen": "x"}))
        self.assertTrue(self.speak(pronounce={"Nguyen": "y"}))
        self.assertTrue(self.speak(lang="b"))
        self.assertTrue(self.speak(lang="b", speed=1.1))
        self.assertFalse(self.speak(lang="b", speed=1.1))

    def test_failed_run_leaves_no_old_line_behind(self):
        self.speak("one")

        def broken(todo, out, cfg):
            self.tone("v/a.wav", 0.2)
            raise SystemExit("Kokoro failed")
        with mock.patch.object(voice, "_kokoro", broken), self.assertRaises(SystemExit):
            voice.speak({"a": "two", "b": "three"}, self.p("v"), dict(spec.VOICE))
        self.assertTrue(self.speak("two"))

    def test_rerecorded_audio_is_picked_up(self):
        cfg, rec = {**spec.VOICE, "engine": "file"}, self.tone("rec.wav", 1)
        go = lambda: media.dur_of(voice.speak({"a": "x"}, self.p("v"), cfg, {"a": rec})["a"])  # noqa: E731
        self.assertAlmostEqual(go(), 1, places=1)
        self.tone("rec.wav", 3)
        os.utime(rec, (1, 1))
        self.assertAlmostEqual(go(), 3, places=1)

    def test_recording_without_text_still_plays(self):
        cfg = {**spec.VOICE, "engine": "file"}
        got = voice.speak({"a": "", "b": ""}, self.p("v"), cfg, {"a": self.tone("rec.wav", 1)})
        self.assertEqual(list(got), ["a"])

    def test_engine_none_is_silent_after_another_engine(self):
        self.speak()
        self.assertEqual(voice.speak({"a": "Hi Nguyen"}, self.p("v"), {**spec.VOICE, "engine": "none"}), {})

    def test_hints_change_whole_words_only(self):
        c = {"pronounce": {"app": "X", "app store": "Y", "C++": "Z", "東京": "T"}}
        self.assertEqual(voice._phonemes("The app's apple, app store, C++ and 東京都.", c),
                         "The [app](/X/)'s apple, [app store](/Y/), [C++](/Z/) and [東京](/T/)都.")
        self.assertEqual(voice._plain("vgen vgens", {"say_as": {"vgen": "vee jen", "jen": "no"}}), "vee jen vgens")


class Footage(Case):
    def test_same_name_in_two_folders_stays_apart(self):
        a = media.cfr(self.color("a/x.mp4", "red"), self.p("cfr"), 30)
        b = media.cfr(self.color("b/x.mp4", "blue"), self.p("cfr"), 30)
        self.assertGreater(rgb(a)[0], 200)
        self.assertGreater(rgb(b)[2], 200)
        pd = self.p("pd", "assets", "img", "_")
        pd = os.path.dirname(os.path.dirname(os.path.dirname(pd)))
        s = {"_dir": self.dir}
        self.assertNotEqual(build._copy_asset(s, "a/x.mp4", pd), build._copy_asset(s, "b/x.mp4", pd))

    def test_replaced_take_is_converted_again_even_if_older(self):
        src = self.color("x.mp4", "red")
        out = media.cfr(src, self.p("cfr"), 30)
        made = os.stat(out).st_ino, os.stat(out).st_ctime_ns
        media.cfr(src, self.p("cfr"), 30)
        self.assertEqual(made, (os.stat(out).st_ino, os.stat(out).st_ctime_ns), "unchanged take was converted twice")
        self.color("x.mp4", "blue")
        os.utime(src, (1, 1))
        self.assertGreater(rgb(media.cfr(src, self.p("cfr"), 30))[2], 200)

    def test_cut_is_exactly_the_scene_length(self):
        self.color("r.mp4", "red", 4)
        self.color("b.mp4", "blue", 4)
        clip = lambda t, d, s=1: {"take": self.p(t), "at": 0, "dur": d, "speed": s}  # noqa: E731
        for clips, total in (([clip("r.mp4", 4), clip("b.mp4", 4)], 5), ([clip("r.mp4", 3), clip("b.mp4", 1)], 2),
                             ([clip("r.mp4", 1), clip("b.mp4", 1, 0)], 6.35)):
            media.cut(clips, total, 64, 64, 30, self.p("o.mp4"), lambda p: p, self.p("cfr"))
            self.assertEqual(frames(self.p("o.mp4")), round(total * 30))
        self.assertGreater(rgb(self.p("o.mp4"), 6)[2], 200)
        self.assertEqual(self.out.getvalue().count("warning"), 1, "only the second case drops a whole clip")

    def test_contact_sheets_cover_the_whole_video(self):
        ff("-f", "lavfi", "-i", "color=red:s=64x64:r=5:d=60", "-f", "lavfi", "-i", "color=blue:s=64x64:r=5:d=40",
           "-filter_complex", "concat=n=2:v=1", self.p("100%.mp4"))
        pages = media.sheet(self.p("100%.mp4"), 1, self.p("s-sheet.jpg"))
        self.assertEqual([os.path.basename(x) for x in pages], ["s-sheet.jpg", "s-sheet-2.jpg", "s-sheet-3.jpg"])
        self.assertGreater(rgb(pages[0])[0], 200)
        self.assertGreater(rgb(pages[1])[2], 100)
        self.assertEqual(len(media.sheet(self.p("100%.mp4"), 4, self.p("s-sheet.jpg"))), 1)
        self.assertFalse(os.path.exists(pages[1]), "an old page was left behind")


class Sound(Case):
    def test_short_music_covers_the_whole_video(self):
        for length, total in ((10, 60), (1.5, 45), (30, 12)):
            audio.mix(total, [], self.p("mix.wav"), self.tone("m.wav", length))
            self.assertAlmostEqual(media.dur_of(self.p("mix.wav")), total, places=1)
            self.assertGreater(volume(self.p("mix.wav"), total - 4, 1), -45, f"{length} s of music over {total} s")

    def test_music_plays_under_the_voice(self):
        audio.mix(20, [(self.tone("v.wav", 2, 880), 1.0)], self.p("mix.wav"), self.tone("m.wav", 5))
        self.assertGreater(volume(self.p("mix.wav"), 1.5, 1), volume(self.p("mix.wav"), 12, 1))


class Spec(Case):
    def load(self, scenes):
        return [s["id"] for s in spec.load(self.write("v.yaml", yaml.safe_dump({"scenes": scenes})))["scenes"]]

    def test_ids_must_differ(self):
        self.assertEqual(self.load([{"say": "a"}, {"id": 7, "say": "b"}]), ["s1", "7"])
        for bad in ([{"id": "a"}, {"id": "a"}], [{"id": "Intro"}, {"id": "intro"}], [{"id": "s2"}, {}], [{"id": "a/b"}]):
            with self.assertRaises(SystemExit):
                self.load(bad)


class Edit(Case):
    def edit(self, preview, **e):
        self.color("a.mp4", "red", 2)
        self.color("b.mp4", "blue", 2)
        e = {"end": 40, "clips": [{"src": "a.mp4"}, {"at": 20, "trans": "fade", "src": "b.mp4"}], **e}
        return edit.build(self.write("e.yaml", yaml.safe_dump(e)), preview)

    def test_previews_have_even_sizes(self):
        out = self.edit(True, size=[1080, 1350])
        self.assertEqual((media.size_of(out), frames(out)), ((540, 674), 40))

    def test_preview_never_replaces_the_full_render(self):
        full, small = self.edit(False, size=[160, 240], out="o.mov"), self.edit(True, size=[160, 240], out="o.mov")
        self.assertNotEqual(full, small)
        self.assertEqual((media.size_of(full), media.size_of(small)), ((160, 240), (80, 120)))


class Stock(Case):
    def test_same_title_keeps_both_files_and_credits(self):
        found = [{"url": f"http://e/{i}.jpg", "title": "Sunset", "id": f"{i}abc-def", "license": "by", "creator": i,
                  "foreign_landing_url": f"http://e/{i}"} for i in "123"]

        def get(url):
            if "3" in url:
                raise OSError("gone")
            return url.encode()
        with mock.patch.object(stock, "search", lambda *a: found), mock.patch.object(stock, "_get", get):
            for _ in range(2):  # the same search again adds nothing
                got = stock.fetch("image", "q", out=self.p("stock"))
        self.assertEqual(len(set(got)), 2)
        self.assertEqual(len(os.listdir(self.p("stock", "image"))), 2)
        with open(self.p("stock", "CREDITS.md")) as f:
            lines = f.read().splitlines()
        self.assertEqual(len(lines), 2)
        for f, line in zip(got, lines):
            self.assertIn(os.path.basename(f), line)


class Scripts(Case):
    def run_with(self, stubs, *cmd, **env):
        """Run a script with stand-ins for the programs it calls. They append to $LOG."""
        for name, body in stubs.items():
            self.write(f"bin/{name}", f"#!/bin/bash\n{body}\n", run=True)
        return subprocess.run(["/bin/bash", *cmd], capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL,
                              env={"HOME": self.dir, "LOG": self.p("log"), "PATH": f"{self.dir}/bin:{os.environ['PATH']}", **env})

    # Python, because bash can't trap an INT that was ignored when it started, as it is for a script's
    # background jobs. simctl sets its own handler, as this does.
    IOS = {"xcrun": f'''[ "$2" = io ] || exit 0; exec "{sys.executable}" - "${{@: -1}}" <<'EOF'
import os, signal, sys, time
def stop(*_):
    open(os.environ["LOG"], "a").write("stopped\\n"); open(sys.argv[1], "w").write("x"); sys.exit()
signal.signal(signal.SIGINT, stop)
time.sleep(20)
EOF''', "maestro": 'echo "maestro $*" >> $LOG; exit ${RC:-0}'}

    def test_ios_recorder_with_default_settings(self):
        r = self.run_with(self.IOS, f"{ROOT}/recorders/ios-sim-take.sh", "flow.yaml", self.p("raw/t.mp4"), RC="3")
        log = open(self.p("log")).read()
        self.assertEqual(r.returncode, 3, r.stderr)
        self.assertIn("maestro test -e APP_ID= flow.yaml", log)
        self.assertEqual(log.count("stopped"), 1)
        self.assertTrue(os.path.exists(self.p("raw/t.mp4")))

    def test_ios_recorder_names_the_chosen_simulator(self):
        self.run_with(self.IOS, f"{ROOT}/recorders/ios-sim-take.sh", "flow.yaml", SIM="My Phone")
        self.assertIn("maestro --device My Phone test", open(self.p("log")).read())

    def test_interrupted_ios_recorder_stops_recording(self):
        stubs = {**self.IOS, "maestro": "kill -TERM $PPID; sleep 0.3"}
        self.run_with(stubs, f"{ROOT}/recorders/ios-sim-take.sh", "flow.yaml", self.p("raw/t.mp4"))
        for _ in range(30):
            if os.path.exists(self.p("log")):
                break
            subprocess.run(["sleep", "0.1"])
        self.assertIn("stopped", open(self.p("log")).read())

    def test_installed_skill_says_where_its_files_are(self):
        tar = self.p("src.tgz")
        subprocess.run(["tar", "-czf", tar, "-C", os.path.dirname(ROOT), *[f"{os.path.basename(ROOT)}/{d}" for d in
                        ("skills", "docs", "recorders", "actors", "blender", "examples/reel")]], check=True)
        # the archive must unpack to general-video-gen-<ref>, as GitHub's does
        py = (f'case "$1" in -m) mkdir -p "$3/bin"; printf "#!/bin/bash\\n" > "$3/bin/pip"; cp "$3/bin/pip" "$3/bin/python"; '
              f'chmod +x "$3/bin/"*;; -c) exit 0;; *) exec "{sys.executable}" "$@";; esac')
        unpack = (f'd=$(mktemp -d); /usr/bin/tar -xz -C "$d" -f {tar}; mv "$d"/* "$d/general-video-gen-main"; '
                  f'/usr/bin/tar -cz -C "$d" general-video-gen-main')
        home = self.p("my tools", "_")[:-2]
        r = self.run_with({"curl": unpack, "python3.13": py, "node": ":"}, f"{ROOT}/install.sh", VGEN_KOKORO="0", VGEN_HOME=home,
                          VGEN_SKILL_DIRS=self.p("skills"))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        text = open(self.p("skills", "video-gen", "SKILL.md")).read()
        self.assertIn(f"`{home}/src`", text)
        for f in ("docs/spec.md", "recorders/ios-sim-take.sh", "blender/terrain_flyover.py", "actors/actors.mjs"):
            self.assertIn(f, text)
            self.assertTrue(os.path.exists(f"{home}/src/{f}"), f)

    def test_scripts_are_executable(self):
        for f in os.listdir(f"{ROOT}/recorders"):
            self.assertTrue(os.stat(f"{ROOT}/recorders/{f}").st_mode & stat.S_IXUSR, f)


@unittest.skipUnless(os.environ.get("VGEN_TEST_BLENDER"), "set VGEN_TEST_BLENDER=1")
class Blender(Case):
    def test_very_short_flyover(self):
        exe = shutil.which("blender") or "/Applications/Blender.app/Contents/MacOS/Blender"
        for seconds, n in ((0.03, 1), (0.1, 3)):
            cfg = self.write("c.json", f'{{"size": [160, 90], "seconds": {seconds}, "samples": 1}}')
            subprocess.run([exe, "-b", "--python-exit-code", "1", "--python", f"{ROOT}/blender/terrain_flyover.py", "--",
                            self.p(f"f{n}", "_")[:-2], cfg], check=True, capture_output=True)
            self.assertEqual(len(os.listdir(self.p(f"f{n}"))), n)


if __name__ == "__main__":
    unittest.main()
