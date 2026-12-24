# Brille, Rune and GPUI on the same scene

48 cards, each with a title, a badge and a paragraph, in a 1280x1300 window at 2x, so 2560x2600 pixels. The scene is from Rune's own `perf-bench`, and so under [its license](LICENSE-Rune.txt). Before each frame, either every badge changes or only the first one does.

All three draw all 48 cards, with 4,262 visible glyphs each, on the same machine. Brille uses one core of the CPU. Rune and GPUI draw on the GPU, as they are made to.

| Median time of a frame | Brille | [Rune](https://github.com/anomalyco/rune) | [GPUI](https://github.com/zed-industries/gpui) |
|---|---|---|---|
| Finished pixels, every badge changes | 7.71 ms | 2.16 ms | 1.86 ms |
| Finished pixels, one badge changes | 1.48 ms | 0.98 ms | 1.27 ms |
| Preparing it, every badge changes | 1.54 ms | 2.25 ms | 1.59 ms |
| Preparing it, one badge changes | 1.45 ms | 0.69 ms | 0.97 ms |

Preparing a frame is all that comes before the pixels: the view, the layout and the list of what to draw. It was measured in runs of its own, so it can be more than a part of the time above it.

**With a GPU, both are faster than Brille.** If every badge changes, they are about four times as fast. If one changes, the difference is small, since Brille draws only that part of the window again and the other two draw all of it.

- **When Brille has to draw every pixel** again, it takes 12.7 ms.
- **When the frames come 120 times a second** and not one right after the other, the GPU clocks down. Then it takes Rune 6.25 ms and GPUI 5.71 ms if every badge changes, and 3.53 ms and 4.54 ms if one does. Brille's program has no such mode.
- **Without a GPU,** Rune has a CPU painter, for the first frames before the GPU is ready. On one core it takes 6.60 ms if every badge changes, and 0.40 ms if one does. On up to 12 threads these are 4.57 ms and 0.39 ms. GPUI has none.
- **When one card changes, Rune prepares the frame in half the time.** Brille calls the whole view and lays all of it out again for any change, however small. Rune keeps what didn't change.

What this doesn't show is the time from a key to the light on the screen, or which of the three is faster in another app.

- **Machine:** Ryzen 9 3900X and GeForce RTX 4060, Linux, Vulkan with NVIDIA's driver 580.178.04.
- **Versions:** Rune `6b12813d` with Rust 1.99.1, GPUI `3a887c8` with Rust 1.100.0, and Brille proved, with `o3 = True`. Skipping the proofs doesn't make it faster.
- **Each number** is the median of three runs of 1,000 frames.
- **Finished pixels** of Rune and GPUI include the wait for the GPU, but no copy back and no window.
- **The scenes differ a little:** GPUI used IBM Plex Sans and has taller rows, and a few paragraphs of Brille and Rune break at another word.

## Running it

**Brille:**

```sh
tools/bazel.sh build //bench/cards && taskset -c 2 bazel-bin/bench/cards/cards
```

It also writes what it drew to `build/cards.png`, if there is a `build` folder. "Damage only" is how an app draws, and "full repaint" draws every pixel each time.

**Rune:** apply [rune.patch](rune.patch) to its repository at that commit, then:

```sh
cargo build --profile perf -p cards
CARDS=all CARD_FRAMES=1000 WAIT=1 target/perf/cards | PATH/TO/brille/bench/median.py       # finished pixels
CARDS=all taskset -c 2 target/perf/cards list | PATH/TO/brille/bench/median.py             # preparing them
CARDS=all RUNE_CPU_FIRST=only CPU_SAMPLES=1 taskset -c 2 target/perf/cards --frames 1240 --fps 120 | PATH/TO/brille/bench/median.py   # without a GPU
```

**GPUI:** apply [gpui.patch](gpui.patch) to its repository at that commit, then:

```sh
CARD_FRAMES=1000 WAIT=1 cargo bench -p gpui_platform --features bench-support --bench cards -- --test all | PATH/TO/brille/bench/median.py
CARD_FRAMES=1000 NO_GPU=1 taskset -c 2 cargo bench -p gpui_platform --features bench-support --bench cards -- --test all | PATH/TO/brille/bench/median.py   # preparing them
```

`one` instead of `all` changes one badge, and `PACED=1` makes the frames come 120 times a second. With `WAIT=1`, both also check that a graphics card draws and not a CPU.
