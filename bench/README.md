# Brille, Rune and GPUI on the same scene

48 cards, each with a title, a badge and a paragraph, in a 1280x1300 window at 2x, so 2560x2600 pixels. The scene is from Rune's own `perf-bench`, and so under [its license](LICENSE-Rune.txt). Before each frame, either every badge changes or only the first one does. All three show all 48 cards, with 4,262 visible glyphs each.

**[Rune](https://github.com/anomalyco/rune) and [GPUI](https://github.com/zed-industries/gpui) are faster than Brille.** Both are with a graphics card, as they are made to be used, and Rune also is without one. Brille has nothing that draws on a graphics card, and uses one core.

All of this was measured on December 25, 2026, under Linux, with Brille at commit `07d19ef`, Rune at `6b12813d` and GPUI at `3a887c8`.

## With a graphics card

On a Ryzen 9 3900X with a GeForce RTX 4060, with Vulkan and NVIDIA's driver 580.196.11:

| One frame right after the other, in ms: median / 95% within | Brille | Rune | GPUI |
|---|---|---|---|
| Prepared on one core, every badge changes | 1.45 / 1.48 | 1.10 / 1.13 | 1.45 / 1.48 |
| Prepared on one core, one badge changes | 1.46 / 1.48 | 0.20 / 0.21 | 0.86 / 0.88 |
| Prepared on one core, one badge changes, and the app keeps the other cards | – | 0.18 / 0.19 | 0.29 / 0.31 |
| Painted on one core, every badge changes | 7.66 / 7.96 | 4.74 / 5.06 | – |
| Painted on one core, one badge changes | 1.48 / 1.50 | 0.29 / 0.30 | – |
| Painted on one core, one badge changes, and the app keeps the other cards | – | 0.26 / 0.27 | – |
| Painted on one core, every pixel drawn again | 12.69 / 13.08 | 15.41 / 15.55 | – |
| Painted with up to 12 threads, every badge changes | – | 3.61 / 3.75 | – |
| Painted with up to 12 threads, one badge changes | – | 0.29 / 0.30 | – |
| Painted with up to 12 threads, every pixel drawn again | – | 3.62 / 4.05 | – |
| On the graphics card, every badge changes | – | 1.74 / 1.77 | 1.75 / 1.79 |
| On the graphics card, one badge changes | – | 0.75 / 0.76 | 1.16 / 1.18 |
| On the graphics card, one badge changes, and the app keeps the other cards | – | 0.71 / 0.73 | 0.59 / 0.60 |

| 120 frames a second, in ms: median / 95% within | Brille | Rune | GPUI |
|---|---|---|---|
| Prepared on one core, every badge changes | 2.86 / 3.06 | 2.21 / 2.34 | 2.86 / 3.07 |
| Prepared on one core, one badge changes | 2.85 / 3.06 | 0.41 / 0.45 | 1.71 / 1.84 |
| Painted on one core, every badge changes | 7.69 / 8.12 | 4.85 / 5.18 | – |
| Painted on one core, one badge changes | 2.91 / 3.11 | 0.58 / 0.62 | – |

"Prepared" is all that comes before the pixels: the view, the layout and the list of what to draw. The painted frames and those on the graphics card include it. GPUI has no painter for the CPU. Rune has one for the time before the graphics card is ready and for computers without one.

## Without a graphics card

On a Ryzen 9 9955HX:

| One frame right after the other, in ms: median / 95% within | Brille | Rune | GPUI |
|---|---|---|---|
| Prepared on one core, every badge changes | 0.92 / 0.92 | 0.60 / 0.61 | 0.85 / 0.86 |
| Prepared on one core, one badge changes | 0.92 / 0.92 | 0.09 / 0.09 | 0.50 / 0.51 |
| Prepared on one core, one badge changes, and the app keeps the other cards | – | 0.07 / 0.08 | 0.17 / 0.18 |
| Painted on one core, every badge changes | 3.56 / 3.59 | 2.74 / 2.92 | – |
| Painted on one core, one badge changes | 0.93 / 0.93 | 0.13 / 0.14 | – |
| Painted on one core, one badge changes, and the app keeps the other cards | – | 0.12 / 0.12 | – |
| Painted on one core, every pixel drawn again | 5.63 / 5.75 | 8.49 / 8.59 | – |
| Painted with up to 12 threads, every badge changes | – | 1.82 / 2.01 | – |
| Painted with up to 12 threads, one badge changes | – | 0.13 / 0.14 | – |
| Painted with up to 12 threads, every pixel drawn again | – | 1.84 / 1.96 | – |

| 120 frames a second, in ms: median / 95% within | Brille | Rune | GPUI |
|---|---|---|---|
| Prepared on one core, every badge changes | 1.71 / 2.02 | 1.76 / 2.07 | 1.87 / 2.13 |
| Prepared on one core, one badge changes | 1.71 / 2.01 | 0.95 / 1.10 | 1.38 / 1.65 |
| Painted on one core, every badge changes | 4.64 / 5.02 | 3.58 / 3.95 | – |
| Painted on one core, one badge changes | 1.76 / 2.05 | 1.04 / 1.23 | – |

## What they say

How many times as fast as Brille on one core the other two are, on the 3900X and then on the 9955HX:

- **On the graphics card, if every badge changes,** both are 4.4 times as fast. Brille draws 51% of the pixels then. The other two draw all of them each time, as Rune always does on a card like this one. When Brille has to do that too, they are 7.3 times as fast.
- **On the graphics card, if one badge changes,** Rune is twice as fast, and GPUI 1.3 times. An app can also tell them to keep the other cards, with `memo` in Rune and `cached` in GPUI. That makes Rune 2.1 times as fast as Brille, and GPUI 2.5 times. Brille has nothing like it.
- **On the CPU, if one badge changes,** Rune is 5.2 and 7 times as fast. It prepares the frame 7 and 10 times as fast, and GPUI 1.7 and 1.9 times. If the app keeps the other cards, Rune prepares it 8 and 12.5 times as fast, and GPUI 5 and 5.5 times. Brille calls the whole view and lays all of it out again for any change, however small, and that is 0.92 of its 0.93 ms on the 9955HX.
- **On the CPU, if every badge changes,** Rune is 1.6 and 1.3 times as fast, and prepares the frame 1.3 and 1.5 times as fast. GPUI prepares it as fast as Brille on the 3900X, and 1.08 times as fast on the 9955HX. Rune's painter draws 7% of the pixels. Brille draws 51%, since it makes one large area of more than twelve small ones.
- **On the CPU, if all pixels are drawn again,** Brille is 1.2 and 1.5 times as fast as Rune on one core. But Rune uses up to 12 threads if it can, and then it is 3.5 and 3.1 times as fast as Brille, which only ever uses one.
- **When the frames come 120 times a second** and not one right after the other, the clock of the CPU goes down in between. On the 3900X, all three then take twice as long to prepare a frame, and on the 9955HX about 1 ms longer. There, Rune prepares one changed badge 1.8 times as fast as Brille, and GPUI 1.2 times, and with every badge the three are about even.

## What the times are

- **Each number** is the median of 12 runs on the 3900X and of nine on the 9955HX, each in a process of its own. The second number is what 95% of a run's frames don't exceed. A run is 1,000 frames, or 600 on the graphics card without pauses. Those before don't count: 240, and at least a second, since the CPU's clock takes 0.2 seconds to go up. Without pauses, the last three runs came within 2.3% or 0.01 ms of the three before on the 3900X, and within 1.6% on the 9955HX.
- **They end when the pixels are there,** in the memory of the app or in that of the graphics card, and don't include a window. For Brille, sending them to the X server comes on top. For a whole window of these cards that takes about half as long as painting it, since Brille doesn't use shared memory yet.
- **One core** has two threads. Rune's painter uses both, and Brille only one.
- **How they were built:** all three for x86-64-v3. Brille with `o3 = True` and its proofs, which don't make it slower. Rune with its `perf` profile and Rust 1.99.1, and GPUI with `cargo bench` and Rust 1.100.0, both with full link-time optimization, which these profiles don't have, but which makes them faster.

## Where the comparison is weak

- **We wait for the graphics card after each frame,** and an app doesn't have to. It can prepare the next frame meanwhile, so Rune and GPUI can show more of them in a second than these times say. With every badge, the card gets the frame after 1.50 of Rune's 1.74 ms and 1.55 of GPUI's 1.75. Both also ask the card for its own time, which adds about 0.02 ms.
- **On the card, the times hold for its full clock.** It has little to do here, so NVIDIA's driver lowers the clock, 2.5 seconds after the start at the earliest. The runs of 600 frames end before that, but for the last 30 frames of one. In a run of 5,000 frames each, the last 500 took Rune 2.28 ms and GPUI 3.12 with every badge, and 0.85 and 1.71 with one. At 120 frames a second, the clock falls from 2,475 to as little as 210 MHz, but differently in each run. The same frame of Rune's took from 1.5 to 3.5 ms then, so the table for that pace has none for the card.
- **Text is more work for the other two.** Rune and GPUI shape it, as ligatures and scripts such as Arabic need. Brille places one glyph for each character, with kerning.
- **The scenes differ a little.** GPUI uses IBM Plex Sans, and the others Inter. GPUI's lines are taller, and so are its cards, which means more pixels to fill. A few paragraphs of Brille and Rune break at another word. Brille and Rune have the cards in rows of four, and GPUI wraps them, which is quicker for each. GPUI's `cached` needs a fixed size for each card, and Rune's `memo` doesn't.
- **It doesn't say whether Rune or GPUI is faster.** On the card with every badge, they are closer to each other than one run is to the next. Nor does it show the time from a key to the light on the screen, or how the three do in another app.

## The samples

[samples](samples) has the time of every single frame, and the command of each run. These make the tables from them:

```sh
bench/table.py bench/samples/3900x
bench/table.py bench/samples/9955hx
```

- `about.txt` in both has the versions. [3900x.txt](samples/3900x.txt) and [9955hx.txt](samples/9955hx.txt) are what `bench/measure.py` printed.
- [3900x/lower-clock](samples/3900x/lower-clock) has what the tables leave out: the card at 120 frames a second, the runs of 5,000 frames, and in `clock.txt` the card's clock during four other runs.
- The times from the 3900X are rounded to microseconds, which makes them two fifths smaller in Git.
- The 3900X ran the program that `tools/bazel.sh build //bench/cards` had made on the 9955HX. Its SHA-256 is `15d8b5c72c681458afa1489ad3a896622dd5899e2533bb5cded663696db09ae8`.

## Running it

Check out [Rune](https://github.com/anomalyco/rune) at `6b12813ddc7f6b9ff3ba2060353fcb46e2cd7e8e` and [GPUI](https://github.com/zed-industries/gpui) at `3a887c8b1ecff68d0783a5383626f877ffda44fb`, and apply [rune.patch](rune.patch) and [gpui.patch](gpui.patch) with `git apply`. They need [rustup](https://rustup.rs), and to link them the development files of libxcb and libxkbcommon.

**All three,** in turns:

```sh
bench/measure.py build/samples --rune PATH/TO/rune --gpui PATH/TO/gpui --gpu
```

It builds them, writes the samples into that folder, and prints the tables. The computer has to be quiet for 20 to 90 minutes. One other busy core already makes the painters slower. With `--unproved` it needs no Bazel.

`--gpu` is for a graphics card of its own, with Vulkan, and Rune and GPUI stop if they would draw on anything else. Without it, all is measured on the CPU. The script asks `nvidia-smi` whether something else uses the card. If that isn't there, as with a card of AMD's, see to it yourself.

**Brille alone:**

```sh
tools/bazel.sh build //bench/cards && taskset -c 2 bazel-bin/bench/cards/cards
```

"Damage only" is how an app draws, and "full repaint" draws every pixel each time. If there is a `build` folder, it also writes what it drew to `build/cards.png`.

**The gallery and the monitor,** whose times and memory are in the [README](../README.md#speed):

```sh
tools/build.sh --o3 examples/gallery examples/monitor && tools/build.sh examples/gallery examples/monitor
bench/window.py
```

It needs Xvfb, and prints the command of each number. [window.txt](samples/window.txt) is what it printed on the Ryzen 9 9955HX.
