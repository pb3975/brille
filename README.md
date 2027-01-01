# Brille

[![CI](https://github.com/pb3975/brille/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/pb3975/brille/actions/workflows/ci.yml)

A native UI library for [Rattle](https://github.com/anthropics/rattle), Anthropic's Rust-like language, whose prover checks Brille for memory safety. It is for x86-64 Linux, on X11 or XWayland. It is an alpha, and an AI wrote nearly all of it.

https://github.com/user-attachments/assets/ed5ddaf8-a58d-49e8-b378-1daaaccfff43

A Rattle program drew every frame of this film with Brille's renderer, on the CPU. The apps in it are the real programs, worked by a script and recorded frame by frame, so it isn't in real time. [The film's own page](https://github.com/pb3975/brille-apps/tree/main/film#readme) says what else in it isn't as in a window. It has sound, which starts switched off.

An app is a plain struct, a function from it to elements, and closures that change it. Below that, everything is written in Rattle: Brille lays out, moves and draws on the CPU, and talks to the display over a socket. There is no C library, no browser and no GPU code under it. [How fast that is](bench/README.md) has been measured. A finished app is one static file, of 1.6 MB for the gallery. [Try it](#setting-up): the download needs nothing else, and building an app takes a minute.

- **An alpha** means that it is new, and that anything can still change. Screen readers get nothing from it yet, and Chinese, Japanese, Korean and Arabic don't work. [Limits](docs/limits.md) says what else is missing.
- **The AI is Claude**, by Anthropic, who also make Rattle. It wrote nearly all of the code, the tests and this text. A person chose what to build and directed it.
- **Rattle is a research preview,** and its README says that it isn't maintained. It isn't security audited either, and its makers say that it and its proof checker have known holes. [What is proved](docs/proofs.md), as far as that goes, is memory safety. Safe Rust promises the same for nearly all of this code. About 630 lines of arithmetic are also proved to do what their contracts say, for example that the children of a row don't overlap, and fill it if they can grow. An app can still panic, hang or run out of memory, and nothing is proved about how it looks.
- **The inspiration is [Rune](https://github.com/anomalyco/rune)**, the UI library for Rust.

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

An app of your own goes into a repository of its own, with Brille in it as a submodule, as [brille-apps](https://github.com/pb3975/brille-apps) is. This makes one beside your clone:

```sh
tools/new.sh ../my_app
```

[The guide](docs/guide.md#your-own-app) says what is in it.

## Without a window

Every app has these options, so a script or an agent can use it and see it with no display:

```sh
build/dev/gallery --snap gallery.png --scale 2 --light   # a picture
build/dev/gallery --tree                                 # what is in the window: role, text, key and place
build/dev/gallery --scene dialog --snap dialog.png       # a state that the app named with App::scene
build/dev/gallery --script steps.txt                     # click, type, drag, wait, expect
```

The clock is simulated, so the same script gives the same pixels each time, unless the app reads something that changes, as the [system monitor](examples/monitor/src/main.rt) does without `--scene demo`. `--help` lists every option and step. In a test, [`Runtime`](crates/brille/src/runtime.rt) does the same from code, as in [the kit's tests](crates/kit/src/tests.rt).

`--size`, `--scale`, `--scene`, `--light` and `--dark` work for a window too. Without `--scale`, a window goes by the variable `BRILLE_SCALE`, or else by the desktop's `Xft.dpi`, also when that changes. If neither is set, on Hyprland with `force_zero_scaling`, as on Omarchy, it asks Hyprland for the scale of the monitor that the window is on, or, before it opens, of the one with the focus. It asks again after the window has moved. On any other desktop it then goes by XSETTINGS, which is where COSMIC has its scale, and follows that too. What the desktop or Hyprland says is rounded to quarters, from 1 to 4. `BRILLE_SCALE` is taken as it is, from 0.5 to 8. The pointer has the desktop's theme and size.

## Problems

If something is wrong, please [open an issue](https://github.com/pb3975/brille/issues), or see [SECURITY.md](SECURITY.md) for a hole. A `--script` that shows it helps most, or what `--tree` prints. If it is about the window itself, say which desktop you use and at which scale. The six apps have [issues of their own](https://github.com/pb3975/brille-apps/issues).

## License

Brille is under the [Apache License 2.0](LICENSE). As with MIT, you may use it, change it, fork it and sell what you make with it. What it asks is credit: if you pass Brille on, as source or inside an app, keep the license and [NOTICE](NOTICE) with it. If you pass on files that you changed, say so in each of them.

[Inter](fonts/OFL-Inter.txt) and [JetBrains Mono](fonts/OFL-JetBrainsMono.txt) are embedded, both under the SIL Open Font License, which must go along with them too. [fonts/build.py](fonts/build.py) makes the embedded versions, also for an app that brings fonts of its own.

An app also contains Rattle's standard library, so Rattle's [license](https://github.com/anthropics/rattle/blob/main/LICENSE) and [NOTICE](https://github.com/anthropics/rattle/blob/main/NOTICE) go along too, with the licenses of [the projects](https://github.com/anthropics/rattle/blob/main/rattle/NOTICE) that parts of it are from. `tools/package.sh` packs all of them.

[NOTICE](NOTICE) names the other code that is adapted here, from font-rs and puff.c.
