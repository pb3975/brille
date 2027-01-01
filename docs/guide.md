# Building an app with Brille

This is for whoever writes an app, a person or an agent. The [README](../README.md) shows what an app looks like, and how to get Brille and Rattle. The sources are short and say the rest: [el.rt](../crates/brille/src/el.rt) has every property of an element, [canvas.rt](../crates/brille/src/canvas.rt) the painter, [input.rt](../crates/brille/src/input.rt) what a handler gets, [app.rt](../crates/brille/src/app.rt) the window, [tok.rt](../crates/brille/src/tok.rt) the colors and type, and [the kit](../crates/kit/src) the components. [The monitor](../examples/monitor/src/main.rt) is a small app that is complete.

## Your own app

An app is a repository with Brille in it as a submodule, so that each version of it says which version of Brille it needs. For a try, a folder in a clone of Brille is enough, as [the counter](../examples/counter) is. The tools are at `tools/` there.

One command in a clone of Brille makes such a repository, with the counter for a start. The app is named like the folder:

```sh
tools/new.sh ../my_app
```

That is the same as what follows. By hand, in a new folder:

```sh
git init
git submodule add https://github.com/pb3975/brille.git
cp -r brille/examples/counter/src .
```

This copy of Brille needs Rattle too: `brille/tools/get-rattle.sh` gets it, with `--proofs` if you want to prove your app. If you have it in another clone already, link that instead: `ln -s /PATH/TO/brille/.toolchain brille/.toolchain`.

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

- The first proof is one of Brille too. It took 2 minutes on 4 threads of a Ryzen 9 9955HX, and 11 GB of disk with the toolchain. After that, only what you change is proved again.
- `brille/tools/test.sh FOLDER` runs the tests of one crate.
- Painting takes twice as long without `--o3`, or without `o3 = True` in the rule of a proved program.
- All tools take the nearest folder upward with a `MODULE.bazel` as the root, so they work from any folder of the repository. Without that file, call them from the root. All paths go from there, and `build/` is there too.
- Bazel also writes `MODULE.bazel.lock`. Commit it with the other files.
- Whoever clones your app needs `git clone --recurse-submodules`.

