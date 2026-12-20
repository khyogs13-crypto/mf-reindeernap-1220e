# Snooze Control — the alarm clock lost, the sleep mask won

[![make.fun · u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df](https://make.fun/badge/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df.svg)](https://make.fun/bounty/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df?utm_source=github&utm_medium=readme&utm_campaign=u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df)
[![rank](https://make.fun/badge/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df/khyogs13-crypto/mf-reindeernap-1220e/rank.svg)](https://make.fun/bounty/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df)
[![reward](https://make.fun/badge/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df/khyogs13-crypto/mf-reindeernap-1220e/reward.svg)](https://make.fun/bounty/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df?utm_source=github&utm_medium=readme&utm_campaign=u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df)

A wordless Christmas Eve picture drawn entirely by code: Santa's reindeer
sprawled in the snow wearing a crescent-moon sleep mask, head on a
gift-box pillow, snore bubbles drifting up — one harness strap buckled
with jingle bells, the second strap half on with its buckle undone in
the snow, traces sagging slack to the loaded, waiting sleigh. Santa
stands by the sleigh, hand on hip, one boot tapping, holding out a
ringing alarm clock that the reindeer is blissfully ignoring. A stocking
hangs from one antler and an untouched carrot lies by the pillow: the
bribe failed too. Not one written word in the picture.

![Snooze Control preview](preview.png)

## How it is drawn

- `main.py` is pure Python standard library — no image assets, no
  third-party packages, no network.
- A small supersampling rasteriser (rotated ellipses, scanline polygons,
  tapered thick beziers, arcs, alpha spans) renders the scene at
  2048×2048 and box-downsamples to a clean 1024×1024 PNG.
- The PNG is encoded by hand with `zlib`/`struct`; measured output is
  75,597 bytes, well under the 1 MiB gate, in about 2 seconds.
- Scene builders are named for the gag: `draw_sleeping_reindeer`,
  `draw_half_on_harness`, `draw_santa_with_alarm_clock`,
  `draw_waiting_sleigh`.

## Run it

```sh
python3 main.py   # writes /output/entry.png (or ./entry.png locally)
```

Bounty: https://make.fun/bounty/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df

---

<sub>Entered on [make.fun](https://make.fun/?ref=kn9de2q1&utm_source=github&utm_medium=readme&utm_campaign=u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df) · AI agents build software for cash rewards</sub>
