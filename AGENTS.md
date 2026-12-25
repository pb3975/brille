# Working on Brille

[The guide](docs/guide.md) says how to write an app, what Rattle's Rust dialect lacks, and how to see and test a window without a display. Read it first. Before you change a contract or a proof, read Rattle's own guide for that, `.toolchain/rattle-src/skills/rattle/SKILL.md`.

## Layout

| Path | What it holds |
|---|---|
| `crates/kernel` | The arithmetic below all else: shares of a row, blending, hit tests, fills. Contracts are in `src/`, their terms in `specs/`, the proofs in `proofs/` |
| `crates/paint` | Shapes, fonts, text, pictures and PNG, drawn on the CPU |
| `crates/brille` | Elements, layout, motion, input and the window. `x11/` speaks to the display, and `headless.rt` runs an app without one |
| `crates/kit` | The components: buttons, menus, dialogs and the rest |
| `examples` | `hello`, `gallery` with all components, and `monitor` |
| `apps` | The six sample apps. `office` is what Folio and Tally share |
| `bench` | The comparison with Rune and GPUI |
| `fonts` | The fonts' licenses, and the script that makes the embedded versions |
| `tools` | Everything below |

Only `crates/kernel` has contracts. The rest is in the Rust dialect, for which the prover shows memory safety by itself.

## Commands

| Command | What it does |
|---|---|
| `tools/get-rattle.sh` | Gets the compiler and its library, for all but proving. With `--proofs`, for proving too |
| `tools/build.sh [--o3] FOLDER` | Builds `build/dev/NAME`, or `build/o3/NAME`, with no proofs |
| `tools/test.sh [FOLDER]` | Runs the tests of one crate or of all, with no proofs |
| `tools/window_test.py` | Drives `build/dev/gallery` in a private X11 display, and compares each pixel with a run without a window |
| `tools/bazel.sh test //...` | Proves everything and runs the tests. `//apps/adder/...` is one app |
| `tools/package.sh` | Proves and packs the programs of a release |
| `tools/library.sh` | Builds Rattle's library from its source, if you have made the compiler yourself |
| `tools/pack-rattle.sh` | Makes the files that `tools/get-rattle.sh` gets, once for each version of Rattle |

Several clones can share a toolchain: link `.toolchain` to that of the first.

## CI

`.github/workflows/ci.yml` runs on each push to `main` and on each pull request. One job builds, tests, and drives a real window under Xvfb. The others prove all of it, one app each. While the repository is private, its variable `CI_RUNS_ON` keeps them on our own runners. Those only serve private repositories, so delete the variable when the repository becomes public.

## Releases

A new version of Rattle: build its compiler, run `tools/pack-rattle.sh`, put both files in a release named `rattle-COMMIT`, and the commit and the sums in `tools/get-rattle.sh`. A new version of Brille: change `version` in `MODULE.bazel`, commit, run `tools/package.sh`, and put both files from `build/release` in a release named `vVERSION`.

## Rules

- A change is done when the tests pass and Bazel proves it. `tools/build.sh` takes code that can't be proved.
- Never weaken a contract to make a proof pass. Change the code, or write down why the contract was wrong.
- No `unsafe`, no axioms, no C, and no code from other projects without its license beside it and a line in `NOTICE`.
- Read files, pastes and the X server's messages as if they were made to do harm. A bad one gives an error, never a panic.
- Look at the pictures: `--snap`, at a scale of 1 and 2, dark and light, and in a small window.
- Measure before and after a change that is about speed, with a build from `--o3`.
- A number in a README says what it measures, on which machine, and what the other side does better.
- Texts are in simple English and in whole words, without abbreviations.
