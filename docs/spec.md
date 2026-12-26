# Spec reference

A spec is one YAML file. Paths in it are relative to the file. The output goes to `out/` next to it, and the
working files (voice, cut clips, the HyperFrames project) to `build/<name>/`.

## Top level

| Key | Default | What it does |
|---|---|---|
| `title` | file name | The video's title, used in `script.md` and the page title |
| `slug` | file name | Output name: `out/<slug>.mp4` |
| `size` | `"16:9"` | `"16:9"` (1920×1080), `"9:16"` (1080×1920), `"1:1"`, `"4:5"`, or `[width, height]` |
| `fps` | `30` | Frame rate |
| `kicker` | empty | Small line above the title on title cards, e.g. "How-to" |
| `voice` | Kokoro af_heart | See [Voice](#voice) |
| `music` | none | `{ file: music.wav, gain: 0.16 }`: a bed that loops with crossfades and ducks under the voice |
| `brand` | none | `{ logo: img/logo.png, cta: example.com }`: the logo shows on the first card and the end card |
| `theme` | light steps, dark cards | Colours and font, see [Theme](#theme) |
| `device` | | `{ height: 0.89, radius: 0.072, bezel: 12 }`: the phone frame's size (share of frame height), corner and bezel |
| `loudness` | `-14` | Target LUFS for the master |
| `out` | `out` | Output folder |
| `scenes` | required | The list below |

## Scenes

Every scene has:

| Key | What it does |
|---|---|
| `id` | A short name, different for every scene (letters, digits, `-`, `_`); also the voice file's name. Default `s1`, `s2`… |
| `type` | `card`, `device`, `video`, `image` or `endcard` |
| `title` | The big words on screen |
| `say` | The narration. Leave it out for a silent scene, then give `dur` |
| `caption` | What the captions and the on-screen line say, if it should differ from `say` (e.g. say "one one two", show "112") |
| `dur` | Fixed length in seconds. By default: lead-in + line + `pad` |
| `pad` | Pause after the line, default `0.9` |
| `audio` | Your own recording for this scene (with `voice.engine: file`) |

### `card`

`kicker` (overrides the top-level one) and `logo: true/false` (default: only the first scene).

### `device` and `video`

`clips`: a list of pieces of your takes, played one after another.

```yaml
clips:
  - [raw/take.mp4, 12.5, 4, 1]               # take, start at (s), seconds on screen, speed
  - { take: raw/take.mp4, at: 30, dur: 3, speed: 2 }   # the same, long form; speed 2 = twice as fast
  - [raw/take.mp4, 41, 2, 0]                 # speed 0 freezes the frame at 41 s
```

The last clip is stretched to fill the scene and holds its last frame if the take runs out, so you
never get black. Clips that run past the end of the scene are cut there, with a warning if one never shows. A `device` scene sizes the frame from the first take's aspect ratio.

`zoom: { at: 2.0, origin: "50% 30%", scale: 1.6, hold: 1.5 }` pushes in on a detail `at` seconds in,
holds, and comes back. `origin` is the point to zoom to, as percentages of the frame.

`video` also takes `fit: cover` (crop to fill, default) or `contain` (letterbox), and
`show_caption: true` to put the caption under the lower-third title.

### `image`

`image: img/photo.jpg`, `fit: cover|contain`, and
`kenburns: { from: 1.0, to: 1.12, origin: "50% 50%" }`.

### `endcard`

Shows the logo, `title` (or `say`), and `cta` (or the top-level `brand.cta`). At least 4 seconds.

## Voice

```yaml
voice:
  engine: kokoro      # kokoro | say | file | none
  voice: af_heart     # Kokoro voice; for `say`, a macOS voice name
  lang: a             # Kokoro language: a = American English, b = British, others in Kokoro's docs
  speed: 1.0
  python: null        # a Python that has kokoro installed, if not this one (or VGEN_KOKORO_PYTHON)
  pronounce:          # Kokoro: whole word -> IPA
    Nguyen: ŋwˈiən
  say_as:             # `say`: whole word -> spelling it reads right
    vgen: vee jen
```

## Theme

```yaml
theme:
  bg: "#F3F4F5"       # step scenes
  fg: "#111417"
  muted: "#3E454C"
  accent: "#FF8540"   # step numbers, kicker, link
  card_bg: "#111417"  # title and end cards
  card_fg: "#FFFFFF"
  card_muted: "#C9CED3"
  frame: "#0E1013"    # the device bezel
  font: Inter         # any font installed on the machine
```

## Commands

```bash
vgen script my.yaml        # voice only; prints the timing table (seconds)
vgen project my.yaml       # build the HyperFrames project, don't render
vgen build my.yaml         # everything: out/my.mp4 + out/my.srt
vgen sheet raw/take.mp4 1  # contact sheets, one frame a second (48 to a sheet)
```

`VGEN_HYPERFRAMES` pins another HyperFrames version (default `hyperframes@0.9.70`).
