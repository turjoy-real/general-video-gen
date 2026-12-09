# Recording footage

The best tutorial footage comes from **scripted** runs: a tool taps through the app while the screen
records. A scripted take can be redone in a minute after a fix, every take is identical, and there are no
fumbled taps to cut around.

## iOS simulator + Maestro

[Maestro](https://maestro.mobile.dev) drives the app; `simctl` records the screen.

```bash
APP_ID=com.example.app SIM="iPhone 16" recorders/ios-sim-take.sh flows/add-stop.yaml raw/add-stop.mp4
```

- The status bar is set to 9:41, full battery and full signal. Use `CLOCK=real` when the screen shows
  times (chat messages, "5 min ago"): a frozen 9:41 next to a 2:37 message looks wrong.
- The simulator records at the device's full resolution (e.g. 1206×2622); `vgen` scales it down.
- Recordings are variable frame rate. `vgen` converts each take to constant frame rate once
  (`build/<name>/cfr/`), because seeking in VFR drifts.

### Pacing a flow for the camera

Maestro moves faster than a person. Add holds where the viewer needs to read:

```yaml
- tapOn: { id: add-stop }
- extendedWaitUntil: { visible: { id: never-there }, timeout: 1500, optional: true }   # a 1.5 s hold
```

Wait for real states (`extendedWaitUntil: visible: …`) rather than fixed sleeps, so a slow network makes
the take longer, not wrong. You trim the dead time later with `at` and `speed`.

Give the elements you tap stable `testID`s in the app: text and coordinates change, IDs don't.

### Shared steps

Put sign-in, permission prompts and other repeated steps in their own flows and `runFlow` them,
so a change to sign-in is fixed in one place.

## Android emulator or phone

```bash
APP_ID=com.example.app recorders/android-take.sh flows/add-stop.yaml raw/add-stop.mp4
```

Uses demo mode for a clean status bar (9:41, full battery, no notifications) and `screenrecord`
(180 seconds a take at most: split long flows).

## Web pages

```bash
recorders/browser-take.sh https://example.com raw/site.mp4 12 1920x1080
```

Loads the page in headless Chromium and scrolls slowly. For clicks and typing, write a short
Playwright script with `recordVideo` instead.

## Real phones and anything else

iOS Control Centre's screen recording, Android's built-in recorder, QuickTime or OBS all work: drop the
file in `raw/` and point a clip at it. Expect more trimming.

## Test data that looks real

The viewer is watching an app in use, so the data on screen matters as much as the taps:

- Seed a test backend with believable names, photos and history. Never film real users' data.
- Keep test words out of frame: no "test", "E2E", "staging", "lorem ipsum" in names, titles or banners.
  Build a variant of the app without debug banners and with a plain icon.
- Make times line up: if the narration says "this morning", the messages should say so too.
- For live, multi-user scenes (a group on a map, people replying), run small scripts that act as the
  other users through your API while you record.
- After a reseed, IDs change: keep them in environment variables passed to Maestro, not in the flows.
