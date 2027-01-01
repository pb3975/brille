# What is proved

**The library and its examples have no undefined behavior:** no access out of bounds and no use after free, for example. That includes the code that talks to the display and the one that reads PNG files. The same is proved of [the six apps](https://github.com/pb3975/brille-apps).

That holds as far as [Rattle](https://github.com/anthropics/rattle) does. It is a research preview that isn't maintained and isn't security audited, and its makers say that it and its proof checker have known holes.

## What you have to trust

For nearly all of the code, this is what safe Rust promises too. What differs is what you have to trust. Rattle also proves the `unsafe` code of its standard library, and the step from the compiler's inner form of a program to its machine code. Among [other things](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL.md), you still trust:

- **The step before that.** Its makers say that it silently miscompiles some programs, and those can still be proved.
- **The proof checker**, and our check of the proofs of Rattle's library, unless you [do that yourself](../README.md#setting-up).
- **A model of Linux 6.18 and of some processors.** Nothing checks that yours are like it.

## The one crate with contracts

[`brille_kernel`](../crates/kernel) also does what its contracts say. It has about 630 lines of arithmetic on whole numbers, contracts and comments included, of the about 14,300 in the library without its tests and fonts. None of these functions can panic or go on forever:

- `share` divides a length by a list of weights. If these add up to less than 2<sup>64</sup>, one after the other gets what is left, times its weight, divided by the weights that are left, rounded down. The parts add up to exactly that length if a weight is above 0.
- `fit` gives each child of a row or a column its length. If there is room left, none gets shorter than it was or longer than it may be, and the lengths and the gaps never add up to more than the space. They add up to exactly the space, unless every child that grows is as long as it may be. If room is missing, they do so too, unless every child that can shrink is as short as it may be.
- `starts` places them. Unless the gap is negative, no two children overlap. And if the lengths and the gaps then fit into the space, every child is inside of it. The last one ends exactly where the space does if they are at the end, or if the room goes between two or more of them, and then the first one starts at 0. It does so too if they are at the start, and if they are in the middle and there is room left, it starts after half of that, rounded down. If the room doesn't go between them, each starts exactly where the one before it ends, plus the gap.
- `needed` is the least length of a row in which the children that grow, each with its part of what the others leave, are as long as they have to be.
- `clip` gives what two rectangles have in common, and `cover` the least one that has both.
- `offset` is 0, half of the room rounded down, or all of it.
- `topmost` finds the last rectangle of a list that has the point.
- `blend` mixes one channel of two colors, rounds to the nearest value, and stays between the two.
- `fill` sets the pixels it was given, as far as the row goes, and no others.

The three for rows count in units of 1/64 of a point, and stop at 8.4 million points: what would start further away starts there, on top of others. That a row is filled is proved only if its gap isn't negative, and its lengths, gaps and weights don't add up to numbers that no layout has: 2<sup>32</sup> units, or 2<sup>64</sup> for the weights.

Layout, painting and the hit test call these functions, and are themselves proved only to be memory safe. So the theorems are about the numbers that layout gives to `fit` and `starts`, and what these give back. That it asks for the right row, and puts each child where they say, is only tested. The painter then rounds edges to whole pixels. Glyphs, shadows and see-through fills mix eight pixels at once, with code of their own that isn't proved to do the same as `blend`. A test compares the two for every value that a channel, a color and an opacity can have. No theorem says that a click goes to what is drawn on top: what is proved of `clip` and `topmost` holds for the list of rectangles that they get, and not for what the painter did with it.

## What it doesn't mean

- An app can still panic, for example on an index out of range, go on forever, or run out of stack or memory.
- Nothing is proved about how things look, or about the X server at the other end.
- Programs from `tools/build.sh` and `tools/test.sh` skip the prover, so they carry no guarantee at all.
