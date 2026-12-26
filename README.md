# general-video-gen

Make narrated videos from a short YAML file: app tutorials, product explainers, release notes, Shorts and Reels.
You write the scenes and the lines; `vgen` makes the voice, cuts your footage to fit each line,
lays out title cards and device frames, renders with [HyperFrames](https://github.com/heygen-com/hyperframes),
and masters the sound to -14 LUFS with captions alongside.

Everything runs on your machine with free tools. No video editor, no paid voice service.

It also does the rest of a launch kit: beat-cut Reels and teasers with fast transitions (`vgen edit`),
openly licensed music and photos with the credits kept for you (`vgen stock`), a voice sampler
(`vgen voices`), a 3D map flyover in Blender, scripts that play the other users while you record, and a
agent skill so any AI agent (Claude Code, Codex, Gemini CLI, Cursor, Copilot) can run the whole job.

```yaml
title: Add a stop
size: "16:9"
voice: { engine: kokoro, voice: af_heart }
scenes:
  - type: card
    title: Add a stop
    say: Need fuel on the way? Here's how to add a stop.
  - type: device
    title: Tap plus on the map
    say: On the ride map, tap plus, then search for the place.
    clips: [[raw/add-stop.mp4, 2.0, 6, 1.5]]
  - type: endcard
    title: That's it.
    say: That's it.
```

```bash
vgen build add-stop.yaml     # -> out/add-stop.mp4 and out/add-stop.srt
```

## Commands

| Command | What it does |
|---|---|
| `vgen build <spec>` | Voice, cuts, scenes, render, master: `out/<name>.mp4` + `.srt` |
| `vgen script <spec>` | Voice only, and every scene's length: the quick loop for writing |
| `vgen project <spec>` | The HyperFrames project without rendering, to preview or hand-edit |
| `vgen sheet <video> [s]` | Contact sheets, one frame every `s` seconds, 48 to a sheet |
| `vgen edit <edit.yaml>` | A beat-cut edit with transitions ([promo.md](docs/promo.md)) |
| `vgen voices "<line>"` | The line in 15 Kokoro voices, to choose by ear |
| `vgen stock audio\|image "<query>"` | Openly licensed media from Openverse, with credits |

## What it makes

| Scene | What you get |
|---|---|
| `card` | A title card: small kicker, a big title that types in word by word, one line under it |
| `device` | A screen recording in a phone frame, with a step number, title and caption beside it, and an optional push-in on a detail |
| `video` | Any footage full frame, with a lower-third title |
| `image` | A still with a slow push (Ken Burns) and a lower-third title |
| `endcard` | Your logo, a closing line and a link |

Each scene lasts as long as its narration plus a short pause, so the voice sets the pace and the
footage is cut, sped up or held to match. Sizes: 16:9, 9:16, 1:1, 4:5, or any width and height; the
layout turns itself around for vertical video.

## Install

You need Python 3.10+, ffmpeg and Node 18+ (HyperFrames runs through `npx`, with headless Chrome).
Optional: [Maestro](https://maestro.mobile.dev) and Xcode or Android Studio for app recordings,
[Blender](https://www.blender.org) 4+ for 3D shots.

One line, no git needed (installs `vgen`, the examples, the recorders and the agent skill):

```bash
curl -fsSL https://raw.githubusercontent.com/turjoy-real/general-video-gen/main/install.sh | bash
```

Or from a clone:

```bash
git clone https://github.com/turjoy-real/general-video-gen && cd general-video-gen
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[kokoro]"         # the Kokoro voice; drop [kokoro] to use macOS `say` or your own audio
brew install ffmpeg espeak-ng      # or your package manager's
```

Try it with stand-in media:

```bash
examples/hello/make-sample-media.sh
vgen build examples/hello/hello.yaml
vgen build examples/hello/hello-vertical.yaml
```

## The workflow

1. **Write the script first.** One scene per idea, one or two short sentences each. Run
   `vgen script my.yaml`: it makes only the voice and prints every scene's length, in seconds.
   Tune the words until the total feels right. This is the cheap loop.
2. **Record the footage.** For apps, script the taps with [Maestro](https://maestro.mobile.dev) and record while
   it runs (`recorders/`), so a take can be redone identically after a fix. Or bring any footage.
3. **Place the clips.** For each scene, pick the moment in the take: `[take, start, seconds, speed]`.
   Use `vgen sheet raw/take.mp4 1` for a contact sheet with one frame a second.
4. **Build and watch.** `vgen build my.yaml`. Then watch it straight through, with sound, once.
   `vgen project` stops before rendering, so you can scrub it in `npx hyperframes preview`.

[docs/workflow.md](docs/workflow.md) has the full method and what we learned making a 12-part tutorial
series with it.

## Docs

- [Spec reference](docs/spec.md): every key
- [Recording footage](docs/recording.md): iOS simulator, Android, web pages, real phones
- [Voice and sound](docs/voice-and-sound.md): voices, pronunciation, music, loudness, captions
- [Workflow and lessons](docs/workflow.md)
- [Promos, Reels and teasers](docs/promo.md): stock media, beat cuts, transitions, Blender 3D
- [Playing the other users](actors/README.md): scripted users for live, multi-user scenes
- [Example: an app tutorial](examples/app-tutorial/) · [Example: a teaser](examples/reel/teaser.yaml)

## Use it with an AI agent

`skills/video-gen/SKILL.md` teaches an agent the method: plan, script, record, cut, build and check.
It uses the open [Agent Skills](https://agentskills.io) format, so it works in Claude Code, OpenAI Codex,
Gemini CLI, Cursor, GitHub Copilot, OpenCode and any other agent that reads `SKILL.md`.

The installer copies it to `~/.agents/skills` and `~/.claude/skills`, plus `~/.codex`, `~/.gemini`,
`~/.cursor`, `~/.copilot` and other agent folders it finds. To choose the folders yourself:

```bash
VGEN_SKILL_DIRS="$HOME/.codex/skills $PWD/.agents/skills" bash install.sh
```

Agents without skills support read [AGENTS.md](AGENTS.md) (also `GEMINI.md`), which points them at the skill.

Then ask for "a 60-second tutorial on how to add a stop, from the add-stop flow".

## How it works

```
spec.yaml ──► voice/  (one WAV per scene, remade when its text, voice or hints change)
          ──► timing  (lead-in + line + pause, or a fixed dur)
          ──► cfr/    (recordings converted to constant frame rate once)
          ──► project/compositions/*.html  (one HyperFrames composition per scene, GSAP animation)
          ──► project/assets/audio/mix.wav  (voice placed in time, music looped and ducked)
          ──► npx hyperframes render ──► loudness master ──► out/<name>.mp4 + .srt
```

The generated HyperFrames project is plain HTML. Open it, change anything, and render it yourself if
you want something the spec can't express.

## Tests

```bash
python -m unittest discover tests                        # needs ffmpeg; no network, phone or Kokoro
VGEN_TEST_BLENDER=1 python -m unittest discover tests    # also renders a few frames in Blender
```

## License

MIT. The voice model, music and fonts you use have their own licenses: Kokoro-82M is Apache-2.0;
check and credit any music you add.
