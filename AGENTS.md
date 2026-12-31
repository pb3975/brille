# Working on Brille

[The guide](docs/guide.md) says how to write an app, what Rattle's Rust dialect lacks, and how to see and test a window without a display. Read it first. Before you change a contract or a proof, read Rattle's own guide for that, `.toolchain/rattle-src/skills/rattle/SKILL.md`.

## Layout

| Path | What it holds |
|---|---|
| `crates/kernel` | The arithmetic below all else: lengths and places in a row, blending, hit tests, fills. Contracts are in `src/`, their terms in `specs/`, the proofs in `proofs/` |
| `crates/paint` | Shapes, fonts, text, pictures and PNG, drawn on the CPU |
| `crates/brille` | Elements, layout, motion, input and the window. `x11/` speaks to the display, and `headless.rt` runs an app without one |
| `crates/kit` | The components: buttons, menus, dialogs and the rest |
| `examples` | `counter`, whose code is in the README, `hello`, `gallery` with the components, and `monitor` |
| `bench` | How fast Brille is: a scene to measure, a script and its results |
| `fonts` | The fonts' licenses, and the script that makes the embedded versions |
| `tools` | Everything below. `harness` is the program that runs a crate's tests, and `probe` an app for `window_test.py` and `touchpad_test.py` |

The six larger apps and the film are in [brille-apps](https://github.com/pb3975/brille-apps), which has this repository as a submodule. Its scripts use those in `tools`, so try them there too if you change one.

Only `crates/kernel` has contracts. The rest is in the Rust dialect, for which the prover shows memory safety nearly by itself: one call of `poll` in `crates/brille` has a proof by hand. No test tells you if such a call is wrong, only the prover does.

## Commands

[The README](README.md#building) has those that build, test and prove everything. For one crate, they are `tools/test.sh crates/kit` and `tools/bazel.sh test //crates/kit/...`, which also proves what is below it. The others:

| Command | What it does |
|---|---|
| `tools/window_test.py` | Uses `build/dev/gallery` in a real X11 window, and compares every pixel with a headless run. Build that first. It also builds a small app of its own, `tools/probe`. Needs Python, Xvfb, xdotool and setxkbmap |
| `tools/touchpad_test.py` | Scrolls in real windows with a virtual touchpad, in a Sway that has no screen, since Xvfb has none. CI doesn't run it, so do so when you change how the pointer is read. Build the gallery first. Needs Python, Sway, XWayland, grim and xdotool |
| `tools/outside_test.sh` | Makes an app in an empty folder as [the guide](docs/guide.md#your-own-app) says, word for word and with the last commit, and builds and tests it. It also checks that `tools/new.sh` makes the same. With `--proofs`, Bazel proves it too |
| `tools/new.sh` | Makes a repository for a new app, with the counter for a start |
| `tools/get-rattle.sh` | Gets the compiler and its library, for all but proving. With `--proofs`, for proving too |
| `tools/package.sh` | Proves and packs the programs of a release, which are in `tools/packed.txt` |
| `tools/library.sh` | Builds Rattle's library from its source, if you have made the compiler yourself |
| `tools/pack-rattle.sh` | Makes the files that `tools/get-rattle.sh` gets, once for each version of Rattle |

Several clones can share a toolchain: link `.toolchain` to that of the first.

## Making the compiler yourself

This is for whoever doesn't want to trust ours, and for a new version of Rattle. It takes [rustup](https://rustup.rs) and 32 GB of memory. Begin with a new clone of Brille, or move `.toolchain` away, since what `tools/get-rattle.sh` puts there would be in the way.

1. Clone [Rattle](https://github.com/anthropics/rattle) into `.toolchain/rattle-src`, at commit `3237c14`, and [build its compiler](https://github.com/anthropics/rattle/blob/main/rattle/README.md#building-from-source), which makes `.toolchain/rattle-src/rattle/build/rattle`. Rattle's own estimate is four to six hours on 12 cores. If your system's coreutils aren't GNU's, as on recent Ubuntu, put GNU's first in the `PATH`.
2. Link it to where the scripts look: `mkdir -p .toolchain/bin && ln -s ../rattle-src/rattle/build/rattle .toolchain/bin/rattle`
3. Run `tools/library.sh`, which builds Rattle's standard library, with no proofs. It took under 3 minutes on the 32 threads of a Ryzen 9 9955HX. This and the proofs need [Bazelisk](https://bazel.build/install/bazelisk), installed as `bazel`.

`tools/bazel.sh test //...` then checks the proofs of Rattle's library too.

## CI

`.github/workflows/ci.yml` runs on each push to `main` and on each pull request. One job builds, tests, drives a real window under Xvfb, and makes an app as the guide says. The other proves everything. Once a week and when it is started by hand, that one also checks the proofs of Rattle's own library. Both use GitHub's own runners, which cost nothing for a public repository.

## Releases

A new version of Rattle: [build its compiler](#making-the-compiler-yourself), run `tools/pack-rattle.sh`, put both files in a release named `rattle-COMMIT`, and the commit and the sums in `tools/get-rattle.sh`. brille-apps gets it from here too. A new version of Brille: change `version` in `MODULE.bazel`, commit, run `tools/package.sh`, and put both files from `build/release` in a release named `vVERSION`.

## Rules

- A change is done when the tests pass and Bazel proves it. `tools/build.sh` takes code that can't be proved.
- Never weaken a contract to make a proof pass. Change the code, or write down why the contract was wrong.
- No `unsafe`, no axioms, no C, and no code from other projects without its license beside it and a line in `NOTICE`.
- Read files, pastes and the X server's messages as if they were made to do harm. A bad one gives an error, never a panic.
- Look at the pictures: `--snap`, at a scale of 1 and 2, dark and light, and in a small window.
- Measure before and after a change that is about speed, with a build from `--o3`.
- [Limits](docs/limits.md) says what is missing, and [What is proved](docs/proofs.md) what the proofs cover. Change them with the code.
- A number in a README says what it measures, on which machine, and where it is weak.
- Texts are in simple English and in whole words, without abbreviations.
