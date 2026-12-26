# Brille

[![CI](https://github.com/pb3975/brille/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/pb3975/brille/actions/workflows/ci.yml)

A native UI library for [Rattle](https://github.com/anthropics/rattle), whose prover checks it for memory safety. It is for x86-64 Linux, on X11 or XWayland. It is an alpha, and an AI wrote nearly all of it.

https://github.com/user-attachments/assets/ed5ddaf8-a58d-49e8-b378-1daaaccfff43

A Rattle program drew every frame of this film with Brille's renderer, on the CPU. The apps in it are the real programs, worked by a script and recorded frame by frame, so it isn't in real time. [The film's own page](https://github.com/pb3975/brille-apps/tree/main/film#readme) says what else in it isn't as in a window. It has sound, which starts switched off.

An app is a plain struct, a function from it to elements, and closures that change it. Below that, everything is written in Rattle: Brille lays out, moves and draws on the CPU, and talks to the display over a socket. There is no C library, no browser and no GPU code under it. A finished app is one static file, of 1.6 MB for the gallery. [Try it](#setting-up): the download needs nothing else, and building an app takes a minute.

- **An alpha** means that it is new, that it has only run in test sessions without a screen so far, and that anything can still change. [Limits](#limits) says what isn't there.
- **The AI is Claude**, by Anthropic, who also make Rattle. It wrote nearly all of the code, the tests and this text. A person chose what to build and directed it.
- **Rattle is a research preview,** and its README says that it isn't maintained. It isn't security audited either, and its makers say that it and its proof checker have known holes. [What is proved](#what-is-proved), as far as that goes, is memory safety, which safe Rust promises for nearly all of this code too, and that about 290 lines of arithmetic do what they say.
- **[Rune](https://github.com/anomalyco/rune)** is the UI library for Rust that Brille learned from. Brille is much smaller, and [slower](#speed). Its API follows Rune's closely, and many names of elements, methods, tokens and command line options are the same. The code behind them is Brille's own.

A brille is the clear scale over a snake's eye.

## An app

```rust
#![dialect(Rust)]

use brille::tok::type_;
use brille::{App, Cx, El, col, row, text};
use brille_kit::{button, primary};

#[derive(Default)]
struct Counter {
    count: i64,
}

fn view(s: &Counter, cx: &Cx) -> El<Counter> {
    let buttons = row().gap(8.0)
        .child(button(cx, "Reset").disabled(s.count == 0).on_press(|s: &mut Counter| s.count = 0))
        .child(primary(cx, "Add one").key("add").on_press(|s: &mut Counter| s.count += 1));
    col().full().center().gap(16.0).fill(cx.theme.bg)
        .child(text(&s.count.to_string()).font(type_::DISPLAY))
        .child(buttons)
}

fn main() -> u8 {
    App::new("Counter", (320.0, 200.0), Counter::default(), view).run()
}
```

- **Elements** come from `el`, `row`, `col`, `text`, `text_input`, `drawing`, `canvas` and `spacer`, and every other property is a method: `.gap(8.0)`, `.radius(7.0)`, `.hover_fill(c)`. They are all in [el.rt](crates/brille/src/el.rt).
- **Motion** is one method. With `.motion(motion::SNAPPY)`, an element moves to its next place, size and color on a spring, and `.enter(x, y, spring)` brings a new one in. Give such an element a `.key("name")`, so that it is still known when others come and go around it. A key can be used only once in a window.
- **Tokens** for colors, type, springs and corners are in [tok.rt](crates/brille/src/tok.rt). Colors come from `cx.theme`, which is dark or light.
- **Handlers** get the state. `on_press_tx`, `on_key` and `on_submit` also get a `Tx`, which can close the window, copy text, move the focus and change the theme.
- **A canvas** is an element that you draw yourself, for a sheet, a game or a picture. See [canvas.rt](crates/brille/src/canvas.rt).
- **Timers**: `App::every(1.0, |s| s.refresh())` runs again and again, and `App::on_frame` runs before each frame.

[Your own app](#your-own-app) says how to build this one, and there is more in [the guide](docs/guide.md).

## Components

| | |
|---|---|
| ![Dark](docs/images/gallery-dark.png) | ![Light](docs/images/gallery-light.png) |

`brille_kit` has buttons, icon buttons, switches, checkboxes, radio groups, segmented controls, tabs, sliders, steppers, fields, search, selects, menus, menu bars, context menus, dialogs, toasts, file dialogs, cards, lists, callouts, badges, progress bars and sparklines. All of them work from the keyboard. Each is a function that gives an element, so `primary(cx, "Save").key("save").w(120.0)` works as you'd expect. None holds hidden state: you say whether a menu is open.

The [gallery](examples/gallery/src/main.rt) shows all but the menu bars, the context menus and the file dialogs, which [Recto](https://github.com/pb3975/brille-apps/tree/main/recto) has.

## Apps

Six larger apps were made to find out what Brille can't do, and most of what they lacked is in it now. They are in a repository of their own, [brille-apps](https://github.com/pb3975/brille-apps). Each is a program that you can use, and shows how to build something of that kind. The film above shows all but Adder. [Its source](https://github.com/pb3975/brille-apps/tree/main/film) is there too, and so is [the film as a file](https://github.com/pb3975/brille-apps/releases/download/v0.1.0/brille-web.mp4).

| | |
|---|---|
| [![Recto](docs/images/recto.png)](https://github.com/pb3975/brille-apps/tree/main/recto) **[Recto](https://github.com/pb3975/brille-apps/tree/main/recto)** is a word processor for `.docx`. Its pages are a canvas and are laid out as you type. The menus and dialogs around them come from the kit | [![Tally](docs/images/tally.png)](https://github.com/pb3975/brille-apps/tree/main/tally) **[Tally](https://github.com/pb3975/brille-apps/tree/main/tally)** is a spreadsheet for `.xlsx`. A sheet has a million rows, and its canvas draws only those that show, in fonts that Tally brings along |
| [![Iris](docs/images/iris.png)](https://github.com/pb3975/brille-apps/tree/main/iris) **[Iris](https://github.com/pb3975/brille-apps/tree/main/iris)** makes pictures from nodes and wires. It computes them on threads, a little in each frame, so that the window stays quick | [![Helix](docs/images/helix.png)](https://github.com/pb3975/brille-apps/tree/main/helix) **[Helix](https://github.com/pb3975/brille-apps/tree/main/helix)** turns molecules around in 3D. It computes every pixel on the CPU, and a canvas shows the picture |
| [![Sidewinder](docs/images/sidewinder.png)](https://github.com/pb3975/brille-apps/tree/main/sidewinder) **[Sidewinder](https://github.com/pb3975/brille-apps/tree/main/sidewinder)** is a pinball table with a little rattlesnake called Pip. It shows how a game goes: a simulation that runs before each frame, and keys that are held | [![Adder](docs/images/adder.png)](https://github.com/pb3975/brille-apps/tree/main/adder) **[Adder](https://github.com/pb3975/brille-apps/tree/main/adder)** is a calculator that keeps fractions exact and draws graphs. Its modes, its switch and its fields come from the kit, and a graph is a canvas |

## Setting up

You need x86-64 Linux with X11 or XWayland, and a processor with AVX2, which Intel's Core have since 2013 and all of AMD's Ryzen do. Without it, the programs end with "Illegal instruction". A panic ends with those words too, but says before that what happened.

**To try it**, download the gallery and the counter, with curl or from the [release page](https://github.com/pb3975/brille/releases). They are proved, and each is one file that needs no other:

```sh
curl -LO https://github.com/pb3975/brille/releases/download/v0.1.0/brille-0.1.0-x86_64-linux.tar.gz
tar -xzf brille-0.1.0-x86_64-linux.tar.gz
brille-0.1.0-x86_64-linux/brille-gallery
```

The six [apps](#apps) are in a [download of their own](https://github.com/pb3975/brille-apps/releases).

**To build with it**, get the source and a compiler. There are no official builds of Rattle, so this is one that we made from its source, unmodified. You need Bash, git, curl, zstd and a download of 44 MB:

```sh
git clone https://github.com/pb3975/brille.git && cd brille
tools/get-rattle.sh
tools/build.sh examples/gallery && build/dev/gallery
```

**To prove it too**, get what that needs, 0.5 GB more, and start Bazel. It also takes gcc:

```sh
tools/get-rattle.sh --proofs
tools/bazel.sh test //...
```

With 4 threads of a Ryzen 9 9955HX that took 5 minutes. It fits into 16 GB of memory, and needs 13 GB of disk with all that is there by then. `tools/bazel.sh clean --expunge` gives most of that back. `//examples/counter/...` instead of `//...` proves one app and what is below it.

The compiler is of Rattle's commit `3237c14`. Anthropic neither made nor checked this build, and you can [make it yourself](AGENTS.md#making-the-compiler-yourself). The script refuses a file whose SHA-256 isn't the one that it names. With `--proofs`, it also has Bazel take the proofs of Rattle's standard library as checked, since we checked them for that commit. `tools/bazel.sh test --define checked=off //...` checks these too, which took 11 minutes on the same 4 threads.

## Building

| Command | What it does |
|---|---|
| `tools/build.sh examples/gallery` | Builds `build/dev/gallery` in well under a second, **with no proofs**. The compiler says so each time |
| `tools/build.sh --o3 examples/gallery` | The same, optimized, in `build/o3` |
| `tools/test.sh` | Runs the tests, with no proofs |
| `tools/bazel.sh test //...` | Proves Brille and its examples, then builds them and runs the tests |

They work from any folder of the clone, and all paths go from its root. Use the first while you work, and the last for what you ship. A proved program is at `bazel-bin/examples/gallery/gallery`. [AGENTS.md](AGENTS.md#commands) has the commands for working on Brille itself.

## Your own app

[The counter above](#an-app) is also in [examples/counter](examples/counter), with a test. This builds it in your clone of Brille and opens its window:

```sh
tools/build.sh examples/counter && build/dev/counter
```

An app of your own goes into a repository of its own, with Brille in it as a submodule, as [brille-apps](https://github.com/pb3975/brille-apps) is. [The guide](docs/guide.md#your-own-app) has the four files and the commands for that.

## Without a window

Every app has these options, so a script or an agent can use it and see it with no display:

```sh
build/dev/gallery --snap gallery.png --scale 2 --light   # a picture
build/dev/gallery --tree                                 # what is in the window: role, text, key and place
build/dev/gallery --scene dialog --snap dialog.png       # a state that the app named with App::scene
build/dev/gallery --script steps.txt                     # click, type, drag, wait, expect
```

The clock is simulated, so the same script gives the same pixels each time, unless the app reads something that changes, as the monitor does without `--scene demo`. `--help` lists every option and step. In a test, [`Runtime`](crates/brille/src/runtime.rt) does the same from code, as in [the kit's tests](crates/kit/src/tests.rt).

`--size`, `--scale`, `--scene`, `--light` and `--dark` work for a window too. Without `--scale`, a window goes by the variable `BRILLE_SCALE`, or else by the desktop's `Xft.dpi`, also when that changes. If neither is set, on Hyprland with `force_zero_scaling`, as on Omarchy, it asks Hyprland for the scale of the monitor with the focus. What the desktop or Hyprland says is rounded to quarters, from 1 to 4. `BRILLE_SCALE` is taken as it is, from 0.5 to 8. The pointer has the desktop's theme and size.

## What is proved

**The library and its examples have no undefined behavior:** no access out of bounds and no use after free, for example. That includes the code that talks to the display and the one that reads PNG files. The same is proved of [the six apps](https://github.com/pb3975/brille-apps).

For nearly all of the code, this is what safe Rust promises too. What differs is what you have to trust. Rattle also proves the `unsafe` code of its standard library, and the step from the compiler's inner form of a program to its machine code. Among [other things](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL.md), you still trust:

- **The step before that.** Its makers say that it silently miscompiles some programs, and those can still be proved.
- **The proof checker**, and our check of the proofs of Rattle's library, unless you [do that yourself](#setting-up).
- **A model of Linux 6.18 and of some processors.** Nothing checks that yours are like it.

**One crate also does what its contracts say.** That is [`brille_kernel`](crates/kernel), with about 290 lines of arithmetic on whole numbers, contracts and comments included, of about 12,300 in the library without its tests and fonts. None of these functions can panic or go on forever:

- `share` divides a length by a list of weights. If these add up to less than 2<sup>64</sup>, one after the other gets what is left, times its weight, divided by the weights that are left, rounded down. The parts add up to exactly that length if a weight is above 0.
- `clip` gives what two rectangles have in common, and `cover` the least one that has both.
- `offset` is 0, half of the room rounded down, or all of it.
- `topmost` finds the last rectangle of a list that has the point.
- `blend` mixes one channel of two colors, rounds to the nearest value, and stays between the two.
- `fill` sets the pixels it was given, as far as the row goes, and no others.

Layout, painting and the hit test call these functions, and are themselves proved only to be memory safe. So no theorem says that the children of a row fill it, or that a click goes to what is drawn on top.

This is what it doesn't mean:

- An app can still panic, for example on an index out of range, go on forever, or run out of stack or memory.
- Nothing is proved about how things look, or about the X server at the other end.
- Programs from `tools/build.sh` and `tools/test.sh` skip the prover, so they carry no guarantee at all.

## Speed

<img src="docs/images/monitor.png" width="700" alt="A system monitor made with Brille">

This is [the monitor](examples/monitor/src/main.rt), one of the examples. The numbers in the picture are made up, and those below are measured.

On one core of a Ryzen 9 9955HX, which has 16 of them and 32 threads:

| | Optimized | Dev build |
|---|---|---|
| Drawing all of 3200x2000 pixels, by page of the gallery | 2.2 to 3.8 ms | 4.5 to 7.5 ms |
| The same with a dialog over the dimmed page | 7 ms | 30 ms |
| The monitor, live in a window of 860x640, where rows glide to new places each second | 11% of a core | 18% of a core |
| The same at 2x | 16% of a core | 36% of a core |

On Xvfb, the optimized gallery shows its first frame 6 ms after it starts, and takes 6 MB of memory. In a window of 2560x2600 pixels it takes 53 MB. [window.txt](bench/samples/window.txt) has all of these numbers, each with its command.

The first two rows end with the pixels in Brille's memory. Sending them to the X server comes on top, without shared memory so far. For a whole window that took [5 ms](bench/samples/sending.txt) on Xvfb, which is longer than the first row. Usually far less is redrawn, since only the areas that changed are. An app where nothing moves waits for events, and uses no CPU.

[bench](bench/README.md) compares Brille with Rune and GPUI on one scene, a window full of cards. **Both are faster.**

- **Without a graphics card,** on one core of the same computer, Rune draws a frame seven times as fast as Brille when one badge changes, since it keeps what didn't change, and 1.3 times when a badge in every card does, or 1.9 times with the 12 threads that it can use. GPUI has no painter of its own for the CPU, but prepares the first of these frames almost twice as fast.
- **With one,** a GeForce RTX 4060 at its full clock, both draw a frame 4.4 times as fast as Brille does on one core of a Ryzen 9 3900X when every badge changes. When one does, Rune is twice as fast, and GPUI 1.3 times, or 2.5 times if the app tells it to keep the other cards. When Brille has to draw the whole window, as they do each time, they are 7.3 times as fast. Here too, Brille's time ends before the X server gets its pixels, which would make the difference larger.

## Limits

**Accessibility.** Screen readers get nothing. Elements have roles and labels, but only `--tree` shows them. The components work from the keyboard alone.

**The desktop**

- On Wayland it needs XWayland. So far it has only been tested without a screen: on Xvfb, a virtual display, and in scripted sessions of GNOME, KDE, COSMIC, Hyprland, Sway, i3, Openbox and the window managers of Xfce and MATE.
- An app has one window. Its icon is the first letter of its name, or what `App::icon` draws. GNOME shows neither, since it takes icons from installed apps only.
- A touchpad scrolls in the steps of a wheel, since Brille doesn't read XInput 2 yet.
- Files can't be dropped on a window, the middle button doesn't paste what is selected, and dark or light is the app's choice and not the desktop's.
- The clipboard takes text only. A paste is cut after 64 MB, and in a field after 64 KB, and nobody is told. What an app copied is gone when it closes, unless the desktop keeps it.
- On Hyprland a window doesn't follow a change of the monitor's scale, or a move to a monitor with another one, until it is opened again.
- A clock limits frames to 120 a second. They aren't in step with the screen's refresh.
- A window that is minimized draws nothing. One that is covered or on another workspace goes on drawing if the desktop doesn't say so. KDE, COSMIC, Sway and Hyprland don't for another workspace, and only window managers without a compositor do for a covered one.
- There is no sound.

**Text and typing**

- Each character is one glyph, with kerning. There are no ligatures, and no scripts that need shaping or run from right to left, such as Arabic. An accent that is a character of its own doesn't get onto its letter.
- The fonts, Inter and JetBrains Mono, cover most languages of Europe: Latin letters, modern Greek, and the Cyrillic of Russian, Ukrainian and their neighbors. Vietnamese and Kazakh, for example, show boxes, and so do emoji. There is no italic. An app can bring fonts of its own, but a letter that one of them lacks isn't looked for in another.
- Accents can be typed with dead keys. There is no input method and no Compose key, so Chinese, Japanese and Korean can't be typed.
- Only the first two keyboard layouts that are set up work. With the third one on, the first one's letters come, and AltGr with the second one can give the first one's signs.
- A `text` has one font and one color, so a sentence can't have a bold word in it. Outside of fields, text can't be selected. A field has a single line.

**Layout and drawing**

- Rows don't wrap onto a next line. Scrolling goes up and down only, and menus have no menus in them.
- The whole view is built and laid out for each change, so a list of thousands of rows should only have elements for those that show.
- Elements can't animate out, only in. If rounded clips are inside of each other, only the innermost one rounds its corners.
- Pictures are PNG only, with 8 bits for each color, and are written without transparency. On a canvas, text can't be turned.

## Problems

If something is wrong, please [open an issue](https://github.com/pb3975/brille/issues), or see [SECURITY.md](SECURITY.md) for a hole. A `--script` that shows it helps most, or what `--tree` prints. If it is about the window itself, say which desktop you use and at which scale. The six apps have [issues of their own](https://github.com/pb3975/brille-apps/issues).

## License

Brille is under the [Apache License 2.0](LICENSE). As with MIT, you may use it, change it, fork it and sell what you make with it. What it asks is credit: if you pass Brille on, as source or inside an app, keep the license and [NOTICE](NOTICE) with it. If you pass on files that you changed, say so in each of them.

[Inter](fonts/OFL-Inter.txt) and [JetBrains Mono](fonts/OFL-JetBrainsMono.txt) are embedded, both under the SIL Open Font License, which must go along with them too. [fonts/build.py](fonts/build.py) makes the embedded versions, also for an app that brings fonts of its own.

An app also contains Rattle's standard library, so Rattle's [license](https://github.com/anthropics/rattle/blob/main/LICENSE) and [NOTICE](https://github.com/anthropics/rattle/blob/main/NOTICE) go along too, with the licenses of [the projects](https://github.com/anthropics/rattle/blob/main/rattle/NOTICE) that parts of it are from. `tools/package.sh` packs all of them.

[NOTICE](NOTICE) names the other code that is adapted here: from font-rs and puff.c in the library, from Rune in the `hello` example and the benchmark, and from GPUI in the benchmark.
