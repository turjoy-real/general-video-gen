# Voice and sound

## Kokoro

[Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) is a small open text-to-speech model (Apache-2.0)
that runs on a laptop CPU, faster than real time. It is the default.

```bash
pip install -e ".[kokoro]"
brew install espeak-ng   # Kokoro's phonemizer falls back to it for unknown words
```

The first run downloads the model (about 330 MB) from Hugging Face.

**Picking a voice.** `af_heart` (warm, American, female) suits how-to videos; `am_michael` (American, male)
suits promos; `bf_emma` and `bm_george` are British. Make the same two lines with a few voices and listen
side by side before choosing; the full list is on the model page.

**Names.** Kokoro guesses unknown words. Give it the IPA. A hint changes whole words only, so one for "app"
leaves "apple" alone:

```yaml
voice:
  pronounce:
    Nguyen: ŋwˈiən
    Kathmandu: kˌætmændˈuː
```

**Numbers.** Write numbers the way they should be spoken in `say`, and put the digits in `caption`:

```yaml
say: If you're in danger, call one one two first.
caption: If you're in danger, call 112 first.
```

**Caching.** Each line is a WAV in `build/<name>/voice/`. It is made again only when
something that changes its sound does: its text, the voice settings, a pronunciation in it, or (with
`file`) the recording itself. Editing one line is quick.

## Other engines

- `say`: macOS's own voices. No install, good enough for a draft. `say_as` fixes names.
- `file`: record yourself. Give each scene `audio: vo/intro.m4a`; its length sets the scene's length.
- `none`: silent; each scene needs `dur`.

## Writing for the ear

- One idea per scene, one or two sentences, mostly under 15 words.
- Say what to do, in the order the viewer does it: "Open Plan, and tap plus."
- Use the app's own button names, exactly as they appear on screen.
- Let commas set the rhythm: Kokoro pauses at them.
- Read the timing table from `vgen script`: a step over 12 seconds usually wants splitting.

## Music

```yaml
music: { file: music/bed.wav, gain: 0.16 }
```

The bed is looped with crossfades (4 seconds, or less for a very short track) to cover the video, faded in and out, and ducked under the
voice with a sidechain compressor. 0.12 to 0.2 is the usual range. Use music you are allowed to use and
credit it in the description: [Pixabay Music](https://pixabay.com/music/), the
[YouTube Audio Library](https://studio.youtube.com) and [Openverse](https://openverse.org) have free
tracks; check each track's license.

## Loudness

The render is mastered to -14 LUFS integrated (YouTube, Instagram and TikTok all normalise near there)
with -2.5 dBTP peaks: a two-pass `loudnorm`, a small cut at 2 kHz where synthetic voices get harsh, and
a limiter. Change it with `loudness: -16` (podcasts, Apple) if you need to.

## Captions

`out/<name>.srt` has one caption per scene, timed to the voice, using `caption` where set. Upload it
next to the video; burned-in captions are left to you (`ffmpeg -vf subtitles=…`) because platforms
style their own better.
