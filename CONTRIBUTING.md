# Contributing

Reports help most now, above all of these three kinds:

- **Something doesn't work on your desktop.** So far, Brille has only run in test sessions without a screen. Say which desktop and window manager you have, at which scale, and which keyboard layout. A picture helps.
- **An app that you write lacks something**, or the guide leaves you alone somewhere. Say what you wanted to build.
- **A number or a claim in the README is wrong or unfair.** [bench/README.md](bench/README.md) says how we measured. If a test puts Rune or GPUI at a disadvantage, tell us how to run it better.

What is about one of the six apps, such as a file that came back changed, belongs to [brille-apps](https://github.com/pb3975/brille-apps/issues).

For a bug in how something looks or acts, a `--script` that shows it is best, since it does the same on every computer. `--tree` prints what is in a window. [The README](README.md#without-a-window) has both.

For code, read [AGENTS.md](AGENTS.md) first. It has the layout, the commands and the rules. A change is ready when `tools/test.sh`, `tools/window_test.py` and `tools/outside_test.sh` pass, and `tools/bazel.sh test //...` proves it. A repair needs a test that fails without it. Before you start on something large, open an issue and ask.

An AI, Claude, wrote nearly all of this code. Tests, proofs and reviews check it. If you send code that an AI wrote, say so, and check it yourself first.

What you send is under the [Apache License 2.0](LICENSE), like the rest.
