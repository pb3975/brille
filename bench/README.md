# Brille, Rune and GPUI on the same scene

48 cards, each with a title, a badge and a paragraph, in a 1280x1300 window at 2x, so 2560x2600 pixels. The scene is from Rune's own `perf-bench`, and so under [its license](LICENSE-Rune.txt). Before each frame, either every badge changes or only the first one does. All three show all 48 cards, with 4,262 visible glyphs each.

**[Rune](https://github.com/anomalyco/rune) and [GPUI](https://github.com/zed-industries/gpui) are faster than Brille.** Both are with a graphics card, as they are made to be used, and Rune also is without one.

## With a graphics card

On a Ryzen 9 3900X with a GeForce RTX 4060, under Linux, with Vulkan and NVIDIA's driver 580.178.04. Brille at commit `2387a9f`, Rune at `6b12813d`, GPUI at `3a887c8`:

| One frame right after the other, in ms: median / 95% within | Brille | Rune | GPUI |
|---|---|---|---|
| Painted on one core, every badge changes | 7.71 / 8.02 | 6.60 / 7.10 | – |
| Painted on one core, one badge changes | 1.48 / 1.50 | 0.40 / 0.41 | – |
| Painted on one core, every pixel drawn again | 12.73 / 13.31 | – | – |
| Painted with up to 12 threads, every badge changes | – | 4.57 / 4.75 | – |
| Painted with up to 12 threads, one badge changes | – | 0.39 / 0.40 | – |
| On the graphics card, every badge changes | – | 2.16 / 2.43 | 1.86 / 1.92 |
| On the graphics card, one badge changes | – | 0.98 / 1.23 | 1.27 / 1.31 |

Brille has nothing that draws on a graphics card, and uses one core. GPUI has no painter for the CPU.

- **On the graphics card,** both are about four times as fast as Brille if every badge changes, and up to one and a half times if one does. But Brille draws only what changed, which is 51% of the pixels in the first case and 0.1% in the second. The other two drew all pixels each time, as Rune always does on a card like this one. When Brille has to do that too, they are six to seven times as fast.
- **On one core of the CPU,** Rune is faster too: a little if every badge changes, and almost four times if one does. It has a painter of its own there, for the time before the graphics card is ready and for computers without one. It keeps what didn't change, while Brille calls the whole view and lays all of it out again for any change, however small. That is 1.45 of its 1.48 ms.

## Without a graphics card

**TO MEASURE:** `bench/measure.py bench/samples/9955hx ...` on a quiet computer. Its tables go here, and what `about.txt` says about the CPU and the versions goes above them: "On one core of a Ryzen 9 9955HX. Brille at commit `TO MEASURE`, proved, with `o3 = True`, Rune at `6b12813d`, GPUI at `3a887c8`."

"Prepared" is all that comes before the pixels: the view, the layout and the list of what to draw. The painted frames include it.

- **Rune prepares a frame with one changed badge TO MEASURE times as fast as Brille,** and GPUI TO MEASURE times, for the reason above. If every badge changes, it's TO MEASURE.
- **When the frames come 120 times a second** and not one right after the other, the CPU clocks down in between, as a graphics card does too. Then all three take longer: TO MEASURE.

## What the times are

- **Each number** is the median of three runs, each in a process of its own. A run is 1,000 frames after 240 that don't count. The second number is what 95% of its frames don't exceed.
- **They end when the pixels are there,** in the memory of the app or in that of the graphics card, and don't include a window. For Brille, sending them to the X server comes on top. For a whole window of these cards that takes about half as long as painting it, since Brille doesn't use shared memory yet.
- **Text is more work for the other two.** Rune and GPUI shape it, as ligatures and scripts such as Arabic need. Brille places one glyph for each character, with kerning.
- **The scenes differ a little:** GPUI uses IBM Plex Sans and has taller rows, and a few paragraphs of Brille and Rune break at another word.
- **All cards are in one view.** An app of GPUI can keep views that didn't change, with `cached`, if each has a fixed size. This one doesn't.
- **How they were built:** Brille with `o3 = True` and its proofs, which don't make it slower, Rune with its `perf` profile and Rust 1.99.1, and GPUI with `cargo bench` and Rust 1.100.0.

What this doesn't show is the time from a key to the light on the screen, or which of the three is faster in another app.

## The samples

[samples](samples) has the time of every single frame. This command makes the first table from them:

```sh
bench/table.py bench/samples/3900x
```

Only Brille's files there have no single frames, since its program printed just the median and the 95% then. It is the program that `tools/bazel.sh build //bench/cards` makes at `2387a9f`, byte for byte: its SHA-256 is `8854b261418a637ccfe739e7044c5b3ca3f214f7ffea20712e0bbda7bb45d36e`.

Not there are runs of that day that this page doesn't use: Rune's and GPUI's at 120 frames a second, which Brille's program couldn't do then, and those of preparing a frame, where the patch of that day had Rune paint each frame twice.

## Running it

Check out [Rune](https://github.com/anomalyco/rune) at `6b12813ddc7f6b9ff3ba2060353fcb46e2cd7e8e` and [GPUI](https://github.com/zed-industries/gpui) at `3a887c8b1ecff68d0783a5383626f877ffda44fb`, and apply [rune.patch](rune.patch) and [gpui.patch](gpui.patch) with `git apply`. They need [rustup](https://rustup.rs), and to link them the development files of libxcb and libxkbcommon.

**Everything that needs no graphics card,** for all three, in turns on one core:

```sh
bench/measure.py build/samples --rune PATH/TO/rune --gpui PATH/TO/gpui
```

It builds them, writes the samples into that folder, and prints the tables. The computer has to be quiet for about 10 minutes. With `--unproved` it needs no Bazel.

**With a graphics card,** each in its own checkout:

```sh
cargo build --profile perf -p cards
CARDS=all CARD_FRAMES=1000 WAIT=1 target/perf/cards | PATH/TO/brille/bench/table.py
CARD_FRAMES=1000 WAIT=1 cargo bench -p gpui_platform --features bench-support --bench cards -- --test all | PATH/TO/brille/bench/table.py
```

`one` instead of `all` changes one badge, and `PACED=1` makes the frames come 120 times a second. `WAIT=1` waits for the card and times it. Both check that a graphics card draws and not a CPU.

**Brille alone:**

```sh
tools/bazel.sh build //bench/cards && taskset -c 2 bazel-bin/bench/cards/cards
```

"Damage only" is how an app draws, and "full repaint" draws every pixel each time. If there is a `build` folder, it also writes what it drew to `build/cards.png`.
