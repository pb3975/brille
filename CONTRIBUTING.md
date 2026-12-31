# Contributing

Reports help most now, above all of these three kinds:

- **Something doesn't work on your desktop.** So far, Brille has only run in test sessions without a screen. Say which desktop and window manager you have, at which scale, and which keyboard layout. A picture helps.
- **An app that you write lacks something**, or the guide leaves you alone somewhere. Say what you wanted to build.
- **A number or a claim here is wrong or unfair.** [bench/README.md](bench/README.md) says how we measured. If that flatters Brille somewhere, tell us how to do it better.

## On a real screen

No test that we have can show these. If you have ten minutes and a desktop, build the gallery and the monitor with `tools/build.sh --o3 examples/gallery examples/monitor`, and tell us what happens, also if all is well:

1. Drag the gallery's edge for a while. Does its content keep up, and does anything flicker or stay black?
2. Watch the monitor's rows glide. Is that smooth, or do they tear or stutter? Say how many frames a second your screen has.
3. Scroll the monitor's list with two fingers on a touchpad, slowly and quickly. Does it stay with your fingers, and in the direction that you know from other apps?
4. Cover the monitor's window, minimize it, and go to another workspace. What does `top` say that `monitor` uses each time?
5. Type in a text field with each of your keyboard layouts, also the signs that need AltGr. Try accents that take two keys too.
6. Move the gallery to a monitor with another scale, or change the scale. Is its text sharp, and the window as large as before?
7. Copy and paste between the gallery and your browser, both ways. Then close the gallery, and paste once more.

What is about one of the six apps, such as a file that came back changed, belongs to [brille-apps](https://github.com/pb3975/brille-apps/issues).

For a bug in how something looks or acts, a `--script` that shows it is best, since we can run it too. `--tree` prints what is in a window. [The README](README.md#without-a-window) has both.

For code, read [AGENTS.md](AGENTS.md) first. It has the layout, the commands and the rules. A change is ready when `tools/test.sh`, `tools/window_test.py` and `tools/outside_test.sh` pass, and `tools/bazel.sh test //...` proves it. A repair needs a test that fails without it. Before you start on something large, open an issue and ask.

An AI, Claude, wrote nearly all of this code. Tests, proofs and reviews check it. If you send code that an AI wrote, say so, and check it yourself first.

What you send is under the [Apache License 2.0](LICENSE), like the rest.