[brille-apps](https://github.com/pb3975/brille-apps) is a repository of this kind.

## A crate

An app can have more crates. Each is a folder with a `BUILD.bazel` and a `src/main.rt`, or a `src/lib.rt` if it is for others to use. Its rule is `rattle_binary`, or for others `rattle_library`, which has no `o3`, as in [the kit's](../crates/kit/BUILD.bazel). The rule's name is the crate's name, and so an identifier, and no two crates of a program can share one. Every dependency in `deps` is on a line of its own, since `tools/build.sh` reads them too. It knows two kinds: `"//folder"` is a crate in the same repository, and `"@brille//crates/kit:brille_kit"` one of Brille's, from anywhere. After the colon is the crate's name. Without a colon, the crate must be named like its folder. More modules are more files in `src/`, with `mod name;` in `main.rt`. If it has tests, it needs the rule `rattle_test` too, as the counter has, or `tools/bazel.sh test //...` leaves them out.

Give the first rule `const_eval = True` if a `const` or a `static` calls a function of another crate, the standard library included, as `const BIG: Font = Font::new(..)` and `static COUNT: AtomicUsize = AtomicUsize::new(0)` do, or if there is a `thread_local!`. Builds without proofs don't need it, and `tools/bazel.sh test //...` fails without it.

## The language

A crate whose `main.rt` or `lib.rt` starts with `#![dialect(Rust)]` is Rust to read and to write. Its other files don't need the line. If it is missing, the compiler doesn't say so, but gives errors such as `` `State` doesn't implement `Drop` ``. You have most of `std`: collections, strings, files, threads, `Rc`, `RefCell`, iterators and closures. There are no outside crates. Rattle's [reference](https://github.com/anthropics/rattle/blob/main/rattle/docs/REFERENCE.md) has a list of what is missing. If the compiler refuses something that Rust takes, its message says what, and writing it more plainly is nearly always enough.

- **No `unsafe`.** Rattle proves that code without it has no undefined behavior, and nearly always there is nothing for you to write. But the system calls in `std::os::linux` have conditions that only the prover checks: the count that `poll` gets has to fit its list, for example. A build without proofs takes a wrong one and can corrupt memory, though no `unsafe` is in sight. If the prover can't see by itself that a call is right, it needs [a proof](../crates/brille/proofs/Lib.antt), as Brille's own call of `poll` has.
- A panic ends the program, as an index out of range does, or an integer that overflows. Use `get`, `checked_add`, `saturating_sub` or `wrapping_mul` where a value comes from outside.
- `include_bytes!` and a build script aren't there. Text can come from a file with `include_str!`. Other data goes in the source, as in [faces.rt](../crates/paint/src/faces.rt).
- A `static` that holds about 10,000 numbers or bytes, or more, such as a font, can't be proved yet when another crate reads it. Keep it private, and give it out with a function.

## State, view, handlers

The view is a function from the state to elements. It runs again after each event, so it has to be quick, and it can't change the state. All of it is built and laid out each time: nothing keeps a part of the window that didn't change, though the texts in it are measured only once. A few hundred rows are fine, but a thousand with a few parts each take about 3 ms, and 10,000 took 100 ms. A longer list is a `long_list` of the kit, which has elements only for the rows near those that show, as in the monitor. With it, the same 10,000 took 0.3 ms ([how that was measured](../bench/README.md#one-frame)). Or draw it on a canvas. Handlers change the state. What a view would compute again each time belongs in the state, worked out when what it depends on changes. Where only the view knows enough, as for a picture at the window's scale, a `RefCell` in the state can keep it.

A handler has to own what it captures, so give it an index or an id rather than a reference. Large data that many places share goes in an `Rc`.

Give a `key` to every element that a test, a script or a person's focus has to find again. A key is used once in a window. If two elements have the same one, the second is drawn in the first one's place and can't be pressed. `--tree` says which that is. An element without a key is known by its place among the others. So a button that something comes and goes above needs one too, as below an error that shows when a field is left. Without it, a click on it can get lost. So does a button in each row of a list that can change its order, or a click can go to the row that is in that place by then.

## A canvas

`canvas(cx, "sheet", |p| ..)` is an element that you draw yourself. `p.width` and `p.height` are the room that the layout gave it, so give it `.grow(1.0)`, `.full()` or `.size(w, h)`. All lengths are points from its corner.

- Draw only what can be seen. A sheet of a million rows draws the forty that show.
- `rect`, `round` and `border` are put on whole pixels, so that lines are sharp. `circle`, `ring`, `line`, `stroke` and `polygon` aren't, so that they move smoothly. Set `p.snaps = false` for boxes that move.
- What never changes can be drawn once, with `canvas::picture(cx.fonts(), w, h, cx.scale, ground, |p| ..)`, kept as `Picture::new(..)` of that, and shown with `p.image(&picture, rect)`. That is a copy, and so much quicker than drawing it again.
- For pixels that you compute, make a `Pixmap::from_pixels(w, h, data)`, each pixel being `0xffRRGGBB`, and show it the same way. Threads can compute the `Vec<u32>`.
- Children of a canvas go on top of it. That is how to put a text field over a cell, with `.absolute(x, y)`.
- `.on_pointer` gets every button, with positions from the canvas's corner, the number of clicks and the keys that are held. `.on_wheel` gets the wheel both ways, and Ctrl with it means zoom. A notch is 60 points. A touchpad gives many small parts of that instead, so add them up if you need whole steps, and often goes both ways at once: `dx` and `dy` can both be set.
- `cx.has_focus("sheet")` says whether to draw a caret or a strong selection, and `.no_ring()` takes away the ring around it.
- It draws while the view runs, with the size from the last layout. If one canvas shows what another's size decides, ask for that with `cx.size` in both.
- A canvas that takes keys needs `.focusable(true)`, and `.autofocus()` if it should have them from the start. If nothing has the focus, keys go to the root's `on_key`.

`cx.size("key")` gives any element's size, and `cx.text_width(font, text)` that of text. A handler that measures text needs fonts in the state: make them with `Rc::new(Fonts::new())`, and give the same ones to `App::fonts`.

## Fields and lists

- An `on_change` that corrects what was typed, as `*` to `×`, does it with `TextEdit::amend`, so that undo still works.
- `on_change` and `on_submit` may be on the field or on anything around it, so one `on_submit` serves a whole form.
- While something `.modal()` is open, as the kit's menus and dialogs are, the page behind it gets no keys, no clicks, no wheel and no pastes, also where it can be seen. A note with a button that has to work then belongs in the dialog.
- `on_blur` may be on the field or on a box around some. A box hears it once the focus has left all that is in it.
- A press on a button takes the focus from a field. Tools that change what is written there say `.leaves_focus()`, and the field keeps it.
- Pastes fill a field up to 64 KB. The rest is left out, and a notice below the field tells the person, until the next key, click or paste. Longer text needs a canvas with `on_paste`, as Recto's pages have. That gets at most 64 MB from another app, with a notice too if there was more, and `tx.is_partial()` tells the app. `--tree` shows a notice as `alert`, and `includes` finds it.
- An `on_key` around a field hears only the keys that the field doesn't use. `cx.is_typing()` says whether a field has the focus, for single letters that do something elsewhere.
- `on_dismiss_tx` is for a list that gives the focus back when it closes. In the handler that opens it, leave the focus alone: `tx.focus` is stronger than `.autofocus()`.
- Ctrl+C with nothing selected isn't used by a field, so the root's `on_key` can copy what the window is about.
- Fields also know Ctrl+Insert, Shift+Delete and Shift+Insert, to copy, cut and paste. An app whose canvas copies has to take the first two itself. Shift+Insert gives it the text by `on_paste`, as Ctrl+V does.
- A right click gives its place to `.on_menu`, and so do the Menu key and Shift+F10 for what has the focus. Keep that place in the state, and show the kit's `context_menu` there.
- `.scroll()` goes along the element's own axis: up and down in a `col`, left and right in a `row`. The wheel goes sideways with Shift, and a turn along the other axis, or at the end of what scrolls, goes to the one around it. A plain `el` is a row too, so what scrolls up and down has to be a `col`. The Left and Right keys scroll a row, and Up, Down, Page Up and Page Down a column.
- `long_list(cx, "rows", count, 30.0, Some(s.chosen), |i| ..)` is for thousands of rows of one height. [Its comment](../crates/kit/src/surface.rt) says how many it can have, and what an `on_key` does to get to a row that isn't there yet. To do the same for something else, ask `cx.scrolled("key", step)` how many steps of that length an element is scrolled.
- `.scroll_to_end()` is for a log or a chat: it stays at the end as more comes, unless a person has scrolled away.
- An app can have fonts of its own: `fonts/build.py` makes a `faces.rt` from `.ttf` files, `Fonts::add` takes each face and gives its number for `Font::new`, and `App::fonts` hands them to the window. [Tally's type_.rt](https://github.com/pb3975/brille-apps/blob/main/tally/src/type_.rt) is all of that in a few lines.
- The fonts have the letters of most languages of Europe, Greek and Cyrillic ones too, and a few signs, but no emoji. `Fonts::has` says whether a character is there, and a test can check a whole window with it, as [Adder's](https://github.com/pb3975/brille-apps/blob/main/adder/src/tests.rt) does.

## Things that move

For an interface, use `.motion(spring)` and `.enter(..)`, and nothing else. For a game or a simulation, `App::on_frame(|s, dt| ..)` runs before each frame, and gives whether there is more to come. The window draws as often as the screen shows a new picture, so 60 times a second on most and 240 on some. It draws nothing while it is minimized, or hidden in another way that the desktop tells, and otherwise it depends on the desktop: in Sway it is one frame a second, and [elsewhere](limits.md#the-desktop) it can be all of them. What has to go on then belongs in a timer or a thread. A simulation has to give the same result at any rate, so step it by a fixed time, and keep the rest of `dt` for the next frame.

For keys that are held, note them in `on_key` and forget them in `on_key_up`. A held key repeats, so `on_key` comes several times.

A game pauses when its window loses the keyboard, since nobody can play it then. `cx.is_active()` says whether the window has it, and the view, which runs again when that changes, notes the pause in the state:

```rust
struct Game {
    had_keys: Cell<bool>,
    is_paused: Cell<bool>,
    // ..
}

fn view(s: &Game, cx: &Cx) -> El<Game> {
    let has_keys = cx.is_active();
    if s.had_keys.replace(has_keys) && !has_keys {
        s.is_paused.set(true);
    }
    // ..
}
```

`on_frame` gives false while `is_paused` is set, and the window sleeps. A key or a button takes it back. Only the change counts, since a click on "Resume" can come before the keyboard does. Do this in the view and not in `on_frame`, which doesn't run while the window is minimized. Runs without a window always have the keyboard, and in a test `runtime.set_active(false)` takes it away.

## Threads

Work that takes longer than a frame goes to a thread, with `std::thread::spawn` and a channel. A window with nothing to do sleeps, so the thread wakes it when it has something: make a `Waker`, give a clone to the thread, and the waker to `App::on_wake(&waker, |s, tx| ..)`, which takes what came. The state stays in the window's own thread, so it needs no lock.

In a script, `wake SECONDS` waits for this in real time.

## Files

`App::on_open` gets the files that the command line names, and can set the title. `--help` then says by itself that the app takes them. `FilePicker` and `file_picker` in the kit are the dialogs to open and to save. `App::on_close` can ask about unsaved work first. Menus and lists that are open have closed by themselves before it runs. `Tx::quit` doesn't run it, so a Ctrl+Q has to ask by itself. `Tx::title` changes the window's title, and `App::icon` draws its icon.

Read files as if they were made to do harm. A bad one gives an error that the person sees, never a panic.

## Seeing and testing it without a window

Every app has `--snap`, `--tree`, `--script`, `--scene` and `--bench`: see `--help`. A script can use canvases with `point KEY X Y` and then `press`, `double`, `menu`, `down` and `up`. `expect TEXT` finds text on a canvas too, and wants all of it; `includes TEXT` is happy with a part.

- Give an app a few `scene`s, so that a picture of each state is one command away. **Look at the pictures**, at `--scale 1` and `2`, dark and light, and in a small window.
- `--snap` waits until nothing moves. For a game, say how long with `--wait 2`. The step `snap` of a script doesn't wait, so put `settle` before it.
- `build/o3/NAME --bench 5` prints how long each frame takes. A frame has 8 ms at 120 a second. Aim for 4 in all.
- Tests with `#[test]` can test a module by itself, or the whole app with `Runtime`, as in [the kit's tests](../crates/kit/src/tests.rt).

## Looks

- Colors come from `cx.theme`, so that dark and light both work. What has its own colors, as a page or a game does, is the exception.
- `.color(..)` and `.font(..)` hold for all that is inside, unless that has its own.
- A column makes its children as wide as itself. `.fit()` keeps one as wide as what is in it.
- Use the type styles in `tok::type_`, the radii in `tok::radius`, and gaps that are multiples of 4.
- One main button in a window, and one accent color. Lines and shadows are faint. Text that matters less is `muted`, and not smaller and smaller.
- Everything that the pointer can do has a key or a visible button, and everything that takes the pointer says so with a cursor or with how it looks under it.
- Words are short and plain. An error says what happened and what to do.
