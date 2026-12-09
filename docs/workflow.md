# Workflow and lessons

This is the method behind a 12-part app tutorial series (about 12 minutes in all) made by one person
with an AI coding agent, on a laptop, with no video editor. It works the same for any narrated video.

## 1. Plan the series before any footage

Write a one-page plan: one video per task the viewer wants to do, in the order they'd meet them
(set up → first use → the core feature → sharing → safety). For each: a title, the steps, and a
target length. Tutorials of 40–90 seconds get watched to the end; split anything longer.

Agree the plan before recording. Changing a script costs seconds; changing footage costs a re-take.

## 2. Script and time the voice

Write each video's spec with only `card` scenes and the narration, then `vgen script`. You now know
every scene's length to the tenth of a second, before recording anything. Rewrite lines that run long.

## 3. Prepare the app and its data

- A build just for filming: no debug banners, a plain icon, the production look.
- A seeded backend with a believable cast: made-up names and photos you are allowed to use.
  Real-looking data is most of what makes a tutorial look finished.
- Scripts that play the other users (accept a request, send a message, move on the map).

## 4. Record with scripted flows

One Maestro flow per take, short holds where the viewer reads, stable IDs for every tap
([recording.md](recording.md)). Record a take, look at its contact sheet (`vgen sheet`), and re-record
until the screen shows exactly what the line says.

## 5. Cut by numbers

For each scene, read the moment off the contact sheet and write the clip:
`[take, start, seconds, speed]`. Speed up the boring parts (typing, loading) with `speed: 2`, freeze a
result with `speed: 0`, and push in (`zoom`) when the thing that matters is small.

## 6. Build, then watch like a viewer

`vgen build`, then watch the whole video with sound, once, without stopping. Note anything that
makes you squint. Then check:

- Does the screen show what the voice says, at the moment it says it?
- Any test words, placeholder data, wrong names, or a clock that jumps between scenes?
- Are names and numbers spoken right?
- Does the end card's line match the voice?

## 7. Publish

`out/<name>.mp4` (1080p, AAC, -14 LUFS, faststart) and `out/<name>.srt`. Write the description with
the steps as a list and the music credit.

## Lessons

- **The voice sets the timing, the footage follows.** Cutting picture to a fixed narration is far easier
  than the other way round, and it keeps every scene tight.
- **Scripted footage beats hand-recorded.** After an app change, re-running ten flows is minutes;
  re-recording by hand is an afternoon and never matches.
- **Convert recordings to constant frame rate before cutting.** Simulator and phone recordings are
  variable frame rate; cuts drift without it.
- **Hold, don't cut to black.** When footage runs short, hold the last frame. When a scene starts, keep
  the device in place between consecutive device scenes; only the text changes.
- **Live clocks.** A frozen status-bar time is clean, but wrong next to timestamped content. Choose per take.
- **Montages for "you can also…".** When a step says "this works in five places", show a two-second clip
  of each place rather than describing it.
- **Spell numbers for the voice, digits for the eye.** `say` and `caption` exist for this.
- **Keep the plan, specs and flows in git.** The whole series can be rebuilt after an app redesign.
- **One heavy job at a time.** Renders and app builds both want all the memory on a laptop.
