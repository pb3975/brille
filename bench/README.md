# Brille, Rune and GPUI on the same scene

48 cards, each with a title, a badge and a paragraph, in a 1280x820 window at 2x, so 2560x1640 pixels. The scene is from Rune's own `perf-bench`, and so under [its license](LICENSE-Rune.txt). Before each frame, either every badge changes or only the first one does.

Rune and GPUI are made to draw on a GPU, and these are only the CPU's times. **No GPU was used here**, so this says nothing about how fast the two are on one.

| Median time of a frame | Brille | [Rune](https://github.com/anomalyco/rune) | [GPUI](https://github.com/zed-industries/gpui) |
|---|---|---|---|
| Preparing it, every card changes | 0.91 ms | 1.09 ms | 0.85 ms |
| Preparing it, one card changes | 0.91 ms | 0.31 ms | 0.49 ms |
| Finished pixels, every card changes, 1 core | 2.69 ms | 2.77 ms | needs a GPU |
| Finished pixels, every card changes, up to 12 threads | uses 1 core | 1.81 ms | needs a GPU |
| Finished pixels, one card changes | 0.92 ms | 0.17 ms | needs a GPU |

Preparing a frame is all that comes before the pixels: the view, the layout and the list of what to draw.

**When one card changes, Rune is five times as fast as Brille.** Brille calls the whole view and lays all of it out again for any change, however small. Rune keeps what didn't change.

- **Machine:** Ryzen 9 9955HX, Linux.
- **Versions:** Rune `6b12813d` with Rust 1.99.1, GPUI `3a887c8` with Rust 1.100.0, and Brille proved, with `o3 = True`. Skipping the proofs doesn't make it faster.
- **Rune's pixels** come from its CPU painter, which it has for the first frames, before the GPU is ready.
- **GPUI** has no CPU painter. It used IBM Plex Sans, and it skips text that is out of sight, so it had 2,734 glyphs to place where Rune had 3,194.

## Running it

**Brille:**

```sh
tools/bazel.sh build //bench/cards && taskset -c 2 bazel-bin/bench/cards/cards
```

It also writes what it drew to `build/cards.png`, if there is a `build` folder. "Damage only" is how an app draws, and "full repaint" draws every pixel each time.

**Rune:** apply [rune.patch](rune.patch) to its repository at that commit, then:

```sh
cargo build --profile perf -p cards
CARDS=all taskset -c 2 target/perf/cards list                # preparing; CARDS=one for one card
RUNE_CPU_FIRST=only python3 PATH/TO/brille/bench/rune_frames.py target/perf/cards 1000   # finished pixels
```

**GPUI:** apply [gpui.patch](gpui.patch) to its repository at that commit, then:

```sh
NO_GPU=1 taskset -c 2 cargo bench -p gpui_platform --features bench-support --bench cards
```

Without `NO_GPU` it draws on the GPU, and also reports the GPU's own times.
