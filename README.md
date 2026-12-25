# Brille

[![CI](https://github.com/pb3975/brille/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/pb3975/brille/actions/workflows/ci.yml)

A native UI library for [Rattle](https://github.com/anthropics/rattle), in the spirit of what [Rune](https://github.com/anomalyco/rune) is for Rust. An app is a plain struct, a function from it to elements, and closures that change it.

**This is an alpha.** It is new, few people have used it, and anything can still change. Keep a copy of the documents that you open with its apps.

**An AI wrote nearly all of the code**, the tests and this text: Claude, by Anthropic, who also make Rattle. A person chose what to build and directed it.

![A system monitor made with Brille](docs/images/monitor.png)

Brille is written in Rattle from the pixels up. It draws the shapes and the text itself, and talks to the X11 display over a socket, so there is no C library, no browser and no GPU code under it. A finished app is one static file, of 1.5 MB for the gallery.

Rattle's prover checks every crate, for memory safety at least. See [what is proved](#what-is-proved), and what isn't.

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

The [gallery](examples/gallery/src/main.rt) shows all but the menu bars, the context menus and the file dialogs, which [Folio](https://github.com/pb3975/brille-apps/tree/main/folio) has.

## Apps

Six larger apps were made to find out what Brille can't do, and most of what they lacked is in it now. They are in a repository of their own, [brille-apps](https://github.com/pb3975/brille-apps). Each is a program that you can use, and shows how to build something of that kind.

| | |
|---|---|
| [![Folio](docs/images/folio.png)](https://github.com/pb3975/brille-apps/tree/main/folio) **[Folio](https://github.com/pb3975/brille-apps/tree/main/folio)** is a word processor for `.docx`. Its pages are a canvas and are laid out as you type. The menus and dialogs around them come from the kit | [![Tally](docs/images/tally.png)](https://github.com/pb3975/brille-apps/tree/main/tally) **[Tally](https://github.com/pb3975/brille-apps/tree/main/tally)** is a spreadsheet for `.xlsx`. A sheet has a million rows, and its canvas draws only those that show, in fonts that Tally brings along |
| [![Iris](docs/images/iris.png)](https://github.com/pb3975/brille-apps/tree/main/iris) **[Iris](https://github.com/pb3975/brille-apps/tree/main/iris)** makes pictures from nodes and wires. It computes them on threads, a little in each frame, so that the window stays quick | [![Helix](docs/images/helix.png)](https://github.com/pb3975/brille-apps/tree/main/helix) **[Helix](https://github.com/pb3975/brille-apps/tree/main/helix)** turns molecules around in 3D. It computes every pixel on the CPU, and a canvas shows the picture |
| [![Sidewinder](docs/images/sidewinder.png)](https://github.com/pb3975/brille-apps/tree/main/sidewinder) **[Sidewinder](https://github.com/pb3975/brille-apps/tree/main/sidewinder)** is a pinball table with a little rattlesnake called Pip. It shows how a game goes: a simulation that runs before each frame, and keys that are held | [![Adder](docs/images/adder.png)](https://github.com/pb3975/brille-apps/tree/main/adder) **[Adder](https://github.com/pb3975/brille-apps/tree/main/adder)** is a calculator that keeps fractions exact and draws graphs. Its modes, its switch and its fields come from the kit, and a graph is a canvas |

## Setting up

Everything here is for x86-64 Linux and a processor with AVX2, which Intel's Core have since 2013 and all of AMD's Ryzen do. Without it, the programs end with "Illegal instruction".

**To try it**, download the gallery, the monitor and the six apps. They are proved, and each is one file that needs no other:

```sh
curl -LO https://github.com/pb3975/brille/releases/download/v0.1.0/brille-0.1.0-x86_64-linux.tar.gz
tar -xzf brille-0.1.0-x86_64-linux.tar.gz
brille-0.1.0-x86_64-linux/gallery
```

**To build with it**, get the source and a compiler that is ready to use. That takes Bash, git, curl, zstd and a download of 44 MB:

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

On 4 threads of a Ryzen 9 9955HX that took 24 minutes, and it fits into 16 GB of memory. It takes 26 GB of disk in all. `//apps/adder/...` instead of `//...` proves one app and what is below it, which is much less. `tools/bazel.sh clean --expunge` gives most of the disk back.

Rattle has no official builds, so the compiler is one that we made from its commit `3237c14`, unmodified. Anthropic neither made nor checked it. The script refuses a file whose SHA-256 isn't the one that it names. It also has Bazel take the proofs of Rattle's standard library as checked, since we checked them for that commit. `tools/bazel.sh test --define checked=off //...` checks these too. That took 46 minutes, while the computer was busy with other work.

**To trust none of that**, make the compiler yourself, once. This needs [rustup](https://rustup.rs) and 32 GB of memory:

1. Clone [Rattle](https://github.com/anthropics/rattle) into `.toolchain/rattle-src`, at commit `3237c14`, and [build its compiler](https://github.com/anthropics/rattle/blob/main/rattle/README.md#building-from-source), which makes `.toolchain/rattle-src/rattle/build/rattle`. Rattle's own estimate is four to six hours on 12 cores. If your system's coreutils aren't GNU's, as on recent Ubuntu, put GNU's first in the `PATH`.
2. Link it to where the scripts look: `mkdir -p .toolchain/bin && ln -s ../rattle-src/rattle/build/rattle .toolchain/bin/rattle`
3. Run `tools/library.sh`, which builds Rattle's standard library, with no proofs. It took under 3 minutes on 32 cores. This and the proofs need [Bazelisk](https://bazel.build/install/bazelisk), installed as `bazel`.

## Building

| Command | What it does |
|---|---|
| `tools/build.sh examples/gallery` | Builds `build/dev/gallery` in well under a second, **with no proofs** |
| `tools/build.sh --o3 examples/gallery` | The same, optimized, in `build/o3` |
| `tools/test.sh` | Runs the tests, with no proofs |
| `tools/window_test.py` | Uses `build/dev/gallery` in a real X11 window, and compares every pixel with a headless run. Build that first. Needs Xvfb and xdotool |
| `tools/outside_test.sh` | Makes an app in an empty folder as [the next part](#your-own-app) says, and builds and tests it. With `--proofs`, Bazel proves it too |
| `tools/bazel.sh test //...` | Proves everything, then builds it and runs the tests. `//examples/monitor/...` is one app and what is below it |

They work from any folder of the clone, and all paths go from its root. Use the first while you work, and the last for what you ship. A proved program is at `bazel-bin/examples/gallery/gallery`. Give your own app's rule `o3 = True`, as the examples have, since painting takes twice as long without it.

## Your own app

**To try one now**, take [the counter above](#an-app). It is also in [examples/counter](examples/counter), with a test. This builds it in your clone of Brille and opens its window:

```sh
tools/build.sh examples/counter && build/dev/counter
```

**An app of your own** goes into a repository of its own, with Brille in it as a submodule. So each version of the app says which version of Brille it needs, and the tools build what is in the repository that you call them from. In a new folder, with the counter for a start:

```sh
git init
git submodule add https://github.com/pb3975/brille.git
cp -r brille/examples/counter/src .
```

This copy of Brille needs Rattle too. If you have [set that up](#setting-up) in another clone, link it: `ln -s /PATH/TO/brille/.toolchain brille/.toolchain`. If not, set it up in `brille/`.

Then add four files. `BUILD.bazel` names the app and what it needs, each on a line of its own:

```python
load("@rattle//bazel:rules.bzl", "rattle_binary", "rattle_test")

rattle_binary(
    name = "counter",
    o3 = True,
    deps = [
        "@brille//crates/brille",
        "@brille//crates/kit:brille_kit",
        "@rattle//library/std",
    ],
)

rattle_test(
    name = "test",
    crate = ":counter",
)
```

`MODULE.bazel` says where Bazel finds Brille and Rattle:

```python
module(name = "counter")

bazel_dep(name = "brille")
local_path_override(
    module_name = "brille",
    path = "brille",
)

bazel_dep(name = "rattle")
local_path_override(
    module_name = "rattle",
    path = "brille/.toolchain/rattle-src/rattle",
)
```

`.bazelignore` keeps Bazel's `//...` out of Brille's folder:

```
brille
build
```

And `.gitignore` leaves out what was built:

```
build/
bazel-*
```

These are the commands. The `.` stands for the app in the root of the repository:

```sh
brille/tools/build.sh . && build/dev/counter   # builds it with no proofs, and opens its window
brille/tools/build.sh --o3 .                   # the same, optimized, in build/o3
brille/tools/test.sh                           # runs the tests, with no proofs
brille/tools/bazel.sh test //...               # proves it and all that is below it, and runs the tests
bazel-bin/counter                              # the proved program
```

- The first proof takes some minutes and about 10 GB of disk, since it is one of Rattle's library and of Brille too. After that, only what you change is proved again.
- Only Bazel reads `MODULE.bazel` and `.bazelignore`. The other tools take the nearest folder upward with a `MODULE.bazel` as the root, so they work from any folder of the repository. Without that file, call them from the root.
- An app can have more crates, each in a folder with a `BUILD.bazel`. One that others use has a `src/lib.rt` instead of `src/main.rt`, and its rule is `rattle_library`, which has no `o3`, as in [the kit's](crates/kit/BUILD.bazel). They depend on it as `"//folder"` if it is named like its folder, and as `"//folder:name"` if not. No two crates can have the same name.
- Bazel also writes `MODULE.bazel.lock`. Commit it with the other files.
- Whoever clones your app needs `git clone --recurse-submodules`.

[brille-apps](https://github.com/pb3975/brille-apps) is a repository of this kind.

## Without a window

Every app has these options, so a script or an agent can use it and see it with no display:

```sh
build/dev/gallery --snap gallery.png --scale 2 --light   # a picture
build/dev/gallery --tree                                 # every element, with its role, text, key and place
build/dev/gallery --scene dialog --snap dialog.png       # a state that the app named with App::scene
build/dev/gallery --script steps.txt                     # click, type, drag, wait, expect
```

The clock is simulated, so the same script gives the same pixels each time. `--help` lists every option and step. `--size`, `--scale`, `--scene`, `--light` and `--dark` work for a window too. Without `--scale`, a window goes by the variable `BRILLE_SCALE`, or else by the desktop's `Xft.dpi`, also when that changes. The pointer has the desktop's theme and size. In a test, [`Runtime`](crates/brille/src/runtime.rt) does the same from code, as in [the kit's tests](crates/kit/src/tests.rt).

## What is proved

| Crate | What the prover checks |
|---|---|
| [`brille_kernel`](crates/kernel) | It does what its contracts say. Shares of a row add up to exactly its width, a blend is the right rounding of the two colors and lies between them, a click goes to the topmost element under it, and a fill writes only the pixels it was given |
| `brille_paint`, `brille`, `brille_kit` and the examples | They have no undefined behavior: no access out of bounds and no use after free, for example. That includes the X11 code |

Of the six apps, the same is proved as of the examples, in [their repository](https://github.com/pb3975/brille-apps).

This is what it doesn't mean:

- An app can still panic, for example on an index out of range, or loop forever.
- Nothing is proved about how things look, or about the X server at the other end.
- Programs from `tools/build.sh` and `tools/test.sh` skip the prover, so they carry no guarantee.
- What Rattle itself has to trust is in [its threat model](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL.md).

## Speed

On a 32-core desktop, using one core:

| | Optimized | Dev build |
|---|---|---|
| Drawing all of 3200x2000 pixels, by page of the gallery | 2 to 5 ms | 5 to 11 ms |
| The same with a dialog over the dimmed page | 8 ms | 30 ms |
| The monitor, live, where rows glide to new places each second | 12% of a core | 19% of a core |
| The same at 2x | 20% of a core | 43% of a core |

Usually far less is redrawn, since only the areas that changed are. An app where nothing moves waits for events, and uses no CPU.

[bench](bench/README.md) compares Brille with Rune and GPUI on one scene. Those two draw on a graphics card, and are faster: about four times when everything changes, and up to one and a half times when little does.

## Limits

- **X11 only.** On a Wayland desktop it needs XWayland. So far it has only been tested without a screen: on Xvfb, a virtual display, and in scripted sessions of GNOME, KDE, Sway, i3, Openbox and the window managers of Xfce and MATE.
- **One window** for each app. Its icon is the first letter of its name, or what `App::icon` draws. GNOME shows neither, since it takes icons from installed apps only.
- **Text** covers most languages of Europe: Latin letters, modern Greek, and the Cyrillic of Russian, Ukrainian and their neighbors. Vietnamese and Kazakh, for example, show boxes. The faces are Inter and JetBrains Mono, with no italic. An app can bring faces of its own, as Folio and Tally do. A letter that a face lacks shows as a box, and isn't looked for in another.
- **Typing**: accents can be typed with dead keys. There is no input method and no Compose key, so Chinese, Japanese and Korean can't be typed.
- **Keyboard layouts** can be switched while an app runs, but only the first two that are set up. With the third one on, the first one's letters come. If three are set up, AltGr with the second one can give the first one's signs.
- **Fields** hold a single line in one color. Folio's pages and Tally's cells are canvases.
- **A `text`** has one font and one color, so a sentence can't have a bold word in it. Outside of fields, text can't be selected.
- **Rows** don't wrap onto a next line.
- **Scrolling** goes up and down only, and menus have no menus in them.
- **Pictures** are read and written as PNG only. On a canvas, text can't be turned.
- **Long lists**: the whole view is laid out for each change, so a list of thousands of rows should only have elements for those that show.
- **The clipboard** takes text only. A paste takes the first 64 MB of it, and a field, which is a single line, only what fills it up to 64 KB. What an app copied is gone when it closes, unless the desktop keeps it.
- **Rounded clips** don't nest: only the innermost one rounds its corners.
- **Elements can't animate out**, only in.
- **Frames** are limited to 120 a second by a clock, and aren't in step with the screen's refresh. There are none while a window is minimized. One that is covered or on another workspace goes on drawing if the desktop doesn't say so. KDE and Sway don't for another workspace, and only window managers without a compositor do for a covered one.
- **Accessibility**: elements have roles and labels, which `--tree` prints, but screen readers don't get them.

## Problems

If something is wrong, please [open an issue](https://github.com/pb3975/brille/issues), or see [SECURITY.md](SECURITY.md) for a hole. A `--script` that shows it helps most, or what `--tree` prints. If it is about the window itself, say which desktop you use and at which scale.

## License

Brille is under the [Apache License 2.0](LICENSE). As with MIT, you may use it, change it, fork it and sell what you make with it. What it asks is credit: if you pass Brille on, as source or inside an app, keep the license and [NOTICE](NOTICE) with it. If you pass on files that you changed, say so in each of them.

[Inter](fonts/OFL-Inter.txt) and [JetBrains Mono](fonts/OFL-JetBrainsMono.txt) are embedded, both under the SIL Open Font License, which must go along with them too. [fonts/build.py](fonts/build.py) makes the embedded versions, also for an app that brings fonts of its own.

An app also contains Rattle's standard library, which is under the Apache License too. So Rattle's [license](https://github.com/anthropics/rattle/blob/main/LICENSE) and [NOTICE](https://github.com/anthropics/rattle/blob/main/NOTICE) go along with an app as well. Some parts of that library are from other projects, under licenses such as MIT that ask for the same. [This list](https://github.com/anthropics/rattle/blob/main/rattle/NOTICE) says which, and where their licenses are.

The `hello` example and the benchmark adapt code from Rune, which is under the [MIT License](bench/LICENSE-Rune.txt). Neither is a part of the library.
