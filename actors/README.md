# Playing the other users

A live scene needs other people: someone replies in the chat, someone joins, three dots move on the map.
Filming with real friends never lines up twice. `actors.mjs` plays them through your app's own API, on a
timeline you start when the recording starts.

```bash
API=http://localhost:8080 TRIP_ID=... CODE=... node actors/actors.mjs actors/example.json
```

1. It signs every actor in and keeps their tokens.
2. You start the recording (`recorders/ios-sim-take.sh ...`) and press Enter.
3. Each step fires at its `at` second: a request, or a `move` that walks the actor along a route and
   posts their position every few seconds (`speedup` makes a 10-minute ride take 2).

`--dry` prints the requests without sending them; `--now` skips the Enter. The format is at the top of
`actors.mjs` and in `example.json`; adapt the paths and bodies to your API.

The device you film moves with `recorders/sim-gps.sh` (iOS simulator) or `adb emu geo fix <lng> <lat>`
(Android emulator).

Point it only at a test backend seeded with made-up people. Never at production or real accounts.
