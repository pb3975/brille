# What is proved

**The library and its examples have no undefined behavior:** no access out of bounds and no use after free, for example. That includes the code that talks to the display and the one that reads PNG files. The same is proved of [the six apps](https://github.com/pb3975/brille-apps).

That holds as far as [Rattle](https://github.com/anthropics/rattle) does. It is a research preview that isn't maintained and isn't security audited, and its makers say that it and its proof checker have known holes.

## What you have to trust

For nearly all of the code, this is what safe Rust promises too. What differs is what you have to trust. Rattle also proves the `unsafe` code of its standard library, and the step from the compiler's inner form of a program to its machine code. Among [other things](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL.md), you still trust:

- **The step before that.** Its makers say that it silently miscompiles some programs, and those can still be proved.
- **The proof checker**, and our check of the proofs of Rattle's library, unless you [do that yourself](../README.md#setting-up).
- **A model of Linux 6.18 and of some processors.** Nothing checks that yours are like it.

## The one crate with contracts

[`brille_kernel`](../crates/kernel) also does what its contracts say. It has about 290 lines of arithmetic on whole numbers, contracts and comments included, of the about 12,300 in the library without its tests and fonts. None of these functions can panic or go on forever:

- `share` divides a length by a list of weights. If these add up to less than 2<sup>64</sup>, one after the other gets what is left, times its weight, divided by the weights that are left, rounded down. The parts add up to exactly that length if a weight is above 0.
- `clip` gives what two rectangles have in common, and `cover` the least one that has both.
- `offset` is 0, half of the room rounded down, or all of it.
- `topmost` finds the last rectangle of a list that has the point.
- `blend` mixes one channel of two colors, rounds to the nearest value, and stays between the two.
- `fill` sets the pixels it was given, as far as the row goes, and no others.

Layout, painting and the hit test call these functions, and are themselves proved only to be memory safe. Glyphs, shadows and see-through fills mix eight pixels at once, with code of their own that isn't proved to do the same as `blend`. A test compares the two for every value that a channel, a color and an opacity can have. So no theorem says that the children of a row fill it, or that a click goes to what is drawn on top.

## What it doesn't mean

- An app can still panic, for example on an index out of range, go on forever, or run out of stack or memory.
- Nothing is proved about how things look, or about the X server at the other end.
- Programs from `tools/build.sh` and `tools/test.sh` skip the prover, so they carry no guarantee at all.
