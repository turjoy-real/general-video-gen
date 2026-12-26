# Promos, Reels and teasers

Tutorials are paced by the voice. Promos are paced by the music. vgen has tools for both, and they mix:
a narrated `vgen build` video can use stock photos, 3D shots and app clips as scenes, and a `vgen edit`
teaser can use the same footage cut on beats.

## Find media with credits: `vgen stock`

```bash
vgen stock audio "upbeat acoustic" --license cc0,by -n 5
vgen stock image "city street night" --license cc0 -n 8
```

Searches [Openverse](https://openverse.org) (openly licensed media from Flickr, Wikimedia, Freesound,
Jamendo and more), downloads to `stock/audio/` or `stock/image/`, and appends a credit line per file to
`stock/CREDITS.md`. File names end in the Openverse id, so two
photos called "Sunset" stay apart. CC0 needs no credit; CC BY does, in the description. Listen before you use: search
ranks by words, not by mood.

Other free sources worth a look by hand: [Pixabay](https://pixabay.com) (music, sound effects, video),
[Pexels](https://www.pexels.com) (photos and video), the [YouTube Audio Library](https://studio.youtube.com).

## Beat-cut edits: `vgen edit`

```bash
vgen edit examples/reel/teaser.yaml --preview   # half size, to check the timing
vgen edit examples/reel/teaser.yaml             # full
```

An edit is a list of clips; each one after the first says where it cuts in (`at`) and how (`trans`).

```yaml
size: [1080, 1920]
bpm: 100                     # or beat: 18 (frames per beat)
end: 12b                     # 12 beats long
music: { src: stock/audio/track.mp3, from: 2.335, gain: 0.9 }   # `from` = the first downbeat
clips:
  - { src: shot1.jpg, drift: [0, 1] }
  - { at: 2b, trans: mosaic, frames: 8, src: app.mp4, in: 3.0 }
sfx:
  - { src: whoosh.wav, at: 2b, gain: 0.4 }
```

| Clip key | What it does |
|---|---|
| `src` | A video or a still |
| `at` | Frame of the cut into this clip, or beats: `4b`, `2.5b` |
| `trans`, `frames` | Transition into it and its length; it is centred on the cut, so the beat lands mid-transition |
| `in` | Start time inside a video |
| `turn` | Rotate 90° (landscape footage on its side in a tall frame) |
| `zoom`, `drift` | Scale past the frame (default 1.12) and pan direction `[x, y]`, -1 to 1 |
| `contrast`, `sat` | Grade (defaults 1.15, 1.25) |
| `fit: contain` | Letterbox on black (logos, end cards) |

Transitions: `cut`, `mosaic`, `chrome`, `slats`, `starburst` (custom), plus ffmpeg's own `fade`,
`dissolve`, `wipeleft`, `slideup`, `circleopen`, `pixelize`, `radial`, `zoomin` and more.
The custom ones run single-threaded, so a 10-second full render takes a few minutes.

**Finding the beat.** You need the BPM and the time of the first downbeat (`music.from`). HyperFrames
can measure them: `npx hyperframes beats track.wav`. Or tap along in any DAW. Then keep every `at` on
whole or half beats.

## 3D shots: Blender

`blender/terrain_flyover.py` renders a stylised map shot: the camera starts straight down on a route over
hills and tilts into a chase as map pins travel it to the summit. Colours, size, length and the number of
pins are in a small JSON file.

```bash
STILL=60 blender -b --python blender/terrain_flyover.py -- out/fly cfg.json   # one frame, to check the look
blender -b --python blender/terrain_flyover.py -- out/fly cfg.json            # all frames
ffmpeg -framerate 30 -i out/fly/f_%04d.png -c:v libx264 -pix_fmt yuv420p -crf 14 flyover.mp4
```

```json
{ "size": [1080, 1920], "seconds": 5, "markers": 3,
  "colors": { "route": "#2A9D8F", "marker": "#2A9D8F", "sky_low": "#FFD6A5" } }
```

It uses Eevee with the Standard view transform, so the colours you give come out as given. Use it as a
starting point: the terrain, route and camera are each a few lines of Python.

## Music under narration

In a `vgen build` spec, `music: { file: ..., gain: 0.16 }` loops the track under the voice and ducks it
while anyone speaks. For promos with a voice, pick a track with a steady energy and no vocals.

## A promo recipe

1. Hook (0-2 s): the problem, in four words on a card, or the most striking shot.
2. Three beats of the product doing its thing: app clips in device frames, or full frame.
3. The payoff: a 3D shot, a result, a happy outcome.
4. End card: logo, one line, the link.

Keep text on screen for at least as long as it takes to read it twice. Put the music credit in the
description.
