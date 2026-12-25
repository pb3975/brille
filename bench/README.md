# Brille, Rune and GPUI on the same scene

48 cards, each with a title, a badge and a paragraph, in a 1280x1300 window at 2x, so 2560x2600 pixels. The scene is from Rune's own `perf-bench`, and so under [its license](LICENSE-Rune.txt). Before each frame, either every badge changes or only the first one does. All three show all 48 cards, with 4,262 visible glyphs each.

**[Rune](https://github.com/anomalyco/rune) and [GPUI](https://github.com/zed-industries/gpui) are faster than Brille.** Both are with a graphics card, as they are made to be used, and Rune also is without one.

## With a graphics card

On a Ryzen 9 3900X with a GeForce RTX 4060, under Linux, with Vulkan and NVIDIA's driver 580.178.04, on December 24, 2026. Brille at commit `2387a9f`, Rune at `6b12813d`, GPUI at `3a887c8`:

| One frame right after the other, in ms: median / 95% within | Brille | Rune | GPUI |
|---|---|---|---|
| Painted on one core, every badge changes | 7.71 / 8.02 | 6.60 / 7.10 | – |
| Painted on one core, one badge changes | 1.48 / 1.50 | 0.40 / 0.41 | – |
| Painted on one core, every pixel drawn again | 12.73 / 13.31 | – | – |
| Painted with up to 12 threads, every badge changes | – | 4.57 / 4.75 | – |
| Painted with up to 12 threads, one badge changes | – | 0.39 / 0.40 | – |
| On the graphics card, every badge changes | – | 2.16 / 2.43 | 1.86 / 1.92 |
| On the graphics card, one badge changes | – | 0.98 / 1.23 | 1.27 / 1.31 |

**Rune and GPUI are faster than this table says.** Their programs were built for any x86-64 CPU then, while Rattle always builds for one with AVX2. GPUI's also counted its allocations, and Rune's let each badge glide to its new width on the graphics card, which is more work. On the computer below, a frame takes 1.2 to 1.6 times as long on the CPU with those builds of Rune's as with today's, and 1.1 to 1.2 times with GPUI's ([builds.txt](samples/builds.txt)). It hasn't been measured on a graphics card since.

Brille has nothing that draws on a graphics card, and uses one core.

- **If every badge changes,** both are about four times as fast as Brille on the graphics card. Brille draws only what changed, which is 51% of the pixels. The other two drew all pixels each time, as Rune always does on a card like this one. When Brille has to do that too, they are six to seven times as fast.
- **If one badge changes,** they are up to one and a half times as fast. Brille draws 0.1% of the pixels then.

## Without a graphics card

On a Ryzen 9 9955HX, under Linux, on December 25, 2026. Brille at commit `07d19ef`, proved, with `o3 = True`, Rune at `6b12813d`, GPUI at `3a887c8`:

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

"Prepared" is all that comes before the pixels: the view, the layout and the list of what to draw. The painted frames include it. GPUI has no painter for the CPU. Rune has one for the time before the graphics card is ready and for computers without one.

- **If one badge changes, Rune prepares the frame ten times as fast as Brille, and GPUI almost twice as fast.** With the pixels, Rune is seven times as fast. Brille calls the whole view and lays all of it out again for any change, however small, and that is 0.92 of its 0.93 ms. The other two keep more from one frame to the next. An app can also tell them to keep whole cards, with `memo` in Rune and `cached` in GPUI, which makes them 12.5 and 5.5 times as fast as Brille. Brille has nothing like that.
- **If every badge changes,** Rune is 1.5 times as fast at preparing the frame and 1.3 times with the pixels. GPUI prepares it 1.08 times as fast.
- **If all pixels are drawn again,** Brille is 1.5 times as fast as Rune on one core. But Rune uses up to 12 threads if it can, and then it is three times as fast as Brille, which only ever uses one.
- **When the frames come 120 times a second** and not one right after the other, the clock of the CPU goes down in between. That adds about 1 ms to each frame of all three. With one changed badge, Rune then prepares it 1.8 times as fast as Brille, and GPUI 1.2 times. With every badge, the three are about even.

## What the times are

- **Each number** is the median of nine runs, and of three in the first table, each in a process of its own. A run is 1,000 frames. Those before them don't count: 240, and in the second and third table at least a second, since the CPU's clock takes 0.2 seconds to go up. The second number is what 95% of its frames don't exceed. The last three runs came within 1.6% of the three before.
- **They end when the pixels are there,** in the memory of the app or in that of the graphics card, and don't include a window. For Brille, sending them to the X server comes on top. For a whole window of these cards that takes about half as long as painting it, since Brille doesn't use shared memory yet.
- **One core** has two threads. Rune's painter uses both, and Brille only one. In the first table all had only one.
- **Text is more work for the other two.** Rune and GPUI shape it, as ligatures and scripts such as Arabic need. Brille places one glyph for each character, with kerning.
- **The scenes differ a little:** GPUI uses IBM Plex Sans and has taller rows, and a few paragraphs of Brille and Rune break at another word. Brille and Rune have the cards in rows of four, and GPUI wraps them, which is quicker for each. In the first table Rune wrapped them too.
- **How they were built:** all three for x86-64-v3. Brille with `o3 = True` and its proofs, which don't make it slower. Rune with its `perf` profile and Rust 1.99.1, and GPUI with `cargo bench` and Rust 1.100.0, both with full link-time optimization, which these profiles don't have, but which makes them faster.

What this doesn't show is the time from a key to the light on the screen, or which of the three is faster in another app.

## The samples

[samples](samples) has the time of every single frame. These commands make the tables from them:

```sh
bench/table.py bench/samples/3900x
bench/table.py bench/samples/9955hx
```

`about.txt` there has the versions, and [9955hx.txt](samples/9955hx.txt) is what `bench/measure.py` printed.

Only Brille's files of the first table have no single frames, since its program printed just the median and the 95% then. It is the program that `tools/bazel.sh build //bench/cards` makes at `2387a9f`, byte for byte: its SHA-256 is `8854b261418a637ccfe739e7044c5b3ca3f214f7ffea20712e0bbda7bb45d36e`.

Not there are runs of that day that this page doesn't use: Rune's and GPUI's at 120 frames a second, which Brille's program couldn't do then, and those of preparing a frame, where the patch of that day had Rune paint each frame twice.

## Running it

Check out [Rune](https://github.com/anomalyco/rune) at `6b12813ddc7f6b9ff3ba2060353fcb46e2cd7e8e` and [GPUI](https://github.com/zed-industries/gpui) at `3a887c8b1ecff68d0783a5383626f877ffda44fb`, and apply [rune.patch](rune.patch) and [gpui.patch](gpui.patch) with `git apply`. They need [rustup](https://rustup.rs), and to link them the development files of libxcb and libxkbcommon.

**Everything that needs no graphics card,** for all three, in turns on one core:

```sh
bench/measure.py build/samples --rune PATH/TO/rune --gpui PATH/TO/gpui
```

It builds them, writes the samples into that folder, and prints the tables. The computer has to be quiet for 20 to 60 minutes. One other busy core already makes the painters slower. With `--unproved` it needs no Bazel.

**With a graphics card,** each in its own checkout:

```sh
export RUSTFLAGS="-C target-cpu=x86-64-v3" CARGO_PROFILE_BENCH_LTO=fat
export CARGO_PROFILE_PERF_LTO=fat CARGO_PROFILE_PERF_CODEGEN_UNITS=1
cargo build --profile perf -p cards
CARDS=all CARD_FRAMES=1000 WAIT=1 target/perf/cards | PATH/TO/brille/bench/table.py
CARD_FRAMES=1000 WAIT=1 cargo bench -p gpui_platform --features bench-support --bench cards -- --test all | PATH/TO/brille/bench/table.py
```

`one` instead of `all` changes one badge, `KEEP=1` keeps the other cards, and `PACED=1` makes the frames come 120 times a second. `WAIT=1` waits for the card and times it. Both check that a graphics card draws and not a CPU.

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
