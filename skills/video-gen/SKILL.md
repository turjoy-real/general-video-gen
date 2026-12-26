---
name: video-gen
description: Make narrated videos with general-video-gen (vgen) - app tutorials, explainers, release videos, Shorts and Reels, beat-cut teasers and 3D map shots. Use when the user asks to plan, script, record, cut, voice, render or fix a video, or to turn an app flow into a how-to video.
---

# Making videos with vgen

You drive the whole job: plan, script, record, cut, build, check. The user decides the plan and watches
the result; everything between is yours.

**Where the files are:** `docs/`, `recorders/`, `actors/`, `blender/` and `examples/` below are inside
`~/.local/share/general-video-gen/src`, not in the user's project. Put that folder in front of every such
path, to read or to run. If you are working in a clone of the repo, they are at its root instead.

The docs hold the details:
`docs/spec.md` (every key), `docs/recording.md`, `docs/voice-and-sound.md`, `docs/workflow.md`,
`docs/promo.md`.

## 1. Plan first, and get it agreed

Before any footage, write a short plan: one video per task the viewer wants to do, each with a
title, its steps, a target length (how-tos 40-90 s; Shorts/Reels under 30 s), the size (16:9, 9:16)
and the voice. Show it and wait for a yes. Changing a plan costs nothing; re-recording costs a lot.

If the voice is not chosen: `vgen voices "<a real line from the script>"` and let the user listen to
`voices/all.wav` (order in `voices/order.txt`).

## 2. Script and time the voice

Write the spec with `card` scenes only and the narration, then `vgen script <spec>`. Tune lines until
each scene is under about 12 s and the total hits the target. Rules for lines:
- One idea per scene, the viewer's actions in order, the app's own button names.
- Names the voice gets wrong go in `voice.pronounce` (IPA). Numbers: words in `say`, digits in `caption`.

## 3. Footage

- **Apps:** one Maestro flow per take; run it with `recorders/ios-sim-take.sh` or
  `recorders/android-take.sh`. Add holds where the viewer reads. Use `CLOCK=real` when the screen shows
  message times. Move the simulator's GPS with `recorders/sim-gps.sh`; play the other users with
  `actors/actors.mjs` (their messages, joins and positions, through the app's API, test backend only).
- **Web:** `recorders/browser-take.sh`, or a Playwright script.
- **Stock:** `vgen stock image|audio "<query>" --license cc0,by`; credits land in `stock/CREDITS.md`.
- **3D:** `blender -b --python blender/terrain_flyover.py -- out/frames cfg.json` (check one frame with
  `STILL=60` first).

Data on screen must look real: made-up names, real-looking photos, no "test", "E2E", "staging",
"lorem" or debug banners anywhere in frame. Never film real users' data.

## 4. Cut

Run `vgen sheet raw/<take>.mp4 1`, read the moments off the sheet, and write each scene's clips as
`[take, start, seconds, speed]`. Speed up typing and loading (`speed: 2`), freeze results (`0`),
`zoom` when the detail is small. For a teaser or Reel with music, use `vgen edit` (cuts on beats,
transitions) instead of narration.

## 5. Build and check, before saying it's done

`vgen build <spec>`. Then look, don't assume:
- `vgen sheet out/<name>.mp4 1` and read every sheet it prints (48 s each): every scene shows what its line says; no test
  words, wrong names, black frames, or a status-bar clock jumping between scenes.
- Loudness is printed (-14 LUFS target).
- Say plainly what you could not check, above all that nobody has listened to the audio yet.

Report: file paths, each video's length, and anything left that the user should watch for.

## Don'ts

- Don't ship music you can't credit; CC BY credits go in the description.
- Don't record against production or real accounts.
- Don't hand-edit files in `build/`: change the spec and rebuild.
